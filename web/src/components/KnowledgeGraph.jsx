import React, { useState, useEffect } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Search, Zap, BookOpen, ArrowLeft } from 'lucide-react';

const KnowledgeGraph = ({ token, folderId, folderName, onClose }) => {
  const [graphData, setGraphData] = useState({ nodes: [], links: [] });
  const [selectedNode, setSelectedNode] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const API_URL = "http://localhost:8888/api";

  const getNodeColor = (node) => {
    // Color based on frequency or some other property
    const frequency = node.frequency || 1;
    if (frequency > 5) return '#ef4444'; // red for high frequency
    if (frequency > 3) return '#f59e0b'; // amber for medium frequency
    if (frequency > 1) return '#10b981'; // emerald for low frequency
    return '#6366f1'; // indigo for default
  };

  useEffect(() => {
    fetchGraphData();
  }, [folderId]);

  const fetchGraphData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const headers = { 'Authorization': `Bearer ${token}` };
      const res = await fetch(`${API_URL}/knowledge-graph/?folder_id=${folderId}`, { headers });
      if (!res.ok) throw new Error('Failed to fetch graph data');
      const data = await res.json();
      
      // Transform to ForceGraph format
      const nodes = data.nodes.map(node => ({
        id: node.id,
        name: node.concept_name,
        definition: node.definition,
        frequency: node.frequency,
        val: Math.max(3, Math.min(10, node.frequency)) // Node size
      }));
      
      const links = data.edges.map(edge => ({
        source: edge.source_node_id,
        target: edge.target_node_id,
        type: edge.relation_type,
        color: getEdgeColor(edge.relation_type)
      }));
      
      setGraphData({ nodes, links });
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  const getEdgeColor = (type) => {
    switch (type) {
      case 'supports': return '#10b981'; // green
      case 'contradicts': return '#ef4444'; // red
      case 'enables': return '#3b82f6'; // blue
      case 'requires': return '#eab308'; // yellow
      default: return '#6b7280'; // gray
    }
  };

  const filteredNodes = graphData.nodes.filter(node =>
    node.name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const handleNodeClick = (node) => {
    setSelectedNode(node);
  };

  if (isLoading) {
    return (
      <div className="fixed inset-0 z-[200] flex items-center justify-center backdrop-blur-3xl bg-slate-950/40">
        <motion.div 
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="glass w-full max-w-6xl rounded-[3.5rem] border border-white/10 shadow-2xl overflow-hidden flex flex-col h-[85vh]"
        >
          <div className="p-10 border-b border-white/5 flex items-center justify-center">
            <div className="animate-pulse flex flex-col items-center gap-4">
              <div className="w-16 h-16 rounded-full bg-accent/20 border-2 border-accent border-t-transparent animate-spin"></div>
              <p className="text-accent font-black tracking-widest uppercase text-xs">Building Knowledge Graph...</p>
            </div>
          </div>
        </motion.div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="fixed inset-0 z-[200] flex items-center justify-center backdrop-blur-3xl bg-slate-950/40">
        <motion.div 
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="glass w-full max-w-6xl rounded-[3.5rem] border border-white/10 shadow-2xl overflow-hidden flex flex-col h-[85vh]"
        >
          <div className="p-10 border-b border-white/5 flex items-center justify-center">
            <div className="text-red-400 text-center">
              <Zap size={48} className="mx-auto mb-4" />
              <h2 className="text-xl font-bold mb-2">Graph Load Error</h2>
              <p>{error}</p>
              <button onClick={fetchGraphData} className="mt-4 px-4 py-2 bg-accent rounded-lg">Retry</button>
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
              <BookOpen size={32} />
            </div>
            <div>
              <h2 className="text-4xl font-black text-white tracking-tight italic uppercase">KNOWLEDGE GRAPH</h2>
              <p className="text-slate-500 text-xs font-bold uppercase tracking-widest flex items-center gap-2">
                Interactive Concept Map for <span className="text-accent">{folderName}</span>
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-4 hover:bg-white/10 rounded-2xl transition-colors text-slate-400">
            <X size={28} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 flex overflow-hidden">
          
          {/* Graph Area */}
          <div className="flex-1 relative">
            {graphData.nodes.length === 0 ? (
              <div className="flex items-center justify-center h-full text-center p-8">
                <div className="text-slate-400">
                  <BookOpen size={64} className="mx-auto mb-4 opacity-50" />
                  <h3 className="text-xl font-bold mb-2">No Concepts Yet</h3>
                  <p>Upload documents to build your knowledge graph. Concepts will appear here as relationships are extracted.</p>
                </div>
              </div>
            ) : (
              <>
                {/* Search */}
                <div className="absolute top-4 left-4 z-10">
                  <div className="relative">
                    <Search size={16} className="absolute left-3 top-1/2 transform -translate-y-1/2 text-slate-400" />
                    <input
                      type="text"
                      placeholder="Search concepts..."
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      className="pl-10 pr-4 py-2 bg-slate-800/50 border border-white/10 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-accent"
                    />
                  </div>
                </div>

                {/* Graph */}
                <ForceGraph2D
                  graphData={{
                    nodes: filteredNodes,
                    links: graphData.links.filter(link =>
                      filteredNodes.some(n => n.id === link.source) &&
                      filteredNodes.some(n => n.id === link.target)
                    )
                  }}
                  nodeLabel={(node) => `${node.name}: ${node.definition}`}
                  nodeColor={() => '#6366f1'}
                  linkColor={(link) => link.color}
                  linkWidth={2}
                  onNodeClick={handleNodeClick}
                  backgroundColor="rgba(15, 23, 42, 0.9)"
                  width={window.innerWidth * 0.6}
                  height={window.innerHeight * 0.7}
                  nodeCanvasObject={(node, ctx, globalScale) => {
                    const label = node.name;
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
              </>
            )}
          </div>

          {/* Side Panel */}
          <AnimatePresence>
            {selectedNode && (
              <motion.div 
                initial={{ x: 300, opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                exit={{ x: 300, opacity: 0 }}
                className="w-96 border-l border-white/5 bg-slate-900/50 backdrop-blur-xl p-6 overflow-y-auto"
              >
                <div className="flex items-center justify-between mb-6">
                  <h3 className="text-xl font-bold text-white">{selectedNode.name}</h3>
                  <button onClick={() => setSelectedNode(null)} className="text-slate-400 hover:text-white">
                    <X size={20} />
                  </button>
                </div>
                
                <div className="space-y-4">
                  <div>
                    <h4 className="text-sm font-bold text-slate-300 uppercase tracking-widest mb-2">Definition</h4>
                    <p className="text-slate-200 text-sm leading-relaxed">{selectedNode.definition}</p>
                  </div>
                  
                  <div>
                    <h4 className="text-sm font-bold text-slate-300 uppercase tracking-widest mb-2">Frequency</h4>
                    <p className="text-accent text-sm">{selectedNode.frequency} occurrences</p>
                  </div>
                  
                  <div>
                    <h4 className="text-sm font-bold text-slate-300 uppercase tracking-widest mb-2">Connected Concepts</h4>
                    <div className="space-y-2">
                      {graphData.links
                        .filter(link => link.source === selectedNode.id || link.target === selectedNode.id)
                        .map((link, i) => {
                          const otherNode = link.source === selectedNode.id ? 
                            graphData.nodes.find(n => n.id === link.target) : 
                            graphData.nodes.find(n => n.id === link.source);
                          return (
                            <div key={i} className="flex items-center gap-2 text-xs">
                              <div className={`w-2 h-2 rounded-full`} style={{ backgroundColor: link.color }}></div>
                              <span className="text-slate-300">{link.type}</span>
                              <span className="text-slate-400">→</span>
                              <span className="text-white">{otherNode?.name}</span>
                            </div>
                          );
                        })}
                    </div>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </motion.div>
    </div>
  );
};

export default KnowledgeGraph;
