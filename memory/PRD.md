# OMNI AI - Product Requirements Document

## Overview
OMNI AI is the most powerful AI assistant web application with comprehensive controls, voice interaction, web search, code execution, image analysis, AI personas, and Android PWA support.

## Original Problem Statement
Build a full-stack web application for OMNI AI with voice recognition, web search, code execution, image analysis, name memory, device hardware monitoring, and AI personas using Gemini 3 Flash. User requested very simplistic design and all possible controls.

## User Personas
1. **Power Users** - Developers and tech enthusiasts who want full control over AI behavior
2. **Mobile Users** - Android users who want an installable AI assistant
3. **Voice Users** - Users who prefer hands-free interaction

## Core Requirements (Static)
- AI Chat with Gemini 3 Flash integration
- Voice input/output (Web Speech API)
- Web search (DuckDuckGo)
- Code execution sandbox
- Image analysis
- Session management
- System monitoring
- Name memory/personalization

## What's Been Implemented ✅

### v3.0 - Ultimate Controls Update (Jan 31, 2026)
**New Features:**
- **User Profile & Name Memory**: OMNI remembers your name and personalizes responses
- **8 AI Personas**: Professional, Creative, Technical, Friendly, Concise, Mentor, Analyst, Charismatic
- **Image Analysis**: Upload images for AI analysis
- **Enhanced Hardware Monitor**: CPU (cores, frequency), Memory (used/available/total), Disk, Network, Uptime, Battery, Platform
- **Sliding Sidebar**: Smooth slide-in/out animation with cubic-bezier easing

**Backend Endpoints:**
- /api/profile - GET/PUT user profile
- /api/profile/set-name - Quick name setter
- /api/personas - List 8 personas
- /api/analyze-image - Image analysis
- Enhanced /api/system-stats with cpu_count, cpu_freq, memory_available, battery, platform

**Frontend:**
- Profile modal for name input (auto-prompts new users)
- User card in sidebar showing name and message count
- Persona selector modal with 8 options
- Hardware modal with detailed system info
- Image upload button in command bar
- Sliding sidebar animation

### v2.0 - Full Controls Update
- Settings: Temperature, Max Tokens, System Prompt
- Voice: Speed, Pitch, Language (10 options)
- Display: Timestamps, Token count, Compact mode
- Model Selector: 6 AI models
- Quick Actions: 12 presets
- Keyboard Shortcuts
- Session Export/Import
- Android PWA

### v1.0 - MVP
- Basic chat with Gemini 3 Flash
- Voice input/output
- Web search
- Code execution
- Dark minimal UI

## Prioritized Backlog

### P0 - Critical
- None - All critical features implemented

### P1 - High Priority
- Custom user-defined quick actions
- Chat sharing via URL
- Multi-language UI

### P2 - Medium Priority
- Code syntax highlighting
- Voice wake word
- Offline mode

## Technical Architecture
```
Frontend (React + PWA)
├── App.js - Main component with modals
├── App.css - Dark theme with animations
└── manifest.json - PWA config

Backend (FastAPI)
├── server.py - All API endpoints
├── PERSONAS dict - 8 AI personality configs
└── MongoDB - Messages/Settings/Profile
```

## Next Tasks
1. Add custom quick actions
2. Implement chat sharing
3. Add code syntax highlighting

