import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Award, Zap, HelpCircle, ChevronRight, X, BookOpen, Star, Info } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const ExamPortal = ({ token, folderId, topic, onClose }) => {
  const [questions, setQuestions] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedQuestion, setSelectedQuestion] = useState(null);

  const API_URL = "http://localhost:8000/api";

  useEffect(() => {
    fetchQuestions();
  }, [folderId, topic]);

  const fetchQuestions = async () => {
    setIsLoading(true);
    try {
      const headers = { 'Authorization': `Bearer ${token}` };
      const res = await fetch(`${API_URL}/exam/predict?folder_id=${folderId}&topic=${topic}`, { headers });
      const data = await res.json();
      if (data.questions) setQuestions(data.questions);
    } catch (err) {
      console.error("Exam prediction failed", err);
    } finally {
      setIsLoading(false);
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
                Predictive Synthesis for <span className="text-accent">{topic}</span> mode
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-4 hover:bg-white/10 rounded-2xl transition-colors text-slate-400">
            <X size={28} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 flex overflow-hidden">
          
          {/* Question List */}
          <div className="w-1/2 border-r border-white/5 p-8 overflow-y-auto space-y-4 custom-scrollbar">
            {isLoading ? (
               <div className="space-y-4">
                  {[1,2,3,4,5].map(i => (
                    <div key={i} className="h-24 bg-white/5 rounded-3xl animate-pulse" />
                  ))}
               </div>
            ) : (
              questions.map((q, i) => (
                <button 
                  key={i}
                  onClick={() => setSelectedQuestion(q)}
                  className={`w-full p-6 rounded-3xl border text-left transition-all group relative overflow-hidden ${
                    selectedQuestion?.id === q.id 
                      ? 'bg-accent/10 border-accent/40 ring-1 ring-accent/20' 
                      : 'bg-white/5 border-white/5 hover:border-white/20'
                  }`}
                >
                  <div className="flex items-start justify-between mb-2">
                    <span className={`text-[10px] font-black tracking-widest px-3 py-1 rounded-full uppercase ${q.marks === 10 ? 'bg-indigo-500/20 text-indigo-400' : 'bg-emerald-500/20 text-emerald-400'}`}>
                      {q.marks} Mark Prediction
                    </span>
                    <Star size={14} className={q.marks === 10 ? 'text-indigo-400' : 'text-emerald-400'} fill={q.marks === 10 ? 'currentColor' : 'none'} />
                  </div>
                  <p className="font-bold text-slate-100 group-hover:text-white transition-colors">{q.question}</p>
                </button>
              ))
            )}
            {!isLoading && !questions.length && (
              <div className="h-full flex flex-col items-center justify-center text-center p-10 space-y-4">
                 <div className="w-16 h-16 rounded-full bg-slate-900 flex items-center justify-center text-slate-600">
                    <Info size={32} />
                 </div>
                 <p className="text-slate-500 font-medium italic">Not enough research data to map potential questions. Upload more documents!</p>
              </div>
            )}
          </div>

          {/* Answer Guide Display */}
          <div className="w-1/2 bg-slate-950/20 p-10 overflow-y-auto custom-scrollbar relative">
            <AnimatePresence mode="wait">
              {selectedQuestion ? (
                <motion.div 
                  key={selectedQuestion.id}
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -20 }}
                  className="space-y-8"
                >
                  <div className="space-y-2">
                    <h3 className="text-[10px] font-bold text-accent uppercase tracking-[0.3em]">Institutional Guide</h3>
                    <h4 className="text-2xl font-black text-white leading-tight">{selectedQuestion.question}</h4>
                  </div>

                  <div className="p-8 rounded-[2rem] bg-white/5 border border-white/5 space-y-6">
                    <div className="flex items-center gap-3 text-slate-400 border-b border-white/5 pb-4">
                       <Zap size={18} className="text-yellow-400" />
                       <span className="text-xs font-bold uppercase tracking-widest">Marking Rubric & Synthesis</span>
                    </div>
                    <div className="prose prose-invert prose-sm max-w-none prose-p:text-slate-300 prose-strong:text-accent">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {selectedQuestion.answer_guide}
                      </ReactMarkdown>
                    </div>
                  </div>

                  <div className="flex items-center gap-4 p-4 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-400">
                    <BookOpen size={20} />
                    <p className="text-xs font-medium">This guide is synthesized directly from your repository's localized context.</p>
                  </div>
                </motion.div>
              ) : (
                <div className="h-full flex flex-col items-center justify-center text-center p-10 space-y-4">
                   <HelpCircle size={48} className="text-slate-800 animate-bounce" />
                   <p className="text-slate-600 font-black tracking-widest uppercase text-xs">Select a predicted question to reveal the research strategy</p>
                </div>
              )}
            </AnimatePresence>
          </div>

        </div>

        {/* Footer */}
        <div className="p-8 border-t border-white/5 bg-white/5 flex items-center justify-between shrink-0">
           <div className="flex items-center gap-3 text-slate-500">
              <Zap size={14} />
              <span className="text-[10px] font-bold uppercase tracking-[0.3em]">Personal Knowledge AI Intelligence Engine v2.0</span>
           </div>
           <button 
             onClick={fetchQuestions}
             className="px-6 py-2 bg-accent/10 border border-accent/20 rounded-xl text-accent text-xs font-bold hover:bg-accent/20 transition-all flex items-center gap-2"
           >
             <Zap size={14} />
             Recalibrate Predictions
           </button>
        </div>
      </motion.div>
    </div>
  );
};

export default ExamPortal;
