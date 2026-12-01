import React, { useState, useRef, useEffect } from 'react';
import { 
  Send, Paperclip, ChevronDown, Folder, FolderOpen, 
  Bell, X, FileText, ChevronRight, Menu, Sun, Moon, 
  Globe, Plus, Trash2, User, Search, Info, LayoutDashboard,
  Layers, Command, Share2, Download, Zap, Database, Award, Palette, Briefcase
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { motion } from 'framer-motion';

import Login from './Login';
import Dashboard from './Dashboard';
import ExamPortal from './ExamPortal';
import ExamPredictor from './ExamPredictor';
import KnowledgeGraph from './KnowledgeGraph';
import PerformanceDashboard from './PerformanceDashboard';

const API_URL = "http://localhost:8888/api";

const THEMES = {
  dark: { name: 'Dark', bg: 'bg-slate-950', sidebar: 'bg-slate-900/50', accent: 'text-accent', border: 'border-white/5' },
  light: { name: 'Light', bg: 'bg-slate-50', sidebar: 'bg-white', accent: 'text-indigo-600', border: 'border-slate-200' },
  midnight: { name: 'Midnight', bg: 'bg-[#020617]', sidebar: 'bg-[#0f172a]/50', accent: 'text-sky-400', border: 'border-sky-900/30' },
  beige: { name: 'Beige', bg: 'bg-[#F5F5DC]', sidebar: 'bg-[#FAF9F6]', accent: 'text-[#8B4513]', border: 'border-[#D2B48C]' },
  coffee: { name: 'Coffee', bg: 'bg-[#3C2A21]', sidebar: 'bg-[#1A120B]', accent: 'text-[#D5CEA3]', border: 'border-white/5' },
  chocolate: { name: 'Chocolate', bg: 'bg-[#1B100E]', sidebar: 'bg-[#2D1B19]', accent: 'text-[#E5B083]', border: 'border-white/5' },
};

const AIAssistant = () => {
  // --- CORE STATE ---
  // Safe localStorage parsing with fallback
  const getInitialUser = () => {
    try {
      const stored = localStorage.getItem('user');
      if (stored) {
        const parsed = JSON.parse(stored);
        return parsed && typeof parsed === 'object' ? parsed : { id: 1, username: 'Scholar', theme: 'dark' };
      }
    } catch (e) {
      console.warn('localStorage corruption detected, using defaults');
    }
    return { id: 1, username: 'Scholar', theme: 'dark' };
  };

  const initialUser = getInitialUser();
  
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: "Welcome to Personal Knowledge AI. How can I help you with your research today?"
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [attachedFile, setAttachedFile] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  
  // Theme State (Default to user's saved theme if available)
  const [user, setUser] = useState(initialUser);
  const [theme, setTheme] = useState(initialUser?.theme || 'dark'); 
  const currentTheme = THEMES[theme] || THEMES.dark;
  const isDark = ['dark', 'midnight', 'coffee', 'chocolate'].includes(theme);

  // --- NAVIGATION & RAG STATE ---
  const [activeFolder, setActiveFolder] = useState({ name: 'General', id: 1 });
  const [retrievalMode, setRetrievalMode] = useState('project'); 
  const [selectedSubject, setSelectedSubject] = useState('General');
  const [selectedDocument, setSelectedDocument] = useState(null);
  
  const [projectFolders, setProjectFolders] = useState([]);
  const [subjectFolders, setSubjectFolders] = useState([]);
  const [careerFolders, setCareerFolders] = useState([]);
  const [availableDocuments, setAvailableDocuments] = useState([]);

  // Auth & Identity State
  const [token, setToken] = useState(localStorage.getItem('token'));
  const userId = user?.id;
  const [profileData, setProfileData] = useState(user);

  // --- UI STATE ---
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [currentCitations, setCurrentCitations] = useState([]);
  const [activeTab, setActiveTab] = useState('chat'); 
  const [insightsReport, setInsightsReport] = useState("Loading global knowledge mapping...");
  
  const [quizModalOpen, setQuizModalOpen] = useState(false);
  const [quizData, setQuizData] = useState(null);
  const [citationModalOpen, setCitationModalOpen] = useState(false);
  const [citationText, setCitationText] = useState("");
  const [scholarModalOpen, setScholarModalOpen] = useState(false);
  const [dashboardOpen, setDashboardOpen] = useState(false);
  const [examPortalOpen, setExamPortalOpen] = useState(false);
  const [graphPortalOpen, setGraphPortalOpen] = useState(false);
  const [performanceDashboardOpen, setPerformanceDashboardOpen] = useState(false);
  const [themePickerOpen, setThemePickerOpen] = useState(false);
  const [createFolderModalOpen, setCreateFolderModalOpen] = useState(false);
  const [createFolderModuleType, setCreateFolderModuleType] = useState('');
  const [createFolderName, setCreateFolderName] = useState('');

  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  // --- AUTH HANDLERS ---
  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setToken(null);
    setUser(null);
    setProfileData(null);
  };

  const authFetch = async (url, options = {}) => {
    // Read token fresh from localStorage each call to avoid stale closure issues
    const currentToken = localStorage.getItem('token');
    const headers = { ...options.headers };
    if (currentToken) {
      headers['Authorization'] = `Bearer ${currentToken}`;
    }
    const response = await fetch(url, { ...options, headers, mode: 'cors' });
    // Auto-logout on 401 to clear stale/expired tokens
    if (response.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      setToken(null);
      setUser(null);
    }
    return response;
  };

  // --- REFS & EFFECTS ---
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  useEffect(() => {
    if (token) {
      fetchDiscovery();
      loadProfile();
      fetchInsights();
    }
  }, [token]);

  const loadProfile = async () => {
    try {
      const res = await authFetch(`${API_URL}/users/me`);
      if (res.ok) {
        const data = await res.json();
        setProfileData(data);
        setUser(data);
        setTheme(data.theme || 'dark');
        localStorage.setItem('user', JSON.stringify(data));
      }
    } catch (err) { console.error("Profile load failed", err); }
  };

  const handleUpdateProfile = async (updated) => {
    try {
      const params = new URLSearchParams(updated);
      const res = await authFetch(`${API_URL}/users/${userId}?${params.toString()}`, { method: 'PUT' });
      if (res.ok) {
        const data = await res.json();
        setProfileData(data);
        setUser(data);
        localStorage.setItem('user', JSON.stringify(data));
        setScholarModalOpen(false);
      }
    } catch (err) { console.error("Profile update failed", err); }
  };

  // NEW: Persistent Theme Toggle
  const handleThemeChange = async (newTheme) => {
    setTheme(newTheme);
    setThemePickerOpen(false);
    try {
      const res = await authFetch(`${API_URL}/users/${userId}?theme=${newTheme}`, { method: 'PUT' });
      if (res.ok) {
        const data = await res.json();
        setUser(data);
        localStorage.setItem('user', JSON.stringify(data));
      }
    } catch (err) { console.error("Theme persistence failed", err); }
  };

  const fetchDiscovery = async () => {
    try {
      const res = await authFetch(`${API_URL}/folders/`);
      const data = await res.json();
      if (Array.isArray(data)) {
        setProjectFolders(data.filter(f => f.module === 'project' || !f.module));
        setSubjectFolders(data.filter(f => f.module === 'subject'));
        setCareerFolders(data.filter(f => f.module === 'career'));
      }
    } catch (err) { console.error("Discovery failed", err); }
  };

  const handleCreateFolder = async (moduleType) => {
    setCreateFolderModuleType(moduleType);
    setCreateFolderName('');
    setCreateFolderModalOpen(true);
  };

  const handleCreateFolderSubmit = async () => {
    if (!createFolderName.trim()) return;
    try {
      const params = new URLSearchParams({ name: createFolderName.trim(), module: createFolderModuleType });
      const res = await authFetch(`${API_URL}/folders/?${params.toString()}`, { method: 'POST' });
      if (res.ok) {
        fetchDiscovery();
        setCreateFolderModalOpen(false);
      } else {
        const errData = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
        console.error('Folder creation failed:', res.status, errData);
        alert(`Failed to create ${createFolderModuleType}: ${errData.detail || res.status}`);
      }
    } catch (err) {
      console.error("Folder creation failed", err);
      alert(`Network error: ${err.message}`);
    }
  };

  const fetchInsights = async () => {
    try {
      const res = await authFetch(`${API_URL}/insights/`);
      if (res.ok) {
        const data = await res.json();
        setInsightsReport(data.insights || "No insights generated.");
      } else {
        setInsightsReport("Error loading insights.");
      }
    } catch (err) {
      console.error("Insights fetch failed", err);
      setInsightsReport("Failed to connect to intelligence engine.");
    }
  };

  useEffect(() => {
    if (activeFolder) fetchDocs();
  }, [activeFolder]);

  const fetchDocs = async () => {
    try {
      const res = await authFetch(`${API_URL}/documents/?folder_id=${activeFolder.id}`);
      const docData = await res.json();
      setAvailableDocuments(Array.isArray(docData) ? docData : []);
    } catch (err) { console.error("Docs fetch failed", err); }
  };

  const handleSendMessage = async () => {
    if (!inputValue.trim()) return;
    
    const userMsg = { role: 'user', content: inputValue, file: attachedFile?.name };
    setMessages(prev => [...prev, userMsg]);
    setInputValue('');
    setIsLoading(true);

    try {
      // Step 1: Handle File Upload independently 
      if (attachedFile) {
        const uploadData = new FormData();
        uploadData.append('file', attachedFile);
        if (activeFolder && activeFolder.id) uploadData.append('folder_id', activeFolder.id);
        else uploadData.append('folder_id', 1);

        const uploadRes = await authFetch(`${API_URL}/upload/`, { method: 'POST', body: uploadData });
        if (!uploadRes.ok) {
          const uErr = await uploadRes.json();
          console.error("Upload failed", uErr);
        }
      }

      // Step 2: Handle the Chat query via POST body (FastAPI expects form data)
      const formData = new FormData();
      formData.append('query', inputValue);
      formData.append('retrieval_mode', retrievalMode);
      formData.append('folder_id', activeFolder?.id || 1);
      
      if (retrievalMode === 'subject') formData.append('subject', selectedSubject || '');
      if (retrievalMode === 'document') formData.append('document_name', selectedDocument || '');

      console.log("Chat request:", { query: inputValue, retrieval_mode: retrievalMode, folder_id: activeFolder?.id });

      let res;
      try {
        res = await authFetch(`${API_URL}/chat/stream`, { 
          method: 'POST',
          body: formData
        });
        console.log("Chat fetch response:", res);
      } catch (fetchErr) {
        console.error("Fetch failed:", fetchErr);
        setMessages(prev => [...prev, { role: 'assistant', content: `❌ Network Error: ${fetchErr.message}. Make sure the backend is running on http://localhost:8888` }]);
        setIsLoading(false);
        return;
      }
      
      if (!res.ok) {
        const errorText = await res.text().catch(() => `HTTP ${res.status}`);
        console.error("Backend error:", res.status, errorText);
        setMessages(prev => [...prev, { role: 'assistant', content: `❌ Server Error: ${errorText}` }]);
        setIsLoading(false);
        return;
      }

      if (!res.body) {
        console.error("No response body from chat stream.", res);
        setMessages(prev => [...prev, { role: 'assistant', content: `❌ Stream Error: response body unavailable.` }]);
        setIsLoading(false);
        return;
      }

      setMessages(prev => [...prev, { role: 'assistant', content: "" }]);
      
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let currentAnswer = "";

      try {
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          
          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split('\n');
          
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const dataStr = line.slice(6).trim();
              if (dataStr === '[DONE]') break;
              if (!dataStr) continue;
              
              try {
                 const parsed = JSON.parse(dataStr);
                 if (parsed.content) {
                    currentAnswer += parsed.content;
                    setMessages(prev => {
                       const newArray = [...prev];
                       newArray[newArray.length - 1] = { role: 'assistant', content: currentAnswer };
                       return newArray;
                    });
                 } else if (parsed.sources) {
                    setCurrentCitations(parsed.sources);
                 } else if (parsed.error) {
                    setMessages(prev => [...prev, {
                      role: 'assistant',
                      content: 'Something went wrong: ' + parsed.detail,
                      isError: true
                    }]);
                    setIsLoading(false);
                    return;
                 }
              } catch(e) {
                console.debug("JSON parse error on:", dataStr, e);
              }
            }
          }
        }
      } catch (streamErr) {
        console.error("Stream error:", streamErr);
        setMessages(prev => [...prev, { role: 'assistant', content: `⚠️ Stream Error: ${streamErr.message}` }]);
      }
      
      setAttachedFile(null);
      setIsLoading(false);
    } catch (err) {
      console.error("Chat error:", err);
      setMessages(prev => [...prev, { role: 'assistant', content: `❌ Error: ${err.message}` }]);
      setIsLoading(false);
    }
  };

  const handleUrlIngest = async (url) => {
    const endpoint = url.includes('youtube.com') ? '/ingest/youtube' : '/ingest/url';
    const formData = new FormData();
    formData.append('url', url);
    formData.append('folder_id', activeFolder.id);

    setIsIngesting(true);
    try {
      const res = await authFetch(`${API_URL}${endpoint}`, { method: 'POST', body: formData });
      if (res.ok) {
        fetchDiscovery();
        setInputValue('');
      } else {
        const error = await res.json();
        alert(`Ingestion failed: ${error.detail}`);
      }
    } catch (err) { console.error("URL Ingestion failed", err); }
    setIsIngesting(false);
  };

  // --- UI COMPONENTS ---
  const SidebarItem = ({ icon: Icon, label, active, onClick, children, badge }) => (
    <div className="mb-1">
      <button 
        onClick={onClick}
        className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-sm transition-all duration-200 group ${
          active 
            ? 'bg-accent/15 text-accent shadow-[0_0_15px_rgba(99,102,241,0.1)] border border-accent/20' 
            : `text-slate-400 hover:text-slate-100 hover:bg-white/5`
        }`}
      >
        <div className="flex items-center gap-3">
          <Icon size={18} className={active ? 'text-accent' : 'text-slate-500 group-hover:text-slate-300'} />
          <span className="font-medium">{label}</span>
        </div>
        {badge && (
          <span className="px-1.5 py-0.5 rounded-md bg-white/5 text-[9px] font-bold text-slate-500">{badge}</span>
        )}
      </button>
      {active && children && (
        <div className="ml-9 mt-1 flex flex-col gap-0.5 animate-in slide-in-from-left-2 duration-300 border-l border-white/5 pl-4 pb-2">
          {children}
        </div>
      )}
    </div>
  );

  if (!token) {
    return <Login onLoginSuccess={(u) => { setToken(localStorage.getItem('token')); setUser(u); setProfileData(u); }} />;
  }

  return (
    <div className={`flex h-screen w-screen overflow-hidden ${currentTheme.bg} ${isDark ? 'text-slate-100' : 'text-slate-900'} antialiased transition-colors duration-700`}>
      
      {/* --- SIDEBAR --- */}
      <aside className={`relative h-full transition-all duration-500 ease-in-out z-30 flex flex-col border-r ${currentTheme.border} ${sidebarOpen ? 'w-72' : 'w-0 -translate-x-full'} ${currentTheme.sidebar}`}>
        {/* Header */}
        <div className="p-8 shrink-0">
          <div className="flex flex-col gap-6">
            <div className={`w-16 h-16 rounded-[1.8rem] glass border ${currentTheme.border} shadow-2xl overflow-hidden flex items-center justify-center p-1 group bg-white/5`}>
               <img 
                 src="/logo.png" 
                 alt="Logo" 
                 className="w-full h-full object-contain group-hover:scale-110 transition-transform duration-500"
                 onError={(e) => { e.target.style.display = 'none'; }}
               />
            </div>
            <div className="flex flex-col gap-1">
              <span className="font-heading font-black text-xl tracking-tight leading-none">
                <span className="bg-gradient-to-r from-[#D4AF37] via-[#F9E4B7] to-[#D4AF37] bg-clip-text text-transparent">PK-AI</span>
              </span>
              <span className="text-[9px] text-slate-500 font-semibold uppercase tracking-widest">Personal Knowledge</span>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-4 overflow-y-auto space-y-6 pt-2 pb-10 scrollbar-hide">
          <div className="space-y-1">
            <span className="px-3 text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-2 block">Scopes</span>
            
            <SidebarItem 
              icon={LayoutDashboard} 
              label="All Workspaces" 
              active={retrievalMode === 'project'} 
              onClick={() => setRetrievalMode('project')}
            />
            
            <SidebarItem 
              icon={FolderOpen} 
              label="Active Repository" 
              active={retrievalMode === 'folder'} 
              onClick={() => setRetrievalMode('folder')}
              children={
                <>
                  {projectFolders.map(f => (
                    <button 
                      key={f.id}
                      onClick={() => { setActiveFolder(f); setRetrievalMode('folder'); }}
                      className={`text-xs py-1.5 text-left transition-colors ${activeFolder.id === f.id && retrievalMode === 'folder' ? 'text-accent font-semibold' : 'text-slate-500 hover:text-slate-300'}`}
                    >
                      {f.name}
                    </button>
                  ))}
                  <button onClick={() => handleCreateFolder('project')} className="text-[10px] py-1 text-slate-500 hover:text-accent flex items-center gap-1 mt-2 font-bold uppercase tracking-widest"><Plus size={10}/> New Workspace</button>
                </>
              }
            />

            <SidebarItem 
              icon={Layers} 
              label="Subject Discovery" 
              active={retrievalMode === 'subject'} 
              onClick={() => setRetrievalMode('subject')}
              children={
                <>
                  {subjectFolders.map(s => (
                    <button 
                      key={s.id}
                      onClick={() => { setActiveFolder(s); setSelectedSubject(s.name); setRetrievalMode('subject'); }}
                      className={`text-xs py-1.5 text-left transition-colors ${activeFolder.id === s.id && retrievalMode === 'subject' ? 'text-accent font-semibold' : 'text-slate-500 hover:text-slate-300'}`}
                    >
                      {s.name}
                    </button>
                  ))}
                  <button onClick={() => handleCreateFolder('subject')} className="text-[10px] py-1 text-slate-500 hover:text-accent flex items-center gap-1 mt-2 font-bold uppercase tracking-widest"><Plus size={10}/> Add Subject</button>
                </>
              }
            />

            <SidebarItem 
              icon={Briefcase} 
              label="Career Path" 
              active={retrievalMode === 'career'} 
              onClick={() => setRetrievalMode('career')}
              children={
                <>
                  {careerFolders.map(c => (
                    <button 
                      key={c.id}
                      onClick={() => { setActiveFolder(c); setRetrievalMode('career'); }}
                      className={`text-xs py-1.5 text-left transition-colors ${activeFolder.id === c.id && retrievalMode === 'career' ? 'text-accent font-semibold' : 'text-slate-500 hover:text-slate-300'}`}
                    >
                      {c.name}
                    </button>
                  ))}
                  <button onClick={() => handleCreateFolder('career')} className="text-[10px] py-1 text-slate-500 hover:text-accent flex items-center gap-1 mt-2 font-bold uppercase tracking-widest"><Plus size={10}/> Add Goal</button>
                </>
              }
            />

            <SidebarItem 
              icon={FileText} 
              label="Document Context" 
              active={retrievalMode === 'document'} 
              onClick={() => setRetrievalMode('document')}
              badge={availableDocuments.length}
              children={availableDocuments.map(d => (
                <button 
                  key={d}
                  onClick={() => { setSelectedDocument(d); setRetrievalMode('document'); }}
                  className={`text-xs py-1.5 text-left truncate transition-colors ${selectedDocument === d ? 'text-accent font-semibold' : 'text-slate-500 hover:text-slate-300'}`}
                >
                  {d}
                </button>
              ))}
            />

            <SidebarItem 
              icon={Globe} 
              label="General Knowledge" 
              active={retrievalMode === 'overall'} 
              onClick={() => setRetrievalMode('overall')}
            />
          </div>

          <div className="space-y-1">
            <span className="px-3 text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-2 block">Coming Soon</span>
            <button 
              onClick={() => setPerformanceDashboardOpen(true)}
              className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-slate-300 hover:text-white hover:bg-white/5 transition-all border border-transparent hover:border-white/10"
            >
              <LayoutDashboard size={16} />
              <span>Performance Map</span>
              <span className="ml-auto text-[8px] font-bold uppercase px-2 py-1 bg-accent/20 text-accent rounded-md">v2.1</span>
            </button>
            <button 
              onClick={() => setExamPortalOpen(true)}
              className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-slate-300 hover:text-white hover:bg-white/5 transition-all border border-transparent hover:border-white/10"
            >
              <Award size={16} />
              <span>Exam Predictor</span>
              <span className="ml-auto text-[8px] font-bold uppercase px-2 py-1 bg-accent/20 text-accent rounded-md">v2.2</span>
            </button>
            <button 
              onClick={() => setGraphPortalOpen(true)}
              className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-slate-300 hover:text-white hover:bg-white/5 transition-all border border-transparent hover:border-white/10"
            >
              <Share2 size={16} />
              <span>Knowledge Graph</span>
              <span className="ml-auto text-[8px] font-bold uppercase px-2 py-1 bg-accent/20 text-accent rounded-md">v2.2</span>
            </button>
          </div>

          <div className="pt-6 border-t border-white/5 mt-6">
            <button 
              onClick={handleLogout}
              className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-red-400/60 hover:bg-red-500/10 hover:text-red-400 transition-all border border-transparent"
            >
              <Zap size={16} />
              <span>Secure Logout</span>
            </button>
          </div>
        </nav>

        {/* Footer Profile */}
        <div className="p-4 mt-auto">
          <button 
            onClick={() => setScholarModalOpen(true)}
            className="w-full glass p-3 rounded-2xl flex items-center justify-between border border-white/5 hover:border-accent/30 transition-all group bg-white/5"
          >
            <div className="flex items-center gap-3 text-left">
              <div className="w-8 h-8 rounded-full bg-slate-800 flex items-center justify-center text-xs font-bold text-accent border border-accent/20 group-hover:scale-110 transition-transform">
                {profileData.username[0]}
              </div>
              <div className="flex flex-col max-w-[120px]">
                <span className="text-xs font-bold truncate">{profileData.username}</span>
                <span className="text-[9px] text-slate-500 truncate">Researcher</span>
              </div>
            </div>
            <div className="text-slate-500 group-hover:text-accent transition-colors">
              <User size={16} />
            </div>
          </button>
        </div>
      </aside>

      {/* --- MAIN CONTENT --- */}
      <main className="flex-1 flex flex-col relative min-w-0">
        
        {/* Background Visuals */}
        <div className="absolute top-0 right-0 w-[500px] h-[500px] bg-accent/5 blur-[120px] -z-10 rounded-full opacity-50 pointer-events-none"></div>

        {/* Header Bar */}
        <header className={`h-20 flex items-center justify-between px-8 shrink-0 border-b ${currentTheme.border} backdrop-blur-md bg-transparent z-20`}>
          <div className="flex items-center gap-4">
            <button 
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-2.5 rounded-xl hover:bg-white/5 text-slate-400 hover:text-slate-100 transition-all"
            >
              <Menu size={20} />
            </button>
            <div className="h-6 w-px bg-white/10 hidden md:block"></div>
            <nav className="hidden md:flex items-center gap-3 text-xs font-bold">
               <span className="text-slate-500 uppercase tracking-widest">Active Scope</span>
               <div className="px-3 py-1.5 bg-accent/10 border border-accent/20 text-accent rounded-xl flex items-center gap-2">
                 <Zap size={12} />
                 <span className="uppercase tracking-widest">{retrievalMode}</span>
               </div>
            </nav>
          </div>

          <div className="flex items-center gap-5">
             {/* THEME PICKER */}
             <div className="relative">
                <button 
                  onClick={() => setThemePickerOpen(!themePickerOpen)}
                  className={`p-2.5 rounded-xl border ${currentTheme.border} hover:bg-white/5 text-slate-400 hover:text-slate-100 transition-all flex items-center gap-2`}
                >
                  <Palette size={18} />
                  <span className="text-[10px] font-black uppercase tracking-widest hidden sm:inline">{currentTheme.name}</span>
                </button>
                {themePickerOpen && (
                  <div className="absolute top-full right-0 mt-4 w-48 glass rounded-[2rem] border border-white/10 p-4 shadow-2xl z-[100] animate-in zoom-in-95 duration-200">
                    <div className="grid grid-cols-1 gap-2">
                      {Object.entries(THEMES).map(([id, t]) => (
                        <button 
                          key={id}
                          onClick={() => handleThemeChange(id)}
                          className={`flex items-center gap-3 p-3 rounded-xl transition-all ${theme === id ? 'bg-accent text-white' : 'hover:bg-white/10 text-slate-400'}`}
                        >
                          <div className={`w-3 h-3 rounded-full ${t.bg} border border-white/10`} />
                          <span className="text-[10px] font-bold uppercase tracking-widest">{t.name}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
             </div>

             <div className="flex items-center bg-slate-900/40 border border-white/5 rounded-2xl p-1 shadow-2xl">
                <button 
                  onClick={() => setActiveTab('chat')}
                  className={`px-5 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${activeTab === 'chat' ? 'bg-accent text-white shadow-lg' : 'text-slate-500 hover:text-slate-300'}`}
                >
                  Workspace
                </button>
                <button 
                  onClick={() => setActiveTab('sources')}
                  className={`px-5 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${activeTab === 'sources' ? 'bg-accent text-white shadow-lg' : 'text-slate-500 hover:text-slate-300'}`}
                >
                  Sources
                </button>
                <button 
                  onClick={() => setActiveTab('insights')}
                  className={`px-5 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${activeTab === 'insights' ? 'bg-accent text-white shadow-lg' : 'text-slate-500 hover:text-slate-300'}`}
                >
                  Insights
                </button>
             </div>
          </div>
        </header>

        {/* Workspace Content */}
        <div className="flex-1 flex min-h-0 overflow-hidden relative">
          
          {/* Chat Window */}
          <div className={`flex-1 flex flex-col min-w-0 transition-opacity duration-500 ${activeTab === 'chat' ? 'opacity-100' : 'opacity-0 hidden'}`}>
            <div className="flex-1 overflow-y-auto px-6 md:px-12 py-12 scrollbar-hide space-y-16">
              <div className="max-w-4xl mx-auto space-y-16 pb-24">
                {messages.map((msg, idx) => (
                  <div key={idx} className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start animate-in fade-in slide-in-from-bottom-6 duration-700'}`}>
                    
                    {msg.role === 'assistant' && (
                      <div className="flex items-center gap-3 mb-4 text-[10px] font-black text-slate-500 uppercase tracking-[0.2em] ml-1">
                        <div className="w-2 h-2 rounded-full bg-accent animate-pulse"></div>
                        <span>Personal Research Agent</span>
                        <span className="opacity-30">| {new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
                      </div>
                    )}

                    <div className={`group relative ${msg.role === 'user' ? 'max-w-[80%]' : 'max-w-[90%]'}`}>
                      {msg.role === 'user' ? (
                        <div className="bg-gradient-to-br from-accent to-indigo-700 text-white px-8 py-5 rounded-[2.5rem] rounded-tr-sm shadow-2xl shadow-accent/20 text-sm leading-relaxed font-medium">
                          {msg.content}
                        </div>
                      ) : (
                        <div className={`glass px-8 py-6 rounded-[2.8rem] rounded-tl-sm border ${currentTheme.border} text-sm leading-relaxed ${isDark ? 'text-slate-200' : 'text-slate-800'} shadow-2xl bg-white/5`}>
                          <div className="prose prose-invert prose-sm max-w-none prose-p:leading-relaxed prose-strong:text-accent prose-code:text-emerald-400">
                             <ReactMarkdown remarkPlugins={[remarkGfm]}>
                               {msg.content}
                             </ReactMarkdown>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                {isLoading && (
                  <div className="flex items-start gap-4 animate-in fade-in">
                     <div className="flex gap-1 mt-1">
                       <div className="w-1.5 h-1.5 rounded-full bg-accent animate-bounce" style={{ animationDelay: '0ms' }} />
                       <div className="w-1.5 h-1.5 rounded-full bg-accent animate-bounce" style={{ animationDelay: '150ms' }} />
                       <div className="w-1.5 h-1.5 rounded-full bg-accent animate-bounce" style={{ animationDelay: '300ms' }} />
                     </div>
                     <span className="text-xs font-medium text-slate-400 italic mt-0.5">Analyzing...</span>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>
            </div>

            {/* Input Container */}
            <div className="p-8 shrink-0">
              <div className="max-w-4xl mx-auto relative group">
                <div className="absolute -inset-1 bg-gradient-to-r from-accent/20 to-indigo-500/20 rounded-[3rem] blur-xl opacity-0 group-focus-within:opacity-100 transition-opacity duration-700" />
                <div className="relative glass border border-white/10 rounded-[3rem] shadow-2xl flex items-center p-3 pl-8 bg-slate-900/40 backdrop-blur-2xl">
                  {attachedFile && (
                    <div className="absolute -top-14 left-4 bg-accent/20 border border-accent/30 text-accent text-[10px] px-4 py-2 rounded-full font-black uppercase flex items-center gap-2 animate-in slide-in-from-bottom-2">
                       <FileText size={12} />
                       {attachedFile.name}
                       <button onClick={() => setAttachedFile(null)}><X size={12}/></button>
                    </div>
                  )}
                  <input 
                    type="text" 
                    placeholder="Describe your research objective..."
                    className="flex-1 bg-transparent border-none focus:ring-0 text-white placeholder:text-slate-600 text-sm py-4 font-medium"
                    value={inputValue}
                    onChange={(e) => setInputValue(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
                  />
                  <div className="flex items-center gap-2">
                    <button 
                      onClick={() => fileInputRef.current.click()}
                      className="p-4 rounded-full hover:bg-white/10 text-slate-500 hover:text-accent transition-all duration-300"
                    >
                      <Paperclip size={20} />
                    </button>
                    <input type="file" ref={fileInputRef} className="hidden" onChange={(e) => setAttachedFile(e.target.files[0])} />
                    <button 
                      onClick={handleSendMessage}
                      className="bg-accent hover:bg-indigo-600 text-white p-5 rounded-full shadow-xl shadow-accent/20 hover:scale-105 active:scale-95 transition-all duration-300"
                    >
                      <Send size={20} />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Sources/Insights Panel */}
          {(activeTab === 'sources' || activeTab === 'insights') && (
            <div className="w-[450px] border-l border-white/10 glass bg-slate-950/20 overflow-hidden flex flex-col animate-in slide-in-from-right-full duration-500">
               <div className="p-10 border-b border-white/5 shrink-0 flex items-center justify-between">
                  <h3 className="text-sm font-black uppercase tracking-[0.3em] font-heading flex items-center gap-3 italic">
                    <div className="w-1.5 h-1.5 rounded-full bg-accent" />
                    {activeTab === 'sources' ? 'Contextual Assets' : 'Synthesis Report'}
                  </h3>
                  <button onClick={() => setActiveTab('chat')} className="p-2 hover:bg-white/10 rounded-xl text-slate-500">
                     <X size={18} />
                  </button>
               </div>
               <div className="flex-1 overflow-y-auto p-10 space-y-10 scrollbar-hide pb-20">
                  {activeTab === 'sources' ? (
                    currentCitations.length > 0 ? (
                      currentCitations.map((cit, i) => (
                        <div key={i} className="group glass p-6 rounded-[2rem] border border-white/5 hover:border-accent/40 transition-all space-y-4">
                           <div className="flex items-start justify-between">
                              <span className="text-[10px] font-black text-accent uppercase tracking-widest italic">{cit.source || 'Primary Doc'}</span>
                              <div className="px-2 py-1 rounded bg-white/5 text-[9px] text-slate-500">Score: {cit.score.toFixed(2)}</div>
                           </div>
                           <p className="text-xs text-slate-300 leading-relaxed italic line-clamp-6 group-hover:line-clamp-none transition-all">"{cit.content}"</p>
                        </div>
                      ))
                    ) : (
                      <div className="h-full flex flex-col items-center justify-center text-center space-y-6 opacity-30">
                        <Database size={48} />
                        <p className="text-xs font-black uppercase tracking-widest">No Active Citations</p>
                      </div>
                    )
                  ) : (
                    <div className="prose prose-invert prose-sm max-w-none text-slate-300 leading-relaxed">
                       <ReactMarkdown remarkPlugins={[remarkGfm]}>{insightsReport}</ReactMarkdown>
                    </div>
                  )}
               </div>
            </div>
          )}
        </div>
      </main>

      {/* Profile Modal */}
      {scholarModalOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-6 backdrop-blur-3xl bg-slate-950/60">
            <div className="glass w-full max-w-md rounded-[3.5rem] border border-white/10 shadow-2xl overflow-hidden animate-in zoom-in-95 duration-300">
               <div className="p-8 border-b border-white/5 flex items-center justify-between bg-white/5">
                  <h3 className="text-sm font-black uppercase tracking-[0.3em] font-heading italic">Identity Mapping</h3>
                  <button onClick={() => setScholarModalOpen(false)} className="p-3 hover:bg-white/10 rounded-2xl transition-colors text-slate-400">
                    <X size={20} />
                  </button>
               </div>
               <form 
                onSubmit={(e) => {
                  e.preventDefault();
                  const formData = new FormData(e.target);
                  handleUpdateProfile(Object.fromEntries(formData));
                }}
                className="p-8 space-y-6"
              >
                 <div className="space-y-4">
                    <div>
                       <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Academic Bio</label>
                       <textarea name="bio" defaultValue={profileData.bio} className="w-full bg-slate-900/50 border border-white/5 rounded-xl p-3 text-sm focus:outline-none focus:ring-1 focus:ring-accent transition-all min-h-[80px]" />
                    </div>
                    <div>
                       <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Primary Subject</label>
                       <input name="subjects" defaultValue={profileData.subjects} className="w-full bg-slate-900/50 border border-white/5 rounded-xl p-3 text-sm focus:outline-none focus:ring-1 focus:ring-accent transition-all" />
                    </div>
                    <div>
                       <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Academic Level</label>
                       <select name="academic_level" defaultValue={profileData.academic_level} className="w-full bg-slate-900/50 border border-white/5 rounded-xl p-3 text-sm focus:outline-none focus:ring-1 focus:ring-accent transition-all appearance-none cursor-pointer text-slate-300">
                          <option value="Undergraduate">Undergraduate</option>
                          <option value="Masters Student">Masters Student</option>
                          <option value="PhD Candidate">PhD Candidate</option>
                          <option value="Senior Researcher">Senior Researcher</option>
                       </select>
                    </div>
                 </div>
                 <button type="submit" className="w-full py-3 bg-gradient-to-r from-accent to-indigo-600 text-white font-bold rounded-2xl shadow-lg shadow-accent/20 hover:scale-[1.02] transition-transform">
                    Sync Identity
                 </button>
              </form>
           </div>
        </div>
      )}

       {dashboardOpen && (
         <Dashboard 
           token={token} 
           onClose={() => setDashboardOpen(false)} 
         />
       )}

       {examPortalOpen && (
         <ExamPredictor 
           token={token} 
           onClose={() => setExamPortalOpen(false)} 
         />
       )}
 
       {graphPortalOpen && (
         <KnowledgeGraph 
           token={token} 
           folderId={activeFolder.id}
           folderName={activeFolder.name}
           onClose={() => setGraphPortalOpen(false)} 
         />
       )}

       {performanceDashboardOpen && (
         <PerformanceDashboard 
           token={token} 
           folderId={activeFolder.id}
           onClose={() => setPerformanceDashboardOpen(false)} 
         />
       )}

       {/* Create Folder Modal */}
       {createFolderModalOpen && (
         <div className="fixed inset-0 z-[300] flex items-center justify-center backdrop-blur-3xl bg-slate-950/80">
           <motion.div 
             initial={{ opacity: 0, scale: 0.9 }}
             animate={{ opacity: 1, scale: 1 }}
             className="glass w-full max-w-md rounded-[2.5rem] border border-white/10 shadow-2xl overflow-hidden"
           >
             <div className="p-8 border-b border-white/5">
               <h2 className="text-2xl font-black text-white tracking-tight uppercase">
                 Create New {createFolderModuleType}
               </h2>
               <p className="text-slate-400 text-sm mt-2">
                 Enter a name for your new {createFolderModuleType.toLowerCase()}.
               </p>
             </div>
             
             <div className="p-8">
               <input
                 type="text"
                 value={createFolderName}
                 onChange={(e) => setCreateFolderName(e.target.value)}
                 placeholder={`Enter ${createFolderModuleType} name...`}
                 className="w-full p-4 bg-white/5 border border-white/10 rounded-2xl text-white placeholder-slate-400 focus:outline-none focus:border-accent/50 focus:ring-1 focus:ring-accent/20"
                 onKeyPress={(e) => e.key === 'Enter' && handleCreateFolderSubmit()}
               />
               
               <div className="flex gap-3 mt-6">
                 <button
                   onClick={() => setCreateFolderModalOpen(false)}
                   className="flex-1 p-4 bg-white/5 border border-white/10 rounded-2xl text-slate-300 hover:bg-white/10 transition-all"
                 >
                   Cancel
                 </button>
                 <button
                   onClick={handleCreateFolderSubmit}
                   disabled={!createFolderName.trim()}
                   className="flex-1 p-4 bg-accent border border-accent/20 rounded-2xl text-white font-bold hover:bg-accent/80 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                 >
                   Create
                 </button>
               </div>
             </div>
           </motion.div>
         </div>
       )}
    </div>
  );
};

export default AIAssistant;
