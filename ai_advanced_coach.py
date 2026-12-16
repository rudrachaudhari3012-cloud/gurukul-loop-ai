# ==============================================================
# AB SCHOOL LOOP AI - AI ADVANCED COACH
# Student progress intelligence, personal study coach and teacher overview
# Integrates with app.py, quiz database, Health Power and Mind Power.
# ==============================================================

from __future__ import annotations

import os
from datetime import datetime, timedelta
from typing import Any
import pandas as pd
import streamlit as st

try:
    from google import genai
except Exception:
    genai = None


def _rows(client, table, filters=None, order_by=None, limit=3000):
    if client is None:
        return []
    columns = "id,username,full_name,role,grade,goal,created_at" if table == "users" else "*"
    query = client.table(table).select(columns)
    for key, value in (filters or {}).items():
        query = query.eq(key, value)
    if order_by:
        query = query.order(order_by, desc=True)
    return query.limit(limit).execute().data or []

def log_page_visit(user_id: Any, page_name: str, supabase_client):
    """Persist one page visit per user/page per active Streamlit session."""
    if not user_id or not page_name or supabase_client is None:
        return
    key = f"_aac_last_page_{user_id}"
    if st.session_state.get(key) == page_name:
        return
    try:
        supabase_client.table("ai_coach_activity").insert({
            "user_id": int(user_id), "page_name": str(page_name)[:100],
            "visited_at": datetime.now().isoformat(timespec="seconds"),
        }).execute()
        st.session_state[key] = page_name
    except Exception as exc:
        st.warning(f"Page activity could not be saved to cloud: {type(exc).__name__}")

def log_learning_event(user_id: Any, event_type: str, subject: str, chapter: str, detail: str, supabase_client):
    """Persist a completed learning action in Supabase."""
    if not user_id or not event_type or supabase_client is None:
        return
    try:
        supabase_client.table("ai_learning_events").insert({
            "user_id": int(user_id), "event_type": str(event_type)[:60],
            "subject": str(subject)[:120], "chapter": str(chapter)[:180],
            "detail": str(detail)[:500],
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }).execute()
    except Exception as exc:
        st.warning(f"Learning activity could not be saved to cloud: {type(exc).__name__}")

def render_learning_activity_report(st, supabase_client, students):
    """Read-only staff report for completed Concept Mapper actions."""
    st.markdown("### 🧠 AI Concept Mapper · Saved Learning Activity")
    if not students:
        st.info("No student records available.")
        return
    try:
        events = _rows(supabase_client, "ai_learning_events", order_by="created_at", limit=3000)
        user_map = {int(u["id"]): u for u in students}
        visible = []
        for event in events:
            profile = user_map.get(int(event.get("user_id", -1)))
            if profile:
                visible.append({
                    "event_type": event.get("event_type"), "subject": event.get("subject"),
                    "chapter": event.get("chapter"), "detail": event.get("detail"),
                    "created_at": event.get("created_at"), "full_name": profile.get("full_name"),
                    "grade": profile.get("grade"), "username": profile.get("username"),
                })
        if visible:
            st.dataframe(pd.DataFrame(visible), use_container_width=True, hide_index=True)
        else:
            st.caption("Concept maps and notebooks will appear here after students generate them.")
    except Exception as exc:
        st.warning(f"Learning activity report is unavailable: {type(exc).__name__}")

def _get_quiz_data(supabase_client, user_id=None):
    try:
        filters = {"user_id": int(user_id)} if user_id is not None else None
        rows = _rows(supabase_client, "quiz_results", filters, "created_at", 5000)
        if user_id is None:
            users = {int(u["id"]): u for u in _get_students(supabase_client)}
            for row in rows:
                profile = users.get(int(row.get("user_id", -1)), {})
                row["full_name"] = profile.get("full_name", "")
                row["username"] = profile.get("username", "")
                row["grade"] = profile.get("grade", "")
        return rows
    except Exception:
        return []

def _get_students(supabase_client):
    try:
        return _rows(supabase_client, "users", {"role": "Student"}, "full_name", 5000)
    except Exception:
        return []

def _get_page_activity(supabase_client, user_id=None):
    try:
        filters = {"user_id": int(user_id)} if user_id is not None else None
        rows = _rows(supabase_client, "ai_coach_activity", filters, "visited_at", 5000)
        if user_id is None:
            users = {int(u["id"]): u for u in _get_students(supabase_client)}
            for row in rows:
                profile = users.get(int(row.get("user_id", -1)), {})
                row["full_name"] = profile.get("full_name", "")
                row["grade"] = profile.get("grade", "")
        return rows
    except Exception:
        return []

def _get_health_data(student_id: Any, supabase_client):
    sid = str(student_id)
    data = {}
    for table in ("activity_logs", "sleep_logs", "food_logs", "habit_logs", "music_logs", "mind_skill_logs"):
        try:
            data[table] = _rows(supabase_client, table, {"student_id": sid}, "created_at", 500)
        except Exception:
            data[table] = []
    return data

def _get_mind_data(user: dict, supabase_client=None, all_students=False):
    if supabase_client is None:
        return []
    try:
        query = supabase_client.table("mind_power_results").select("*")
        if not all_students:
            query = query.eq("student_id", str(user.get("id", "")))
        return query.order("played_at", desc=True).limit(3000).execute().data or []
    except Exception:
        return []

def _percent(row):
    try:
        total = float(row.get("total") or 0)
        return round(float(row.get("score") or 0) / total * 100, 1) if total else 0.0
    except Exception:
        return 0.0


def _student_summary(user: dict, quizzes: list, mind: list, health: dict, visits: list):
    now = datetime.now()
    recent_cutoff = now - timedelta(days=30)
    recent_quizzes = [q for q in quizzes if _parse_date(q.get("created_at")) >= recent_cutoff]
    scores = [_percent(q) for q in quizzes]
    subject_scores = {}
    topic_scores = {}
    for q in quizzes:
        subject_scores.setdefault(str(q.get("subject", "Other")), []).append(_percent(q))
        topic_scores.setdefault(str(q.get("topic", "Other")), []).append(_percent(q))
    weakest_subjects = sorted(
        ((k, round(sum(v) / len(v), 1)) for k, v in subject_scores.items()),
        key=lambda x: x[1]
    )[:3]
    strongest_subjects = sorted(
        ((k, round(sum(v) / len(v), 1)) for k, v in subject_scores.items()),
        key=lambda x: x[1], reverse=True
    )[:3]
    sleep = health.get("sleep_logs", [])
    activity = health.get("activity_logs", [])
    habits = health.get("habit_logs", [])
    food = health.get("food_logs", [])
    sleep_avg = round(sum(float(x.get("duration") or 0) for x in sleep[:14]) / min(len(sleep), 14), 1) if sleep else None
    activity_minutes = sum(int(x.get("minutes") or 0) for x in activity[:30])
    mind_acc = [float(x.get("accuracy") or 0) for x in mind if x.get("accuracy") is not None]
    return {
        "student": user.get("full_name", "Student"),
        "username": user.get("username", ""),
        "class": user.get("grade", ""),
        "goal": user.get("goal", ""),
        "quiz_attempts_total": len(quizzes),
        "quiz_attempts_last_30_days": len(recent_quizzes),
        "average_quiz_percent": round(sum(scores) / len(scores), 1) if scores else None,
        "latest_quiz_percent": scores[0] if scores else None,
        "subject_average_percent": {k: round(sum(v) / len(v), 1) for k, v in subject_scores.items()},
        "weakest_subjects": weakest_subjects,
        "strongest_subjects": strongest_subjects,
        "mind_games_played": len(mind),
        "mind_game_average_accuracy": round(sum(mind_acc) / len(mind_acc), 1) if mind_acc else None,
        "health_activity_entries": len(activity),
        "health_activity_minutes_recent_records": activity_minutes,
        "sleep_records": len(sleep),
        "average_sleep_hours_recent_records": sleep_avg,
        "healthy_habit_missions": len(habits),
        "food_learning_entries": len(food),
        "music_sessions_saved": len(health.get("music_logs", [])),
        "music_minutes_saved": sum(int(x.get("duration_minutes") or 0) for x in health.get("music_logs", [])),
        "website_page_visits_logged": len(visits),
        "recent_quiz_records": [
            {"subject": q.get("subject"), "topic": q.get("topic"), "percent": _percent(q), "date": q.get("created_at")}
            for q in quizzes[:12]
        ],
    }


def _parse_date(value):
    if not value:
        return datetime.min
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        try:
            return datetime.strptime(str(value)[:10], "%Y-%m-%d")
        except Exception:
            return datetime.min


def _rule_based_report(summary: dict, language: str):
    avg = summary.get("average_quiz_percent")
    weak = summary.get("weakest_subjects", [])
    recent = summary.get("quiz_attempts_last_30_days", 0)
    if language == "ગુજરાતી":
        lines = ["## તમારો અભ્યાસ પ્રગતિ રિપોર્ટ", "આ રિપોર્ટ વેબસાઇટમાં સાચવાયેલા રેકોર્ડ પરથી બનાવ્યો છે."]
        lines.append(f"- કુલ Quiz Attempts: **{summary['quiz_attempts_total']}**")
        lines.append(f"- છેલ્લા 30 દિવસના Quiz: **{recent}**")
        lines.append(f"- સરેરાશ Quiz સ્કોર: **{str(avg) + '%' if avg is not None else 'હજુ ડેટા નથી'}**")
        lines.append(f"- Mind Power ગેમ્સ: **{summary['mind_games_played']}**")
        lines.append(f"- Health Power activity entries: **{summary['health_activity_entries']}**")
        lines.append("### સુધારાની દિશા")
        if weak:
            lines.append("- વધુ અભ્યાસની જરૂર હોય તેવા વિષયો: " + ", ".join(f"{s} ({v}%)" for s, v in weak))
        if recent == 0:
            lines.append("- છેલ્લા 30 દિવસમાં Quiz record નથી. દર અઠવાડિયે થોડા topic-wise quiz આપો.")
        if avg is not None and avg < 60:
            lines.append("- દરેક નબળા topic માટે પહેલા concept સમજો, પછી ઉદાહરણો અને ટૂંકી quiz કરો.")
        elif avg is not None and avg < 80:
            lines.append("- ભૂલ થયેલા પ્રશ્નો ફરી ઉકેલો અને અઠવાડિયે એક revision quiz આપો.")
        elif avg is not None:
            lines.append("- સારું કામ! નિયમિત revision અને mixed practice ચાલુ રાખો.")
        lines.append("### સરળ 7 દિવસનો અભ્યાસ પ્લાન")
        lines.extend([
            "- દિવસ 1–2: નબળા topic નું revision કરો અને પોતાના શબ્દોમાં ટૂંકી નોંધ બનાવો.",
            "- દિવસ 3–4: ઉદાહરણો અને પ્રશ્નો જવાબ જોયા વગર ઉકેલો.",
            "- દિવસ 5: સમય મર્યાદામાં mixed quiz આપો અને ભૂલો નોંધો.",
            "- દિવસ 6: ભૂલ થયેલા પ્રશ્નો ફરી ઉકેલો અને exam-style જવાબ લખવાની પ્રેક્ટિસ કરો.",
            "- દિવસ 7: નાની revision test આપો અને આવતા અઠવાડિયાનું લક્ષ્ય નક્કી કરો.",
            "Board/વાર્ષિક પરીક્ષા માટે સ્વચ્છ જવાબલેખન, જરૂરી હોય ત્યાં stepwise solution અને સમય વ્યવસ્થાપનનો અભ્યાસ કરો.",
        ])
        lines.append("### Website activities નો લાભ")
        lines.extend([
            "- AI Quiz Generator: સમજ ચકાસે અને કયા topic માં વધુ practice જોઈએ તે બતાવે.",
            "- Mind Power: memory, attention અને reasoning games નો practice record રાખે.",
            "- Health Power: routine અને activity records પર વિચારવામાં મદદ કરે; આ medical diagnosis નથી.",
            "- Learning Dashboard: અભ્યાસની મુલાકાતો/પ્રગતિનું tracking કરવામાં મદદ કરે.",
        ])
        return "\n\n".join(lines)
    if language == "हिन्दी":
        lines = ["## आपकी अध्ययन प्रगति रिपोर्ट", "यह रिपोर्ट वेबसाइट में सहेजे गए रिकॉर्ड पर आधारित है।"]
        lines += [
            f"- कुल क्विज़ प्रयास: **{summary['quiz_attempts_total']}**",
            f"- पिछले 30 दिनों के क्विज़: **{recent}**",
            f"- औसत क्विज़ स्कोर: **{str(avg) + '%' if avg is not None else 'अभी कोई डेटा नहीं'}**",
            f"- Mind Power गेम रिकॉर्ड: **{summary['mind_games_played']}**",
            "### सुधार के सुझाव",
        ]
        if weak:
            lines.append("- अधिक अभ्यास वाले विषय: " + ", ".join(f"{s} ({v}%)" for s, v in weak))
        lines += [
            "- हर दिन एक छोटा टॉपिक पढ़ें, उदाहरण हल करें और बिना उत्तर देखे अभ्यास करें।",
            "- सप्ताह के अंत में समय-सीमा के साथ मिश्रित रिविज़न क्विज़ दें।",
            "- बोर्ड/वार्षिक परीक्षा के लिए लिखित उत्तर, चरणबद्ध समाधान और समय प्रबंधन का अभ्यास करें।",
            "### वेबसाइट गतिविधियों का लाभ",
            "- AI Quiz Generator समझ जाँचता है और दोहराने वाले टॉपिक पहचानने में मदद करता है।",
            "- Mind Power स्मृति, ध्यान और तर्क के अभ्यास का रिकॉर्ड रखता है।",
            "- Health Power दिनचर्या और गतिविधि पर विचार करने में मदद करता है; यह चिकित्सा जाँच नहीं है।",
        ]
        return "\n\n".join(lines)
    lines = ["## Your Study Progress Report", "This report uses records saved by the website."]
    lines += [
        f"- Total quiz attempts: **{summary['quiz_attempts_total']}**",
        f"- Quiz attempts in last 30 days: **{recent}**",
        f"- Average quiz score: **{str(avg) + '%' if avg is not None else 'No quiz data yet'}**",
        f"- Mind Power games recorded: **{summary['mind_games_played']}**",
        f"- Health Power activity entries: **{summary['health_activity_entries']}**",
        "### Suggested improvement",
    ]
    if weak:
        lines.append("- Focus subjects: " + ", ".join(f"{s} ({v}%)" for s, v in weak))
    if recent == 0:
        lines.append("- No quiz attempts were recorded in the last 30 days. Try short topic-wise quizzes each week.")
    if avg is not None and avg < 60:
        lines.append("- Revisit concepts first, then solve worked examples and take a short quiz.")
    elif avg is not None and avg < 80:
        lines.append("- Review incorrect answers and take one mixed revision quiz each week.")
    elif avg is not None:
        lines.append("- Good progress. Maintain regular revision and mixed practice.")
    lines += [
        "### Simple 7-day study routine",
        "- Days 1–2: revise one weak topic and write a short summary in your own words.",
        "- Days 3–4: solve worked examples and practise questions without looking at answers.",
        "- Day 5: attempt a timed mixed quiz and note every mistake.",
        "- Day 6: revise the mistakes and practise writing complete exam-style answers.",
        "- Day 7: take a short revision test and set the next week's target.",
        "For board/annual exams, practise clear written answers, stepwise solutions where relevant, and time management.",
        "### How website activities help",
        "- AI Quiz Generator checks understanding and highlights topics for more practice.",
        "- Mind Power records memory, attention and reasoning game practice.",
        "- Health Power helps reflect on routines and activity; it is not a medical assessment.",
        "- Learning Dashboard visits help show which learning areas are being used.",
    ]
    return "\n\n".join(lines)


def _generate_ai_report(summary: dict, language: str, api_key: str | None):
    if not api_key or genai is None:
        return _rule_based_report(summary, language)
    try:
        client = genai.Client(api_key=api_key)
        prompt = f"""You are the personal academic coach inside AB SCHOOL LOOP AI.
Write a supportive, practical student progress report in {language}.
Use only the supplied data. Never invent activity or claim that a student completed something not recorded.
Do not diagnose health, intelligence, disability, or personality. Treat health records as optional self-entered routine data.
Include: progress snapshot, strengths, subjects/topics needing practice, a realistic 7-day study plan,
next measurable goals, how each used website feature can help, and encouraging closing guidance.
Keep the advice age-appropriate, constructive, specific, and non-judgmental.
DATA: {summary}
"""
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite", contents=prompt,
            config={"temperature": 0.35},
        )
        answer = (response.text or "").strip()
        return answer if answer else _rule_based_report(summary, language)
    except Exception:
        return _rule_based_report(summary, language)


def _render_student(st, user, supabase_client, api_key):
    quizzes = _get_quiz_data(supabase_client, user["id"])
    mind = _get_mind_data(user, supabase_client)
    health = _get_health_data(user["id"], supabase_client)
    visits = _get_page_activity(supabase_client, user["id"])
    summary = _student_summary(user, quizzes, mind, health, visits)

    st.markdown("<div class='aac-hero'><div class='aac-kicker'>PERSONAL LEARNING INTELLIGENCE</div><h1>✦ AI Advanced Coach</h1><p>Your learning activity, progress and next-step study guidance</p></div>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Quiz Attempts", summary["quiz_attempts_total"])
    c2.metric("Average Score", f"{summary['average_quiz_percent']}%" if summary["average_quiz_percent"] is not None else "—")
    c3.metric("Mind Games", summary["mind_games_played"])
    c4.metric("Learning Visits", summary["website_page_visits_logged"])

    language = st.selectbox("Report Language / રિપોર્ટની ભાષા", ["English", "ગુજરાતી", "हिन्दी"], key="aac_student_language")
    if "aac_student_report" not in st.session_state or st.session_state.get("aac_report_owner") != str(user["id"]):
        st.session_state["aac_student_report"] = ""
        st.session_state["aac_report_owner"] = str(user["id"])
        try:
            saved_reports = _rows(supabase_client, "ai_coach_reports", {"user_id": int(user["id"]), "report_type": "student_progress"}, "created_at", 1)
            if saved_reports:
                st.session_state["aac_student_report"] = saved_reports[0].get("report_content", "")
        except Exception:
            pass
    if st.session_state.get("aac_answer_owner") != str(user["id"]):
        st.session_state["aac_last_answer"] = ""
        st.session_state["aac_answer_owner"] = str(user["id"])

    left, right = st.columns([1, 1])
    with left:
        st.markdown("### Your learning pattern")
        if quizzes:
            qdf = pd.DataFrame(quizzes)
            qdf["Score (%)"] = qdf.apply(_percent, axis=1)
            by_subject = qdf.groupby("subject", as_index=False)["Score (%)"].mean().sort_values("Score (%)")
            st.dataframe(by_subject, use_container_width=True, hide_index=True)
        else:
            st.info("Quiz complete કરશો ત્યારે subject-wise progress અહીં દેખાશે.")
        if summary["weakest_subjects"]:
            st.markdown("**Topics/subjects to revisit**")
            for name, score in summary["weakest_subjects"]:
                st.write(f"• {name}: {score}% average")
    with right:
        st.markdown("### Your activity snapshot")
        st.write(f"- Health Power: {summary['health_activity_entries']} activity records, {summary['sleep_records']} sleep records, {summary['healthy_habit_missions']} habit missions")
        st.write(f"- Mind Power: {summary['mind_games_played']} recorded games")
        st.write(f"- Learning pages: {summary['website_page_visits_logged']} recorded visits")
        st.caption("Only saved records are counted. Opening a page is not counted as completing its activity.")

    st.markdown("### Personal AI report")
    if st.button("✨ Generate / Refresh My Full Progress Report", type="primary", use_container_width=True):
        with st.spinner("તમારા saved records પરથી report તૈયાર થઈ રહ્યો છે..."):
            st.session_state["aac_student_report"] = _generate_ai_report(summary, language, api_key)
            try:
                supabase_client.table("ai_coach_reports").insert({
                    "user_id": int(user["id"]), "generated_by": int(user["id"]),
                    "report_type": "student_progress", "language": language,
                    "report_content": st.session_state["aac_student_report"],
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                }).execute()
            except Exception as exc:
                st.warning(f"Progress report could not be saved to cloud: {type(exc).__name__}")
    report = st.session_state.get("aac_student_report", "")
    if report:
        st.markdown(report)
        st.download_button("⬇️ Download My Report", report.encode("utf-8"), file_name=f"{user.get('username','student')}_progress_report.md", mime="text/markdown", use_container_width=True)
    else:
        st.info("તમારો report બનાવવા ઉપરનું button દબાવો. Report તમારા login ID ના records પરથી બનશે.")

    st.markdown("### Ask your personal coach")
    question = st.text_input("તમારે કઈ બાબતમાં મદદ જોઈએ છે? / What would you like help with?", key="aac_question")
    if st.button("Ask Coach", key="aac_ask") and question.strip():
        if api_key and genai is not None:
            try:
                client = genai.Client(api_key=api_key)
                prompt = f"You are a supportive school study coach. Reply in {language}. Use this student's recorded summary only where relevant: {summary}. Give practical age-appropriate guidance. Student asks: {question}"
                with st.spinner("Coach is preparing guidance..."):
                    response = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
                st.session_state["aac_last_answer"] = response.text or "Please try again."
            except Exception as exc:
                st.session_state["aac_last_answer"] = f"AI service is temporarily unavailable. Please try again later. ({type(exc).__name__})"
        else:
            st.session_state["aac_last_answer"] = "AI key is not configured. Your progress report and rule-based suggestions are still available."
        try:
            supabase_client.table("ai_coach_conversations").insert({
                "user_id": int(user["id"]), "question": str(question)[:2000],
                "answer": str(st.session_state.get("aac_last_answer", ""))[:12000],
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }).execute()
        except Exception as exc:
            st.warning(f"Coach conversation could not be saved to cloud: {type(exc).__name__}")
    if st.session_state.get("aac_last_answer"):
        st.info(st.session_state["aac_last_answer"])
    with st.expander("Saved Coach Conversation History", expanded=False):
        try:
            history = _rows(supabase_client, "ai_coach_conversations", {"user_id": int(user["id"])}, "created_at", 30)
            if history:
                for item in history:
                    st.markdown(f"**You · {item.get('created_at', '')}**")
                    st.write(item.get("question", ""))
                    st.markdown("**AI Coach**")
                    st.write(item.get("answer", ""))
                    st.divider()
            else:
                st.caption("Your saved coach conversations will appear here.")
        except Exception as exc:
            st.caption(f"Conversation history is temporarily unavailable: {type(exc).__name__}")


def _render_teacher(st, user, supabase_client, api_key):
    students = _get_students(supabase_client)
    all_quizzes = _get_quiz_data(supabase_client, None)
    all_mind = _get_mind_data(user, supabase_client, all_students=True)
    all_visits = _get_page_activity(supabase_client, None)
    st.markdown("<div class='aac-hero'><div class='aac-kicker'>SCHOOL LEARNING INTELLIGENCE</div><h1>Teacher Progress Overview</h1><p>Student participation, quiz performance and learning activity</p></div>", unsafe_allow_html=True)
    total_attempts = len(all_quizzes)
    avg = round(sum(_percent(x) for x in all_quizzes) / total_attempts, 1) if total_attempts else None
    a, b, c, d = st.columns(4)
    a.metric("Students", len(students)); b.metric("Quiz Attempts", total_attempts)
    c.metric("Class Average", f"{avg}%" if avg is not None else "—")
    d.metric("Mind Power Records", len(all_mind))

    if students:
        rows = []
        for student in students:
            sq = [q for q in all_quizzes if int(q.get("user_id", -1)) == int(student["id"])]
            sv = [v for v in all_visits if int(v.get("user_id", -1)) == int(student["id"])]
            sm = [m for m in all_mind if str(m.get("student_id", "")) == str(student["id"]) or str(m.get("username", "")).lower() == str(student.get("username", "")).lower()]
            sh = _get_health_data(student["id"], supabase_client)
            rows.append({
                "Student": student.get("full_name"), "Class": student.get("grade"),
                "Quiz Attempts": len(sq),
                "Quiz Average (%)": round(sum(_percent(x) for x in sq) / len(sq), 1) if sq else None,
                "Mind Power Games": len(sm), "Health Activity Entries": len(sh.get("activity_logs", [])),
                "Music Sessions": len(sh.get("music_logs", [])),
                "Learning Page Visits": len(sv),
            })
        st.markdown("### Class activity table")
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.download_button("⬇️ Download Class Overview CSV", pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"), "class_progress_overview.csv", "text/csv")

        choices = {f"{s['full_name']} · {s.get('grade') or 'Class not set'} · ID {s['id']}": s for s in students}
        selected_label = st.selectbox("View individual student", list(choices.keys()), key="aac_teacher_student")
        selected = choices[selected_label]
        if st.session_state.get("aac_teacher_summary_owner") != str(selected["id"]):
            st.session_state["aac_teacher_summary"] = ""
            st.session_state["aac_teacher_summary_owner"] = str(selected["id"])
        sq = [q for q in all_quizzes if int(q.get("user_id", -1)) == int(selected["id"])]
        sv = [v for v in all_visits if int(v.get("user_id", -1)) == int(selected["id"])]
        sm = [m for m in all_mind if str(m.get("student_id", "")) == str(selected["id"]) or str(m.get("username", "")).lower() == str(selected.get("username", "")).lower()]
        st.markdown(f"### {selected['full_name']} — individual progress")
        selected_health = _get_health_data(selected["id"], supabase_client)
        health_count = len(selected_health.get("activity_logs", []))
        music_count = len(selected_health.get("music_logs", []))
        x, y, z, w = st.columns(4)
        x.metric("Quiz Attempts", len(sq)); y.metric("Quiz Average", f"{round(sum(_percent(q) for q in sq)/len(sq),1)}%" if sq else "—"); z.metric("Mind Power Games", len(sm)); w.metric("Music Sessions", music_count)
        if sq:
            qdf = pd.DataFrame(sq)
            qdf["Score (%)"] = qdf.apply(_percent, axis=1)
            st.dataframe(qdf[["subject", "topic", "score", "total", "Score (%)", "created_at"]], use_container_width=True, hide_index=True)
        if sv:
            st.caption("Recent page visits (visits indicate pages opened, not completed work).")
            st.dataframe(pd.DataFrame(sv)[["page_name", "visited_at"]], use_container_width=True, hide_index=True)
        if selected_health.get("music_logs"):
            st.markdown("**Health Power · Music sessions**")
            st.dataframe(pd.DataFrame(selected_health["music_logs"])[["log_date", "sound_type", "duration_minutes", "created_at"]], use_container_width=True, hide_index=True)
        if sm:
            st.markdown("**Mind Power game records**")
            mdf = pd.DataFrame(sm)
            show_cols = [x for x in ["game", "score", "accuracy", "level_reached", "played_at"] if x in mdf.columns]
            st.dataframe(mdf[show_cols], use_container_width=True, hide_index=True)
        if st.button("Generate teacher summary for selected student", key="aac_teacher_ai_report"):
            # Teacher-facing AI summary uses academic and learning-activity data only.
            summary = _student_summary(selected, sq, sm, {}, sv)
            st.session_state["aac_teacher_summary"] = _generate_ai_report(summary, "English", api_key)
            try:
                supabase_client.table("ai_coach_reports").insert({
                    "user_id": int(selected["id"]), "generated_by": int(user["id"]),
                    "report_type": "teacher_student_summary", "language": "English",
                    "report_content": st.session_state["aac_teacher_summary"],
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                }).execute()
            except Exception as exc:
                st.warning(f"Teacher summary could not be saved to cloud: {type(exc).__name__}")
        if st.session_state.get("aac_teacher_summary"):
            st.markdown(st.session_state["aac_teacher_summary"])
    else:
        st.info("No student accounts have been registered yet.")


def render_ai_advanced_coach(
    st,
    user: dict,
    app_db_path: str,
    supabase_client=None,
    *args,
    **kwargs
):
    """Render student-only personal coach or teacher class overview."""
    st.markdown("""
    <style>
    .aac-hero{padding:25px 28px;border-radius:20px;margin-bottom:18px;
      background:radial-gradient(circle at 88% 10%,rgba(196,181,253,.25),transparent 32%),
      linear-gradient(115deg,#0B0B22,#24205B 58%,#4F46E5);
      border:1px solid rgba(124,58,237,.42);box-shadow:0 12px 30px rgba(0,0,0,.18)}
    .aac-kicker{color:#C4B5FD;font-size:11px;font-weight:800;letter-spacing:2px}
    .aac-hero h1{color:#f3f8ff;font-size:30px;margin:7px 0}
    .aac-hero p{color:#c8d9ed;margin:0}
    </style>
    """, unsafe_allow_html=True)
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY"))
    except Exception:
        api_key = os.getenv("GEMINI_API_KEY")
    if str(user.get("role", "")).lower() == "teacher":
        _render_teacher(st, user, supabase_client, api_key)
    else:
        _render_student(st, user, supabase_client, api_key)
