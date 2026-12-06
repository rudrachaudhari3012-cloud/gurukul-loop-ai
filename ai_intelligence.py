"""
AB SCHOOL LOOP AI — AI Intelligence Studio
Uses the existing google-genai SDK and Supabase schema.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Any

import streamlit as st
from google import genai

MODEL_NAME = "gemini-3.5-flash-lite"


def _api_key() -> str:
    try:
        value = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        value = ""
    return str(value or os.getenv("GEMINI_API_KEY", "")).strip()


def _client() -> genai.Client:
    key = _api_key()
    if not key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it in Streamlit Cloud → Settings → Secrets."
        )
    return genai.Client(api_key=key)


def _generate(prompt: str, temperature: float = 0.35) -> str:
    """
    Generate one synchronous response with a request-scoped Gemini client.

    Keep a strong reference to the client until the request and response
    extraction have both completed, then close its HTTP resources.
    """
    client = _client()
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config={
                "temperature": temperature,
                "max_output_tokens": 7000,
            },
        )
        response_text = getattr(response, "text", None)
        if not response_text or not str(response_text).strip():
            raise RuntimeError(
                "Gemini returned an empty response. Please try again."
            )
        return str(response_text).strip()
    finally:
        # Close only after the synchronous request has finished.
        close_method = getattr(client, "close", None)
        if callable(close_method):
            try:
                close_method()
            except Exception:
                # A cleanup failure should not hide the original API result/error.
                pass


def _json_from_text(raw: str) -> dict:
    cleaned = re.sub(r"^\s*```(?:json)?\s*", "", raw.strip(), flags=re.I)
    cleaned = re.sub(r"\s*```\s*$", "", cleaned)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("AI response was not valid JSON. Please generate again.")
    return json.loads(cleaned[start:end + 1])


def _safe_rows(supabase, table: str, user_id: int, order_col: str, limit: int = 100):
    try:
        result = (
            supabase.table(table)
            .select("*")
            .eq("user_id", int(user_id))
            .order(order_col, desc=True)
            .limit(limit)
            .execute()
        )
        return result.data or []
    except Exception:
        return []


def _save_report(supabase, user_id: int, report_type: str, language: str, content: str):
    try:
        supabase.table("ai_coach_reports").insert({
            "user_id": int(user_id),
            "generated_by": int(user_id),
            "report_type": report_type,
            "language": language,
            "report_content": content,
        }).execute()
    except Exception as exc:
        st.warning(f"Report generated, but cloud saving failed: {exc}")


def _save_conversation(supabase, user_id: int, question: str, answer: str):
    try:
        supabase.table("ai_coach_conversations").insert({
            "user_id": int(user_id),
            "question": question[:12000],
            "answer": answer[:30000],
        }).execute()
    except Exception:
        pass


def _save_notebook(supabase, student_id: int, chapter: str, topic: str, content: str):
    key = re.sub(r"[^a-zA-Z0-9_-]+", "-", f"{chapter}-{topic}".lower()).strip("-")[:120]
    payload = {
        "student_id": str(student_id),
        "notebook_key": key or f"notes-{datetime.now().timestamp()}",
        "payload": {
            "chapter": chapter,
            "topic": topic,
            "content": content,
            "created_at": datetime.now(timezone.utc).isoformat(),
        },
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        supabase.table("generated_notebooks").upsert(
            payload, on_conflict="student_id,notebook_key"
        ).execute()
        return True
    except Exception as exc:
        st.warning(f"Notes generated, but cloud saving failed: {exc}")
        return False


def _quiz_data_prompt(student, quiz_rows, learning_rows):
    return (
        f"Student profile: {json.dumps(student, ensure_ascii=False, default=str)}\n"
        f"Recent quiz records: {json.dumps(quiz_rows, ensure_ascii=False, default=str)}\n"
        f"Recent learning activity: {json.dumps(learning_rows, ensure_ascii=False, default=str)}\n"
    )


def _render_ai_guru(student, supabase, quiz_rows, learning_rows):
    st.subheader("AI Your Guru")
    st.caption("Personalized guidance based on the records available in your account.")
    language = st.selectbox("Response language", ["English", "Gujarati", "Hindi"], key="ais_guru_lang")
    if st.button("Analyze my learning", type="primary", key="ais_guru_run"):
        prompt = f"""
You are the learning coach in AB SCHOOL LOOP AI.
{_quiz_data_prompt(student, quiz_rows, learning_rows)}
Write in {language}. Give:
- a concise learning summary;
- subjects/topics with stronger evidence of progress;
- topics that may need practice, only where records support this;
- 3 practical next steps;
- a balanced next study session.
If there are no records, clearly say there is not enough data. Never invent scores,
diagnose the student, assign an IQ label, or promise exam results. Be supportive and age-appropriate.
"""
        with st.spinner("AI Guru is reviewing the available learning records..."):
            try:
                answer = _generate(prompt)
                st.session_state["ais_guru_answer"] = answer
                _save_report(supabase, student["id"], "AI Your Guru", language, answer)
            except Exception as exc:
                st.error(f"AI Guru could not complete the request: {exc}")
    if st.session_state.get("ais_guru_answer"):
        st.markdown(st.session_state["ais_guru_answer"])


def _render_notes(student, supabase):
    st.subheader("Smart Notes Generator")
    c1, c2 = st.columns(2)
    with c1:
        subject = st.selectbox("Subject", ["Physics", "Chemistry", "Mathematics", "Biology", "English", "Other"], key="ais_notes_subject")
        chapter = st.text_input("Chapter", key="ais_notes_chapter")
    with c2:
        topic = st.text_input("Topic", key="ais_notes_topic")
        language = st.selectbox("Notes language", ["English", "Gujarati", "Hindi"], key="ais_notes_language")
    detail = st.selectbox("Detail level", ["Detailed classroom notes", "Exam revision notes", "Concepts with worked examples"], key="ais_notes_detail")
    if st.button("Generate notes", type="primary", key="ais_notes_run"):
        if not chapter.strip() or not topic.strip():
            st.warning("Enter both chapter and topic.")
        else:
            prompt = f"""
Create original, accurate, student-friendly notebook notes.
Class: {student.get('grade') or 'Not specified'}
Subject: {subject}; Chapter: {chapter}; Topic: {topic}
Language: {language}; Style: {detail}.
Use headings: Overview, Prerequisite ideas, Core concepts, Definitions,
Formulas and symbol meanings (when relevant), worked examples (when relevant),
common mistakes, exam-useful points, quick revision, and practice questions with answers.
Explain step by step. Do not invent textbook page numbers or claim these are verbatim textbook notes.
"""
            with st.spinner("Creating notebook-style notes..."):
                try:
                    answer = _generate(prompt, 0.25)
                    st.session_state["ais_notes_answer"] = answer
                    _save_notebook(supabase, student["id"], chapter.strip(), topic.strip(), answer)
                except Exception as exc:
                    st.error(f"Notes could not be generated: {exc}")
    answer = st.session_state.get("ais_notes_answer")
    if answer:
        st.markdown(answer)
        st.download_button("Download notes (.md)", answer, "AB_School_Loop_AI_Notes.md", "text/markdown", key="ais_notes_download")


def _render_quiz(student, supabase):
    st.subheader("AI Quiz Engine")
    c1, c2 = st.columns(2)
    with c1:
        subject = st.selectbox("Subject", ["Physics", "Chemistry", "Mathematics", "Biology", "English"], key="ais_quiz_subject")
        chapter = st.text_input("Chapter", key="ais_quiz_chapter")
    with c2:
        topic = st.text_input("Topic", key="ais_quiz_topic")
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard", "JEE Main", "JEE Advanced"], key="ais_quiz_level")
    language = st.selectbox("Quiz language", ["English", "Gujarati", "Hindi"], key="ais_quiz_lang")
    count = st.selectbox("Number of questions", [5, 10, 15], index=1, key="ais_quiz_count")
    if st.button("Generate quiz", type="primary", key="ais_quiz_generate"):
        if not chapter.strip() or not topic.strip():
            st.warning("Enter the chapter and topic first.")
        else:
            prompt = f"""
Create exactly {count} original MCQs for Class {student.get('grade') or 'school'}.
Subject: {subject}; chapter: {chapter}; topic: {topic}; difficulty: {difficulty}; language: {language}.
Return ONLY JSON: {{"title":"...", "questions":[{{"question":"...", "options":["A","B","C","D"], "answer_index":0, "explanation":"..."}}]}}
Each question must have exactly 4 options and answer_index must be 0,1,2,or 3.
Use correct curriculum-level concepts and clear explanations. Do not include markdown fences.
"""
            with st.spinner("Generating quiz questions..."):
                try:
                    quiz = _json_from_text(_generate(prompt, 0.25))
                    questions = quiz.get("questions", [])
                    if len(questions) != count:
                        raise ValueError(f"Expected {count} questions; AI returned {len(questions)}.")
                    for q in questions:
                        if len(q.get("options", [])) != 4 or q.get("answer_index") not in range(4):
                            raise ValueError("AI returned a question with invalid options or answer key.")
                    st.session_state["ais_active_quiz"] = {
                        "quiz": quiz, "subject": subject, "chapter": chapter, "topic": topic
                    }
                    st.session_state["ais_quiz_submitted"] = False
                    st.session_state["ais_quiz_answers"] = {}
                except Exception as exc:
                    st.error(f"Quiz generation failed: {exc}")
    active = st.session_state.get("ais_active_quiz")
    if active:
        quiz = active["quiz"]
        st.markdown(f"### {quiz.get('title', 'Practice Quiz')}")
        for idx, q in enumerate(quiz["questions"]):
            st.markdown(f"**Q{idx+1}. {q['question']}**")
            chosen = st.radio(
                "Select an answer",
                options=list(range(4)),
                format_func=lambda n, opts=q["options"]: f"{'ABCD'[n]}. {opts[n]}",
                key=f"ais_quiz_q_{idx}",
                index=None,
            )
            st.session_state["ais_quiz_answers"][idx] = chosen
        if st.button("Submit quiz", type="primary", key="ais_quiz_submit"):
            answers = st.session_state["ais_quiz_answers"]
            score = sum(answers.get(i) == q["answer_index"] for i, q in enumerate(quiz["questions"]))
            total = len(quiz["questions"])
            try:
                supabase.table("quiz_results").insert({
                    "user_id": int(student["id"]),
                    "subject": active["subject"],
                    "topic": f"{active['chapter']} — {active['topic']}",
                    "score": int(score),
                    "total": int(total),
                }).execute()
                for q in quiz["questions"]:
                    supabase.table("quiz_question_history").insert({
                        "user_id": int(student["id"]),
                        "subject": active["subject"],
                        "topic": active["topic"],
                        "question": q["question"][:4000],
                    }).execute()
                st.session_state["ais_quiz_submitted"] = True
                st.session_state["ais_quiz_score"] = (score, total)
            except Exception as exc:
                st.error(f"Quiz score calculated, but saving to Supabase failed: {exc}")
                st.session_state["ais_quiz_score"] = (score, total)
                st.session_state["ais_quiz_submitted"] = True
        if st.session_state.get("ais_quiz_submitted"):
            score, total = st.session_state["ais_quiz_score"]
            st.success(f"Your score: {score}/{total} ({score/total*100:.1f}%)")
            for idx, q in enumerate(quiz["questions"]):
                chosen = st.session_state["ais_quiz_answers"].get(idx)
                correct = q["answer_index"]
                if chosen == correct:
                    st.success(f"Q{idx+1}: Correct")
                else:
                    st.error(f"Q{idx+1}: Correct answer — {'ABCD'[correct]}")
                with st.expander(f"Explanation {idx+1}"):
                    st.write(q.get("explanation", ""))


def _render_weak_topics(student, supabase, quiz_rows):
    st.subheader("Weak Topic Analysis")
    st.caption("This analysis uses your saved quiz results; it is a practice guide, not a fixed label.")
    if not quiz_rows:
        st.info("No quiz records are available yet. Complete a quiz to build your analysis.")
        return
    language = st.selectbox("Language", ["English", "Gujarati", "Hindi"], key="ais_weak_lang")
    if st.button("Analyze my topics", type="primary", key="ais_weak_run"):
        prompt = f"""
Analyze only these quiz records for this student.
{json.dumps(quiz_rows, ensure_ascii=False, default=str)}
Respond in {language}. Return concise Markdown with: data overview, topics that may need revision,
evidence from records, practical next steps. Mention when sample size is small.
Do not infer ability, intelligence, or exact future marks. Do not invent records.
"""
        with st.spinner("Analyzing quiz performance..."):
            try:
                answer = _generate(prompt)
                st.session_state["ais_weak_answer"] = answer
                _save_report(supabase, student["id"], "Weak Topic Analysis", language, answer)
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")
    if st.session_state.get("ais_weak_answer"):
        st.markdown(st.session_state["ais_weak_answer"])


def _render_planner(student, supabase, quiz_rows):
    st.subheader("Smart Study Planner")
    subjects = st.multiselect("Subjects", ["Physics", "Chemistry", "Mathematics", "Biology", "English"], default=["Physics", "Chemistry", "Mathematics"], key="ais_plan_subjects")
    minutes = st.slider("Available study time per day (minutes)", 30, 180, 60, 15, key="ais_plan_minutes")
    language = st.selectbox("Plan language", ["English", "Gujarati", "Hindi"], key="ais_plan_lang")
    if st.button("Create my study plan", type="primary", key="ais_plan_run"):
        if not subjects:
            st.warning("Select at least one subject.")
            return
        prompt = f"""
Create a realistic weekly study plan for Class {student.get('grade') or 'school'}.
Subjects: {subjects}; available study time per day: {minutes} minutes.
Recent quiz records: {json.dumps(quiz_rows, ensure_ascii=False, default=str)}
Language: {language}.
Allocate no more than {minutes} minutes of study per day. Include breaks, active recall,
practice, revision and one weekly review. Keep it age-appropriate and avoid extreme schedules.
"""
        with st.spinner("Building your study plan..."):
            try:
                answer = _generate(prompt)
                st.session_state["ais_plan_answer"] = answer
                _save_report(supabase, student["id"], "Smart Study Plan", language, answer)
            except Exception as exc:
                st.error(f"Study plan failed: {exc}")
    if st.session_state.get("ais_plan_answer"):
        st.markdown(st.session_state["ais_plan_answer"])


def _render_doubt_solver(student, supabase):
    st.subheader("AI Doubt Solver")
    subject = st.selectbox("Subject", ["Physics", "Chemistry", "Mathematics", "Biology", "English", "Other"], key="ais_doubt_subject")
    language = st.selectbox("Answer language", ["English", "Gujarati", "Hindi"], key="ais_doubt_lang")
    question = st.text_area("Write your doubt", height=130, key="ais_doubt_question")
    if st.button("Solve my doubt", type="primary", key="ais_doubt_run"):
        if not question.strip():
            st.warning("Write your question first.")
        else:
            prompt = f"""
You are a patient school tutor. Student class: {student.get('grade') or 'not specified'}.
Subject: {subject}. Answer language: {language}. Student doubt: {question}
Explain step by step, define symbols and units when relevant, show working for numerical problems,
then give one short practice question. If information is missing, say what is missing.
"""
            with st.spinner("Working through your doubt..."):
                try:
                    answer = _generate(prompt, 0.25)
                    st.session_state["ais_doubt_answer"] = answer
                    _save_conversation(supabase, student["id"], question, answer)
                except Exception as exc:
                    st.error(f"Doubt solver failed: {exc}")
    if st.session_state.get("ais_doubt_answer"):
        st.markdown(st.session_state["ais_doubt_answer"])


def render_ai_intelligence(student: dict, supabase_client):
    """Render the AI Intelligence Studio for the currently signed-in student."""
    if not student or not student.get("id"):
        st.warning("Please sign in to use AI Intelligence Studio.")
        return
    if str(student.get("role", "Student")).lower() != "student":
        st.info("AI Intelligence Studio is currently designed for student accounts.")
        return

    user_id = int(student["id"])
    quiz_rows = _safe_rows(supabase_client, "quiz_results", user_id, "created_at", 100)
    learning_rows = _safe_rows(supabase_client, "ai_learning_events", user_id, "created_at", 100)

    st.markdown(
        """
        <div style="background:linear-gradient(115deg,#0B0B22,#312E81,#7C3AED);
        padding:24px 26px;border-radius:18px;margin:0 0 20px 0;color:#fff;">
          <div style="font-size:12px;letter-spacing:1.2px;font-weight:700;color:#DCD6FF;">
            AB SCHOOL LOOP AI · STUDENT INTELLIGENCE
          </div>
          <div style="font-size:27px;font-weight:850;color:#fff;margin-top:5px;">
            AI Intelligence Studio
          </div>
          <div style="font-size:14px;color:#E9E7FF;">
            Learn smarter · Practice better · Grow with evidence
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(f"Signed in as {student.get('full_name', 'Student')} · Class {student.get('grade') or '—'}")
    tabs = st.tabs([
        "AI Your Guru", "Smart Notes", "AI Quiz",
        "Weak Topics", "Study Planner", "Doubt Solver"
    ])
    with tabs[0]:
        _render_ai_guru(student, supabase_client, quiz_rows, learning_rows)
    with tabs[1]:
        _render_notes(student, supabase_client)
    with tabs[2]:
        _render_quiz(student, supabase_client)
    with tabs[3]:
        _render_weak_topics(student, supabase_client, quiz_rows)
    with tabs[4]:
        _render_planner(student, supabase_client, quiz_rows)
    with tabs[5]:
        _render_doubt_solver(student, supabase_client)
    
