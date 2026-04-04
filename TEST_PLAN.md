# Testing Personal Knowledge AI - Performance & Stability

## Quick Start Tests

### Test 1: Verify React App Starts Without Crash
**Objective**: Confirm localStorage parsing doesn't break app on load

**Steps**:
1. Open DevTools Console (F12)
2. Clear all localStorage: `localStorage.clear()`
3. Refresh page
4. **Expected**: App loads, shows Login screen (no error messages)
5. **Result**: ✓ / ✗

---

### Test 2: Measure Chat Latency (Simple Query)
**Objective**: First token should appear within 1-2 seconds

**Setup**:
1. Upload any document (PDF/TXT) to a folder
2. Navigate to that folder in chat sidebar
3. Type simple query: "hello"
4. Open DevTools Network tab

**Steps**:
1. Click Send
2. Watch Network tab for `/chat/stream` request
3. Note time from Send click to first character appearing in chat

**Expected Metrics**:
- Request sent: ~50-200ms
- First token received: ~500-1200ms (total ~1s)
- Full response stream: ~3-5s

**Result**: ✓ / ✗
- ✓ If first token appears within 2s
- ✗ If frozen spinner appears for >3s before first token

---

### Test 3: Verify Animated Loader
**Objective**: Confirm UI feels responsive during streaming

**Steps**:
1. Send a query that generates 2-3 sentence response
2. Watch the animation during response

**Expected**: 
- 3 bouncing dots appear (not static grey circle)
- Text "Analyzing..." appears
- Chat message streams in smoothly

**Result**: ✓ / ✗

---

### Test 4: Test Upload Performance (Background Task)
**Objective**: Upload should return immediately (202 Accepted), processing happens in background

**Setup**:
1. Create a folder
2. Prepare a 2-5MB PDF document

**Steps**:
1. Click Upload
2. Select file
3. Watch Network tab for `/upload/` response

**Expected**:
- Response returns within 500-800ms
- Status code: 202 or 200 (returns immediately)
- Message: "File accepted for processing"
- Backend processes concept extraction in background
- Check terminal logs: "Background task error:" or "Task ID:" messages

**Result**: ✓ / ✗

---

### Test 5: Verify Coming Soon Modules
**Objective**: Non-functional modules should show as locked/coming soon

**Steps**:
1. Look at sidebar under "Coming Soon" section
2. Hover over each button

**Expected**:
- Performance Map → "v2.1" badge visible
- Exam Predictor → "v2.2" badge visible
- Knowledge Graph → "v2.2" badge visible
- Buttons are disabled (greyed out, non-clickable)

**Result**: ✓ / ✗

---

### Test 6: Contradiction Detection (Background)
**Objective**: Verify contradiction detection runs without blocking chat

**Setup**:
1. Create a folder
2. Upload 2 documents with conflicting information:
   - Doc A: "Machine learning requires large datasets"
   - Doc B: "Effective machine learning is possible with small datasets using transfer learning"

**Steps**:
1. Upload both documents
2. Check backend terminal for "[Contradiction]" log messages
3. Query about dataset requirements

**Expected**:
- Both documents indexed quickly
- Terminal shows extraction/contradiction processing
- Chat responds normally (not blocked by background tasks)
- No crashes

**Result**: ✓ / ✗

---

### Test 7: Theme Persistence
**Objective**: User's theme selection should persist across sessions

**Steps**:
1. Login
2. Click theme picker (gear icon on header)
3. Select different theme (e.g., "Midnight")
4. Refresh page
5. Check if theme is still applied

**Expected**:
- Theme persists after refresh
- localStorage shows `"theme":"midnight"` in user object

**Result**: ✓ / ✗

---

## Performance Benchmarking

### Chat Latency Benchmark
Run this test 5 times and record timings:

**Query**: "What is gradient descent?"
**Document**: Upload any NLP paper

| Run | First Token (ms) | Full Response (s) | Status |
|-----|------------------|-------------------|--------|
| 1 | ___ | ___ | ✓/✗ |
| 2 | ___ | ___ | ✓/✗ |
| 3 | ___ | ___ | ✓/✗ |
| 4 | ___ | ___ | ✓/✗ |
| 5 | ___ | ___ | ✓/✗ |

**Target**:
- First token: <1500ms
- Full response: <5s
- Average: Should trend toward <1s first token

---

## Stress Testing

### Test 8: Multiple Rapid Queries
**Objective**: System should handle rapid successive messages

**Steps**:
1. Send 3 queries in rapid succession (0.5s apart):
   - "hello"
   - "what is ML"
   - "explain backprop"
2. Monitor for:
   - Memory leaks (open DevTools Memory tab)
   - Queue overflow
   - Dropped messages

**Expected**:
- All 3 queries complete
- No console errors
- Memory stays roughly constant

**Result**: ✓ / ✗

---

### Test 9: Large Document Ingestion
**Objective**: System handles large files without crashing

**Setup**:
- Download a large PDF (>50MB) academic paper

**Steps**:
1. Try to upload large file
2. Monitor memory usage
3. Check if app freezes

**Expected**:
- File accepted for processing (202)
- No UI freeze during upload
- Backend logs show extraction in progress
- No memory spike or crash

**Result**: ✓ / ✗

---

## Bug Validation

### Bug 1: React Crash on Bad localStorage
**Status**: Fixed ✓

**Validation**:
1. In DevTools, execute: `localStorage.setItem('user', 'CORRUPTED{broken')`
2. Refresh page
3. Expected: App recovers and loads
4. Result: ✓ / ✗

### Bug 2: Chat Freezing on Simple Query
**Status**: Fixed ✓

**Validation**:
1. Query: "hi"
2. Measure: First character should appear <1s
3. Expected: Smooth streaming (not frozen)
4. Result: ✓ / ✗

### Bug 3: Spinner Not Animating
**Status**: Fixed ✓

**Validation**:
1. Send query
2. Expected: 3 bouncing dots, not static circle
3. Result: ✓ / ✗

---

## Sign-off Checklist

- [ ] All 7 quick start tests pass
- [ ] Chat latency: 5/5 runs under 1.5s first token
- [ ] No console errors during typical usage
- [ ] No memory leaks after 10+ messages
- [ ] Large file upload doesn't crash app
- [ ] localStorage corruption handled gracefully
- [ ] UI feels responsive (animated loaders, smooth streams)

**Overall Status**: ✓ Ready for Production / ✗ Needs More Work

---

**Last Updated**: Today
**Tester**: [Your Name]
**Date Tested**: [Date]
