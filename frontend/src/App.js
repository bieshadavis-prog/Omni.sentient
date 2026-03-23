import { useState, useEffect, useRef, useCallback } from "react";
import "@/App.css";
import axios from "axios";
import { Toaster, toast } from "sonner";
import { 
  Send, Mic, MicOff, Menu, X, Plus, Trash2, 
  Settings, User, Trophy, StickyNote, Zap, 
  Volume2, VolumeX, Sun, Moon, Sparkles,
  Brain, Palette, Code, Dumbbell, Leaf,
  ChevronRight, Search, MessageSquare, Copy,
  Lightbulb, TrendingUp
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const genId = () => `s_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;

// Persona icons
const personaIcons = {
  default: Zap,
  genius: Brain,
  creative: Palette,
  coder: Code,
  coach: Dumbbell,
  zen: Leaf
};

function App() {
  // Core state
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(genId());
  
  // UI state
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [darkMode, setDarkMode] = useState(true);
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const [isListening, setIsListening] = useState(false);
  
  // Data state
  const [sessions, setSessions] = useState([]);
  const [personas, setPersonas] = useState([]);
  const [currentPersona, setCurrentPersona] = useState("default");
  const [profile, setProfile] = useState({ name: "", total_chats: 0, achievements: [] });
  const [achievements, setAchievements] = useState([]);
  const [notes, setNotes] = useState([]);
  const [stats, setStats] = useState({});
  const [dailyTip, setDailyTip] = useState({});
  
  // Refs
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const recognitionRef = useRef(null);

  // Initialize
  useEffect(() => {
    fetchPersonas();
    fetchProfile();
    fetchSessions();
    fetchAchievements();
    fetchNotes();
    fetchStats();
    fetchDailyTip();
    initSpeechRecognition();
    
    const statsInterval = setInterval(fetchStats, 10000);
    return () => clearInterval(statsInterval);
  }, []);

  // Auto-scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Apply theme
  useEffect(() => {
    document.documentElement.classList.toggle("light", !darkMode);
  }, [darkMode]);

  // Speech recognition setup
  const initSpeechRecognition = () => {
    if ('webkitSpeechRecognition' in window) {
      const SR = window.webkitSpeechRecognition;
      recognitionRef.current = new SR();
      recognitionRef.current.continuous = false;
      recognitionRef.current.interimResults = false;
      
      recognitionRef.current.onresult = (e) => {
        setInput(e.results[0][0].transcript);
        setIsListening(false);
      };
      
      recognitionRef.current.onerror = () => setIsListening(false);
      recognitionRef.current.onend = () => setIsListening(false);
    }
  };

  // Fetch functions
  const fetchPersonas = async () => {
    try {
      const { data } = await axios.get(`${API}/personas`);
      setPersonas(data);
    } catch (e) { console.error(e); }
  };

  const fetchProfile = async () => {
    try {
      const { data } = await axios.get(`${API}/profile`);
      setProfile(data);
    } catch (e) { console.error(e); }
  };

  const fetchSessions = async () => {
    try {
      const { data } = await axios.get(`${API}/sessions`);
      setSessions(data);
    } catch (e) { console.error(e); }
  };

  const fetchAchievements = async () => {
    try {
      const { data } = await axios.get(`${API}/achievements`);
      setAchievements(data);
    } catch (e) { console.error(e); }
  };

  const fetchNotes = async () => {
    try {
      const { data } = await axios.get(`${API}/notes`);
      setNotes(data);
    } catch (e) { console.error(e); }
  };

  const fetchStats = async () => {
    try {
      const { data } = await axios.get(`${API}/stats`);
      setStats(data);
    } catch (e) { console.error(e); }
  };

  const fetchDailyTip = async () => {
    try {
      const { data } = await axios.get(`${API}/daily-tip`);
      setDailyTip(data);
    } catch (e) { console.error(e); }
  };

  // Actions
  const sendMessage = async () => {
    if (!input.trim() || loading) return;
    
    const userMsg = { role: "user", content: input, id: Date.now() };
    setMessages(prev => [...prev, userMsg]);
    const msg = input;
    setInput("");
    setLoading(true);

    try {
      const { data } = await axios.post(`${API}/chat`, {
        session_id: sessionId,
        message: msg,
        persona: currentPersona
      });
      
      setMessages(prev => [...prev, { 
        role: "assistant", 
        content: data.content, 
        id: data.id,
        suggestions: data.suggestions,
        persona: data.persona
      }]);
      
      if (voiceEnabled) speak(data.content);
      fetchSessions();
      fetchStats();
      fetchAchievements();
    } catch (e) {
      toast.error("Failed to send message");
    } finally {
      setLoading(false);
    }
  };

  const speak = useCallback((text) => {
    if (!voiceEnabled || !window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const clean = text.replace(/```[\s\S]*?```/g, '').replace(/\*\*/g, '').slice(0, 300);
    const utterance = new SpeechSynthesisUtterance(clean);
    utterance.rate = 1.1;
    window.speechSynthesis.speak(utterance);
  }, [voiceEnabled]);

  const toggleVoice = () => {
    if (!recognitionRef.current) {
      toast.error("Voice not supported");
      return;
    }
    if (isListening) {
      recognitionRef.current.stop();
    } else {
      recognitionRef.current.start();
      setIsListening(true);
    }
  };

  const newChat = () => {
    setSessionId(genId());
    setMessages([]);
    setSidebarOpen(false);
  };

  const loadSession = async (id) => {
    try {
      const { data } = await axios.get(`${API}/sessions/${id}/messages`);
      setMessages(data);
      setSessionId(id);
      setSidebarOpen(false);
    } catch (e) {
      toast.error("Failed to load session");
    }
  };

  const deleteSession = async (id, e) => {
    e.stopPropagation();
    await axios.delete(`${API}/sessions/${id}`);
    setSessions(sessions.filter(s => s.id !== id));
    if (sessionId === id) newChat();
    toast.success("Deleted");
  };

  const updateName = async (name) => {
    await axios.put(`${API}/profile?name=${encodeURIComponent(name)}`);
    setProfile(prev => ({ ...prev, name }));
    toast.success(`Welcome, ${name}!`);
    setSettingsOpen(false);
  };

  const handleSuggestion = (suggestion) => {
    setInput(suggestion);
    inputRef.current?.focus();
  };

  const copyMessage = (text) => {
    navigator.clipboard.writeText(text);
    toast.success("Copied!");
  };

  const currentPersonaData = personas.find(p => p.id === currentPersona) || {};
  const PersonaIcon = personaIcons[currentPersona] || Zap;
  const unlockedCount = achievements.filter(a => a.unlocked).length;

  return (
    <div className={`app ${darkMode ? 'dark' : 'light'}`} data-testid="app">
      <Toaster position="top-center" theme={darkMode ? "dark" : "light"} />
      
      {/* Sidebar Overlay */}
      {sidebarOpen && <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />}
      
      {/* Sidebar */}
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`} data-testid="sidebar">
        <div className="sidebar-header">
          <div className="brand">
            <Zap className="brand-icon" />
            <span>OMNI</span>
          </div>
          <button className="icon-btn" onClick={() => setSidebarOpen(false)}>
            <X size={20} />
          </button>
        </div>

        {/* User Stats */}
        <div className="user-stats">
          <div className="stat">
            <MessageSquare size={16} />
            <span>{stats.total_chats || 0}</span>
          </div>
          <div className="stat">
            <Trophy size={16} />
            <span>{unlockedCount}/{achievements.length}</span>
          </div>
          <div className="stat">
            <TrendingUp size={16} />
            <span>{stats.streak || 0}🔥</span>
          </div>
        </div>

        {/* New Chat */}
        <button className="new-chat-btn" onClick={newChat} data-testid="new-chat">
          <Plus size={18} />
          <span>New Chat</span>
        </button>

        {/* Personas */}
        <div className="section-title">Personas</div>
        <div className="personas-grid">
          {personas.map(p => {
            const Icon = personaIcons[p.id] || Zap;
            return (
              <button
                key={p.id}
                className={`persona-btn ${currentPersona === p.id ? 'active' : ''}`}
                onClick={() => setCurrentPersona(p.id)}
                style={{ '--persona-color': p.color }}
                data-testid={`persona-${p.id}`}
              >
                <Icon size={18} />
                <span>{p.emoji}</span>
              </button>
            );
          })}
        </div>

        {/* Sessions */}
        <div className="section-title">History</div>
        <div className="sessions-list">
          {sessions.slice(0, 10).map(s => (
            <div 
              key={s.id} 
              className={`session-item ${sessionId === s.id ? 'active' : ''}`}
              onClick={() => loadSession(s.id)}
            >
              <span className="session-preview">{s.preview || "New chat"}</span>
              <button className="delete-btn" onClick={(e) => deleteSession(s.id, e)}>
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>

        {/* Bottom Actions */}
        <div className="sidebar-footer">
          <button className="footer-btn" onClick={() => setSettingsOpen(true)} data-testid="settings-btn">
            <Settings size={18} />
          </button>
          <button className="footer-btn" onClick={() => setDarkMode(!darkMode)} data-testid="theme-btn">
            {darkMode ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <button className={`footer-btn ${voiceEnabled ? 'active' : ''}`} onClick={() => setVoiceEnabled(!voiceEnabled)}>
            {voiceEnabled ? <Volume2 size={18} /> : <VolumeX size={18} />}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main">
        {/* Header */}
        <header className="header">
          <button className="icon-btn" onClick={() => setSidebarOpen(true)} data-testid="menu-btn">
            <Menu size={22} />
          </button>
          <div className="current-persona" style={{ '--persona-color': currentPersonaData.color || '#3B82F6' }}>
            <PersonaIcon size={18} />
            <span>{currentPersonaData.name || 'OMNI'}</span>
          </div>
          <div className="header-stats">
            <span className="cpu-stat">CPU {stats.cpu?.toFixed(0) || 0}%</span>
          </div>
        </header>

        {/* Messages */}
        <div className="messages" data-testid="messages">
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon">
                <Zap size={64} />
              </div>
              <h1>OMNI</h1>
              <p className="tagline">Your Ultimate AI Companion</p>
              
              {profile.name && <p className="welcome-name">Welcome back, {profile.name}!</p>}
              
              {dailyTip.tip && (
                <div className="daily-tip">
                  <Lightbulb size={16} />
                  <span>{dailyTip.tip}</span>
                </div>
              )}

              <div className="quick-actions">
                <button onClick={() => setInput("What can you help me with?")}>
                  <Sparkles size={16} /> Get Started
                </button>
                <button onClick={() => setInput("Search the web for latest tech news")}>
                  <Search size={16} /> Web Search
                </button>
                <button onClick={() => setInput("Write a Python function to sort a list")}>
                  <Code size={16} /> Write Code
                </button>
              </div>
            </div>
          ) : (
            messages.map((msg, i) => (
              <div key={msg.id || i} className={`message ${msg.role}`} data-testid={`msg-${i}`}>
                <div className="message-content">
                  {msg.content}
                </div>
                {msg.role === 'assistant' && (
                  <div className="message-actions">
                    <button onClick={() => copyMessage(msg.content)} title="Copy">
                      <Copy size={14} />
                    </button>
                    {msg.suggestions?.length > 0 && (
                      <div className="suggestions">
                        {msg.suggestions.map((s, j) => (
                          <button key={j} onClick={() => handleSuggestion(s)} className="suggestion-btn">
                            {s} <ChevronRight size={12} />
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))
          )}
          {loading && (
            <div className="message assistant">
              <div className="typing">
                <span></span><span></span><span></span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="input-area">
          <div className="input-container">
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
              placeholder="Ask OMNI anything..."
              disabled={loading}
              data-testid="chat-input"
            />
            <button 
              className={`voice-btn ${isListening ? 'listening' : ''}`} 
              onClick={toggleVoice}
              data-testid="voice-btn"
            >
              {isListening ? <MicOff size={20} /> : <Mic size={20} />}
            </button>
            <button 
              className="send-btn" 
              onClick={sendMessage} 
              disabled={loading || !input.trim()}
              data-testid="send-btn"
            >
              <Send size={20} />
            </button>
          </div>
        </div>
      </main>

      {/* Settings Panel */}
      <div className={`settings-panel ${settingsOpen ? 'open' : ''}`}>
        <div className="panel-header">
          <h2>Settings</h2>
          <button className="icon-btn" onClick={() => setSettingsOpen(false)}>
            <X size={20} />
          </button>
        </div>
        <div className="panel-content">
          <div className="setting-group">
            <label>Your Name</label>
            <input 
              type="text" 
              defaultValue={profile.name}
              placeholder="Enter your name"
              onBlur={(e) => e.target.value && updateName(e.target.value)}
              data-testid="name-input"
            />
          </div>

          <div className="setting-group">
            <label>Achievements ({unlockedCount}/{achievements.length})</label>
            <div className="achievements-grid">
              {achievements.map(a => (
                <div key={a.id} className={`achievement ${a.unlocked ? 'unlocked' : ''}`} title={a.description}>
                  <span className="achievement-icon">{a.icon}</span>
                  <span className="achievement-name">{a.name}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="setting-group">
            <label>Notes ({notes.length})</label>
            <div className="notes-list">
              {notes.slice(0, 5).map((n, i) => (
                <div key={i} className="note-item">
                  <StickyNote size={14} />
                  <span>{n.content?.slice(0, 50) || n.title}</span>
                </div>
              ))}
              {notes.length === 0 && <p className="empty">No notes yet. Ask OMNI to save one!</p>}
            </div>
          </div>
        </div>
      </div>
      {settingsOpen && <div className="panel-overlay" onClick={() => setSettingsOpen(false)} />}
    </div>
  );
}

export default App;
