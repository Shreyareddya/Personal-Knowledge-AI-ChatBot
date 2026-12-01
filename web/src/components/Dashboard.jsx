import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, 
  AreaChart, Area, Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis 
} from 'recharts';
import { motion } from 'framer-motion';
import { Activity, ShieldAlert, Zap, TrendingUp, Clock, BookOpen, X } from 'lucide-react';

const Dashboard = ({ token, onClose }) => {
  const [activityData, setActivityData] = useState(null);
  const [performanceData, setPerformanceData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  const API_URL = "http://localhost:8888/api";

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const fetchAnalytics = async () => {
    try {
      const headers = { 'Authorization': `Bearer ${token}` };
      const [actRes, perfRes] = await Promise.all([
        fetch(`${API_URL}/analytics/activity`, { headers }),
        fetch(`${API_URL}/analytics/performance`, { headers })
      ]);
      if (actRes.ok) setActivityData(await actRes.ok ? await actRes.json() : null);
      if (perfRes.ok) setPerformanceData(await perfRes.ok ? await perfRes.json() : null);
    } catch (err) {
      console.error("Dashboard load failed", err);
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) return (
    <div className="fixed inset-0 z-[200] flex items-center justify-center backdrop-blur-3xl bg-slate-950/80">
      <div className="animate-pulse flex flex-col items-center gap-4">
        <div className="w-16 h-16 rounded-full bg-accent/20 border-2 border-accent border-t-transparent animate-spin"></div>
        <p className="text-accent font-black tracking-widest uppercase text-xs">Calibrating Analytics...</p>
      </div>
    </div>
  );

  return (
    <div className="fixed inset-0 z-[200] flex items-center justify-center p-6 backdrop-blur-3xl bg-slate-950/40 overflow-y-auto">
      <motion.div 
        initial={{ opacity: 0, scale: 0.9, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        className="glass w-full max-w-6xl rounded-[3rem] border border-white/10 shadow-2xl overflow-hidden flex flex-col max-h-[90vh]"
      >
        {/* Header */}
        <div className="p-8 border-b border-white/5 flex items-center justify-between bg-white/5 shrink-0">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-accent/10 rounded-2xl border border-accent/20 text-accent">
              <Activity size={24} />
            </div>
            <div>
              <h2 className="text-3xl font-black text-white tracking-tight uppercase italic">Personal Intelligence</h2>
              <p className="text-slate-500 text-xs font-bold uppercase tracking-widest">Mastery Mapping & Research Insights</p>
            </div>
          </div>
          <button 
            onClick={onClose}
            className="p-3 hover:bg-white/10 rounded-2xl transition-colors text-slate-400"
          >
            <X size={24} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-10 space-y-10 custom-scrollbar">
          
          {/* Top Row: Quick Stats */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            {[
              { label: 'Total Queries', val: activityData?.total_queries || 0, icon: Zap, color: 'text-yellow-400' },
              { label: 'Mastery Score', val: '78%', icon: TrendingUp, color: 'text-emerald-400' },
              { label: 'Research Time', val: '12h 4m', icon: Clock, color: 'text-blue-400' },
              { label: 'Topics Mapped', val: performanceData?.performance?.length || 0, icon: BookOpen, color: 'text-indigo-400' },
            ].map((stat, i) => (
              <div key={i} className="p-6 rounded-3xl bg-white/5 border border-white/5 flex items-center justify-between">
                <div>
                  <p className="text-[10px] font-bold text-slate-500 uppercase tracking-[0.2em] mb-1">{stat.label}</p>
                  <p className="text-3xl font-black text-white">{stat.val}</p>
                </div>
                <stat.icon className={stat.color} size={28} />
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            
            {/* Activity Heatmap */}
            <div className="p-8 rounded-[2.5rem] bg-white/5 border border-white/5 space-y-6">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-slate-100 flex items-center gap-2">
                  <Activity size={18} className="text-accent" />
                  Engagement Intensity
                </h3>
                <span className="text-[10px] bg-accent/10 text-accent px-3 py-1 rounded-full font-bold uppercase tracking-widest">Live Flow</span>
              </div>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={activityData?.queries_per_day || []}>
                    <defs>
                      <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="#6366f1" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#ffffff05" vertical={false} />
                    <XAxis dataKey="day" stroke="#475569" fontSize={10} tickLine={false} axisLine={false} />
                    <YAxis stroke="#475569" fontSize={10} tickLine={false} axisLine={false} />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #ffffff10', borderRadius: '12px' }}
                      itemStyle={{ color: '#6366f1' }}
                    />
                    <Area type="monotone" dataKey="count" stroke="#6366f1" strokeWidth={3} fillOpacity={1} fill="url(#colorCount)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Performance Radar */}
            <div className="p-8 rounded-[2.5rem] bg-white/5 border border-white/5 space-y-6">
               <div className="flex items-center justify-between">
                <h3 className="font-bold text-slate-100 flex items-center gap-2">
                  <TrendingUp size={18} className="text-emerald-400" />
                  Pedagogical Mastery
                </h3>
                  <span className="text-[10px] bg-emerald-400/10 text-emerald-400 px-3 py-1 rounded-full font-bold uppercase tracking-widest">Expert Mapping</span>
              </div>
              <div className="h-64 w-full flex items-center justify-center">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart cx="50%" cy="50%" outerRadius="80%" data={performanceData?.performance || []}>
                    <PolarGrid stroke="#ffffff10" />
                    <PolarAngleAxis dataKey="topic" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                    <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
                    <Radar 
                      name="Researcher" 
                      dataKey="mastery" 
                      stroke="#10b981" 
                      fill="#10b981" 
                      fillOpacity={0.6} 
                    />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>

          </div>

          {/* Bottom Alerts: Weak Areas */}
          <div className="space-y-4">
             <h3 className="text-[10px] font-bold text-slate-500 uppercase tracking-[0.2em] px-2 flex items-center gap-2">
                <ShieldAlert size={14} className="text-red-400" />
                Critical Knowledge Gaps
             </h3>
             <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
               {performanceData?.weak_areas?.map((wa, i) => (
                 <div key={i} className="p-6 rounded-3xl bg-red-400/5 border border-red-400/10 flex items-center justify-between group hover:border-red-400/40 transition-all cursor-default">
                    <div className="space-y-1">
                       <p className="font-bold text-white group-hover:text-red-400 transition-colors uppercase tracking-tight">{wa.topic}</p>
                       <p className="text-xs text-slate-500">Mastery: {wa.mastery}% | Queries: {wa.frequency}</p>
                    </div>
                    <div className="px-4 py-2 bg-red-400/10 rounded-xl text-red-400 text-[10px] font-black tracking-widest uppercase">
                       Revision Required
                    </div>
                 </div>
               ))}
               {!performanceData?.weak_areas?.length && (
                 <div className="p-8 text-center bg-white/5 rounded-3xl border border-white/5 col-span-full">
                    <p className="text-slate-500 text-sm italic font-medium">No knowledge gaps detected. Your research current shows high-fidelity mastery.</p>
                 </div>
               )}
             </div>
          </div>

        </div>

        {/* Footer */}
        <div className="p-6 border-t border-white/5 bg-white/5 text-center shrink-0">
           <p className="text-[10px] font-bold text-slate-600 uppercase tracking-[0.4em]">Personal Knowledge AI Intelligence Engine v2.0</p>
        </div>
      </motion.div>
    </div>
  );
};

export default Dashboard;
