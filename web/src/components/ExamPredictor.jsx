import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Award, Zap, HelpCircle, ChevronRight, X, BookOpen, Star, Info, Copy, Check } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const ExamPredictor = ({ token, onClose }) => {
  const [folders, setFolders] = useState([]);
  const [selectedFolder, setSelectedFolder] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [copiedId, setCopiedId] = useState(null);

  const API_URL = "http://localhost:8888/api";

  useEffect(() => {
    fetchFolders();
  }, []);

  const fetchFolders = async () => {
    try {
      const headers = { 'Authorization': `Bearer ${token}` };
      const res = await fetch(`${API_URL}/folders/`, { headers });
      const data = await res.json();
      setFolders(data);
    } catch (err) {
      console.error("Folders fetch failed", err);
    }
  };

  const handlePredict = async () => {
    if (!selectedFolder) return;
    
    setIsLoading(true);
    try {
      const headers = { 
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      };
      const res = await fetch(`${API_URL}/exam-predictor/`, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          folder_id: selectedFolder.id,
          question_types: ["5-mark", "10-mark"]
        })
      });
      const data = await res.json();
      if (data.questions) setQuestions(data.questions);
    } catch (err) {
      console.error("Prediction failed", err);
    } finally {
      setIsLoading(false);
    }
  };

  const copyToClipboard = async (text, id) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch (err) {
      console.error("Copy failed", err);
    }
  };

  return (
    <div className="fixed inset-0 z-[200] flex items-center justify-center p-6 backdrop-blur-3xl bg-slate-950/40">
      <motion.div 
        initial={{ opacity: 0, scale: 0.9, y: 30 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        className="glass w-full max-w-5xl rounded-[3.5rem] border border-white/10 shadow-2xl overflow-hidden flex flex-col h-[85vh]"
      >
        {/* Header */}
        <div className="p-10 border-b border-white/5 flex items-center justify-between bg-gradient-to-r from-accent/10 to-transparent shrink-0">
          <div className="flex items-center gap-6">
            <div className="p-4 bg-accent/20 rounded-3xl border border-accent/20 text-accent animate-pulse-slow">
              <Award size={32} />
            </div>
            <div>
              <h2 className="text-4xl font-black text-white tracking-tight italic uppercase">EXAM PREDICTOR</h2>
              <p className="text-slate-500 text-xs font-bold uppercase tracking-widest flex items-center gap-2">
                AI-Powered Question Generation for <span className="text-accent">Strategic Learning</span>
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-4 hover:bg-white/10 rounded-2xl transition-colors text-slate-400">
            <X size={28} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 flex flex-col overflow-hidden">
          
          {/* Controls */}
          <div className="p-8 border-b border-white/5">
            <div className="flex items-center gap-6">
              <div className="flex-1">
                <label className="block text-sm font-bold text-slate-300 uppercase tracking-widest mb-2">
                  Select Workspace
                </label>
                <select
                  value={selectedFolder?.id || ''}
                  onChange={(e) => {
                    const folder = folders.find(f => f.id === parseInt(e.target.value));
                    setSelectedFolder(folder);
                  }}
                  className="w-full bg-slate-800/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:outline-none focus:ring-1 focus:ring-accent"
                >
                  <option value="">Choose a workspace...</option>
                  {folders.map(folder => (
                    <option key={folder.id} value={folder.id}>{folder.name}</option>
                  ))}
                </select>
              </div>
              
              <button
                onClick={handlePredict}
                disabled={!selectedFolder || isLoading}
                className="px-8 py-3 bg-gradient-to-r from-accent to-indigo-600 rounded-xl font-black text-white text-sm shadow-lg shadow-accent/10 hover:shadow-accent/20 active:scale-[0.98] transition-all flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isLoading ? (
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                ) : (
                  <Zap size={16} />
                )}
                Generate Predictions
              </button>
            </div>
          </div>

          {/* Questions */}
          <div className="flex-1 overflow-y-auto p-8">
            {isLoading ? (
              <div className="space-y-4">
                {[1,2,3,4,5].map(i => (
                  <div key={i} className="h-32 bg-white/5 rounded-3xl animate-pulse" />
                ))}
              </div>
            ) : questions.length === 0 ? (
              <div className="flex items-center justify-center h-full text-center">
                <div className="text-slate-400">
                  <BookOpen size={64} className="mx-auto mb-4 opacity-50" />
                  <h3 className="text-xl font-bold mb-2">No Predictions Yet</h3>
                  <p>Select a workspace and generate exam predictions to see likely questions.</p>
                </div>
              </div>
            ) : (
              <div className="space-y-6">
                {questions.map((q, i) => (
                  <motion.div 
                    key={i}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.1 }}
                    className="bg-white/5 border border-white/10 rounded-3xl p-6 hover:bg-white/10 transition-colors"
                  >
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex items-center gap-3">
                        <div className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-widest ${
                          q.marks === 10 ? 'bg-indigo-500/20 text-indigo-400' : 'bg-emerald-500/20 text-emerald-400'
                        }`}>
                          {q.marks} Marks
                        </div>
                        <div className="flex items-center gap-2">
                          <div className="w-2 h-2 bg-accent rounded-full animate-pulse"></div>
                          <span className="text-xs text-slate-400 font-bold uppercase tracking-widest">
                            Confidence: {Math.round(q.confidence * 100)}%
                          </span>
                        </div>
                      </div>
                      
                      <button
                        onClick={() => copyToClipboard(q.question, q.id)}
                        className="p-2 hover:bg-white/10 rounded-lg transition-colors text-slate-400 hover:text-white"
                        title="Copy question"
                      >
                        {copiedId === q.id ? <Check size={16} /> : <Copy size={16} />}
                      </button>
                    </div>
                    
                    <div className="prose prose-invert max-w-none">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {q.question}
                      </ReactMarkdown>
                    </div>
                    
                    {q.topic && (
                      <div className="mt-4 pt-4 border-t border-white/10">
                        <span className="text-xs text-slate-500 font-bold uppercase tracking-widest">
                          Topic: {q.topic}
                        </span>
                      </div>
                    )}
                  </motion.div>
                ))}
              </div>
            )}
          </div>
        </div>
      </motion.div>
    </div>
  );
};

export default ExamPredictor;