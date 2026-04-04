import React, { useState, useEffect, useRef } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import { motion } from 'framer-motion';
import { Share2, X, Zap, Info, Maximize2 } from 'lucide-react';

const KnowledgeGraph = ({ token, onClose }) => {
  const [graphData, setGraphData] = useState({ nodes: [], links: [] });
  const [isLoading, setIsLoading] = useState(true);
  const fgRef = useRef();

  const API_URL = "http://localhost:8000/api";

  useEffect(() => {
    fetchGraphData();
  }, []);

  const fetchGraphData = async () => {
    try {
      const headers = { 'Authorization': `Bearer ${token}` };
      const res = await fetch(`${API_URL}/graph/data`, { headers });
      const data = await res.json();
      if (data.nodes) setGraphData(data);
    } catch (err) {
      console.error("Graph fetch failed", err);
    } finally {
      setIsLoading(false);
    }
  };

  const getNodeColor = (node) => {
    switch (node.type) {
      case 'root': return '#f43f5e'; // Rose
      case 'folder': return '#6366f1'; // Indigo (Accent)
      case 'subject': return '#10b981'; // Emerald
      case 'document': return '#94a3b8'; // Slate
      default: return '#475569';
    }
  };

  return (
    <div className="fixed inset-0 z-[200] flex items-center justify-center p-6 backdrop-blur-3xl bg-slate-950/40">
      <motion.div 
        initial={{ opacity: 0, scale: 0.9, rotate: -1 }}
        animate={{ opacity: 1, scale: 1, rotate: 0 }}
        className="glass w-full max-w-6xl rounded-[4rem] border border-white/10 shadow-2xl overflow-hidden flex flex-col h-[85vh] relative"
      >
        {/* Header Overlay */}
        <div className="absolute top-8 left-10 pointer-events-none z-10">
           <div className="flex items-center gap-4 mb-2">
              <div className="p-3 bg-accent/20 rounded-2xl border border-accent/20 text-accent">
                 <Share2 size={24} />
              </div>
              <h2 className="text-3xl font-black text-white tracking-tighter uppercase italic">Semantic Knowledge Map</h2>
           </div>
           <p className="text-slate-500 text-[10px] font-bold tracking-[0.3em] uppercase ml-14">High-Fidelity Relationship Visualization</p>
        </div>

        {/* Legend Overlay */}
        <div className="absolute bottom-10 left-10 z-10 flex flex-col gap-3 p-6 glass rounded-3xl border border-white/5 pointer-events-none">
           {[
             { label: 'Personal Hub', color: '#f43f5e' },
             { label: 'Research Folder', color: '#6366f1' },
             { label: 'Thematic Subject', color: '#10b981' },
             { label: 'Research Document', color: '#94a3b8' },
           ].map((item, i) => (
             <div key={i} className="flex items-center gap-3">
                <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">{item.label}</span>
             </div>
           ))}
        </div>

        {/* Close Button */}
        <button 
           onClick={onClose}
           className="absolute top-8 right-10 p-4 hover:bg-white/10 rounded-2xl text-slate-400 z-20 transition-all border border-transparent hover:border-white/10"
        >
           <X size={28} />
        </button>

        {/* Graph Container */}
        <div className="flex-1 bg-slate-950 rounded-[4rem] m-2 overflow-hidden relative">
          {isLoading ? (
            <div className="h-full flex flex-col items-center justify-center gap-4 text-accent animate-pulse">
               <Zap size={48} />
               <p className="text-xs font-black tracking-widest uppercase">Mapping Semantic Network...</p>
            </div>
          ) : (
            <ForceGraph2D
              ref={fgRef}
              graphData={graphData}
              backgroundColor="rgba(0,0,0,0)"
              nodeColor={getNodeColor}
              nodeLabel="label"
              nodeRelSize={6}
              linkColor={() => 'rgba(255,255,255,0.05)'}
              linkDirectionalParticles={2}
              linkDirectionalParticleSpeed={0.005}
              nodeCanvasObject={(node, ctx, globalScale) => {
                const label = node.label;
                const fontSize = 12/globalScale;
                ctx.font = `${fontSize}px Inter, sans-serif`;
                const textWidth = ctx.measureText(label).width;
                const bckgDimensions = [textWidth, fontSize].map(n => n + fontSize * 0.5);

                ctx.fillStyle = getNodeColor(node);
                ctx.beginPath(); 
                ctx.arc(node.x, node.y, 4 / globalScale + 2, 0, 2 * Math.PI, false); 
                ctx.fill();

                if (globalScale > 3) {
                  ctx.fillStyle = 'rgba(255, 255, 255, 0.6)';
                  ctx.fillText(label, node.x + 6/globalScale, node.y + (fontSize / 3));
                }
              }}
            />
          )}

          {/* Controls Overlay */}
          <div className="absolute top-32 left-10 z-10 flex flex-col gap-2">
             <button onClick={() => fgRef.current.zoomToFit(400, 50)} className="p-3 glass rounded-xl border border-white/5 text-slate-400 hover:text-white transition-all">
                <Maximize2 size={16} />
             </button>
             <div className="p-3 glass rounded-xl border border-white/5 text-slate-500">
                <Info size={16} />
                <div className="absolute left-full ml-4 top-0 p-4 glass w-48 rounded-2xl border border-white/10 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none">
                   <p className="text-[10px] font-bold text-slate-300 leading-relaxed uppercase tracking-wider">Drag nodes to explore. Zoom with mouse wheel to reveal primary document labels.</p>
                </div>
             </div>
          </div>
        </div>
        
        {/* Footer */}
        <div className="p-6 text-center text-slate-600">
            <span className="text-[10px] font-bold uppercase tracking-[0.5em] opacity-30">Personal Knowledge AI Knowledge Graph v2.0</span>
        </div>
      </motion.div>
    </div>
  );
};

export default KnowledgeGraph;
