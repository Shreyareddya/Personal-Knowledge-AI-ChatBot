"""
Career Gap Engine Service
Compares a user's resume (from their uploaded documents) against a pasted Job Description.
Uses LLM to produce:
  - Skills the user is strong on
  - Skills the user is weak on
  - Skills completely missing
  - A 4-week actionable roadmap
"""

import json
from app.services.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate


GAP_ENGINE_PROMPT = """You are an elite Career Gap Analyst.

You are given TWO inputs:
1. A candidate's resume content (extracted from their uploaded document).
2. A Job Description (JD) they are targeting.

Perform a deep semantic skill-gap analysis and return ONLY valid JSON:
{{
  "strong_skills": ["skill1", "skill2", ...],
  "weak_skills": ["skill1", ...],
  "missing_skills": ["skill1", ...],
  "match_percentage": 75,
  "summary": "One paragraph executive summary of fit.",
  "roadmap": [
    {{"week": 1, "focus": "...", "actions": ["action1", "action2"]}},
    {{"week": 2, "focus": "...", "actions": ["action1", "action2"]}},
    {{"week": 3, "focus": "...", "actions": ["action1", "action2"]}},
    {{"week": 4, "focus": "...", "actions": ["action1", "action2"]}}
  ]
}}

Rules:
- Be specific. Don't say "improve technical skills" — say "learn Apache Spark" or "practice SQL window functions".
- strong_skills = things the candidate clearly demonstrates
- weak_skills = things mentioned but not deeply demonstrated
- missing_skills = things in the JD that are completely absent from the resume
- match_percentage = estimated fit (0-100)

Resume Content:
{resume}

Job Description:
{jd}
"""


def analyze_career_gap(resume_text: str, jd_text: str) -> dict:
    """
    Core gap analysis between resume content and a job description.
    Returns structured gap data with a 4-week roadmap.
    """
    llm = get_llm()
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a precise JSON-only career gap analyst."),
        ("user", GAP_ENGINE_PROMPT)
    ])
    chain = prompt | llm

    try:
        response = chain.invoke({"resume": resume_text[:6000], "jd": jd_text[:4000]})
        content = response.content if hasattr(response, "content") else str(response)

        # Strip markdown fences
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].strip()

        data = json.loads(content)
        return data
    except Exception as e:
        print(f"[CareerGap] Analysis failed: {e}")
        return {
            "strong_skills": [],
            "weak_skills": [],
            "missing_skills": [],
            "match_percentage": 0,
            "summary": f"Analysis failed: {str(e)}",
            "roadmap": []
        }


def get_resume_text_from_folder(user_id: int, folder_id: int) -> str:
    """
    Retrieves all document text from a folder to use as 'resume' content.
    In practice, the user should have their resume uploaded in the active workspace.
    """
    from app.vector_store.chroma_client import get_chroma_collection
    collection = get_chroma_collection()
    
    try:
        results = collection.get(
            where={"$and": [
                {"user_id": user_id},
                {"folder_id": folder_id}
            ]},
            include=["documents", "metadatas"]
        )
        
        if not results or not results.get("documents"):
            return ""
        
        # Combine all document chunks, skip concept nodes
        texts = []
        for i, meta in enumerate(results.get("metadatas", [])):
            if meta.get("type") not in ("concept_node", "concept_edge"):
                doc_text = results["documents"][i] if i < len(results["documents"]) else ""
                if doc_text:
                    texts.append(doc_text)
        
        return "\n\n".join(texts[:20])  # Cap at 20 chunks to stay within token limits
    except Exception:
        return ""
