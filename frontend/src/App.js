import { useState, useEffect, useRef, useCallback } from "react";
import "@/App.css";
import axios from "axios";
import { Toaster, toast } from "sonner";
import { 
  Send, Mic, MicOff, Search, Code, Settings, 
  MessageSquare, Trash2, Plus, Volume2, VolumeX,
  Cpu, MemoryStick, Zap
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Generate unique session ID
const generateSessionId = () => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [currentSession, setCurrentSession] = useState(generateSessionId());
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [systemStats, setSystemStats] = useState({ cpu_percent: 0, memory_percent: 0 });
  const [isListening, setIsListening] = useState(false);
  const [speechEnabled, setSpeechEnabled] = useState(true);
  const messagesEndRef = useRef(null);
  const recognitionRef = useRef(null);

  // Initialize speech recognition
  useEffect(() => {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      recognitionRef.current = new SpeechRecognition();
      recognitionRef.current.continuous = false;
      recognitionRef.current.interimResults = false;
      recognitionRef.current.lang = 'en-US';

      recognitionRef.current.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        setInput(transcript);
        setIsListening(false);
      };

      recognitionRef.current.onerror = () => {
        setIsListening(false);
        toast.error("Speech recognition failed");
      };

      recognitionRef.current.onend = () => {
        setIsListening(false);
      };
    }
  }, []);

  // Fetch sessions and system stats
  useEffect(() => {
    fetchSessions();
    fetchSystemStats();
    const interval = setInterval(fetchSystemStats, 5000);
    return () => clearInterval(interval);
  }, []);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const fetchSessions = async () => {
    try {
      const res = await axios.get(`${API}/sessions`);
      setSessions(res.data);
    } catch (e) {
      console.error("Failed to fetch sessions:", e);
    }
  };

  const fetchSystemStats = async () => {
    try {
      const res = await axios.get(`${API}/system-stats`);
      setSystemStats(res.data);
    } catch (e) {
      console.error("Failed to fetch system stats:", e);
    }
  };

  const loadSession = async (sessionId) => {
    try {
      setCurrentSession(sessionId);
      const res = await axios.get(`${API}/sessions/${sessionId}/messages`);
      setMessages(res.data);
    } catch (e) {
      toast.error("Failed to load session");
    }
  };

  const deleteSession = async (sessionId, e) => {
    e.stopPropagation();
    try {
      await axios.delete(`${API}/sessions/${sessionId}`);
      setSessions(sessions.filter(s => s.id !== sessionId));
      if (currentSession === sessionId) {
        startNewSession();
      }
      toast.success("Session deleted");
    } catch (e) {
      toast.error("Failed to delete session");
    }
  };

  const startNewSession = () => {
    setCurrentSession(generateSessionId());
    setMessages([]);
  };

  const speak = useCallback((text) => {
    if (!speechEnabled || !('speechSynthesis' in window)) return;
    
    // Clean up the text
    const cleanText = text.replace(/```[\s\S]*?```/g, '').replace(/\*\*/g, '').substring(0, 500);
    
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.rate = 1;
    utterance.pitch = 1;
    window.speechSynthesis.speak(utterance);
  }, [speechEnabled]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;

    const userMessage = { role: "user", content: input, id: Date.now().toString() };
    setMessages(prev => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    try {
      const res = await axios.post(`${API}/chat`, {
        session_id: currentSession,
        message: input
      });

      setMessages(prev => [...prev, res.data]);
      speak(res.data.content);
      fetchSessions();
    } catch (e) {
      toast.error("Failed to get response");
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const toggleListening = () => {
    if (!recognitionRef.current) {
      toast.error("Speech recognition not supported");
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      recognitionRef.current.start();
      setIsListening(true);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="app-container" data-testid="app-container">
      <Toaster position="top-right" theme="dark" />
      
      {/* Sidebar */}
      <aside className={`sidebar ${sidebarOpen ? 'open' : 'closed'}`} data-testid="sidebar">
        <div className="sidebar-header">
          <div className="logo">
            <Zap className="logo-icon" />
            <span className="logo-text">OMNI</span>
          </div>
          <button 
            className="new-chat-btn" 
            onClick={startNewSession}
            data-testid="new-chat-btn"
          >
            <Plus size={18} />
            New
          </button>
        </div>

        {/* System Stats */}
        <div className="system-stats" data-testid="system-stats">
          <div className="stat-item">
            <Cpu size={14} />
            <span className="stat-label">CPU</span>
            <span className="stat-value">{systemStats.cpu_percent?.toFixed(0)}%</span>
          </div>
          <div className="stat-item">
            <MemoryStick size={14} />
            <span className="stat-label">MEM</span>
            <span className="stat-value">{systemStats.memory_percent?.toFixed(0)}%</span>
          </div>
        </div>

        {/* Sessions List */}
        <div className="sessions-list" data-testid="sessions-list">
          <div className="sessions-title">HISTORY</div>
          {sessions.map(session => (
            <div 
              key={session.id}
              className={`session-item ${currentSession === session.id ? 'active' : ''}`}
              onClick={() => loadSession(session.id)}
              data-testid={`session-${session.id}`}
            >
              <MessageSquare size={14} />
              <span className="session-name">{session.name}</span>
              <span className="session-count">{session.message_count}</span>
              <button 
                className="delete-btn" 
                onClick={(e) => deleteSession(session.id, e)}
                data-testid={`delete-session-${session.id}`}
              >
                <Trash2 size={12} />
              </button>
            </div>
          ))}
        </div>

        {/* Settings */}
        <div className="sidebar-footer">
          <button 
            className={`settings-btn ${speechEnabled ? 'active' : ''}`}
            onClick={() => setSpeechEnabled(!speechEnabled)}
            data-testid="toggle-speech-btn"
          >
            {speechEnabled ? <Volume2 size={16} /> : <VolumeX size={16} />}
            <span>Voice {speechEnabled ? 'On' : 'Off'}</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content" data-testid="main-content">
        {/* Toggle Sidebar */}
        <button 
          className="toggle-sidebar-btn"
          onClick={() => setSidebarOpen(!sidebarOpen)}
          data-testid="toggle-sidebar-btn"
        >
          <MessageSquare size={20} />
        </button>

        {/* Messages Area */}
        <div className="messages-area" data-testid="messages-area">
          {messages.length === 0 ? (
            <div className="welcome-screen">
              <div className="welcome-icon">
                <Zap size={48} />
              </div>
              <h1 className="welcome-title">OMNI AI</h1>
              <p className="welcome-subtitle">Your intelligent assistant with web search & code execution</p>
              <div className="capabilities">
                <div className="capability">
                  <Search size={18} />
                  <span>Web Search</span>
                </div>
                <div className="capability">
                  <Code size={18} />
                  <span>Code Execution</span>
                </div>
                <div className="capability">
                  <Mic size={18} />
                  <span>Voice Input</span>
                </div>
              </div>
            </div>
          ) : (
            <div className="messages-container">
              {messages.map((msg, idx) => (
                <div 
                  key={msg.id || idx} 
                  className={`message ${msg.role}`}
                  data-testid={`message-${msg.role}-${idx}`}
                >
                  <div className="message-content">
                    {msg.content}
                    {msg.tool_used && (
                      <div className="tool-badge">
                        {msg.tool_used === 'search' ? <Search size={12} /> : <Code size={12} />}
                        <span>{msg.tool_used}</span>
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {loading && (
                <div className="message assistant loading" data-testid="loading-indicator">
                  <div className="typing-indicator">
                    <span></span><span></span><span></span>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Command Bar */}
        <div className="command-bar" data-testid="command-bar">
          <div className="input-wrapper">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask OMNI anything..."
              disabled={loading}
              data-testid="chat-input"
            />
            <div className="input-actions">
              <button 
                className={`voice-btn ${isListening ? 'listening' : ''}`}
                onClick={toggleListening}
                disabled={loading}
                data-testid="voice-input-btn"
              >
                {isListening ? <MicOff size={18} /> : <Mic size={18} />}
              </button>
              <button 
                className="send-btn"
                onClick={handleSend}
                disabled={loading || !input.trim()}
                data-testid="send-btn"
              >
                <Send size={18} />
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
