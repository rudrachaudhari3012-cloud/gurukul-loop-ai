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


def _normalise_grade(value: Any) -> str:
    """Accept grade values stored as 'Class 11', '11', 'Std. 11', etc."""
    raw = str(value or "").strip().lower()
    match = re.search(r"(9|10|11|12)", raw)
    return f"Class {match.group(1)}" if match else ""


def _notes_subjects(grade: str) -> list[str]:
    """NCERT-oriented subject options for the student's registered class."""
    if grade in ("Class 9", "Class 10"):
        return ["Mathematics", "Science", "Social Science", "English", "Hindi"]
    if grade in ("Class 11", "Class 12"):
        # Science stream only, as selected for AB SCHOOL LOOP AI.
        return ["Physics", "Chemistry", "Mathematics", "Biology", "English"]
    return []


def _catalog_json(prompt: str, list_key: str) -> tuple[str, list[str], str]:
    """Ask Gemini for a structured curriculum list; never silently invent a fallback."""
    raw = _generate(prompt, 0.1)
    data = _json_from_text(raw)
    values = data.get(list_key, [])
    if not isinstance(values, list):
        raise ValueError(f"Curriculum response did not contain a valid '{list_key}' list.")
    cleaned = []
    for item in values:
        value = str(item).strip()
        if value and value not in cleaned:
            cleaned.append(value)
    title = str(data.get("book_title", "NCERT textbook")).strip()
    note = str(data.get("source_note", "")).strip()
    if not cleaned:
        raise ValueError(
            "AI could not confidently identify this edition's list. Please verify the "
            "2025–26 textbook and retry; no chapter list has been guessed."
        )
    return title, cleaned, note


def _get_notes_chapters(grade: str, subject: str, refresh: bool = False):
    cache = st.session_state.setdefault("ais_notes_chapter_cache", {})
    cache_key = f"2025-26|{grade}|{subject}"
    if refresh:
        cache.pop(cache_key, None)
    if cache_key not in cache:
        prompt = f"""
You are preparing a curriculum index for AB SCHOOL LOOP AI Smart Notes Generator.
Return ONLY one JSON object with keys: book_title (string), chapters (array of strings),
and source_note (string).
Target: {grade}; subject: {subject}; academic edition: 2025-26; board/textbook: NCERT.
List the complete chapter titles in the correct order from the relevant NCERT 2025-26
student textbook(s). For Class 11 and 12, this app supports the SCIENCE stream only.
For Class 9/10 Social Science, include the relevant NCERT Social Science books/parts
as chapter entries and make the book/part clear in each title where needed.
Do not include exercises as chapters. Do not make up chapter names, chapter numbers,
book titles, or claim that you accessed Shala Mitra or NCERT live. If you cannot confidently
identify the correct 2025-26 edition's complete chapter list, return chapters as [] and
explain the uncertainty in source_note. Do not return markdown or extra text.
"""
        title, chapters, note = _catalog_json(prompt, "chapters")
        cache[cache_key] = {"book_title": title, "items": chapters, "source_note": note}
    return cache[cache_key]


def _get_notes_topics(grade: str, subject: str, chapter: str, refresh: bool = False):
    cache = st.session_state.setdefault("ais_notes_topic_cache", {})
    cache_key = f"2025-26|{grade}|{subject}|{chapter}"
    if refresh:
        cache.pop(cache_key, None)
    if cache_key not in cache:
        prompt = f"""
Return ONLY JSON with keys: book_title (string), topics (array of strings), source_note (string).
Curriculum: NCERT 2025-26; class: {grade}; subject: {subject}; selected chapter: {chapter}.
List the main teachable concepts/subtopics in this exact chapter in a sensible textbook order.
Include all major concepts but do not invent unrelated topics. Do not reproduce textbook prose.
If the chapter cannot be identified confidently, return topics as [] and explain in source_note.
Do not claim you accessed Shala Mitra or NCERT live. No markdown fences.
"""
        title, topics, note = _catalog_json(prompt, "topics")
        cache[cache_key] = {"book_title": title, "items": topics, "source_note": note}
    return cache[cache_key]


def _render_notes(student, supabase):
    st.subheader("Smart Notes Generator")
    st.caption("Your registered class is used automatically. Choose a subject, chapter and topic.")

    grade = _normalise_grade(student.get("grade"))
    if not grade:
        st.warning("Smart Notes currently supports student accounts in Class 9 to Class 12.")
        return

    subjects = _notes_subjects(grade)
    if not subjects:
        st.warning("No subjects are configured for this class yet.")
        return

    st.markdown(f"**Registered Class:** {grade}  ·  **Textbook edition:** NCERT 2025–26")
    st.caption("Chapter and topic lists are AI-assisted; please cross-check the exact edition and chapter titles with your school textbook.")
    if grade in ("Class 11", "Class 12"):
        st.caption("Stream: Science")

    subject = st.selectbox("Select Subject", subjects, key=f"ais_notes_subject_{grade.replace(' ', '_')}")
    chapter_cache_key = f"2025-26|{grade}|{subject}"
    refresh_chapters = st.button("↻ Refresh chapter list", key="ais_notes_refresh_chapters")

    try:
        with st.spinner(f"Loading {grade} {subject} chapters..."):
            chapter_data = _get_notes_chapters(grade, subject, refresh=refresh_chapters)
    except Exception as exc:
        st.error(f"Chapter list could not be loaded: {exc}")
        st.info("Check GEMINI_API_KEY in Streamlit Secrets, then use Refresh chapter list.")
        return

    st.caption(f"Textbook: {chapter_data.get('book_title', 'NCERT textbook')}")
    if chapter_data.get("source_note"):
        st.caption(chapter_data["source_note"])
    chapters = chapter_data.get("items", [])
    chapter = st.selectbox("Select Chapter", chapters, key=f"ais_notes_chapter_{grade}_{subject}")

    refresh_topics = st.button("↻ Refresh topic list", key="ais_notes_refresh_topics")
    try:
        with st.spinner("Loading chapter topics..."):
            topic_data = _get_notes_topics(grade, subject, chapter, refresh=refresh_topics)
    except Exception as exc:
        st.error(f"Topic list could not be loaded: {exc}")
        return

    if topic_data.get("source_note"):
        st.caption(topic_data["source_note"])
    topics = topic_data.get("items", [])
    topic_options = ["Full Chapter Notes"] + topics
    topic = st.selectbox("Select Topic", topic_options, key=f"ais_notes_topic_{grade}_{subject}_{abs(hash(chapter))}")

    c1, c2 = st.columns(2)
    with c1:
        language = st.selectbox("Notes language", ["English", "Gujarati", "Hindi"], key="ais_notes_language")
    with c2:
        detail = st.selectbox(
            "Notes style",
            ["Detailed classroom notes", "Exam revision notes", "Concepts with worked examples"],
            key="ais_notes_detail",
        )

    if st.button("✨ Generate Smart Notes", type="primary", key="ais_notes_run"):
        topic_instruction = (
            "Cover the complete chapter, organized into its major concepts."
            if topic == "Full Chapter Notes"
            else f"Focus only on this selected topic/subtopic: {topic}. Briefly explain its place within the chapter."
        )
        prompt = f"""
Create original, accurate, student-friendly notebook notes for AB SCHOOL LOOP AI.
Student class: {grade}. Stream: {"Science" if grade in ("Class 11", "Class 12") else "Not applicable"}.
Curriculum: NCERT, academic edition 2025-26.
Subject: {subject}. Textbook: {chapter_data.get('book_title', 'NCERT textbook')}.
Chapter: {chapter}. Topic selection: {topic}.
{topic_instruction}
Language: {language}. Notes style: {detail}.
Use class-appropriate depth and explain concepts clearly. Use these headings where relevant:
1. Chapter/topic overview
2. Learning objectives
3. Important definitions and key terms
4. Core concepts explained step by step
5. Formulae, symbols and SI units (where relevant)
6. Diagrams described in words or simple labelled text (where relevant)
7. Solved examples (where relevant)
8. Common mistakes and exam-useful points
9. Quick revision summary
10. Practice questions with answers
For Mathematics and Science, show working and explain symbols. For English/Hindi,
cover the lesson's themes, vocabulary and learning points without reproducing long passages.
For Social Science, organize facts, concepts, timelines/maps and key terms where relevant.
Write original notes; do not reproduce textbook paragraphs, do not invent page numbers,
and do not claim these are verbatim NCERT notes. If a fact depends on a specific textbook
edition and you are uncertain, clearly mark it for textbook verification.
"""
        with st.spinner("Creating your NCERT-aligned Smart Notes..."):
            try:
                answer = _generate(prompt, 0.2)
                st.session_state["ais_notes_answer"] = answer
                st.session_state["ais_notes_meta"] = {
                    "grade": grade, "subject": subject, "chapter": chapter,
                    "topic": topic, "language": language,
                }
                _save_notebook(supabase, student["id"], chapter, topic, answer)
            except Exception as exc:
                st.error(f"Notes could not be generated: {exc}")

    answer = st.session_state.get("ais_notes_answer")
    if answer:
        meta = st.session_state.get("ais_notes_meta", {})
        st.markdown("---")
        st.markdown(
            f"**{meta.get('grade', grade)} · {meta.get('subject', subject)} · "
            f"{meta.get('chapter', chapter)} · {meta.get('topic', topic)}**"
        )
        st.markdown(answer)
        st.download_button(
            "Download notes (.md)", answer, "AB_School_Loop_AI_Notes.md",
            "text/markdown", key="ais_notes_download",
        )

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
