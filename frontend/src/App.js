import { useState, useEffect, useRef, useCallback } from "react";
import "@/App.css";
import axios from "axios";
import { Toaster, toast } from "sonner";
import { 
  Send, Mic, MicOff, Search, Code, Settings, X,
  MessageSquare, Trash2, Plus, Volume2, VolumeX,
  Cpu, MemoryStick, Zap, HardDrive, Wifi, Clock,
  Thermometer, Download, ChevronDown, Check,
  Globe, Calculator, BookOpen, FileText, Bug, Lightbulb,
  GitCompare, ListOrdered, Sliders, Copy,
  Smartphone, Image, User, Briefcase, Palette, Smile,
  GraduationCap, BarChart, Sparkles, Battery, Activity,
  Upload, Flame
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const generateSessionId = () => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

// Icon mapping
const iconMap = {
  'search': Search,
  'calculator': Calculator,
  'code': Code,
  'book-open': BookOpen,
  'file-text': FileText,
  'globe': Globe,
  'bug': Bug,
  'lightbulb': Lightbulb,
  'git-compare': GitCompare,
  'list-ordered': ListOrdered,
  'image': Image,
  'flame': Flame,
  'briefcase': Briefcase,
  'palette': Palette,
  'cpu': Cpu,
  'smile': Smile,
  'zap': Zap,
  'graduation-cap': GraduationCap,
  'bar-chart': BarChart,
  'sparkles': Sparkles,
};

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [currentSession, setCurrentSession] = useState(generateSessionId());
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [systemStats, setSystemStats] = useState({});
  const [isListening, setIsListening] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [quickActionsOpen, setQuickActionsOpen] = useState(false);
  const [modelSelectorOpen, setModelSelectorOpen] = useState(false);
  const [personaSelectorOpen, setPersonaSelectorOpen] = useState(false);
  const [profileModalOpen, setProfileModalOpen] = useState(false);
  const [hardwareModalOpen, setHardwareModalOpen] = useState(false);
  const [quickActions, setQuickActions] = useState([]);
  const [availableModels, setAvailableModels] = useState([]);
  const [personas, setPersonas] = useState([]);
  const [userProfile, setUserProfile] = useState({ name: '', preferred_name: '', total_messages: 0 });
  const [selectedImage, setSelectedImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  
  // Settings state
  const [settings, setSettings] = useState({
    temperature: 0.7,
    max_tokens: 2048,
    model: "gemini-3-flash-preview",
    provider: "gemini",
    voice_enabled: true,
    voice_speed: 1.0,
    voice_pitch: 1.0,
    voice_language: "en-US",
    theme: "dark",
    auto_save: true,
    show_timestamps: true,
    show_tokens: false,
    compact_mode: false,
    keyboard_shortcuts: true,
    notification_sound: true,
    system_prompt: "You are OMNI, the most powerful AI assistant.",
    persona: "friendly",
    user_name: ""
  });
  
  const messagesEndRef = useRef(null);
  const recognitionRef = useRef(null);
  const inputRef = useRef(null);
  const fileInputRef = useRef(null);

  // Initialize speech recognition
  useEffect(() => {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      recognitionRef.current = new SpeechRecognition();
      recognitionRef.current.continuous = false;
      recognitionRef.current.interimResults = false;
      recognitionRef.current.lang = settings.voice_language;

      recognitionRef.current.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        setInput(transcript);
        setIsListening(false);
      };

      recognitionRef.current.onerror = () => {
        setIsListening(false);
        toast.error("Speech recognition failed");
      };

      recognitionRef.current.onend = () => setIsListening(false);
    }
  }, [settings.voice_language]);

  // Keyboard shortcuts
  useEffect(() => {
    if (!settings.keyboard_shortcuts) return;
    
    const handleKeyDown = (e) => {
      if (e.key === '/' && !e.target.closest('input, textarea')) {
        e.preventDefault();
        inputRef.current?.focus();
      }
      if (e.key === 'Escape') {
        setSettingsOpen(false);
        setQuickActionsOpen(false);
        setModelSelectorOpen(false);
        setPersonaSelectorOpen(false);
        setProfileModalOpen(false);
        setHardwareModalOpen(false);
      }
      if (e.ctrlKey && e.key === 'n') {
        e.preventDefault();
        startNewSession();
      }
      if (e.ctrlKey && e.key === 'k') {
        e.preventDefault();
        setQuickActionsOpen(true);
      }
      if (e.ctrlKey && e.key === 'p') {
        e.preventDefault();
        setPersonaSelectorOpen(true);
      }
    };
    
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [settings.keyboard_shortcuts]);

  // Fetch initial data
  useEffect(() => {
    fetchSessions();
    fetchSystemStats();
    fetchSettings();
    fetchQuickActions();
    fetchModels();
    fetchPersonas();
    fetchProfile();
    const interval = setInterval(fetchSystemStats, 3000);
    return () => clearInterval(interval);
  }, []);

  // Auto-scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Check if user has set their name
  useEffect(() => {
    if (!userProfile.name && !profileModalOpen && messages.length === 0) {
      // Prompt for name on first visit
      setTimeout(() => {
        if (!userProfile.name) {
          setProfileModalOpen(true);
        }
      }, 2000);
    }
  }, [userProfile.name, profileModalOpen, messages.length]);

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

  const fetchSettings = async () => {
    try {
      const res = await axios.get(`${API}/settings`);
      setSettings(prev => ({ ...prev, ...res.data }));
    } catch (e) {
      console.error("Failed to fetch settings:", e);
    }
  };

  const fetchQuickActions = async () => {
    try {
      const res = await axios.get(`${API}/quick-actions`);
      setQuickActions(res.data);
    } catch (e) {
      console.error("Failed to fetch quick actions:", e);
    }
  };

  const fetchModels = async () => {
    try {
      const res = await axios.get(`${API}/models`);
      setAvailableModels(res.data.models);
    } catch (e) {
      console.error("Failed to fetch models:", e);
    }
  };

  const fetchPersonas = async () => {
    try {
      const res = await axios.get(`${API}/personas`);
      setPersonas(res.data);
    } catch (e) {
      console.error("Failed to fetch personas:", e);
    }
  };

  const fetchProfile = async () => {
    try {
      const res = await axios.get(`${API}/profile`);
      setUserProfile(res.data);
    } catch (e) {
      console.error("Failed to fetch profile:", e);
    }
  };

  const saveSettings = async (newSettings) => {
    try {
      setSettings(newSettings);
      await axios.put(`${API}/settings`, newSettings);
      toast.success("Settings saved");
    } catch (e) {
      toast.error("Failed to save settings");
    }
  };

  const saveProfile = async (name, preferredName) => {
    try {
      await axios.post(`${API}/profile/set-name?name=${encodeURIComponent(name)}&preferred_name=${encodeURIComponent(preferredName || name)}`);
      setUserProfile(prev => ({ ...prev, name, preferred_name: preferredName || name }));
      setSettings(prev => ({ ...prev, user_name: name }));
      toast.success(`Nice to meet you, ${preferredName || name}!`);
      setProfileModalOpen(false);
    } catch (e) {
      toast.error("Failed to save profile");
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
      if (currentSession === sessionId) startNewSession();
      toast.success("Session deleted");
    } catch (e) {
      toast.error("Failed to delete session");
    }
  };

  const exportSession = async () => {
    try {
      const res = await axios.get(`${API}/sessions/${currentSession}/export`);
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `omni_session_${currentSession.slice(0, 8)}.json`;
      a.click();
      toast.success("Session exported");
    } catch (e) {
      toast.error("Export failed");
    }
  };

  const startNewSession = () => {
    setCurrentSession(generateSessionId());
    setMessages([]);
    setSelectedImage(null);
    setImagePreview(null);
  };

  const speak = useCallback((text) => {
    if (!settings.voice_enabled || !('speechSynthesis' in window)) return;
    
    window.speechSynthesis.cancel();
    const cleanText = text.replace(/```[\s\S]*?```/g, '').replace(/\*\*/g, '').substring(0, 500);
    
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.rate = settings.voice_speed;
    utterance.pitch = settings.voice_pitch;
    utterance.lang = settings.voice_language;
    window.speechSynthesis.speak(utterance);
  }, [settings.voice_enabled, settings.voice_speed, settings.voice_pitch, settings.voice_language]);

  const handleImageSelect = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (file.size > 10 * 1024 * 1024) {
        toast.error("Image too large (max 10MB)");
        return;
      }
      
      const reader = new FileReader();
      reader.onloadend = () => {
        setSelectedImage(reader.result);
        setImagePreview(URL.createObjectURL(file));
        toast.success("Image attached");
      };
      reader.readAsDataURL(file);
    }
  };

  const clearImage = () => {
    setSelectedImage(null);
    setImagePreview(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleSend = async () => {
    if ((!input.trim() && !selectedImage) || loading) return;

    const userMessage = { 
      role: "user", 
      content: input || "Analyze this image", 
      id: Date.now().toString(),
      hasImage: !!selectedImage
    };
    setMessages(prev => [...prev, userMessage]);
    const currentInput = input;
    const currentImage = selectedImage;
    setInput("");
    clearImage();
    setLoading(true);

    try {
      const res = await axios.post(`${API}/chat`, {
        session_id: currentSession,
        message: currentInput || "Please analyze this image in detail",
        temperature: settings.temperature,
        max_tokens: settings.max_tokens,
        model: settings.model,
        provider: settings.provider,
        system_prompt: settings.system_prompt,
        persona: settings.persona,
        image_data: currentImage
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

  const handleQuickAction = (action) => {
    setInput(action.prompt);
    setQuickActionsOpen(false);
    inputRef.current?.focus();
  };

  const selectModel = (model) => {
    const newSettings = { ...settings, model: model.model, provider: model.provider };
    saveSettings(newSettings);
    setModelSelectorOpen(false);
    toast.success(`Switched to ${model.name}`);
  };

  const selectPersona = (persona) => {
    const newSettings = { ...settings, persona: persona.id };
    saveSettings(newSettings);
    setPersonaSelectorOpen(false);
    toast.success(`Persona: ${persona.name}`);
  };

  const copyMessage = (content) => {
    navigator.clipboard.writeText(content);
    toast.success("Copied to clipboard");
  };

  const currentModel = availableModels.find(m => m.model === settings.model) || { name: "Gemini 3 Flash" };
  const currentPersona = personas.find(p => p.id === settings.persona) || { name: "Friendly", icon: "smile" };
  const PersonaIcon = iconMap[currentPersona.icon] || Smile;

  return (
    <div className={`app-container ${settings.compact_mode ? 'compact' : ''}`} data-testid="app-container">
      <Toaster position="top-right" theme="dark" />
      
      {/* Sidebar */}
      <aside className={`sidebar ${sidebarOpen ? 'open' : 'closed'}`} data-testid="sidebar">
        <div className="sidebar-header">
          <div className="logo">
            <Zap className="logo-icon" />
            <span className="logo-text">OMNI</span>
          </div>
          <button className="new-chat-btn" onClick={startNewSession} data-testid="new-chat-btn">
            <Plus size={16} />
            New
          </button>
        </div>

        {/* User Profile Card */}
        {userProfile.name && (
          <div className="user-card" onClick={() => setProfileModalOpen(true)} data-testid="user-card">
            <User size={16} />
            <span className="user-name">Hey, {userProfile.preferred_name || userProfile.name}!</span>
            <span className="message-count">{userProfile.total_messages} msgs</span>
          </div>
        )}

        {/* System Stats Grid */}
        <div className="system-stats-grid" onClick={() => setHardwareModalOpen(true)} data-testid="system-stats">
          <div className="stat-card">
            <Cpu size={14} />
            <span className="stat-value">{systemStats.cpu_percent?.toFixed(0)}%</span>
            <span className="stat-label">CPU</span>
          </div>
          <div className="stat-card">
            <MemoryStick size={14} />
            <span className="stat-value">{systemStats.memory_percent?.toFixed(0)}%</span>
            <span className="stat-label">RAM</span>
          </div>
          <div className="stat-card">
            <HardDrive size={14} />
            <span className="stat-value">{systemStats.disk_percent?.toFixed(0)}%</span>
            <span className="stat-label">Disk</span>
          </div>
          <div className="stat-card">
            <Clock size={14} />
            <span className="stat-value">{systemStats.uptime_hours?.toFixed(0)}h</span>
            <span className="stat-label">Up</span>
          </div>
          {systemStats.temperature && (
            <div className="stat-card temp">
              <Thermometer size={14} />
              <span className="stat-value">{systemStats.temperature?.toFixed(0)}°</span>
              <span className="stat-label">Temp</span>
            </div>
          )}
          {systemStats.battery_percent !== null && systemStats.battery_percent !== undefined && (
            <div className="stat-card">
              <Battery size={14} />
              <span className="stat-value">{systemStats.battery_percent?.toFixed(0)}%</span>
              <span className="stat-label">Bat</span>
            </div>
          )}
        </div>

        {/* Model & Persona Selectors */}
        <div className="selector-row">
          <div className="model-selector" onClick={() => setModelSelectorOpen(true)} data-testid="model-selector">
            <Zap size={14} className="selector-icon" />
            <span className="selector-name">{currentModel.name?.split(' ').slice(0, 2).join(' ')}</span>
            <ChevronDown size={12} />
          </div>
          <div className="persona-selector" onClick={() => setPersonaSelectorOpen(true)} data-testid="persona-selector">
            <PersonaIcon size={14} className="selector-icon" />
            <span className="selector-name">{currentPersona.name}</span>
            <ChevronDown size={12} />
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
              <div className="session-info">
                <span className="session-name">{session.name}</span>
                {session.last_message && (
                  <span className="session-preview">{session.last_message}</span>
                )}
              </div>
              <span className="session-count">{session.message_count}</span>
              <button className="delete-btn" onClick={(e) => deleteSession(session.id, e)} data-testid={`delete-session-${session.id}`}>
                <Trash2 size={12} />
              </button>
            </div>
          ))}
        </div>

        {/* Sidebar Footer */}
        <div className="sidebar-footer">
          <button className="footer-btn" onClick={exportSession} data-testid="export-btn">
            <Download size={16} />
          </button>
          <button 
            className={`footer-btn ${settings.voice_enabled ? 'active' : ''}`}
            onClick={() => saveSettings({ ...settings, voice_enabled: !settings.voice_enabled })}
            data-testid="toggle-speech-btn"
          >
            {settings.voice_enabled ? <Volume2 size={16} /> : <VolumeX size={16} />}
          </button>
          <button className="footer-btn" onClick={() => setSettingsOpen(true)} data-testid="settings-btn">
            <Settings size={16} />
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content" data-testid="main-content">
        <button className="toggle-sidebar-btn" onClick={() => setSidebarOpen(!sidebarOpen)} data-testid="toggle-sidebar-btn">
          <MessageSquare size={20} />
        </button>

        {/* Messages Area */}
        <div className="messages-area" data-testid="messages-area">
          {messages.length === 0 ? (
            <div className="welcome-screen">
              <div className="welcome-icon">
                <Zap size={56} />
              </div>
              <h1 className="welcome-title">OMNI AI</h1>
              <p className="welcome-subtitle">
                {userProfile.name ? `Welcome back, ${userProfile.preferred_name || userProfile.name}!` : 'The most powerful AI assistant'}
              </p>
              
              {/* Quick Actions Grid */}
              <div className="quick-actions-grid">
                {quickActions.slice(0, 6).map(action => {
                  const IconComponent = iconMap[action.icon] || Search;
                  return (
                    <button 
                      key={action.id} 
                      className="quick-action-card"
                      onClick={() => handleQuickAction(action)}
                      data-testid={`quick-action-${action.id}`}
                    >
                      <IconComponent size={20} />
                      <span>{action.name}</span>
                    </button>
                  );
                })}
              </div>

              {/* Features row */}
              <div className="features-row">
                <div className="feature-tag" onClick={() => fileInputRef.current?.click()}>
                  <Image size={14} /> Image Analysis
                </div>
                <div className="feature-tag" onClick={() => setPersonaSelectorOpen(true)}>
                  <Sparkles size={14} /> {personas.length} Personas
                </div>
                <div className="feature-tag" onClick={() => setHardwareModalOpen(true)}>
                  <Activity size={14} /> Device Stats
                </div>
              </div>

              {/* PWA Hint */}
              <div className="pwa-hint">
                <Smartphone size={14} />
                <span>Install on Android: Menu → Add to Home Screen</span>
              </div>
            </div>
          ) : (
            <div className="messages-container">
              {messages.map((msg, idx) => (
                <div key={msg.id || idx} className={`message ${msg.role}`} data-testid={`message-${msg.role}-${idx}`}>
                  <div className="message-content">
                    {msg.hasImage && (
                      <div className="message-image-badge">
                        <Image size={12} /> Image attached
                      </div>
                    )}
                    <div className="message-text">{msg.content}</div>
                    {msg.tool_used && (
                      <div className="tool-badge">
                        {msg.tool_used === 'search' ? <Search size={12} /> : <Code size={12} />}
                        <span>{msg.tool_used}</span>
                      </div>
                    )}
                    {settings.show_timestamps && msg.timestamp && (
                      <div className="message-meta">
                        <span className="timestamp">{new Date(msg.timestamp).toLocaleTimeString()}</span>
                        {settings.show_tokens && msg.tokens_used && (
                          <span className="tokens">{msg.tokens_used} tokens</span>
                        )}
                      </div>
                    )}
                  </div>
                  {msg.role === 'assistant' && (
                    <button className="copy-btn" onClick={() => copyMessage(msg.content)}>
                      <Copy size={14} />
                    </button>
                  )}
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

        {/* Image Preview */}
        {imagePreview && (
          <div className="image-preview-bar">
            <img src={imagePreview} alt="Preview" className="preview-thumb" />
            <span>Image attached</span>
            <button onClick={clearImage} className="clear-image-btn">
              <X size={16} />
            </button>
          </div>
        )}

        {/* Command Bar */}
        <div className="command-bar" data-testid="command-bar">
          <div className="input-wrapper">
            <button className="quick-actions-btn" onClick={() => setQuickActionsOpen(!quickActionsOpen)} data-testid="quick-actions-btn">
              <Sliders size={18} />
            </button>
            
            <input type="file" ref={fileInputRef} accept="image/*" onChange={handleImageSelect} style={{ display: 'none' }} />
            <button className="image-upload-btn" onClick={() => fileInputRef.current?.click()} data-testid="image-upload-btn">
              <Image size={18} />
            </button>
            
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder={selectedImage ? "Describe what to analyze..." : "Ask OMNI anything... (Press / to focus)"}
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
                disabled={loading || (!input.trim() && !selectedImage)}
                data-testid="send-btn"
              >
                <Send size={18} />
              </button>
            </div>
          </div>
          
          {settings.keyboard_shortcuts && (
            <div className="shortcuts-hint">
              <span><kbd>/</kbd> Focus</span>
              <span><kbd>Ctrl+N</kbd> New</span>
              <span><kbd>Ctrl+K</kbd> Actions</span>
              <span><kbd>Ctrl+P</kbd> Persona</span>
            </div>
          )}
        </div>
      </main>

      {/* Settings Modal */}
      {settingsOpen && (
        <div className="modal-overlay" onClick={() => setSettingsOpen(false)}>
          <div className="modal settings-modal" onClick={e => e.stopPropagation()} data-testid="settings-modal">
            <div className="modal-header">
              <h2>Settings</h2>
              <button className="close-btn" onClick={() => setSettingsOpen(false)}><X size={20} /></button>
            </div>
            <div className="modal-content">
              {/* AI Settings */}
              <div className="settings-section">
                <h3>AI Configuration</h3>
                <div className="setting-item">
                  <label>Temperature (Creativity)</label>
                  <div className="slider-container">
                    <input type="range" min="0" max="1" step="0.1" value={settings.temperature}
                      onChange={(e) => setSettings({...settings, temperature: parseFloat(e.target.value)})}
                      data-testid="temperature-slider"
                    />
                    <span className="slider-value">{settings.temperature}</span>
                  </div>
                  <span className="setting-hint">Lower = precise, Higher = creative</span>
                </div>
                <div className="setting-item">
                  <label>Max Tokens</label>
                  <select value={settings.max_tokens} onChange={(e) => setSettings({...settings, max_tokens: parseInt(e.target.value)})} data-testid="max-tokens-select">
                    <option value={1024}>1024 (Short)</option>
                    <option value={2048}>2048 (Medium)</option>
                    <option value={4096}>4096 (Long)</option>
                    <option value={8192}>8192 (Very Long)</option>
                  </select>
                </div>
                <div className="setting-item">
                  <label>System Prompt</label>
                  <textarea value={settings.system_prompt} onChange={(e) => setSettings({...settings, system_prompt: e.target.value})} rows={3} data-testid="system-prompt-input" />
                </div>
              </div>

              {/* Voice Settings */}
              <div className="settings-section">
                <h3>Voice Settings</h3>
                <div className="setting-item toggle">
                  <label>Voice Output</label>
                  <button className={`toggle-switch ${settings.voice_enabled ? 'on' : ''}`} onClick={() => setSettings({...settings, voice_enabled: !settings.voice_enabled})} data-testid="voice-toggle">
                    <span className="toggle-thumb" />
                  </button>
                </div>
                <div className="setting-item">
                  <label>Speech Speed</label>
                  <div className="slider-container">
                    <input type="range" min="0.5" max="2" step="0.1" value={settings.voice_speed} onChange={(e) => setSettings({...settings, voice_speed: parseFloat(e.target.value)})} data-testid="voice-speed-slider" />
                    <span className="slider-value">{settings.voice_speed}x</span>
                  </div>
                </div>
                <div className="setting-item">
                  <label>Speech Pitch</label>
                  <div className="slider-container">
                    <input type="range" min="0.5" max="2" step="0.1" value={settings.voice_pitch} onChange={(e) => setSettings({...settings, voice_pitch: parseFloat(e.target.value)})} data-testid="voice-pitch-slider" />
                    <span className="slider-value">{settings.voice_pitch}</span>
                  </div>
                </div>
                <div className="setting-item">
                  <label>Voice Language</label>
                  <select value={settings.voice_language} onChange={(e) => setSettings({...settings, voice_language: e.target.value})} data-testid="voice-language-select">
                    <option value="en-US">English (US)</option>
                    <option value="en-GB">English (UK)</option>
                    <option value="es-ES">Spanish</option>
                    <option value="fr-FR">French</option>
                    <option value="de-DE">German</option>
                    <option value="it-IT">Italian</option>
                    <option value="pt-BR">Portuguese</option>
                    <option value="ja-JP">Japanese</option>
                    <option value="ko-KR">Korean</option>
                    <option value="zh-CN">Chinese</option>
                  </select>
                </div>
              </div>

              {/* Display Settings */}
              <div className="settings-section">
                <h3>Display</h3>
                <div className="setting-item toggle">
                  <label>Show Timestamps</label>
                  <button className={`toggle-switch ${settings.show_timestamps ? 'on' : ''}`} onClick={() => setSettings({...settings, show_timestamps: !settings.show_timestamps})}>
                    <span className="toggle-thumb" />
                  </button>
                </div>
                <div className="setting-item toggle">
                  <label>Show Token Count</label>
                  <button className={`toggle-switch ${settings.show_tokens ? 'on' : ''}`} onClick={() => setSettings({...settings, show_tokens: !settings.show_tokens})}>
                    <span className="toggle-thumb" />
                  </button>
                </div>
                <div className="setting-item toggle">
                  <label>Compact Mode</label>
                  <button className={`toggle-switch ${settings.compact_mode ? 'on' : ''}`} onClick={() => setSettings({...settings, compact_mode: !settings.compact_mode})}>
                    <span className="toggle-thumb" />
                  </button>
                </div>
                <div className="setting-item toggle">
                  <label>Keyboard Shortcuts</label>
                  <button className={`toggle-switch ${settings.keyboard_shortcuts ? 'on' : ''}`} onClick={() => setSettings({...settings, keyboard_shortcuts: !settings.keyboard_shortcuts})}>
                    <span className="toggle-thumb" />
                  </button>
                </div>
              </div>
            </div>
            <div className="modal-footer">
              <button className="save-btn" onClick={() => { saveSettings(settings); setSettingsOpen(false); }} data-testid="save-settings-btn">
                <Check size={16} /> Save Settings
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Quick Actions Modal */}
      {quickActionsOpen && (
        <div className="modal-overlay" onClick={() => setQuickActionsOpen(false)}>
          <div className="modal quick-actions-modal" onClick={e => e.stopPropagation()} data-testid="quick-actions-modal">
            <div className="modal-header">
              <h2>Quick Actions</h2>
              <button className="close-btn" onClick={() => setQuickActionsOpen(false)}><X size={20} /></button>
            </div>
            <div className="quick-actions-list">
              {quickActions.map(action => {
                const IconComponent = iconMap[action.icon] || Search;
                return (
                  <button key={action.id} className="quick-action-item" onClick={() => handleQuickAction(action)}>
                    <IconComponent size={18} />
                    <div className="action-info">
                      <span className="action-name">{action.name}</span>
                      <span className="action-prompt">{action.prompt}</span>
                    </div>
                    <span className="action-category">{action.category}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Model Selector Modal */}
      {modelSelectorOpen && (
        <div className="modal-overlay" onClick={() => setModelSelectorOpen(false)}>
          <div className="modal model-selector-modal" onClick={e => e.stopPropagation()} data-testid="model-selector-modal">
            <div className="modal-header">
              <h2>Select AI Model</h2>
              <button className="close-btn" onClick={() => setModelSelectorOpen(false)}><X size={20} /></button>
            </div>
            <div className="models-list">
              {availableModels.map(model => (
                <button key={model.model} className={`model-item ${settings.model === model.model ? 'active' : ''}`} onClick={() => selectModel(model)} data-testid={`model-${model.model}`}>
                  <div className="model-info">
                    <span className="model-name">{model.name}</span>
                    <span className="model-provider">{model.provider}</span>
                  </div>
                  <div className="model-badges">
                    <span className={`badge speed-${model.speed}`}>{model.speed}</span>
                    <span className={`badge quality-${model.quality}`}>{model.quality}</span>
                  </div>
                  {settings.model === model.model && <Check size={18} className="check-icon" />}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Persona Selector Modal */}
      {personaSelectorOpen && (
        <div className="modal-overlay" onClick={() => setPersonaSelectorOpen(false)}>
          <div className="modal persona-selector-modal" onClick={e => e.stopPropagation()} data-testid="persona-selector-modal">
            <div className="modal-header">
              <h2>Choose Persona</h2>
              <button className="close-btn" onClick={() => setPersonaSelectorOpen(false)}><X size={20} /></button>
            </div>
            <div className="personas-list">
              {personas.map(persona => {
                const IconComponent = iconMap[persona.icon] || Smile;
                return (
                  <button key={persona.id} className={`persona-item ${settings.persona === persona.id ? 'active' : ''}`} onClick={() => selectPersona(persona)} data-testid={`persona-${persona.id}`}>
                    <IconComponent size={24} className="persona-icon" />
                    <div className="persona-info">
                      <span className="persona-name">{persona.name}</span>
                      <span className="persona-desc">{persona.description}</span>
                    </div>
                    {settings.persona === persona.id && <Check size={18} className="check-icon" />}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Profile Modal */}
      {profileModalOpen && (
        <div className="modal-overlay" onClick={() => userProfile.name && setProfileModalOpen(false)}>
          <div className="modal profile-modal" onClick={e => e.stopPropagation()} data-testid="profile-modal">
            <div className="modal-header">
              <h2>{userProfile.name ? 'Your Profile' : 'Welcome to OMNI!'}</h2>
              {userProfile.name && <button className="close-btn" onClick={() => setProfileModalOpen(false)}><X size={20} /></button>}
            </div>
            <div className="modal-content">
              <div className="profile-intro">
                <User size={48} className="profile-icon" />
                <p>{userProfile.name ? 'Update your profile' : "What should I call you?"}</p>
              </div>
              <div className="setting-item">
                <label>Your Name</label>
                <input 
                  type="text" 
                  placeholder="Enter your name"
                  defaultValue={userProfile.name}
                  id="profile-name-input"
                  data-testid="profile-name-input"
                />
              </div>
              <div className="setting-item">
                <label>Preferred Name (optional)</label>
                <input 
                  type="text" 
                  placeholder="Nickname or how you'd like to be called"
                  defaultValue={userProfile.preferred_name}
                  id="profile-preferred-input"
                  data-testid="profile-preferred-input"
                />
              </div>
            </div>
            <div className="modal-footer">
              <button className="save-btn" onClick={() => {
                const name = document.getElementById('profile-name-input').value;
                const preferred = document.getElementById('profile-preferred-input').value;
                if (name.trim()) saveProfile(name.trim(), preferred.trim());
                else toast.error("Please enter your name");
              }} data-testid="save-profile-btn">
                <Check size={16} /> {userProfile.name ? 'Update' : 'Get Started'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Hardware Stats Modal */}
      {hardwareModalOpen && (
        <div className="modal-overlay" onClick={() => setHardwareModalOpen(false)}>
          <div className="modal hardware-modal" onClick={e => e.stopPropagation()} data-testid="hardware-modal">
            <div className="modal-header">
              <h2>Device Hardware</h2>
              <button className="close-btn" onClick={() => setHardwareModalOpen(false)}><X size={20} /></button>
            </div>
            <div className="hardware-content">
              <div className="hardware-section">
                <h3><Cpu size={16} /> CPU</h3>
                <div className="hardware-stats">
                  <div className="hw-stat">
                    <span className="hw-label">Usage</span>
                    <span className="hw-value">{systemStats.cpu_percent?.toFixed(1)}%</span>
                    <div className="hw-bar"><div className="hw-fill" style={{width: `${systemStats.cpu_percent || 0}%`}} /></div>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Cores</span>
                    <span className="hw-value">{systemStats.cpu_count || 'N/A'}</span>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Frequency</span>
                    <span className="hw-value">{systemStats.cpu_freq_current?.toFixed(0) || 'N/A'} MHz</span>
                  </div>
                </div>
              </div>

              <div className="hardware-section">
                <h3><MemoryStick size={16} /> Memory</h3>
                <div className="hardware-stats">
                  <div className="hw-stat">
                    <span className="hw-label">Usage</span>
                    <span className="hw-value">{systemStats.memory_percent?.toFixed(1)}%</span>
                    <div className="hw-bar"><div className="hw-fill" style={{width: `${systemStats.memory_percent || 0}%`}} /></div>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Used</span>
                    <span className="hw-value">{systemStats.memory_used_gb?.toFixed(1)} GB</span>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Total</span>
                    <span className="hw-value">{systemStats.memory_total_gb?.toFixed(1)} GB</span>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Available</span>
                    <span className="hw-value">{systemStats.memory_available_gb?.toFixed(1)} GB</span>
                  </div>
                </div>
              </div>

              <div className="hardware-section">
                <h3><HardDrive size={16} /> Storage</h3>
                <div className="hardware-stats">
                  <div className="hw-stat">
                    <span className="hw-label">Usage</span>
                    <span className="hw-value">{systemStats.disk_percent?.toFixed(1)}%</span>
                    <div className="hw-bar"><div className="hw-fill" style={{width: `${systemStats.disk_percent || 0}%`}} /></div>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Used</span>
                    <span className="hw-value">{systemStats.disk_used_gb?.toFixed(1)} GB</span>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Total</span>
                    <span className="hw-value">{systemStats.disk_total_gb?.toFixed(1)} GB</span>
                  </div>
                </div>
              </div>

              <div className="hardware-section">
                <h3><Wifi size={16} /> Network</h3>
                <div className="hardware-stats">
                  <div className="hw-stat">
                    <span className="hw-label">Sent</span>
                    <span className="hw-value">{systemStats.network_sent_mb?.toFixed(1)} MB</span>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Received</span>
                    <span className="hw-value">{systemStats.network_recv_mb?.toFixed(1)} MB</span>
                  </div>
                </div>
              </div>

              <div className="hardware-section">
                <h3><Activity size={16} /> System</h3>
                <div className="hardware-stats">
                  <div className="hw-stat">
                    <span className="hw-label">Uptime</span>
                    <span className="hw-value">{systemStats.uptime_hours?.toFixed(1)} hours</span>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Processes</span>
                    <span className="hw-value">{systemStats.process_count || 'N/A'}</span>
                  </div>
                  <div className="hw-stat">
                    <span className="hw-label">Platform</span>
                    <span className="hw-value">{systemStats.platform || 'Unknown'}</span>
                  </div>
                  {systemStats.temperature && (
                    <div className="hw-stat temp">
                      <span className="hw-label">Temperature</span>
                      <span className="hw-value">{systemStats.temperature?.toFixed(1)}°C</span>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
