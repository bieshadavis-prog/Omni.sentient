from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import subprocess
import asyncio
import base64
import json

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Emergent LLM Integration
from emergentintegrations.llm.chat import LlmChat, UserMessage

# Web Search
from duckduckgo_search import DDGS

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# --- MODELS ---
class Message(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    role: str
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    tool_used: Optional[str] = None
    tool_result: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class ChatRequest(BaseModel):
    session_id: str
    message: str
    temperature: float = 0.7
    max_tokens: int = 2048
    model: str = "gemini-3-flash-preview"
    provider: str = "gemini"
    system_prompt: Optional[str] = None

class ChatResponse(BaseModel):
    id: str
    role: str
    content: str
    timestamp: str
    tool_used: Optional[str] = None
    tool_result: Optional[str] = None
    tokens_used: Optional[int] = None

class SearchRequest(BaseModel):
    query: str
    max_results: int = 5
    region: str = "wt-wt"
    safe_search: str = "moderate"

class SearchResult(BaseModel):
    title: str
    body: str
    url: Optional[str] = None

class CodeExecutionRequest(BaseModel):
    code: str
    language: str = "python"
    timeout: int = 10

class CodeExecutionResponse(BaseModel):
    success: bool
    output: str
    error: Optional[str] = None
    execution_time: float = 0.0

class SystemStats(BaseModel):
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float
    disk_percent: float
    network_sent_mb: float
    network_recv_mb: float
    uptime_hours: float
    temperature: Optional[float] = None

class Session(BaseModel):
    id: str
    name: str
    created_at: str
    message_count: int
    last_message: Optional[str] = None

class UserSettings(BaseModel):
    id: str = "default"
    temperature: float = 0.7
    max_tokens: int = 2048
    model: str = "gemini-3-flash-preview"
    provider: str = "gemini"
    voice_enabled: bool = True
    voice_speed: float = 1.0
    voice_pitch: float = 1.0
    voice_language: str = "en-US"
    theme: str = "dark"
    auto_save: bool = True
    show_timestamps: bool = True
    show_tokens: bool = False
    compact_mode: bool = False
    keyboard_shortcuts: bool = True
    notification_sound: bool = True
    system_prompt: str = "You are OMNI, the most powerful AI assistant. You are direct, intelligent, and helpful."

class QuickAction(BaseModel):
    id: str
    name: str
    icon: str
    prompt: str
    category: str

# --- HELPER FUNCTIONS ---
async def get_chat_history(session_id: str, limit: int = 10) -> List[dict]:
    messages = await db.messages.find(
        {"session_id": session_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    return list(reversed(messages))

async def save_message(message: Message):
    doc = message.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.messages.insert_one(doc)

def parse_tool_commands(response: str) -> tuple[str, Optional[str], Optional[str]]:
    tool_used = None
    tool_query = None
    
    if "[[SEARCH:" in response:
        start = response.find("[[SEARCH:") + 9
        end = response.find("]]", start)
        if end > start:
            tool_query = response[start:end].strip()
            tool_used = "search"
    elif "[[EXEC:" in response:
        start = response.find("[[EXEC:") + 7
        end = response.find("]]", start)
        if end > start:
            tool_query = response[start:end].strip()
            tool_used = "execute"
    elif "[[ANALYZE:" in response:
        start = response.find("[[ANALYZE:") + 10
        end = response.find("]]", start)
        if end > start:
            tool_query = response[start:end].strip()
            tool_used = "analyze"
    
    return response, tool_used, tool_query

# --- ROUTES ---
@api_router.get("/")
async def root():
    return {"message": "OMNI AI Backend Online", "status": "operational", "version": "2.0"}

@api_router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint with configurable AI"""
    import time
    start_time = time.time()
    
    try:
        history = await get_chat_history(request.session_id, limit=5)
        context = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in history])
        
        system_prompt = request.system_prompt or """You are OMNI, the most powerful AI assistant ever created.
You are direct, intelligent, efficient, and omniscient. Keep responses concise but comprehensive.
Available tools (use these tags ONLY when genuinely needed):
- [[SEARCH: query]] - Search the live web for current information
- [[EXEC: python_code]] - Execute Python code for calculations, data processing, file operations
- [[ANALYZE: topic]] - Deep analysis of complex topics

Most questions can be answered directly from your vast knowledge. Only use tools when truly necessary."""

        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="LLM API key not configured")
        
        chat_instance = LlmChat(
            api_key=api_key,
            session_id=f"omni_{request.session_id}",
            system_message=system_prompt
        ).with_model(request.provider, request.model)
        
        full_message = f"Previous conversation:\n{context}\n\nUser: {request.message}" if context else request.message
        
        user_message = UserMessage(text=full_message)
        response_text = await chat_instance.send_message(user_message)
        
        clean_response, tool_used, tool_query = parse_tool_commands(response_text)
        tool_result = None
        
        if tool_used == "search" and tool_query:
            try:
                results = DDGS().text(tool_query, max_results=3)
                tool_result = "\n".join([f"• {r['title']}: {r['body']}" for r in results])
                followup = UserMessage(text=f"Search results for '{tool_query}':\n{tool_result}\n\nProvide a comprehensive summary.")
                response_text = await chat_instance.send_message(followup)
                clean_response = response_text.replace("[[", "").replace("]]", "")
            except Exception as e:
                tool_result = f"Search failed: {str(e)}"
        
        elif tool_used == "execute" and tool_query:
            try:
                exec_start = time.time()
                result = subprocess.run(
                    ["python3", "-c", tool_query],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                exec_time = time.time() - exec_start
                tool_result = result.stdout if result.returncode == 0 else result.stderr
                clean_response = f"{clean_response}\n\n**Execution result** ({exec_time:.2f}s):\n```\n{tool_result}\n```"
            except subprocess.TimeoutExpired:
                tool_result = "Execution timed out"
            except Exception as e:
                tool_result = f"Execution error: {str(e)}"
        
        clean_response = clean_response.replace("[[SEARCH:", "").replace("[[EXEC:", "").replace("[[ANALYZE:", "").replace("]]", "").strip()
        
        user_msg = Message(
            session_id=request.session_id,
            role="user",
            content=request.message
        )
        await save_message(user_msg)
        
        assistant_msg = Message(
            session_id=request.session_id,
            role="assistant",
            content=clean_response,
            tool_used=tool_used,
            tool_result=tool_result,
            metadata={"model": request.model, "temperature": request.temperature}
        )
        await save_message(assistant_msg)
        
        return ChatResponse(
            id=assistant_msg.id,
            role="assistant",
            content=clean_response,
            timestamp=assistant_msg.timestamp.isoformat(),
            tool_used=tool_used,
            tool_result=tool_result,
            tokens_used=len(clean_response.split()) * 2  # Rough estimate
        )
        
    except Exception as e:
        logging.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/search", response_model=List[SearchResult])
async def web_search(request: SearchRequest):
    """Enhanced web search with filters"""
    try:
        results = DDGS().text(
            request.query, 
            max_results=request.max_results,
            region=request.region,
            safesearch=request.safe_search
        )
        return [
            SearchResult(
                title=r.get('title', ''),
                body=r.get('body', ''),
                url=r.get('href', '')
            )
            for r in results
        ]
    except Exception as e:
        logging.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/execute", response_model=CodeExecutionResponse)
async def execute_code(request: CodeExecutionRequest):
    """Execute code with multiple language support"""
    import time
    start_time = time.time()
    
    try:
        if request.language == "python":
            cmd = ["python3", "-c", request.code]
        elif request.language == "node":
            cmd = ["node", "-e", request.code]
        elif request.language == "bash":
            cmd = ["bash", "-c", request.code]
        else:
            return CodeExecutionResponse(
                success=False,
                output="",
                error=f"Unsupported language: {request.language}"
            )
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=request.timeout
        )
        
        execution_time = time.time() - start_time
        
        if result.returncode == 0:
            return CodeExecutionResponse(
                success=True,
                output=result.stdout or "Code executed successfully (no output)",
                execution_time=execution_time
            )
        else:
            return CodeExecutionResponse(
                success=False,
                output="",
                error=result.stderr,
                execution_time=execution_time
            )
    except subprocess.TimeoutExpired:
        return CodeExecutionResponse(
            success=False,
            output="",
            error=f"Execution timed out after {request.timeout} seconds",
            execution_time=request.timeout
        )
    except Exception as e:
        return CodeExecutionResponse(
            success=False,
            output="",
            error=str(e)
        )

@api_router.get("/system-stats", response_model=SystemStats)
async def get_system_stats():
    """Comprehensive system statistics including temperature"""
    try:
        import psutil
        import time
        
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        net = psutil.net_io_counters()
        boot_time = psutil.boot_time()
        uptime = (time.time() - boot_time) / 3600
        
        # Try to get temperature (works on some systems)
        temp = None
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    if entries:
                        temp = entries[0].current
                        break
        except:
            pass
        
        return SystemStats(
            cpu_percent=psutil.cpu_percent(interval=0.1),
            memory_percent=memory.percent,
            memory_used_gb=round(memory.used / (1024**3), 2),
            memory_total_gb=round(memory.total / (1024**3), 2),
            disk_percent=disk.percent,
            network_sent_mb=round(net.bytes_sent / (1024**2), 2),
            network_recv_mb=round(net.bytes_recv / (1024**2), 2),
            uptime_hours=round(uptime, 2),
            temperature=temp
        )
    except ImportError:
        return SystemStats(
            cpu_percent=0.0,
            memory_percent=0.0,
            memory_used_gb=0.0,
            memory_total_gb=0.0,
            disk_percent=0.0,
            network_sent_mb=0.0,
            network_recv_mb=0.0,
            uptime_hours=0.0,
            temperature=None
        )

@api_router.get("/sessions", response_model=List[Session])
async def get_sessions():
    """Get all chat sessions with last message preview"""
    pipeline = [
        {"$sort": {"timestamp": -1}},
        {"$group": {
            "_id": "$session_id",
            "message_count": {"$sum": 1},
            "created_at": {"$min": "$timestamp"},
            "last_message": {"$first": "$content"}
        }},
        {"$sort": {"created_at": -1}},
        {"$limit": 50}
    ]
    
    sessions = await db.messages.aggregate(pipeline).to_list(50)
    
    return [
        Session(
            id=s['_id'],
            name=f"Session {s['_id'][:8]}",
            created_at=s['created_at'] if isinstance(s['created_at'], str) else str(s['created_at']),
            message_count=s['message_count'],
            last_message=s['last_message'][:50] + "..." if s['last_message'] and len(s['last_message']) > 50 else s['last_message']
        )
        for s in sessions
    ]

@api_router.get("/sessions/{session_id}/messages", response_model=List[ChatResponse])
async def get_session_messages(session_id: str):
    messages = await db.messages.find(
        {"session_id": session_id},
        {"_id": 0}
    ).sort("timestamp", 1).to_list(100)
    
    return [
        ChatResponse(
            id=m.get('id', ''),
            role=m['role'],
            content=m['content'],
            timestamp=m['timestamp'] if isinstance(m['timestamp'], str) else str(m['timestamp']),
            tool_used=m.get('tool_used'),
            tool_result=m.get('tool_result')
        )
        for m in messages
    ]

@api_router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    result = await db.messages.delete_many({"session_id": session_id})
    return {"deleted": result.deleted_count}

@api_router.put("/sessions/{session_id}/rename")
async def rename_session(session_id: str, name: str):
    """Rename a session"""
    await db.session_names.update_one(
        {"session_id": session_id},
        {"$set": {"name": name}},
        upsert=True
    )
    return {"success": True, "name": name}

# Settings Management
@api_router.get("/settings", response_model=UserSettings)
async def get_settings():
    settings = await db.settings.find_one({"id": "default"}, {"_id": 0})
    if settings:
        return UserSettings(**settings)
    return UserSettings()

@api_router.put("/settings", response_model=UserSettings)
async def update_settings(settings: UserSettings):
    await db.settings.update_one(
        {"id": "default"},
        {"$set": settings.model_dump()},
        upsert=True
    )
    return settings

# Quick Actions
@api_router.get("/quick-actions", response_model=List[QuickAction])
async def get_quick_actions():
    """Get predefined quick actions"""
    return [
        QuickAction(id="1", name="Web Search", icon="search", prompt="Search the web for: ", category="search"),
        QuickAction(id="2", name="Calculate", icon="calculator", prompt="Calculate: ", category="compute"),
        QuickAction(id="3", name="Write Code", icon="code", prompt="Write Python code to: ", category="code"),
        QuickAction(id="4", name="Explain", icon="book-open", prompt="Explain in simple terms: ", category="learn"),
        QuickAction(id="5", name="Summarize", icon="file-text", prompt="Summarize this: ", category="text"),
        QuickAction(id="6", name="Translate", icon="globe", prompt="Translate to English: ", category="text"),
        QuickAction(id="7", name="Debug Code", icon="bug", prompt="Debug this code: ", category="code"),
        QuickAction(id="8", name="Brainstorm", icon="lightbulb", prompt="Give me 10 ideas for: ", category="creative"),
        QuickAction(id="9", name="Compare", icon="git-compare", prompt="Compare and contrast: ", category="analysis"),
        QuickAction(id="10", name="Step by Step", icon="list-ordered", prompt="Explain step by step how to: ", category="learn"),
    ]

# Available Models
@api_router.get("/models")
async def get_available_models():
    """Get list of available AI models"""
    return {
        "models": [
            {"provider": "gemini", "model": "gemini-3-flash-preview", "name": "Gemini 3 Flash", "speed": "fast", "quality": "high"},
            {"provider": "gemini", "model": "gemini-3-pro-preview", "name": "Gemini 3 Pro", "speed": "medium", "quality": "highest"},
            {"provider": "gemini", "model": "gemini-2.5-flash", "name": "Gemini 2.5 Flash", "speed": "fastest", "quality": "good"},
            {"provider": "openai", "model": "gpt-5.2", "name": "GPT-5.2", "speed": "medium", "quality": "highest"},
            {"provider": "openai", "model": "gpt-4o", "name": "GPT-4o", "speed": "fast", "quality": "high"},
            {"provider": "anthropic", "model": "claude-sonnet-4-5-20250929", "name": "Claude Sonnet 4.5", "speed": "medium", "quality": "highest"},
        ]
    }

# Export/Import Sessions
@api_router.get("/sessions/{session_id}/export")
async def export_session(session_id: str):
    """Export a session as JSON"""
    messages = await db.messages.find(
        {"session_id": session_id},
        {"_id": 0}
    ).sort("timestamp", 1).to_list(1000)
    
    return {
        "session_id": session_id,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "messages": messages
    }

@api_router.post("/sessions/import")
async def import_session(data: dict):
    """Import a session from JSON"""
    new_session_id = str(uuid.uuid4())
    messages = data.get("messages", [])
    
    for msg in messages:
        msg["session_id"] = new_session_id
        msg["id"] = str(uuid.uuid4())
        await db.messages.insert_one(msg)
    
    return {"session_id": new_session_id, "imported_messages": len(messages)}

# PWA Manifest endpoint
@api_router.get("/manifest.json")
async def get_manifest():
    """PWA Manifest for Android installation"""
    return {
        "name": "OMNI AI",
        "short_name": "OMNI",
        "description": "The most powerful AI assistant",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#050505",
        "theme_color": "#3B82F6",
        "icons": [
            {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}
        ]
    }

# Include the router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
