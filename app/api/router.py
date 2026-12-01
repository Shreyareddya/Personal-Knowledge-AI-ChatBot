from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status, BackgroundTasks
from fastapi.responses import PlainTextResponse, StreamingResponse
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.models.folder import Folder
from app.models.memory import ChatSession, ChatMessage
from app.services.ingestion import ingest_document, ingest_url, ingest_youtube
from app.services.llm import generate_answer, stream_answer
from app.vector_store.chroma_client import get_chroma_collection
import shutil
import os
import json

api_router = APIRouter()

# ─── Health ───────────────────────────────────────────────────────────────────

@api_router.get("/health")
def health_check():
    return {"status": "ok"}

# ─── Authentication & Identity ────────────────────────────────────────────────

from fastapi.security import OAuth2PasswordRequestForm
from app.services.auth import create_access_token, verify_password, get_password_hash, get_current_user

@api_router.post("/auth/register")
def register_user(username: str = Form(...), email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        raise HTTPException(status_code=409, detail="Username already taken")
    
    user = User(
        username=username, 
        email=email, 
        hashed_password=get_password_hash(password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"status": "success", "user_id": user.id}

@api_router.post("/auth/token")
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer", "user": user}

@api_router.get("/users/me")
def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

@api_router.put("/users/{user_id}")
def update_user(
    user_id: int, 
    email: str = None, 
    subjects: str = None, 
    projects: str = None, 
    theme: str = None,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if email is not None:
        user.email = email
    if subjects is not None:
        user.subjects = subjects
    if projects is not None:
        user.projects = projects
    if theme is not None:
        user.theme = theme
        
    db.commit()
    db.refresh(user)
    return user

# ─── Folders ──────────────────────────────────────────────────────────────────

@api_router.post("/folders/")
def create_folder(name: str, description: str = "", module: str = "project", current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    folder = Folder(name=name, user_id=current_user.id, description=description, module=module)
    db.add(folder)
    db.commit()
    db.refresh(folder)
    return folder

@api_router.get("/folders/")
def list_folders(module: str = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return all folders belonging to the authenticated user, optionally filtered by module."""
    q = db.query(Folder).filter(Folder.user_id == current_user.id)
    if module:
        q = q.filter(Folder.module == module)
    return q.all()

@api_router.delete("/folders/{folder_id}")
def delete_folder(folder_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete a folder and purge its vectors (Strictly for the owner)."""
    folder = db.query(Folder).filter(Folder.id == folder_id, Folder.user_id == current_user.id).first()
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found or unauthorized")

    # Purge vectors from Chroma
    try:
        collection = get_chroma_collection()
        results = collection.get(where={"folder_id": folder_id})
        if results and results.get("ids"):
            collection.delete(ids=results["ids"])
    except Exception:
        pass  # Non-fatal if Chroma has nothing to delete

    # Delete related DB records
    sessions = db.query(ChatSession).filter(ChatSession.folder_id == folder_id).all()
    for session in sessions:
        db.query(ChatMessage).filter(ChatMessage.session_id == session.id).delete()
    db.query(ChatSession).filter(ChatSession.folder_id == folder_id).delete()
    db.delete(folder)
    db.commit()
    return {"message": f"Folder '{folder.name}' deleted successfully"}

# ─── Document Upload ──────────────────────────────────────────────────────────

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}

@api_router.post("/upload/", status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    background_tasks: BackgroundTasks,
    folder_id: int = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext}'. Allowed: {ALLOWED_EXTENSIONS}")

    os.makedirs("./data/uploads", exist_ok=True)
    file_path = f"./data/uploads/{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    result = ingest_document(file_path, current_user.id, folder_id)

    # Trigger proactive features
    from app.services.concept_extractor import extract_concept_graph
    from app.services.contradiction import detect_contradictions
    import uuid
    task_id = str(uuid.uuid4())
    
    # Needs a separate session so background task doesn't use closed session
    def run_post_ingestion(filepath, fname, f_id, u_id):
        new_db = next(get_db())
        try:
            from app.services.ingestion import extract_text
            text = extract_text(filepath)
            extract_concept_graph(text, fname, f_id, u_id, new_db)
            detect_contradictions(u_id, f_id, new_db, text=text, doc_name=fname)
        except Exception as e:
            print(f"Background task error: {e}")
        finally:
            new_db.close()
            
    background_tasks.add_task(run_post_ingestion, file_path, file.filename, folder_id, current_user.id)

    observation = f"Indexed {file.filename}. Task ID: {task_id}. Semantic extraction ongoing."

    return {"message": "File accepted for processing", "task_id": task_id, "details": result, "ai_observation": observation}

@api_router.post("/ingest/url")
async def ingest_web_url(
    url: str = Form(...),
    folder_id: int = Form(...),
    current_user: User = Depends(get_current_user)
):
    """Scrape and index a web URL."""
    result = ingest_url(url, current_user.id, folder_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return {"message": "URL content indexed successfully", "details": result}

@api_router.post("/ingest/youtube")
async def ingest_yt_video(
    url: str = Form(...),
    folder_id: int = Form(...),
    current_user: User = Depends(get_current_user)
):
    """Extract transcript and index a YouTube video for the authenticated researcher."""
    result = ingest_youtube(url, current_user.id, folder_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return {"message": "YouTube transcript indexed successfully", "details": result}

# ─── Chat ─────────────────────────────────────────────────────────────────────

@api_router.post("/chat/")
def chat(
    folder_id: int,
    query: str,
    retrieval_mode: str = "project",
    subject: str = None,
    document_name: str = None,
    session_id: int = None,
    socratic_mode: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        user_id = current_user.id
        if not session_id:
            chat_session = ChatSession(user_id=user_id, folder_id=folder_id, title=query[:30])
            db.add(chat_session)
            db.commit()
            db.refresh(chat_session)
            session_id = chat_session.id

        # Retrieve past messages for context window
        past_messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).all()
        history_str = "\n".join([f"{m.role}: {m.content}" for m in past_messages[-2:]])

        # Save user message
        user_msg = ChatMessage(session_id=session_id, role="user", content=query)
        db.add(user_msg)

        # Fetch user profile to construct the Personal Pillar
        user = db.query(User).filter(User.id == user_id).first()
        user_profile = f"Name: {user.username}\nSubjects of Interest: {user.subjects}\nProjects: {user.projects}" if user else "Unknown User Profile"

        # Generate answer with multi-mode retrieval
        answer = generate_answer(query, user_id, folder_id, history_str, retrieval_mode, subject, document_name, user_profile, socratic_mode)
        # Save assistant message
        ai_msg = ChatMessage(session_id=session_id, role="assistant", content=answer)
        db.add(ai_msg)
        db.commit()

        return {"session_id": session_id, "answer": answer}
    except Exception as e:
        import traceback
        import sys
        return {"error": traceback.format_exc()}

@api_router.post("/chat/stream")
async def chat_stream(
    folder_id: int = Form(...),
    query: str = Form(...),
    retrieval_mode: str = Form("project"),
    subject: str = Form(None),
    document_name: str = Form(None),
    session_id: int = Form(None),
    socratic_mode: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user_id = current_user.id
    
    if retrieval_mode == "overall":
        folder_id = None
        
    if not session_id:
        chat_session = ChatSession(user_id=user_id, folder_id=folder_id, title=query[:30])
        db.add(chat_session)
        db.commit()
        db.refresh(chat_session)
        session_id = chat_session.id

    # Retrieve past messages for context window
    past_messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).all()
    history_str = "\n".join([f"{m.role}: {m.content}" for m in past_messages[-2:]])

    # Save user message
    user_msg = ChatMessage(session_id=session_id, role="user", content=query)
    db.add(user_msg)
    db.commit()

    async def event_generator():
        full_answer = ""
        
        # Fetch user profile to construct the Personal Pillar
        user = db.query(User).filter(User.id == user_id).first()
        user_profile = f"Name: {user.username}\nSubjects of Interest: {user.subjects}\nProjects: {user.projects}" if user else "Unknown User Profile"

        # Send session_id first as a special message
        yield f"data: {json.dumps({'session_id': session_id})}\n\n"
        try:
            for chunk in stream_answer(query, user_id, folder_id, history_str, retrieval_mode, subject, document_name, user_profile, socratic_mode):
                if isinstance(chunk, dict):
                    # This is metadata (sources)
                    yield f"data: {json.dumps(chunk)}\n\n"
                else:
                    # This is content string
                    full_answer += chunk
                    yield f"data: {json.dumps({'content': chunk})}\n\n"
        except Exception as exc:
            error_payload = {
                'error': 'Stream failed',
                'detail': str(exc)
            }
            print(f"DEBUG /chat/stream ERROR: {exc}")
            yield f"data: {json.dumps(error_payload)}\n\n"
        finally:
            try:
                new_db = next(get_db())
                ai_msg = ChatMessage(session_id=session_id, role="assistant", content=full_answer)
                new_db.add(ai_msg)
                new_db.commit()
            except Exception as save_exc:
                print(f"DEBUG /chat/stream DB save failed: {save_exc}")
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )

# ─── Sessions ─────────────────────────────────────────────────────────────────

@api_router.get("/sessions/")
def list_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List all chat sessions for the authenticated researcher."""
    sessions = db.query(ChatSession).filter(ChatSession.user_id == current_user.id).all()
    return sessions

@api_router.get("/sessions/{session_id}/messages")
def get_session_messages(session_id: int, db: Session = Depends(get_db)):
    """Return all messages for a given session."""
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).all()
    return messages

@api_router.get("/sessions/{session_id}/export", response_class=PlainTextResponse)
def export_session(session_id: int, db: Session = Depends(get_db)):
    """Export a full chat session as plain text."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).all()
    lines = [f"=== Chat Export: {session.title} ===\n"]
    for msg in messages:
        label = "YOU" if msg.role == "user" else "AI"
        lines.append(f"[{label}] {msg.content}\n")
    return "\n".join(lines)

# ─── Insights ─────────────────────────────────────────────────────────────────

@api_router.get("/insights/")
def get_insights(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.insights import generate_insights
    insights = generate_insights(current_user.id, db)
    return {"insights": insights}

@api_router.get("/insights/contradictions")
def get_contradictions(folder_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.contradiction import get_cached_contradictions
    return get_cached_contradictions(current_user.id, folder_id, db)

@api_router.get("/insights/gap-analysis")
def get_gap_analysis(folder_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.gap_analysis import get_coverage_map
    return get_coverage_map(current_user.id, folder_id, db)

@api_router.get("/subjects/")
def list_subjects(current_user: User = Depends(get_current_user)):
    """Return all unique subject tags from the authenticated researcher's vector store."""
    try:
        from app.services.retrieval import get_chroma_collection
        collection = get_chroma_collection()
        results = collection.get(where={"user_id": current_user.id}, include=["metadatas"])
        if not results or not results.get("metadatas"):
            return ["General"]
        subjects = {m.get("subject", "General") for m in results["metadatas"]}
        return sorted(list(subjects))
    except Exception:
        return ["General"]

@api_router.get("/documents/")
def list_documents(current_user: User = Depends(get_current_user)):
    """Return all unique filenames from the authenticated researcher's vector store."""
    try:
        from app.services.retrieval import get_chroma_collection
        collection = get_chroma_collection()
        results = collection.get(where={"user_id": current_user.id}, include=["metadatas"])
        if not results or not results.get("metadatas"):
            return []
        filenames = {m.get("file_name") for m in results["metadatas"] if m.get("file_name")}
        return sorted(list(filenames))
    except Exception:
        return []

@api_router.delete("/subjects/")
def delete_subject(user_id: int, subject: str):
    """Remove a specific subject tag from all documents in the vector store."""
    try:
        from app.services.retrieval import get_chroma_collection
        collection = get_chroma_collection()
        collection.delete(where={"subject": subject, "user_id": user_id})
        return {"status": "success", "message": f"Subject '{subject}' and related data removed."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Citation Export ──────────────────────────────────────────────────────────

@api_router.get("/citations/export")
def export_citations(
    folder_id: int = None,
    format: str = "bibtex",
    current_user: User = Depends(get_current_user)
):
    from app.services.citation import generate_bibliography
    bibliography = generate_bibliography(current_user.id, folder_id, format)
    return {"bibliography": bibliography}

# ─── Quiz ─────────────────────────────────────────────────────────────────────

@api_router.post("/quiz/")
def generate_quiz_endpoint(
    folder_id: int,
    topic: str,
    num_questions: int = 5,
    current_user: User = Depends(get_current_user)
):
    from app.services.quiz import generate_quiz
    quiz = generate_quiz(topic, current_user.id, folder_id, num_questions)
    return {"quiz": quiz}

# ─── Scholar PDF Export ───────────────────────────────────────────────────────

@api_router.get("/export/pdf/{folder_id}")
def export_scholar_pdf(
    folder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from app.services.export import generate_study_guide_pdf
    from app.services.insights import generate_insights
    from app.services.citation import generate_bibliography
    from app.services.quiz import generate_quiz
    
    user = current_user
    folder = db.query(Folder).filter(Folder.id == folder_id, Folder.user_id == current_user.id).first()
    
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found or unauthorized")
        
    # Compile report data
    insights = generate_insights(current_user.id, db)
    bibliography = generate_bibliography(current_user.id, folder_id, format="apa")
    quiz = generate_quiz("General", current_user.id, folder_id, num_questions=3)
    
    pdf_buffer = generate_study_guide_pdf(
        user_name=user.username,
        folder_name=folder.name,
        insights=insights,
        bibliography=bibliography,
        quiz=quiz
    )
    
    filename = f"Personal_Knowledge_AI_Scholar_Report_{folder.name.replace(' ', '_')}.pdf"
    
    return StreamingResponse(
        pdf_buffer, 
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

# ─── Analytics & Performance ──────────────────────────────────────────────────

@api_router.get("/analytics/activity")
def get_activity(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.analytics import get_activity_stats
    return get_activity_stats(current_user.id, db)

@api_router.get("/analytics/performance")
def get_performance(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.analytics import get_performance_stats
    return get_performance_stats(current_user.id, db)

@api_router.get("/exam/predict")
def predict_exam(folder_id: int, topic: str = "General", current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.exam import predict_exam_questions
    return predict_exam_questions(current_user.id, folder_id, topic)

@api_router.get("/graph/data")
def get_graph(folder_id: int = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.concept_extractor import get_semantic_graph
    return get_semantic_graph(current_user.id, folder_id, db)

@api_router.get("/knowledge-graph/")
def get_knowledge_graph(folder_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models.graph import ConceptNode, ConceptEdge
    nodes = db.query(ConceptNode).filter(ConceptNode.folder_id == folder_id, ConceptNode.user_id == current_user.id).all()
    edges = db.query(ConceptEdge).filter(ConceptEdge.folder_id == folder_id).all()
    return {
        "nodes": [{"id": n.id, "concept_name": n.concept_name, "definition": n.definition, "frequency": n.frequency} for n in nodes],
        "edges": [{"source_node_id": e.source_node_id, "target_node_id": e.target_node_id, "relation_type": e.relation_type} for e in edges]
    }

@api_router.post("/exam-predictor/")
def predict_exam_questions(folder_id: int, question_types: list = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.exam import predict_exam_questions
    if not question_types:
        question_types = ["5-mark", "10-mark"]
    return predict_exam_questions(current_user.id, folder_id, question_types)

@api_router.get("/performance-map/")
def get_performance_map(folder_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.analytics import get_performance_stats
    stats = get_performance_stats(current_user.id, db)
    return {
        "concepts": [
            {"name": item["topic"], "mastery": item["mastery"]}
            for item in stats.get("performance", [])
        ],
        "weak_areas": [
            {"topic": item["topic"], "gap": 100 - item["mastery"]}
            for item in stats.get("weak_areas", [])
        ]
    }

# ─── Career Gap Engine ────────────────────────────────────────────────────────

@api_router.post("/career/gap-engine")
def career_gap_analysis(
    folder_id: int,
    jd_text: str = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Compares the user's uploaded resume/documents in the active workspace
    against a pasted Job Description. Returns skill gaps and a 4-week roadmap.
    """
    from app.services.career import analyze_career_gap, get_resume_text_from_folder
    resume_text = get_resume_text_from_folder(current_user.id, folder_id)
    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="No documents found in this workspace. Upload your resume first.")
    result = analyze_career_gap(resume_text, jd_text)
    return result

# ─── Spaced Repetition / Flashcards ──────────────────────────────────────────

@api_router.post("/flashcards/generate")
def generate_flashcards(
    folder_id: int,
    num_cards: int = 5,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Auto-generate flashcards from documents in the active workspace."""
    from app.services.spaced_repetition import generate_flashcards_from_text
    from app.services.career import get_resume_text_from_folder
    text = get_resume_text_from_folder(current_user.id, folder_id)
    if not text.strip():
        raise HTTPException(status_code=400, detail="No documents found. Upload content first.")
    cards = generate_flashcards_from_text(text, current_user.id, folder_id, "document", num_cards, db)
    return {"flashcards": cards, "count": len(cards)}

@api_router.get("/flashcards/due")
def get_due_cards(
    folder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Returns flashcards due for review (SM-2 scheduled)."""
    from app.services.spaced_repetition import get_due_flashcards
    cards = get_due_flashcards(current_user.id, folder_id, db)
    return {"flashcards": cards, "count": len(cards)}

@api_router.get("/flashcards/all")
def get_all_cards(
    folder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Returns all flashcards for a folder."""
    from app.services.spaced_repetition import get_all_flashcards
    cards = get_all_flashcards(current_user.id, folder_id, db)
    return {"flashcards": cards, "count": len(cards)}

@api_router.post("/flashcards/{card_id}/review")
def review_card(
    card_id: int,
    quality: int = 3,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Review a flashcard with quality 0-5. Updates SM-2 scheduling."""
    from app.services.spaced_repetition import review_flashcard
    result = review_flashcard(card_id, quality, db)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result

# ─── Proactive Insights (Post-Ingestion) ──────────────────────────────────────

@api_router.get("/insights/proactive")
def get_proactive_insights(
    folder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns proactive AI observations for a workspace:
    - Contradiction alerts
    - Coverage gaps  
    - Concept count
    - Suggested questions
    """
    from app.services.contradiction import get_cached_contradictions
    from app.services.gap_analysis import get_coverage_map
    from app.services.concept_extractor import get_all_concepts_for_folder
    
    contradictions = get_cached_contradictions(current_user.id, folder_id, db)
    coverage = get_coverage_map(current_user.id, folder_id, db)
    concepts = get_all_concepts_for_folder(current_user.id, folder_id, db)
    
    alerts = []
    
    # Contradiction alerts
    if contradictions.get("contradictions"):
        for c in contradictions["contradictions"]:
            alerts.append({
                "type": "contradiction",
                "icon": "⚠️",
                "title": f"Conflict: {c.get('conflict', 'Unknown')}",
                "detail": f"{c.get('doc_a', '?')} vs {c.get('doc_b', '?')}"
            })
    
    # Gap alerts
    if coverage.get("gaps"):
        gap_sample = coverage["gaps"][:5]
        alerts.append({
            "type": "gap",
            "icon": "📊",
            "title": f"Knowledge Gap: {len(coverage['gaps'])} unexplored concepts",
            "detail": f"You haven't explored: {', '.join([g.title() for g in gap_sample])}{'...' if len(coverage['gaps']) > 5 else ''}"
        })
    
    return {
        "alerts": alerts,
        "concept_count": len(concepts),
        "coverage_pct": coverage.get("coverage_pct", 0),
        "contradiction_count": len(contradictions.get("contradictions", []))
    }
