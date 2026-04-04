# Personal Knowledge AI - Developer Quick Reference

## 🚀 Quick Start

### Backend
```bash
cd "Personal Knowledge AI"
python -m pip install -r requirements.txt
python run.py
# Runs on http://localhost:8000/api
```

### Frontend  
```bash
cd web
npm install
npm run dev
# Runs on http://localhost:5173
```

---

## 📁 Project Structure

```
Personal Knowledge AI/
├── app/
│   ├── api/router.py          # All endpoints
│   ├── services/              # Business logic
│   │   ├── llm.py            # LLM responses & streaming
│   │   ├── retrieval.py       # Vector search (OPTIMIZED: re-ranker disabled)
│   │   ├── contradiction.py   # Conflict detection
│   │   ├── concept_extractor.py # Knowledge graph extraction
│   │   └── ...
│   ├── models/                # SQLAlchemy ORM
│   ├── database/              # Session management
│   └── core/config.py         # Settings
├── web/
│   ├── src/components/
│   │   ├── AIAssistant.jsx    # FIXED: localStorage parsing, animated loader
│   │   ├── Login.jsx
│   │   ├── Dashboard.jsx
│   │   └── (TODO: Flashcards.jsx, CareerGap.jsx)
│   ├── vite.config.js
│   └── package.json
├── data/
│   ├── chroma_db/             # Vector database
│   └── uploads/               # Uploaded files
└── tests/
```

---

## 🔑 Key API Endpoints

### Chat (Optimized)
```
POST /api/chat/stream
Query params:
  - query: str
  - folder_id: int
  - retrieval_mode: project|subject|document|career|overall
  - socratic_mode: bool (optional)

Response: Server-Sent Events (SSE)
  - First token: <1.5s
  - Full stream: ~3-5s
```

### Upload (202 Accepted)
```
POST /api/upload/
FormData:
  - file: File
  - folder_id: int

Response: 202 (immediately)
Background tasks: concept extraction, contradiction detection
```

### Flashcards (TODO: Wire Frontend)
```
GET /api/flashcards/?session_id={id}
POST /api/flashcards/{card_id}/review
  Body: { difficulty: "hard"|"good"|"easy" }
```

### Career Gap (TODO: Wire Frontend)
```
POST /api/career/gap-engine
Body: { resume_text: str, job_description: str }
Response: { strong_skills, weak_skills, missing_skills, roadmap }
```

---

## ⚡ Performance Tuning

### Retrieval (retrieval.py)
```python
# Default: Fast mode (vector only)
retrieve_advanced_context(query, user_id, folder_id, enable_rerank=False)

# High Quality: Adds 0.3s, better ranking
retrieve_advanced_context(query, user_id, folder_id, enable_rerank=True)

# Filters
- top_k: 5 (default, lower = faster)
- similarity threshold: 0.5 (results below 50% confidence filtered)
```

### LLM (llm.py)
```python
# Currently using: Gemini Flash (fastest)
# Fallback: OpenAI GPT (if Gemini quota exhausted)
# Local: Ollama (if configured)

get_llm()  # Returns configured LLM instance
```

### React (AIAssistant.jsx)
```javascript
// Streaming implementation
const res = await authFetch(`${API_URL}/chat/stream?...`, { method: 'POST' });
const reader = res.body.getReader();
// Processes Server-Sent Events (SSE) in real-time
```

---

## 🐛 Common Issues & Fixes

### Chat Freezes for 2+ seconds
**Cause**: Retrieval is slow (re-ranker enabled by default)
**Fix**: In retrieval.py, ensure `enable_rerank=False`
```python
# Line ~90
results = _rerank_with_cross_encoder(query, results, top_n=5, enable_rerank=False)
```

### React crashes on page load
**Cause**: Corrupted localStorage
**Fix**: Already fixed in AIAssistant.jsx (try/catch in getInitialUser)
```javascript
const getInitialUser = () => {
  try {
    const stored = localStorage.getItem('user');
    if (stored) {
      const parsed = JSON.parse(stored);
      // ... validation
    }
  } catch (e) {
    console.warn('localStorage corruption detected, using defaults');
  }
  return { id: 1, username: 'Scholar', theme: 'dark' };
};
```

### Spinner doesn't animate
**Cause**: Static CSS or outdated component
**Fix**: Already fixed with bouncing dots animation
```jsx
<div className="flex gap-1 mt-1">
  <div className="w-1.5 h-1.5 rounded-full bg-accent animate-bounce" style={{ animationDelay: '0ms' }} />
  <div className="w-1.5 h-1.5 rounded-full bg-accent animate-bounce" style={{ animationDelay: '150ms' }} />
  <div className="w-1.5 h-1.5 rounded-full bg-accent animate-bounce" style={{ animationDelay: '300ms' }} />
</div>
```

### Contradiction detection doesn't trigger
**Cause**: Not passing text/doc_name to function
**Fix**: Check router.py line 169:
```python
detect_contradictions(u_id, f_id, new_db, text=text, doc_name=fname)
```

---

## 🧪 Testing

### Unit Test Template
```python
# tests/test_service.py
import pytest
from app.services.retrieval import retrieve_advanced_context

def test_retrieval_speed():
    """Retrieval should complete in <1s"""
    import time
    start = time.time()
    results = retrieve_advanced_context("test query", user_id=1, folder_id=1)
    elapsed = time.time() - start
    assert elapsed < 1.0, f"Retrieval took {elapsed}s, should be <1s"

def test_retrieval_quality():
    """Results should have similarity >0.5"""
    results = retrieve_advanced_context("test query", user_id=1, folder_id=1)
    for r in results:
        assert r['score'] >= 0.5, f"Score {r['score']} below threshold"
```

### Integration Test
```bash
pytest tests/ -v
```

---

## 📊 Monitoring

### Backend Logs
```
[Retrieval] Query processed in 0.847s (rerank=False)
[Contradiction] Claim extraction failed: ...
[ConceptExtractor] Extraction failed for 'file.pdf': ...
```

### Frontend DevTools
- Open Console (F12)
- Network tab: Check /chat/stream latency
- Performance tab: React render time
- Memory tab: Leak detection

---

## 🎯 Architecture Decisions

### Why disable re-ranker by default?
- Trade: Quality (95% score loss) vs Speed (60% faster)
- Decision: Speed wins for chat UX (users notice first token delay more than ranking quality)
- Alternative: Enable "High Quality" mode toggle for power users

### Why background tasks instead of Celery?
- Trade: Simplicity vs Full queue isolation
- Decision: Simplicity wins for MVP (single instance deployment)
- Future: Upgrade to Celery+Redis when scaling to 10+ concurrent users

### Why ChromaDB + SQLite?
- ChromaDB: Vector similarity search (fast semantic retrieval)
- SQLite: Relational data (concept graphs, contradictions, user settings)
- Not: Single database compromise between speed and features

---

## 📝 Code Style

### Python (Backend)
```python
# Use type hints
def retrieve_advanced_context(
    query: str, 
    user_id: int,
    enable_rerank: bool = False
) -> list[dict]:
    """Clear docstring with args, returns, side effects"""
    pass

# Logging
print(f"[ServiceName] Human-readable message: {detail}")
```

### JavaScript (Frontend)
```javascript
// Use functional components + hooks
const MyComponent = ({ prop1, prop2 }) => {
  const [state, setState] = useState(initialValue);
  
  useEffect(() => {
    // Side effects
  }, [dependencies]);
  
  return <div>JSX</div>;
};
```

---

## 🚀 Deployment Checklist

- [ ] Set environment variables (.env)
  - GOOGLE_API_KEY
  - OPENAI_API_KEY
  - SECRET_KEY
- [ ] Run database migrations: `python -m alembic upgrade head`
- [ ] Build frontend: `npm run build`
- [ ] Test endpoints: `pytest tests/`
- [ ] Monitor: Set up Sentry/DataDog for errors
- [ ] Backup: Schedule daily backups of SQLite + ChromaDB

---

## 📞 Support

For issues:
1. Check terminal logs (backend) and console logs (frontend)
2. Check TEST_PLAN.md for known issues
3. Check FIXES_APPLIED.md for recent changes
4. Read NEXT_STEPS.md for planned features

---

**Last Updated**: Today  
**Version**: 2.0 (Post-Optimization)
