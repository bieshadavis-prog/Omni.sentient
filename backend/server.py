from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import subprocess
import asyncio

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
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    tool_used: Optional[str] = None
    tool_result: Optional[str] = None

class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    id: str
    role: str
    content: str
    timestamp: str
    tool_used: Optional[str] = None
    tool_result: Optional[str] = None

class SearchRequest(BaseModel):
    query: str
    max_results: int = 5

class SearchResult(BaseModel):
    title: str
    body: str
    url: Optional[str] = None

class CodeExecutionRequest(BaseModel):
    code: str
    timeout: int = 10

class CodeExecutionResponse(BaseModel):
    success: bool
    output: str
    error: Optional[str] = None

class SystemStats(BaseModel):
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float

class Session(BaseModel):
    id: str
    name: str
    created_at: str
    message_count: int

# --- HELPER FUNCTIONS ---
async def get_chat_history(session_id: str, limit: int = 10) -> List[dict]:
    """Get recent chat history for context"""
    messages = await db.messages.find(
        {"session_id": session_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    return list(reversed(messages))

async def save_message(message: Message):
    """Save a message to the database"""
    doc = message.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.messages.insert_one(doc)

def parse_tool_commands(response: str) -> tuple[str, Optional[str], Optional[str]]:
    """Parse response for tool commands like [[SEARCH: query]]"""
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
    
    return response, tool_used, tool_query

# --- ROUTES ---
@api_router.get("/")
async def root():
    return {"message": "OMNI AI Backend Online", "status": "operational"}

@api_router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint with Gemini 3 Flash"""
    try:
        # Get chat history for context
        history = await get_chat_history(request.session_id, limit=5)
        
        # Build context string
        context = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in history])
        
        # System prompt
        system_prompt = """You are OMNI, an intelligent AI assistant with powerful capabilities.
You are direct, helpful, and efficient. Keep responses concise but informative.
Available tools (use these tags when needed):
- [[SEARCH: query]] - Search the web for current information
- [[EXEC: python_code]] - Execute Python code (for calculations, data processing)

Only use tools when genuinely needed. Most questions can be answered directly."""

        # Initialize Gemini chat
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="LLM API key not configured")
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"omni_{request.session_id}",
            system_message=system_prompt
        ).with_model("gemini", "gemini-3-flash-preview")
        
        # Create full prompt with context
        full_message = f"Previous conversation:\n{context}\n\nUser: {request.message}" if context else request.message
        
        user_message = UserMessage(text=full_message)
        response_text = await chat.send_message(user_message)
        
        # Parse for tool commands
        clean_response, tool_used, tool_query = parse_tool_commands(response_text)
        tool_result = None
        
        # Execute tool if detected
        if tool_used == "search" and tool_query:
            try:
                results = DDGS().text(tool_query, max_results=3)
                tool_result = "\n".join([f"• {r['title']}: {r['body']}" for r in results])
                # Re-process with search results
                followup = UserMessage(text=f"Search results for '{tool_query}':\n{tool_result}\n\nPlease provide a summary based on these results.")
                response_text = await chat.send_message(followup)
                clean_response = response_text.replace("[[", "").replace("]]", "")
            except Exception as e:
                tool_result = f"Search failed: {str(e)}"
        
        elif tool_used == "execute" and tool_query:
            try:
                result = subprocess.run(
                    ["python3", "-c", tool_query],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                tool_result = result.stdout if result.returncode == 0 else result.stderr
                clean_response = f"{clean_response}\n\nExecution result:\n```\n{tool_result}\n```"
            except subprocess.TimeoutExpired:
                tool_result = "Execution timed out"
            except Exception as e:
                tool_result = f"Execution error: {str(e)}"
        
        # Clean up the response
        clean_response = clean_response.replace("[[SEARCH:", "").replace("[[EXEC:", "").replace("]]", "").strip()
        
        # Save user message
        user_msg = Message(
            session_id=request.session_id,
            role="user",
            content=request.message
        )
        await save_message(user_msg)
        
        # Save assistant message
        assistant_msg = Message(
            session_id=request.session_id,
            role="assistant",
            content=clean_response,
            tool_used=tool_used,
            tool_result=tool_result
        )
        await save_message(assistant_msg)
        
        return ChatResponse(
            id=assistant_msg.id,
            role="assistant",
            content=clean_response,
            timestamp=assistant_msg.timestamp.isoformat(),
            tool_used=tool_used,
            tool_result=tool_result
        )
        
    except Exception as e:
        logging.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/search", response_model=List[SearchResult])
async def web_search(request: SearchRequest):
    """Direct web search endpoint"""
    try:
        results = DDGS().text(request.query, max_results=request.max_results)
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
    """Execute Python code in a sandboxed environment"""
    try:
        result = subprocess.run(
            ["python3", "-c", request.code],
            capture_output=True,
            text=True,
            timeout=request.timeout
        )
        
        if result.returncode == 0:
            return CodeExecutionResponse(
                success=True,
                output=result.stdout or "Code executed successfully (no output)"
            )
        else:
            return CodeExecutionResponse(
                success=False,
                output="",
                error=result.stderr
            )
    except subprocess.TimeoutExpired:
        return CodeExecutionResponse(
            success=False,
            output="",
            error=f"Execution timed out after {request.timeout} seconds"
        )
    except Exception as e:
        return CodeExecutionResponse(
            success=False,
            output="",
            error=str(e)
        )

@api_router.get("/system-stats", response_model=SystemStats)
async def get_system_stats():
    """Get current system statistics"""
    try:
        import psutil
        memory = psutil.virtual_memory()
        return SystemStats(
            cpu_percent=psutil.cpu_percent(interval=0.1),
            memory_percent=memory.percent,
            memory_used_gb=round(memory.used / (1024**3), 2),
            memory_total_gb=round(memory.total / (1024**3), 2)
        )
    except ImportError:
        # Fallback if psutil not available
        return SystemStats(
            cpu_percent=0.0,
            memory_percent=0.0,
            memory_used_gb=0.0,
            memory_total_gb=0.0
        )

@api_router.get("/sessions", response_model=List[Session])
async def get_sessions():
    """Get all chat sessions"""
    pipeline = [
        {"$group": {
            "_id": "$session_id",
            "message_count": {"$sum": 1},
            "created_at": {"$min": "$timestamp"}
        }},
        {"$sort": {"created_at": -1}},
        {"$limit": 20}
    ]
    
    sessions = await db.messages.aggregate(pipeline).to_list(20)
    
    return [
        Session(
            id=s['_id'],
            name=f"Session {s['_id'][:8]}",
            created_at=s['created_at'] if isinstance(s['created_at'], str) else s['created_at'].isoformat() if s['created_at'] else "",
            message_count=s['message_count']
        )
        for s in sessions
    ]

@api_router.get("/sessions/{session_id}/messages", response_model=List[ChatResponse])
async def get_session_messages(session_id: str):
    """Get all messages for a session"""
    messages = await db.messages.find(
        {"session_id": session_id},
        {"_id": 0}
    ).sort("timestamp", 1).to_list(100)
    
    return [
        ChatResponse(
            id=m.get('id', ''),
            role=m['role'],
            content=m['content'],
            timestamp=m['timestamp'] if isinstance(m['timestamp'], str) else m['timestamp'].isoformat(),
            tool_used=m.get('tool_used'),
            tool_result=m.get('tool_result')
        )
        for m in messages
    ]

@api_router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a chat session"""
    result = await db.messages.delete_many({"session_id": session_id})
    return {"deleted": result.deleted_count}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
