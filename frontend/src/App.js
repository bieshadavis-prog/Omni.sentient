import { useState, useEffect, useRef, useCallback } from "react";
import "@/App.css";
import axios from "axios";
import AdvisoryWorkbench from "./AdvisoryWorkbench";
import { Toaster, toast } from "sonner";
import { 
  Send, Mic, MicOff, Menu, X, Plus, Trash2, 
  Settings, Zap, Volume2, VolumeX,
  Brain, Sparkles, Image, Search, Copy, Download,
  ChevronRight, MessageSquare, Cpu,
  MemoryStick, RefreshCw
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const genId = () => `s_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;

// Selene is one consistent personality.

function App() {
  // State
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(genId());
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [sessions, setSessions] = useState([]);
  const currentMode = "default";
  const [researchEnabled, setResearchEnabled] = useState(false);
  const [connectionLabel, setConnectionLabel] = useState("Checking server connection…");
  const [specialist, setSpecialist] = useState("selene");
  const [dailyLesson, setDailyLesson] = useState(null);
  const [profile, setProfile] = useState({ name: "", total_chats: 0, images_generated: 0, memories: [] });
  const [stats, setStats] = useState({});
  const [inspiration, setInspiration] = useState({});
  const [imagePreview, setImagePreview] = useState(null);
  
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const recognitionRef = useRef(null);
  const voiceEnabledRef = useRef(false);
  voiceEnabledRef.current = voiceEnabled;

  // Initialize
  useEffect(() => {
    fetchProfile();
    fetchSessions();
    fetchStats();
    fetchInspiration();
    fetchDailyLesson();
    const interval = setInterval(fetchStats, 15000);
    let connectionActive = true;
    const checkConnection = async () => {
      if (!connectionActive || document.hidden) return;
      if (!navigator.onLine) { setConnectionLabel("Device offline — reconnect to use Selene"); return; }
      try {
        const { data } = await axios.get(`${API}/connectivity`, { timeout: 5000 });
        if (!connectionActive) return;
        const checked = data.last_checked_at ? ` Last checked ${new Date(data.last_checked_at).toLocaleTimeString()}.` : "";
        setConnectionLabel(data.search_provider === "reachable"
          ? `Server connected · last web search succeeded.${checked}`
          : data.search_provider === "unavailable"
            ? `Server connected · web search unavailable; retries resume shortly.${checked}`
            : "Server connected · web search not checked yet");
      } catch (e) {
        if (connectionActive) setConnectionLabel("Server unreachable — check the connection and try again");
      }
    };
    checkConnection();
    const connectionInterval = setInterval(checkConnection, 30000);
    window.addEventListener("online", checkConnection);
    window.addEventListener("offline", checkConnection);
    document.addEventListener("visibilitychange", checkConnection);
    const stopAudio = () => {
      recognitionRef.current?.abort();
      window.speechSynthesis?.cancel();
      setIsListening(false);
    };
    const onVisibilityChange = () => {
      if (document.hidden) stopAudio();
    };
    document.addEventListener("visibilitychange", onVisibilityChange);
    window.addEventListener("pagehide", stopAudio);
    return () => {
      clearInterval(interval);
      connectionActive = false;
      clearInterval(connectionInterval);
      window.removeEventListener("online", checkConnection);
      window.removeEventListener("offline", checkConnection);
      document.removeEventListener("visibilitychange", checkConnection);
      document.removeEventListener("visibilitychange", onVisibilityChange);
      window.removeEventListener("pagehide", stopAudio);
      if (recognitionRef.current) {
        recognitionRef.current.onresult = null;
        recognitionRef.current.onerror = null;
        recognitionRef.current.onend = null;
        recognitionRef.current.abort();
      }
      window.speechSynthesis?.cancel();
    };
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const initSpeech = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SR) {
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

  const fetchStats = async () => {
    try {
      const { data } = await axios.get(`${API}/stats`);
      setStats(data);
    } catch (e) { console.error(e); }
  };

  const fetchInspiration = async () => {
    try {
      const { data } = await axios.get(`${API}/inspire`);
      setInspiration(data);
    } catch (e) { console.error(e); }
  };

  const fetchDailyLesson = async () => {
    const now = new Date();
    const day = [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"), String(now.getDate()).padStart(2, "0")].join("-");
    try {
      const { data } = await axios.get(`${API}/daily-lesson`, { params: { day } });
      setDailyLesson(data);
    } catch (e) {
      setDailyLesson(null);
    }
  };

  const speak = useCallback((text) => {
    if (!voiceEnabledRef.current || document.hidden || !window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const clean = text.replace(/```[\s\S]*?```/g, '').replace(/\*\*/g, '').replace(/\[\[.*?\]\]/g, '').slice(0, 400);
    const utterance = new SpeechSynthesisUtterance(clean);
    utterance.rate = 1.05;
    utterance.pitch = 1;
    window.speechSynthesis.speak(utterance);
  }, []);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;
    if (!navigator.onLine) { toast.error("You are offline. Your draft is still here."); return; }
    
    const userMsg = { role: "user", content: input, id: Date.now() };
    setMessages(prev => [...prev, userMsg]);
    const msg = input;
    setInput("");
    setLoading(true);

    try {
      const { data } = await axios.post(`${API}/chat`, {
        session_id: sessionId,
        message: msg,
        mode: currentMode,
        research: researchEnabled,
        specialist
      });
      
      const assistantMsg = { 
        role: "assistant", 
        content: data.content, 
        id: data.id,
        suggestions: data.suggestions,
        mode: data.mode,
        image: data.image,
        thinking: data.thinking,
        actions: data.actions_taken,
        sources: data.sources,
        research_status: data.research_status
      };
      
      setMessages(prev => [...prev, assistantMsg]);
      speak(data.content);
      fetchSessions();
      fetchStats();
      fetchProfile();
    } catch (e) {
      toast.error("Selene encountered an error");
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const generateImage = async (prompt) => {
    setLoading(true);
    try {
      const { data } = await axios.post(`${API}/imagine`, { prompt });
      if (data.success) {
        setImagePreview(data.image);
        toast.success("Image generated!");
        fetchStats();
      } else {
        toast.error("Couldn't generate image");
      }
    } catch (e) {
      toast.error("Image generation failed");
    } finally {
      setLoading(false);
    }
  };

  const toggleVoice = () => {
    if (!recognitionRef.current) initSpeech();
    if (!recognitionRef.current) return toast.error("Voice not supported");
    if (isListening) {
      recognitionRef.current.stop();
    } else {
      try {
        recognitionRef.current.start();
        setIsListening(true);
      } catch (e) {
        setIsListening(false);
        toast.error("Microphone could not start. Please try again.");
      }
    }
  };

  const newChat = () => {
    setSessionId(genId());
    setMessages([]);
    setSidebarOpen(false);
    fetchInspiration();
  };

  const loadSession = async (id) => {
    try {
      const { data } = await axios.get(`${API}/sessions/${id}/messages`);
      setMessages(data);
      setSessionId(id);
      setSidebarOpen(false);
    } catch (e) {
      toast.error("Failed to load");
    }
  };

  const deleteSession = async (id, e) => {
    e.stopPropagation();
    await axios.delete(`${API}/sessions/${id}`);
    setSessions(s => s.filter(x => x.id !== id));
    if (sessionId === id) newChat();
  };

  const updateName = async (name) => {
    await axios.put(`${API}/profile?name=${encodeURIComponent(name)}`);
    setProfile(p => ({ ...p, name }));
    toast.success(`Welcome, ${name}!`);
    setSettingsOpen(false);
  };

  const handleSuggestion = (s) => {
    if (s.toLowerCase().includes("generate") || s.toLowerCase().includes("image")) {
      const lastMsg = messages[messages.length - 1];
      if (lastMsg?.content) {
        const match = lastMsg.content.match(/imagine[:\s]+([^.!?\n]+)/i);
        if (match) {
          generateImage(match[1]);
          return;
        }
      }
    }
    setInput(s);
    inputRef.current?.focus();
  };

  const copyMsg = (t) => {
    navigator.clipboard.writeText(t);
    toast.success("Copied!");
  };

  const downloadImage = (base64) => {
    const link = document.createElement('a');
    link.href = `data:image/png;base64,${base64}`;
    link.download = `omni_${Date.now()}.png`;
    link.click();
  };

  const currentModeData = { name: "Selene", emoji: "🌙", color: "#6366f1" };
  const ModeIcon = Sparkles;

  return (
    <div className="app" data-testid="app">
      <Toaster position="top-center" theme="dark" />
      
      {sidebarOpen && <div className="overlay" onClick={() => setSidebarOpen(false)} />}
      
      {/* Sidebar */}
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`} data-testid="sidebar">
        <div className="sidebar-head">
          <div className="logo">
            <div className="logo-icon"><Zap /></div>
            <span>Selene</span>
            <span className="version">v5</span>
          </div>
          <button className="close-btn" onClick={() => setSidebarOpen(false)}><X size={20} /></button>
        </div>

        {/* Stats Row */}
        <div className="stats-row">
          <div className="mini-stat"><MessageSquare size={14} />{stats.total_chats || 0}</div>
          <div className="mini-stat"><Image size={14} />{stats.images_generated || 0}</div>
          <div className="mini-stat"><Brain size={14} />{stats.memories || 0}</div>
          <div className="mini-stat"><Cpu size={14} />{stats.cpu?.toFixed(0) || 0}%</div>
        </div>

        <button className="new-btn" onClick={newChat} data-testid="new-chat">
          <Plus size={18} /> New Conversation
        </button>

        {/* One core personality */}
        <div className="section-label">Your companion</div>
        <p data-testid="selene-identity">🌙 Selene</p>
        <p className="empty-text">Finance, learning, and thoughtful support.</p>
        <label htmlFor="specialist">Who helps with this task?</label>
        <select id="specialist" data-testid="specialist-select" value={specialist} onChange={e => setSpecialist(e.target.value)}>
          <option value="selene">Selene — Finance and tutoring</option>
          <option value="atlas">Atlas — Systems and power planning</option>
          <option value="iris">Iris — Creative and image support</option>
        </select>
        <p className="empty-text">Specialist profiles share one AI model.</p>

        {/* Sessions */}
        <div className="section-label">History</div>
        <div className="sessions">
          {sessions.slice(0, 12).map(s => (
            <div key={s.id} className={`session ${sessionId === s.id ? 'active' : ''}`} onClick={() => loadSession(s.id)}>
              <span className="session-text">{s.preview || "New conversation"}</span>
              <button className="del-btn" onClick={(e) => deleteSession(s.id, e)}><Trash2 size={12} /></button>
            </div>
          ))}
        </div>

        {/* Footer */}
        <div className="sidebar-foot">
          <button className="foot-btn" onClick={() => setSettingsOpen(true)} data-testid="settings-btn"><Settings size={18} /></button>
          <button className={`foot-btn ${voiceEnabled ? 'on' : ''}`} aria-label={voiceEnabled ? "Turn spoken replies off" : "Turn spoken replies on"}
            aria-pressed={voiceEnabled}
            onClick={() => {
              if (voiceEnabled) window.speechSynthesis?.cancel();
              setVoiceEnabled(!voiceEnabled);
            }}>
            {voiceEnabled ? <Volume2 size={18} /> : <VolumeX size={18} />}
          </button>
        </div>
      </aside>

      {/* Main */}
      <main className="main">
        {/* Header */}
        <header className="header">
          <button className="menu-btn" onClick={() => setSidebarOpen(true)} data-testid="menu-btn">
            <Menu size={22} />
          </button>
          <div className="current-mode" style={{ '--mode-color': currentModeData.color }}>
            <ModeIcon size={16} />
            <span>{currentModeData.name}</span>
            <span className="mode-emoji">{currentModeData.emoji}</span>
          </div>
          <div className="header-right">
            <span className="stat-badge"><Cpu size={12} /> {stats.cpu?.toFixed(0) || 0}%</span>
            <span className="stat-badge"><MemoryStick size={12} /> {stats.memory?.toFixed(0) || 0}%</span>
          </div>
        </header>

        {/* Messages */}
        <div className="messages" data-testid="messages">
          <AdvisoryWorkbench api={API} onDiscuss={(prompt, helper) => {
            setInput(prompt);
            setSpecialist(helper);
            setResearchEnabled(false);
            inputRef.current?.focus();
          }} />
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-orb">
                <Zap size={48} />
              </div>
              <h1>Selene</h1>
              <p className="subtitle">One companion. Space to think.</p>
              
              {profile.name && <p className="greeting">Hello, {profile.name}.</p>}

              {inspiration.content && (
                <div className="inspiration" onClick={fetchInspiration}>
                  <span className="insp-emoji">{inspiration.emoji}</span>
                  <p>{inspiration.content}</p>
                  <RefreshCw size={14} className="refresh-icon" />
                </div>
              )}

              {dailyLesson && (
                <section data-testid="daily-lesson">
                  <h2>Today's learning: {dailyLesson.title}</h2>
                  <p>{dailyLesson.prompt}</p>
                  <button onClick={() => { setInput(dailyLesson.prompt); setSpecialist("selene"); }}>Explore this lesson</button>
                  <p className="empty-text">A daily exercise when you visit, not an automatic notification.</p>
                </section>
              )}
              <div className="quick-btns">
                <button onClick={() => setInput("Help me organize my monthly budget. Ask what you need first.")}>
                  <Sparkles size={16} /> Budget
                </button>
                <button onClick={() => { setInput("Help me research the stock market using dated primary sources. Explain what you cannot verify."); setResearchEnabled(true); }}>
                  <Search size={16} /> Markets
                </button>
                <button onClick={() => setInput("Teach me one financial concept step by step, then ask a practice question.")}>
                  <Brain size={16} /> Learn
                </button>
                <button onClick={() => setInput("Generate an image of a futuristic city at sunset")}>
                  <Image size={16} /> Imagine
                </button>
              </div>

              <div className="capabilities">
                <span>💭 Thinks</span>
                <span>🎨 Creates</span>
                <span>🖼️ Imagines</span>
                <span>🔍 Searches</span>
                <span>💻 Codes</span>
                <span>🧠 Remembers</span>
              </div>
            </div>
          ) : (
            messages.map((msg, i) => (
              <div key={msg.id || i} className={`msg ${msg.role}`} data-testid={`msg-${i}`}>
                {msg.thinking && (
                  <div className="thinking">
                    <Brain size={14} />
                    <span>Thinking: {msg.thinking}</span>
                  </div>
                )}
                <div className="msg-bubble">
                  <p>{msg.content}</p>
                  {msg.image && (
                    <div className="msg-image">
                      <img src={`data:image/png;base64,${msg.image}`} alt="Generated" />
                      <button className="download-btn" onClick={() => downloadImage(msg.image)}>
                        <Download size={14} /> Save
                      </button>
                    </div>
                  )}
                </div>
                {msg.role === 'assistant' && (
                  <div className="msg-footer">
                    <button onClick={() => copyMsg(msg.content)}><Copy size={12} /></button>
                    {msg.actions?.length > 0 && (
                      <span className="actions-badge">{msg.actions.join(', ')}</span>
                    )}
                  </div>
                )}
                {msg.research_status && msg.research_status !== "not_requested" && (
                  <div data-testid={`research-status-${i}`}>
                    <p>{msg.research_status === "excerpts_only" ? "Search excerpts retrieved — full sources and claims are not independently verified. No live price feed." : "Research could not supply sources. Current facts remain unverified."}</p>
                    {msg.sources?.map(source => (
                      /^https?:\/\//i.test(source.url) && (
                        <p key={source.id}>
                          <a href={source.url} target="_blank" rel="noopener noreferrer">[{source.id}] {source.title}</a>
                          <small> Retrieved {source.retrieved_at}</small>
                        </p>
                      )
                    ))}
                  </div>
                )}
                {msg.suggestions?.length > 0 && (
                  <div className="suggestions">
                    {msg.suggestions.map((s, j) => (
                      <button key={j} onClick={() => handleSuggestion(s)} className="suggest-btn">
                        {s} <ChevronRight size={12} />
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))
          )}
          {loading && (
            <div className="msg assistant">
              <div className="typing"><span></span><span></span><span></span></div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <div className="input-area">
          <p role="status" data-testid="connection-status">{connectionLabel}</p>
          <label>
            <input type="checkbox" checked={researchEnabled} onChange={e => setResearchEnabled(e.target.checked)} data-testid="research-toggle" />
            Search the web for this question
          </label>
          {researchEnabled && <p className="empty-text">Your question is sent to web search. Leave out account numbers, balances linked to your identity, and private documents.</p>}
          <p role="status" data-testid="microphone-status">
            {isListening ? "Microphone on — tap to stop" : "Microphone off — tap to dictate"}
          </p>
          <div className="input-box">
            <input
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
              placeholder="Talk to Selene..."
              disabled={loading}
              data-testid="chat-input"
            />
            <button className={`voice-btn ${isListening ? 'on' : ''}`} onClick={toggleVoice} aria-label={isListening ? "Stop microphone" : "Start microphone"} aria-pressed={isListening} data-testid="voice-btn">
              {isListening ? <MicOff size={18} /> : <Mic size={18} />}
            </button>
            <button className="send-btn" onClick={sendMessage} disabled={loading || !input.trim()} data-testid="send-btn">
              <Send size={18} />
            </button>
          </div>
        </div>
      </main>

      {/* Settings Panel */}
      <div className={`settings-panel ${settingsOpen ? 'open' : ''}`}>
        <div className="panel-head">
          <h2>Settings</h2>
          <button onClick={() => setSettingsOpen(false)}><X size={20} /></button>
        </div>
        <div className="panel-body">
          <div className="field">
            <label>Your Name</label>
            <input 
              type="text" 
              defaultValue={profile.name} 
              placeholder="What should I call you?"
              onBlur={(e) => e.target.value && updateName(e.target.value)}
              data-testid="name-input"
            />
          </div>
          <div className="field">
            <label>Selene's optional avatar</label>
            <p>Light-brown skin, curly dark-blue hair, and a strong build.</p>
            <p>No camera or background listening. Tap the microphone to dictate; spoken replies are off until you enable them.</p>
          </div>
          <div className="field">
            <label>Stats</label>
            <div className="stats-grid">
              <div className="stat-item">
                <span className="stat-num">{profile.total_chats}</span>
                <span className="stat-label">Conversations</span>
              </div>
              <div className="stat-item">
                <span className="stat-num">{profile.images_generated}</span>
                <span className="stat-label">Images Created</span>
              </div>
              <div className="stat-item">
                <span className="stat-num">{profile.memories?.length || 0}</span>
                <span className="stat-label">Memories</span>
              </div>
            </div>
          </div>
          <div className="field">
            <label>Selene Remembers</label>
            <div className="memories-list">
              {profile.memories?.slice(-5).map((m, i) => (
                <div key={i} className="memory-item">
                  <Brain size={12} />
                  <span>{m}</span>
                </div>
              ))}
              {(!profile.memories || profile.memories.length === 0) && (
                <p className="empty-text">No memories yet. I'll remember important things about you as we chat.</p>
              )}
            </div>
          </div>
        </div>
      </div>
      {settingsOpen && <div className="overlay" onClick={() => setSettingsOpen(false)} />}

      {/* Image Preview Modal */}
      {imagePreview && (
        <div className="image-modal" onClick={() => setImagePreview(null)}>
          <div className="image-modal-content" onClick={e => e.stopPropagation()}>
            <img src={`data:image/png;base64,${imagePreview}`} alt="Generated" />
            <div className="image-modal-actions">
              <button onClick={() => downloadImage(imagePreview)}><Download size={16} /> Download</button>
              <button onClick={() => setImagePreview(null)}><X size={16} /> Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;

