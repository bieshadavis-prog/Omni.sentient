# OMNI AI - Product Requirements Document

## Overview
OMNI AI is the most powerful AI assistant web application with comprehensive controls, voice interaction, web search, code execution, and Android PWA support.

## Original Problem Statement
Build a full-stack web application for OMNI AI with voice recognition, web search, code execution, phone integration using Gemini 3 Flash. User requested very simplistic design and all possible controls.

## User Personas
1. **Power Users** - Developers and tech enthusiasts who want full control over AI behavior
2. **Mobile Users** - Android users who want an installable AI assistant
3. **Voice Users** - Users who prefer hands-free interaction

## Core Requirements (Static)
- AI Chat with Gemini 3 Flash integration
- Voice input/output (Web Speech API)
- Web search (DuckDuckGo)
- Code execution sandbox
- Session management
- System monitoring

## What's Been Implemented ✅

### v2.0 - Full Controls Update (Jan 29, 2026)
**Backend (FastAPI):**
- Chat endpoint with configurable temperature, max_tokens, model, provider
- Settings management (GET/PUT /api/settings)
- Quick actions endpoint (10 predefined prompts)
- Model selection endpoint (6 AI models: Gemini, OpenAI, Anthropic)
- Enhanced system stats (CPU, RAM, Disk, Network, Uptime, Temperature)
- Session export/import
- Multi-language code execution (Python, Node, Bash)

**Frontend (React):**
- Settings Modal:
  - AI Configuration: Temperature slider, Max tokens, System prompt
  - Voice Settings: Enable/disable, Speed, Pitch, Language (10 languages)
  - Display: Timestamps, Token count, Compact mode, Keyboard shortcuts
- Model Selector Modal: 6 models with speed/quality badges
- Quick Actions Modal: 10 actions (Search, Calculate, Code, Explain, Summarize, Translate, Debug, Brainstorm, Compare, Step-by-step)
- Keyboard Shortcuts: / (focus), Ctrl+N (new), Ctrl+K (actions)
- Session Export (JSON download)
- Message copy button
- Enhanced system stats grid

**PWA (Android):**
- manifest.json with app metadata
- Standalone display mode
- Home screen installation support
- Safe area handling for mobile

### v1.0 - MVP (Jan 29, 2026)
- Basic chat with Gemini 3 Flash
- Voice input/output
- Web search integration
- Code execution
- Session history
- Dark minimal UI

## Prioritized Backlog

### P0 - Critical (Next)
- None - All critical features implemented

### P1 - High Priority
- Image upload and analysis
- Multi-file code execution
- Custom quick actions (user-defined)
- Chat sharing via URL

### P2 - Medium Priority
- Multiple conversation threads
- Code syntax highlighting with language detection
- Voice wake word ("Hey OMNI")
- Offline mode for basic functions

### P3 - Nice to Have
- Desktop notifications
- Widget for Android home screen
- Browser extension
- API rate limiting dashboard

## Technical Architecture
```
Frontend (React)
├── App.js - Main component with all modals
├── App.css - Dark theme styles
└── public/manifest.json - PWA config

Backend (FastAPI)
├── server.py - All API endpoints
├── .env - Configuration (EMERGENT_LLM_KEY)
└── MongoDB - Message/Settings storage
```

## Next Tasks
1. Add image analysis capability
2. Implement code syntax highlighting
3. Add custom quick actions
4. Add chat sharing feature
