# Personal Knowledge AI - Next Steps & Roadmap

## Current Status
✅ **Performance & Stability Fixed**
- Chat latency optimized (now <1s)
- React app stability fixed (no more localStorage crashes)
- UI/UX polished (animated loaders, cleaner navigation)

⚠️ **Missing Features** (Backend built, Frontend missing)
- Flashcards (Spaced Repetition with SM-2)
- Career Gap Engine (Resume vs JD Analysis)

---

## Priority 1: Complete Missing Frontend Components

### 1.1 Build Flashcards.jsx Component

**Backend Endpoint**: `/flashcards/` (already exists)

**What to build**:
```jsx
// web/src/components/Flashcards.jsx
import React, { useState, useEffect } from 'react';
import { ChevronRight, RotateCcw, Check, X } from 'lucide-react';

const Flashcards = ({ sessionId, token }) => {
  const [cards, setCards] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [revealed, setRevealed] = useState(false);
  const [feedback, setFeedback] = useState(null); // 'hard', 'good', 'easy'
  
  useEffect(() => {
    // Fetch flashcards for this session
    fetch(`http://localhost:8000/api/flashcards/?session_id=${sessionId}`)
      .then(r => r.json())
      .then(data => setCards(data.cards))
      .catch(err => console.error('Failed to fetch flashcards:', err));
  }, [sessionId]);
  
  const handleReview = async (difficulty) => {
    // Send review feedback (hard/good/easy) to backend SM-2 engine
    const cardId = cards[currentIndex]?.id;
    await fetch(`http://localhost:8000/api/flashcards/${cardId}/review`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ difficulty })
    });
    
    // Move to next card
    if (currentIndex < cards.length - 1) {
      setCurrentIndex(currentIndex + 1);
      setFlipped(false);
      setRevealed(false);
      setFeedback(null);
    } else {
      setFeedback('complete');
    }
  };
  
  if (!cards.length) return <div>No flashcards generated yet.</div>;
  
  const card = cards[currentIndex];
  
  return (
    <div className="flex flex-col gap-6 p-8">
      <div className="text-sm text-slate-400">
        Card {currentIndex + 1} of {cards.length}
      </div>
      
      {/* Flashcard Container */}
      <div 
        className="w-full aspect-video bg-gradient-to-br from-slate-800 to-slate-900 rounded-2xl 
                   border border-accent/30 shadow-xl cursor-pointer flex items-center justify-center
                   transition-transform duration-500"
        onClick={() => setFlipped(!flipped)}
      >
        <div className="text-center px-8">
          <div className="text-sm font-semibold text-slate-400 mb-4">
            {flipped ? 'ANSWER' : 'QUESTION'}
          </div>
          <div className="text-2xl font-bold text-white">
            {flipped ? card.answer : card.question}
          </div>
          <div className="text-xs text-slate-500 mt-4">Click to flip</div>
        </div>
      </div>
      
      {/* Review Buttons */}
      {flipped && (
        <div className="flex gap-4 justify-center">
          <button 
            onClick={() => handleReview('hard')}
            className="px-6 py-2 rounded-lg bg-red-500/20 border border-red-500/30 text-red-400 
                       hover:bg-red-500/30 font-semibold flex items-center gap-2"
          >
            <X size={16} /> Hard
          </button>
          <button 
            onClick={() => handleReview('good')}
            className="px-6 py-2 rounded-lg bg-yellow-500/20 border border-yellow-500/30 text-yellow-400 
                       hover:bg-yellow-500/30 font-semibold"
          >
            Good
          </button>
          <button 
            onClick={() => handleReview('easy')}
            className="px-6 py-2 rounded-lg bg-green-500/20 border border-green-500/30 text-green-400 
                       hover:bg-green-500/30 font-semibold flex items-center gap-2"
          >
            <Check size={16} /> Easy
          </button>
        </div>
      )}
    </div>
  );
};

export default Flashcards;
```

**Wire into AIAssistant.jsx**:
- Add button in sidebar or as a modal popup
- Pass sessionId from current chat session
- Display card progress and SM-2 scheduling info

**Backend Integration**:
- Endpoint: `GET /flashcards/?session_id={id}` - fetch cards
- Endpoint: `POST /flashcards/{card_id}/review` - submit review (hard/good/easy)
- SM-2 algorithm recalculates next review date based on difficulty

---

### 1.2 Build CareerGap.jsx Component

**Backend Endpoint**: `/career/gap-engine` (already exists)

**What to build**:
```jsx
// web/src/components/CareerGap.jsx
import React, { useState } from 'react';
import { Upload, Send, CheckCircle, AlertCircle, Target } from 'lucide-react';

const CareerGap = ({ token, currentTheme }) => {
  const [resume, setResume] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  
  const handleAnalyze = async () => {
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/api/career/gap-engine', {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          resume_text: resume,
          job_description: jobDescription
        })
      });
      
      const data = await res.json();
      setAnalysis(data); // { strong_skills: [...], weak_skills: [...], missing_skills: [...], roadmap: [...] }
    } catch (err) {
      console.error('Analysis failed:', err);
    } finally {
      setLoading(false);
    }
  };
  
  return (
    <div className="flex flex-col gap-8 p-8 max-w-4xl">
      <h2 className="text-2xl font-bold text-white">Resume → Job Description Gap Analysis</h2>
      
      {/* Resume Input */}
      <div>
        <label className="block text-sm font-semibold text-slate-300 mb-3">Your Resume</label>
        <textarea 
          value={resume}
          onChange={(e) => setResume(e.target.value)}
          placeholder="Paste your resume here..."
          className="w-full h-32 bg-slate-800 border border-slate-700 rounded-lg px-4 py-3 
                     text-slate-100 placeholder:text-slate-600 focus:ring-2 focus:ring-accent"
        />
      </div>
      
      {/* JD Input */}
      <div>
        <label className="block text-sm font-semibold text-slate-300 mb-3">Job Description</label>
        <textarea 
          value={jobDescription}
          onChange={(e) => setJobDescription(e.target.value)}
          placeholder="Paste the job description here..."
          className="w-full h-32 bg-slate-800 border border-slate-700 rounded-lg px-4 py-3 
                     text-slate-100 placeholder:text-slate-600 focus:ring-2 focus:ring-accent"
        />
      </div>
      
      {/* Analyze Button */}
      <button 
        onClick={handleAnalyze}
        disabled={!resume || !jobDescription || loading}
        className="px-6 py-3 bg-accent/20 border border-accent/50 rounded-lg text-accent 
                   hover:bg-accent/30 font-semibold disabled:opacity-50 flex items-center gap-2"
      >
        {loading ? '...' : <>
          <Target size={16} /> Analyze Gap
        </>}
      </button>
      
      {/* Analysis Results */}
      {analysis && (
        <div className="space-y-6">
          {/* Strong Skills */}
          <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-4">
            <div className="flex items-center gap-2 mb-3">
              <CheckCircle size={20} className="text-green-400" />
              <h3 className="font-bold text-green-400">Strong Skills ({analysis.strong_skills?.length || 0})</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {analysis.strong_skills?.map(skill => (
                <span key={skill} className="px-3 py-1 bg-green-500/20 border border-green-500/30 rounded-full text-sm text-green-300">
                  {skill}
                </span>
              ))}
            </div>
          </div>
          
          {/* Weak Skills */}
          <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-4">
            <div className="flex items-center gap-2 mb-3">
              <AlertCircle size={20} className="text-yellow-400" />
              <h3 className="font-bold text-yellow-400">Skills to Strengthen ({analysis.weak_skills?.length || 0})</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {analysis.weak_skills?.map(skill => (
                <span key={skill} className="px-3 py-1 bg-yellow-500/20 border border-yellow-500/30 rounded-full text-sm text-yellow-300">
                  {skill}
                </span>
              ))}
            </div>
          </div>
          
          {/* Missing Skills */}
          <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4">
            <div className="flex items-center gap-2 mb-3">
              <AlertCircle size={20} className="text-red-400" />
              <h3 className="font-bold text-red-400">Must Learn ({analysis.missing_skills?.length || 0})</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {analysis.missing_skills?.map(skill => (
                <span key={skill} className="px-3 py-1 bg-red-500/20 border border-red-500/30 rounded-full text-sm text-red-300">
                  {skill}
                </span>
              ))}
            </div>
          </div>
          
          {/* Roadmap */}
          {analysis.roadmap && (
            <div className="bg-accent/10 border border-accent/30 rounded-lg p-4">
              <h3 className="font-bold text-accent mb-3">4-Week Learning Roadmap</h3>
              <div className="space-y-2 text-sm text-slate-300 whitespace-pre-wrap">
                {analysis.roadmap}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default CareerGap;
```

**Wire into AIAssistant.jsx**:
- Add button in sidebar: "Career Gap Analyzer"
- Open as modal or new tab
- Display results with skill scoring

**Backend Integration**:
- Endpoint: `POST /career/gap-engine` with resume_text and job_description
- Returns: { strong_skills, weak_skills, missing_skills, roadmap }

---

## Priority 2: Enhanced Features (After Core Fixes)

### 2.1 "High Quality" Mode Toggle
**Feature**: Allow users to enable re-ranker for better accuracy (at cost of +0.3s latency)

**Implementation**:
```javascript
// In AIAssistant.jsx header
const [qualityMode, setQualityMode] = useState('fast'); // or 'high'

// Pass to backend
params.append('enable_rerank', qualityMode === 'high' ? 'true' : 'false');
```

---

### 2.2 Knowledge Gap Visualization
**Feature**: Show which concepts user has explored vs. missed

**Implementation**:
- Semantic gap analysis UI showing coverage map
- Bar chart: concept frequency vs. user engagement
- Suggestions: "You've missed regularization (appears in 4 of your papers)"

---

## Deployment Checklist

- [ ] All 3 main issues verified fixed (performance, UI, stability)
- [ ] Flashcards component wired and tested
- [ ] Career Gap component wired and tested
- [ ] End-to-end testing completed (see TEST_PLAN.md)
- [ ] Production API keys configured
- [ ] Error logging setup (Sentry/similar)
- [ ] Performance monitoring enabled

---

## Performance Targets for v2.0

| Metric | Target | Current |
|--------|--------|---------|
| Chat first token | <1.5s | <1s ✓ |
| React startup | <2s | <1s ✓ |
| Upload latency | 202 response | <1s ✓ |
| Memory per message | <50MB | TBD |
| Concurrent users | 10+ | TBD |

---

## Known Limitations (By Design)

1. **Re-ranker disabled by default**: Quality vs speed tradeoff
2. **Single device focus**: Concept graph not yet implemented
3. **No real-time collaboration**: Single-user per session
4. **SM-2 only**: No other spaced repetition algorithms yet

---

## Future Versions

### v2.1 (Q2)
- [ ] Performance Map (learning analytics dashboard)
- [ ] Advanced concept visualization with D3
- [ ] Export to Anki/Quizlet

### v2.2 (Q3)
- [ ] Knowledge Graph (visual concept mapping with D3/Cytoscape)
- [ ] Exam Predictor (practice tests with performance tracking)
- [ ] Multi-user collaboration

### v3.0 (Q4)
- [ ] Real-time collaboration
- [ ] Mobile app
- [ ] Advanced LLM fine-tuning per user

---

**Last Updated**: Today
**Status**: ✅ Ready for Testing
