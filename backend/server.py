from fastapi import FastAPI, APIRouter, HTTPException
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
import random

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

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ============== PERSONAS ==============
PERSONAS = {
    "default": {
        "name": "OMNI",
        "emoji": "⚡",
        "color": "#3B82F6",
        "prompt": "You are OMNI, the ultimate AI assistant. Be helpful, intelligent, and occasionally witty."
    },
    "genius": {
        "name": "Genius",
        "emoji": "🧠",
        "color": "#8B5CF6",
        "prompt": "You are OMNI in Genius mode. Provide deep, analytical insights. Think like a polymath."
    },
    "creative": {
        "name": "Creative",
        "emoji": "🎨",
        "color": "#EC4899",
        "prompt": "You are OMNI in Creative mode. Be imaginative, artistic, and think outside the box."
    },
    "coder": {
        "name": "Coder",
        "emoji": "💻",
        "color": "#10B981",
        "prompt": "You are OMNI in Coder mode. Focus on code, technical details, and best practices."
    },
    "coach": {
        "name": "Coach",
        "emoji": "💪",
        "color": "#F59E0B",
        "prompt": "You are OMNI in Coach mode. Be motivating, supportive, and help users achieve their goals."
    },
    "zen": {
        "name": "Zen",
        "emoji": "🧘",
        "color": "#06B6D4",
        "prompt": "You are OMNI in Zen mode. Be calm, mindful, and provide thoughtful, peaceful guidance."
    }
}

# ============== MODELS ==============
class Message(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    role: str
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    persona: str = "default"
    mood: Optional[str] = None

class ChatRequest(BaseModel):
    session_id: str
    message: str
    persona: str = "default"

class ChatResponse(BaseModel):
    id: str
    content: str
    timestamp: str
    persona: str
    suggestions: List[str] = []
    mood: Optional[str] = None

class UserProfile(BaseModel):
    id: str = "default"
    name: str = ""
    favorite_persona: str = "default"
    total_chats: int = 0
    streak_days: int = 0
    achievements: List[str] = []
    notes: List[Dict[str, str]] = []
    created_at: str = ""

class Note(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    content: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class Achievement(BaseModel):
    id: str
    name: str
    description: str
    icon: str
    unlocked: bool = False

# ============== ACHIEVEMENTS ==============
ACHIEVEMENTS = [
    {"id": "first_chat", "name": "First Contact", "description": "Send your first message", "icon": "🎉"},
    {"id": "night_owl", "name": "Night Owl", "description": "Chat after midnight", "icon": "🦉"},
    {"id": "early_bird", "name": "Early Bird", "description": "Chat before 6 AM", "icon": "🐦"},
    {"id": "code_master", "name": "Code Master", "description": "Execute 10 code snippets", "icon": "💻"},
    {"id": "curious_mind", "name": "Curious Mind", "description": "Ask 50 questions", "icon": "🔍"},
    {"id": "polyglot", "name": "Polyglot", "description": "Use 3 different personas", "icon": "🎭"},
    {"id": "note_taker", "name": "Note Taker", "description": "Save 5 notes", "icon": "📝"},
    {"id": "streak_3", "name": "On Fire", "description": "3 day chat streak", "icon": "🔥"},
    {"id": "streak_7", "name": "Unstoppable", "description": "7 day chat streak", "icon": "⚡"},
    {"id": "power_user", "name": "Power User", "description": "Send 100 messages", "icon": "🚀"},
]

# ============== HELPERS ==============
def detect_mood(text: str) -> str:
    """Simple mood detection from text"""
    text_lower = text.lower()
    if any(w in text_lower for w in ["happy", "great", "awesome", "love", "excited", "amazing"]):
        return "positive"
    elif any(w in text_lower for w in ["sad", "bad", "terrible", "hate", "angry", "frustrated"]):
        return "negative"
    elif any(w in text_lower for w in ["help", "how", "what", "why", "?", "explain"]):
        return "curious"
    return "neutral"

def generate_suggestions(content: str, persona: str) -> List[str]:
    """Generate follow-up suggestions based on response"""
    suggestions = []
    if "code" in content.lower() or "```" in content:
        suggestions.append("Explain this code")
        suggestions.append("How can I improve it?")
    elif "?" in content:
        suggestions.append("Tell me more")
        suggestions.append("Give me an example")
    else:
        suggestions.append("Continue")
        suggestions.append("Summarize this")
    
    if persona == "coder":
        suggestions.append("Show me the code")
    elif persona == "creative":
        suggestions.append("Make it more creative")
    
    return suggestions[:3]

async def get_user_profile() -> UserProfile:
    profile = await db.user_profile.find_one({"id": "default"}, {"_id": 0})
    if profile:
        return UserProfile(**profile)
    return UserProfile(created_at=datetime.now(timezone.utc).isoformat())

async def save_user_profile(profile: UserProfile):
    await db.user_profile.update_one(
        {"id": "default"},
        {"$set": profile.model_dump()},
        upsert=True
    )

async def check_achievements(profile: UserProfile) -> List[str]:
    """Check and unlock new achievements"""
    new_achievements = []
    
    if profile.total_chats >= 1 and "first_chat" not in profile.achievements:
        profile.achievements.append("first_chat")
        new_achievements.append("First Contact")
    
    if profile.total_chats >= 100 and "power_user" not in profile.achievements:
        profile.achievements.append("power_user")
        new_achievements.append("Power User")
    
    if profile.streak_days >= 3 and "streak_3" not in profile.achievements:
        profile.achievements.append("streak_3")
        new_achievements.append("On Fire")
    
    if profile.streak_days >= 7 and "streak_7" not in profile.achievements:
        profile.achievements.append("streak_7")
        new_achievements.append("Unstoppable")
    
    if len(profile.notes) >= 5 and "note_taker" not in profile.achievements:
        profile.achievements.append("note_taker")
        new_achievements.append("Note Taker")
    
    hour = datetime.now().hour
    if hour >= 0 and hour < 5 and "night_owl" not in profile.achievements:
        profile.achievements.append("night_owl")
        new_achievements.append("Night Owl")
    
    if hour >= 5 and hour < 7 and "early_bird" not in profile.achievements:
        profile.achievements.append("early_bird")
        new_achievements.append("Early Bird")
    
    return new_achievements

# ============== ROUTES ==============
@api_router.get("/")
async def root():
    return {"status": "OMNI Online", "version": "4.0", "tagline": "Your Ultimate AI Companion"}

@api_router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint"""
    try:
        # Get persona
        persona = PERSONAS.get(request.persona, PERSONAS["default"])
        
        # Get recent history
        history = await db.messages.find(
            {"session_id": request.session_id},
            {"_id": 0}
        ).sort("timestamp", -1).limit(5).to_list(5)
        history = list(reversed(history))
        
        context = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in history])
        
        # Get user profile for personalization
        profile = await get_user_profile()
        name_context = f"The user's name is {profile.name}. " if profile.name else ""
        
        # Detect mood
        mood = detect_mood(request.message)
        
        # Build system prompt
        system_prompt = f"""{persona['prompt']}

{name_context}Keep responses concise but helpful. Be conversational.
If the user seems {mood}, respond appropriately.
You can use these tools when needed:
- [[SEARCH: query]] - Search the web
- [[CODE: python_code]] - Execute Python code
- [[NOTE: content]] - Save a note for the user"""

        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="API key not configured")
        
        chat_instance = LlmChat(
            api_key=api_key,
            session_id=f"omni_{request.session_id}",
            system_message=system_prompt
        ).with_model("gemini", "gemini-3-flash-preview")
        
        full_message = f"Context:\n{context}\n\nUser: {request.message}" if context else request.message
        user_message = UserMessage(text=full_message)
        response_text = await chat_instance.send_message(user_message)
        
        # Process tool commands
        if "[[SEARCH:" in response_text:
            query = response_text.split("[[SEARCH:")[1].split("]]")[0].strip()
            try:
                results = DDGS().text(query, max_results=3)
                search_data = "\n".join([f"• {r['title']}: {r['body']}" for r in results])
                followup = UserMessage(text=f"Search results for '{query}':\n{search_data}\n\nSummarize briefly.")
                response_text = await chat_instance.send_message(followup)
            except:
                pass
        
        if "[[CODE:" in response_text:
            code = response_text.split("[[CODE:")[1].split("]]")[0].strip()
            try:
                result = subprocess.run(["python3", "-c", code], capture_output=True, text=True, timeout=5)
                output = result.stdout if result.returncode == 0 else result.stderr
                response_text = f"{response_text}\n\n**Output:**\n```\n{output}\n```"
            except:
                pass
        
        if "[[NOTE:" in response_text:
            note_content = response_text.split("[[NOTE:")[1].split("]]")[0].strip()
            profile.notes.append({"content": note_content, "created_at": datetime.now(timezone.utc).isoformat()})
            await save_user_profile(profile)
        
        # Clean response
        response_text = response_text.replace("[[SEARCH:", "").replace("[[CODE:", "").replace("[[NOTE:", "").replace("]]", "").strip()
        
        # Generate suggestions
        suggestions = generate_suggestions(response_text, request.persona)
        
        # Save messages
        user_msg = Message(session_id=request.session_id, role="user", content=request.message, persona=request.persona, mood=mood)
        await db.messages.insert_one({**user_msg.model_dump(), "timestamp": user_msg.timestamp.isoformat()})
        
        assistant_msg = Message(session_id=request.session_id, role="assistant", content=response_text, persona=request.persona)
        await db.messages.insert_one({**assistant_msg.model_dump(), "timestamp": assistant_msg.timestamp.isoformat()})
        
        # Update profile
        profile.total_chats += 1
        await check_achievements(profile)
        await save_user_profile(profile)
        
        return ChatResponse(
            id=assistant_msg.id,
            content=response_text,
            timestamp=assistant_msg.timestamp.isoformat(),
            persona=request.persona,
            suggestions=suggestions,
            mood=mood
        )
        
    except Exception as e:
        logging.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/personas")
async def get_personas():
    """Get all available personas"""
    return [{"id": k, **v} for k, v in PERSONAS.items()]

@api_router.get("/profile", response_model=UserProfile)
async def get_profile():
    return await get_user_profile()

@api_router.put("/profile")
async def update_profile(name: str = "", favorite_persona: str = "default"):
    profile = await get_user_profile()
    if name:
        profile.name = name
    profile.favorite_persona = favorite_persona
    await save_user_profile(profile)
    return profile

@api_router.get("/achievements")
async def get_achievements():
    profile = await get_user_profile()
    return [
        {**a, "unlocked": a["id"] in profile.achievements}
        for a in ACHIEVEMENTS
    ]

@api_router.get("/notes")
async def get_notes():
    profile = await get_user_profile()
    return profile.notes

@api_router.post("/notes")
async def add_note(note: Note):
    profile = await get_user_profile()
    profile.notes.append({"id": note.id, "title": note.title, "content": note.content, "created_at": note.created_at})
    await check_achievements(profile)
    await save_user_profile(profile)
    return {"success": True}

@api_router.delete("/notes/{note_id}")
async def delete_note(note_id: str):
    profile = await get_user_profile()
    profile.notes = [n for n in profile.notes if n.get("id") != note_id]
    await save_user_profile(profile)
    return {"success": True}

@api_router.get("/sessions")
async def get_sessions():
    pipeline = [
        {"$sort": {"timestamp": -1}},
        {"$group": {"_id": "$session_id", "count": {"$sum": 1}, "last": {"$first": "$content"}, "created": {"$min": "$timestamp"}}},
        {"$sort": {"created": -1}},
        {"$limit": 20}
    ]
    sessions = await db.messages.aggregate(pipeline).to_list(20)
    return [{"id": s["_id"], "messages": s["count"], "preview": s["last"][:50] if s["last"] else "", "created": s["created"]} for s in sessions]

@api_router.get("/sessions/{session_id}/messages")
async def get_session_messages(session_id: str):
    messages = await db.messages.find({"session_id": session_id}, {"_id": 0}).sort("timestamp", 1).to_list(100)
    return messages

@api_router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    await db.messages.delete_many({"session_id": session_id})
    return {"success": True}

@api_router.get("/stats")
async def get_stats():
    """Get system and usage stats"""
    try:
        import psutil
        profile = await get_user_profile()
        return {
            "cpu": psutil.cpu_percent(),
            "memory": psutil.virtual_memory().percent,
            "total_chats": profile.total_chats,
            "achievements": len(profile.achievements),
            "notes": len(profile.notes),
            "streak": profile.streak_days
        }
    except:
        return {"cpu": 0, "memory": 0, "total_chats": 0, "achievements": 0, "notes": 0, "streak": 0}

@api_router.get("/daily-tip")
async def get_daily_tip():
    """Get a random tip or fact"""
    tips = [
        {"tip": "Try different personas for different tasks!", "icon": "🎭"},
        {"tip": "Use voice input for hands-free chatting", "icon": "🎤"},
        {"tip": "Save important info as notes with [[NOTE: content]]", "icon": "📝"},
        {"tip": "Ask OMNI to search the web for current info", "icon": "🔍"},
        {"tip": "Execute Python code by asking OMNI to run it", "icon": "💻"},
        {"tip": "Your streak increases each day you chat!", "icon": "🔥"},
        {"tip": "Unlock achievements by using different features", "icon": "🏆"},
        {"tip": "Try the Zen persona for mindful conversations", "icon": "🧘"},
    ]
    return random.choice(tips)

@api_router.post("/execute")
async def execute_code(code: str):
    """Execute Python code"""
    try:
        result = subprocess.run(["python3", "-c", code], capture_output=True, text=True, timeout=10)
        return {"success": result.returncode == 0, "output": result.stdout or result.stderr}
    except Exception as e:
        return {"success": False, "output": str(e)}

@api_router.post("/search")
async def web_search(query: str, max_results: int = 5):
    """Search the web"""
    try:
        results = DDGS().text(query, max_results=max_results)
        return [{"title": r.get("title"), "body": r.get("body"), "url": r.get("href")} for r in results]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)

@app.on_event("shutdown")
async def shutdown():
    client.close()
