import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, 
  AreaChart, Area, Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  LineChart, Line
} from 'recharts';
import { motion } from 'framer-motion';
import { Activity, ShieldAlert, Zap, TrendingUp, Clock, BookOpen, X, Target, Award } from 'lucide-react';

const PerformanceDashboard = ({ token, folderId, onClose }) => {
  const [activityData, setActivityData] = useState(null);
  const [performanceData, setPerformanceData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  const API_URL = "http://localhost:8888/api";

  useEffect(() => {
    fetchAnalytics();
  }, [folderId]);

  const fetchAnalytics = async () => {
    setIsLoading(true);
    try {
      const headers = { 'Authorization': `Bearer ${token}` };
      const [actRes, perfRes] = await Promise.all([
        fetch(`${API_URL}/analytics/activity`, { headers }),
        fetch(`${API_URL}/performance-map/?folder_id=${folderId}`, { headers })
      ]);
      if (actRes.ok) setActivityData(await actRes.json());
      if (perfRes.ok) setPerformanceData(await perfRes.json());
    } catch (err) {
      console.error("Dashboard load failed", err);
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="fixed inset-0 z-[200] flex items-center justify-center backdrop-blur-3xl bg-slate-950/80">
        <motion.div 
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="glass w-full max-w-6xl rounded-[3.5rem] border border-white/10 shadow-2xl overflow-hidden flex flex-col h-[85vh]"
        >
          <div className="p-10 border-b border-white/5 flex items-center justify-center">
            <div className="animate-pulse flex flex-col items-center gap-4">
              <div className="w-16 h-16 rounded-full bg-accent/20 border-2 border-accent border-t-transparent animate-spin"></div>
              <p className="text-accent font-black tracking-widest uppercase text-xs">Calibrating Analytics...</p>
            </div>
          </div>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="fixed inset-0 z-[200] flex items-center justify-center p-6 backdrop-blur-3xl bg-slate-950/40">
      <motion.div 
        initial={{ opacity: 0, scale: 0.9, y: 30 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        className="glass w-full max-w-7xl rounded-[3.5rem] border border-white/10 shadow-2xl overflow-hidden flex flex-col h-[90vh]"
      >
        {/* Header */}
        <div className="p-8 border-b border-white/5 flex items-center justify-between bg-gradient-to-r from-accent/10 to-transparent shrink-0">
          <div className="flex items-center gap-6">
            <div className="p-4 bg-accent/20 rounded-3xl border border-accent/20 text-accent animate-pulse-slow">
              <Activity size={32} />
            </div>
            <div>
              <h2 className="text-4xl font-black text-white tracking-tight italic uppercase">PERFORMANCE MAP</h2>
              <p className="text-slate-500 text-xs font-bold uppercase tracking-widest flex items-center gap-2">
                Learning Analytics & Progress Tracking for <span className="text-accent">Data-Driven Growth</span>
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-4 hover:bg-white/10 rounded-2xl transition-colors text-slate-400">
            <X size={28} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            
            {/* Engagement Over Time */}
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white/5 border border-white/10 rounded-3xl p-6"
            >
              <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                <TrendingUp size={20} className="text-accent" />
                Engagement Over Time
              </h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={activityData?.engagement || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                    <XAxis dataKey="date" stroke="#9CA3AF" />
                    <YAxis stroke="#9CA3AF" />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '0.5rem' }}
                      labelStyle={{ color: '#F9FAFB' }}
                    />
                    <Area type="monotone" dataKey="sessions" stroke="#6366F1" fill="#6366F1" fillOpacity={0.3} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </motion.div>

            {/* Concept Mastery */}
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-white/5 border border-white/10 rounded-3xl p-6"
            >
              <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                <Target size={20} className="text-accent" />
                Concept Mastery
              </h3>
              <div className="space-y-4">
                {performanceData?.concepts?.slice(0, 5).map((concept, i) => (
                  <div key={i} className="flex items-center justify-between">
                    <span className="text-slate-300 text-sm">{concept.name}</span>
                    <div className="flex items-center gap-2">
                      <div className="w-24 h-2 bg-slate-700 rounded-full overflow-hidden">
                        <div 
                          className="h-full bg-accent rounded-full transition-all duration-500"
                          style={{ width: `${concept.mastery}%` }}
                        ></div>
                      </div>
                      <span className="text-xs text-accent font-bold">{concept.mastery}%</span>
                    </div>
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Study Heatmap */}
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="bg-white/5 border border-white/10 rounded-3xl p-6"
            >
              <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                <Clock size={20} className="text-accent" />
                Study Heatmap
              </h3>
              <div className="grid grid-cols-7 gap-1">
                {Array.from({ length: 35 }, (_, i) => {
                  const intensity = Math.random() * 4; // Mock data
                  return (
                    <div 
                      key={i}
                      className={`w-4 h-4 rounded-sm ${
                        intensity > 3 ? 'bg-accent' :
                        intensity > 2 ? 'bg-accent/70' :
                        intensity > 1 ? 'bg-accent/40' :
                        'bg-slate-700'
                      }`}
                      title={`Day ${i + 1}: ${Math.round(intensity * 25)}% activity`}
                    ></div>
                  );
                })}
              </div>
              <div className="flex items-center justify-between mt-4 text-xs text-slate-400">
                <span>Less</span>
                <div className="flex gap-1">
                  <div className="w-3 h-3 bg-slate-700 rounded-sm"></div>
                  <div className="w-3 h-3 bg-accent/40 rounded-sm"></div>
                  <div className="w-3 h-3 bg-accent/70 rounded-sm"></div>
                  <div className="w-3 h-3 bg-accent rounded-sm"></div>
                </div>
                <span>More</span>
              </div>
            </motion.div>

            {/* Weak Areas */}
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="bg-white/5 border border-white/10 rounded-3xl p-6"
            >
              <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                <ShieldAlert size={20} className="text-red-400" />
                Focus Areas
              </h3>
              <div className="space-y-3">
                {performanceData?.weak_areas?.slice(0, 5).map((area, i) => (
                  <div key={i} className="flex items-center justify-between p-3 bg-red-500/10 border border-red-500/20 rounded-lg">
                    <span className="text-slate-300 text-sm">{area.topic}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-red-400 font-bold">{area.gap}% gap</span>
                      <Award size={14} className="text-red-400" />
                    </div>
                  </div>
                ))}
              </div>
            </motion.div>

          </div>
        </div>
      </motion.div>
    </div>
  );
};

export default PerformanceDashboard;