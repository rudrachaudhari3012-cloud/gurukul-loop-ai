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


# ==============================================================
# DATABASE HELPERS
# ==============================================================

def _rows(client, table, filters=None, order_by=None, limit=3000):
    if client is None:
        return []

    columns = (
        "id,username,full_name,role,grade,goal,created_at"
        if table == "users" else "*"
    )

    query = client.table(table).select(columns)

    for key, value in (filters or {}).items():
        query = query.eq(key, value)

    if order_by:
        query = query.order(order_by, desc=True)

    return query.limit(limit).execute().data or []


# ==============================================================
# ACTIVITY TRACKING
# ==============================================================

def log_page_visit(user_id: Any, page_name: str, supabase_client):
    """Save one page visit per user/page during an active session."""

    if not user_id or not page_name or supabase_client is None:
        return

    key = f"_aac_last_page_{user_id}"

    if st.session_state.get(key) == page_name:
        return

    try:
        supabase_client.table("ai_coach_activity").insert({
            "user_id": int(user_id),
            "page_name": str(page_name)[:100],
            "visited_at": datetime.now().isoformat(timespec="seconds"),
        }).execute()

        st.session_state[key] = page_name

    except Exception as exc:
        st.warning(
            f"Page activity could not be saved to cloud: {type(exc).__name__}"
        )


def log_learning_event(
    user_id: Any,
    event_type: str,
    subject: str,
    chapter: str,
    detail: str,
    supabase_client
):
    """Save a completed learning action in Supabase."""

    if not user_id or not event_type or supabase_client is None:
        return

    try:
        supabase_client.table("ai_learning_events").insert({
            "user_id": int(user_id),
            "event_type": str(event_type)[:60],
            "subject": str(subject)[:120],
            "chapter": str(chapter)[:180],
            "detail": str(detail)[:500],
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }).execute()

    except Exception as exc:
        st.warning(
            f"Learning activity could not be saved to cloud: {type(exc).__name__}"
        )


# ==============================================================
# CONCEPT MAPPER ACTIVITY REPORT
# ==============================================================

def render_learning_activity_report(st, supabase_client, students):

    st.markdown("### 🧠 AI Concept Mapper · Saved Learning Activity")

    if not students:
        st.info("No student records available.")
        return

    try:
        events = _rows(
            supabase_client,
            "ai_learning_events",
            order_by="created_at",
            limit=3000
        )

        user_map = {
            int(u["id"]): u for u in students
        }

        visible = []

        for event in events:

            profile = user_map.get(
                int(event.get("user_id", -1))
            )

            if profile:
                visible.append({
                    "Event Type": event.get("event_type"),
                    "Subject": event.get("subject"),
                    "Chapter": event.get("chapter"),
                    "Details": event.get("detail"),
                    "Created At": event.get("created_at"),
                    "Student Name": profile.get("full_name"),
                    "Class": profile.get("grade"),
                    "Username": profile.get("username"),
                })

        if visible:
            st.dataframe(
                pd.DataFrame(visible),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.caption(
                "Concept maps and notebooks will appear here "
                "after students generate them."
            )

    except Exception as exc:
        st.warning(
            f"Learning activity report is unavailable: {type(exc).__name__}"
        )


# ==============================================================
# QUIZ DATA
# ==============================================================

def _get_quiz_data(supabase_client, user_id=None):

    try:
        filters = (
            {"user_id": int(user_id)}
            if user_id is not None else None
        )

        rows = _rows(
            supabase_client,
            "quiz_results",
            filters,
            "created_at",
            5000
        )

        if user_id is None:

            users = {
                int(u["id"]): u
                for u in _get_students(supabase_client)
            }

            for row in rows:

                profile = users.get(
                    int(row.get("user_id", -1)), {}
                )

                row["full_name"] = profile.get("full_name", "")
                row["username"] = profile.get("username", "")
                row["grade"] = profile.get("grade", "")

        return rows

    except Exception:
        return []


# ==============================================================
# STUDENT DATA
# ==============================================================

def _get_students(supabase_client):

    try:
        return _rows(
            supabase_client,
            "users",
            {"role": "Student"},
            "full_name",
            5000
        )

    except Exception:
        return []


# ==============================================================
# PAGE ACTIVITY
# ==============================================================

def _get_page_activity(supabase_client, user_id=None):

    try:
        filters = (
            {"user_id": int(user_id)}
            if user_id is not None else None
        )

        rows = _rows(
            supabase_client,
            "ai_coach_activity",
            filters,
            "visited_at",
            5000
        )

        if user_id is None:

            users = {
                int(u["id"]): u
                for u in _get_students(supabase_client)
            }

            for row in rows:

                profile = users.get(
                    int(row.get("user_id", -1)), {}
                )

                row["full_name"] = profile.get("full_name", "")
                row["grade"] = profile.get("grade", "")

        return rows

    except Exception:
        return []


# ==============================================================
# HEALTH POWER DATA
# ==============================================================

def _get_health_data(student_id: Any, supabase_client):

    sid = str(student_id)
    data = {}

    tables = (
        "activity_logs",
        "sleep_logs",
        "food_logs",
        "habit_logs",
        "music_logs",
        "mind_skill_logs"
    )

    for table in tables:

        try:
            data[table] = _rows(
                supabase_client,
                table,
                {"student_id": sid},
                "created_at",
                500
            )

        except Exception:
            data[table] = []

    return data


# ==============================================================
# MIND POWER DATA
# ==============================================================

def _get_mind_data(user: dict, supabase_client=None, all_students=False):

    if supabase_client is None:
        return []

    try:

        query = supabase_client.table(
            "mind_power_results"
        ).select("*")

        if not all_students:
            query = query.eq(
                "student_id",
                str(user.get("id", ""))
            )

        return (
            query.order("played_at", desc=True)
            .limit(3000)
            .execute()
            .data or []
        )

    except Exception:
        return []


# ==============================================================
# SCORE CALCULATION
# ==============================================================

def _percent(row):

    try:
        total = float(row.get("total") or 0)

        return (
            round(float(row.get("score") or 0) / total * 100, 1)
            if total else 0.0
        )

    except Exception:
        return 0.0


# ==============================================================
# STUDENT PROGRESS SUMMARY
# ==============================================================

def _student_summary(
    user: dict,
    quizzes: list,
    mind: list,
    health: dict,
    visits: list
):

    now = datetime.now()
    recent_cutoff = now - timedelta(days=30)

    recent_quizzes = [
        q for q in quizzes
        if _parse_date(q.get("created_at")) >= recent_cutoff
    ]

    scores = [_percent(q) for q in quizzes]

    subject_scores = {}
    topic_scores = {}

    for q in quizzes:

        subject_scores.setdefault(
            str(q.get("subject", "Other")), []
        ).append(_percent(q))

        topic_scores.setdefault(
            str(q.get("topic", "Other")), []
        ).append(_percent(q))

    weakest_subjects = sorted(
        (
            (k, round(sum(v) / len(v), 1))
            for k, v in subject_scores.items()
        ),
        key=lambda x: x[1]
    )[:3]

    strongest_subjects = sorted(
        (
            (k, round(sum(v) / len(v), 1))
            for k, v in subject_scores.items()
        ),
        key=lambda x: x[1],
        reverse=True
    )[:3]

    sleep = health.get("sleep_logs", [])
    activity = health.get("activity_logs", [])
    habits = health.get("habit_logs", [])
    food = health.get("food_logs", [])

    sleep_avg = (
        round(
            sum(
                float(x.get("duration") or 0)
                for x in sleep[:14]
            ) / min(len(sleep), 14),
            1
        )
        if sleep else None
    )

    activity_minutes = sum(
        int(x.get("minutes") or 0)
        for x in activity[:30]
    )

    mind_acc = [
        float(x.get("accuracy") or 0)
        for x in mind
        if x.get("accuracy") is not None
    ]

    return {

        "student": user.get("full_name", "Student"),
        "username": user.get("username", ""),
        "class": user.get("grade", ""),
        "goal": user.get("goal", ""),

        "quiz_attempts_total": len(quizzes),
        "quiz_attempts_last_30_days": len(recent_quizzes),

        "average_quiz_percent": (
            round(sum(scores) / len(scores), 1)
            if scores else None
        ),

        "latest_quiz_percent": (
            scores[0] if scores else None
        ),

        "subject_average_percent": {
            k: round(sum(v) / len(v), 1)
            for k, v in subject_scores.items()
        },

        "weakest_subjects": weakest_subjects,
        "strongest_subjects": strongest_subjects,

        "mind_games_played": len(mind),

        "mind_game_average_accuracy": (
            round(sum(mind_acc) / len(mind_acc), 1)
            if mind_acc else None
        ),

        "health_activity_entries": len(activity),
        "health_activity_minutes_recent_records": activity_minutes,

        "sleep_records": len(sleep),
        "average_sleep_hours_recent_records": sleep_avg,

        "healthy_habit_missions": len(habits),
        "food_learning_entries": len(food),

        "music_sessions_saved": len(
            health.get("music_logs", [])
        ),

        "music_minutes_saved": sum(
            int(x.get("duration_minutes") or 0)
            for x in health.get("music_logs", [])
        ),

        "website_page_visits_logged": len(visits),

        "recent_quiz_records": [
            {
                "subject": q.get("subject"),
                "topic": q.get("topic"),
                "percent": _percent(q),
                "date": q.get("created_at")
            }
            for q in quizzes[:12]
        ],
    }


# ==============================================================
# DATE PARSER
# ==============================================================

def _parse_date(value):

    if not value:
        return datetime.min

    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        ).replace(tzinfo=None)

    except Exception:

        try:
            return datetime.strptime(
                str(value)[:10],
                "%Y-%m-%d"
            )

        except Exception:
            return datetime.min


# ==============================================================
# ENGLISH RULE-BASED PROGRESS REPORT
# ==============================================================

def _rule_based_report(summary: dict, language="English"):

    avg = summary.get("average_quiz_percent")
    weak = summary.get("weakest_subjects", [])
    recent = summary.get("quiz_attempts_last_30_days", 0)

    lines = [
        "## Your Study Progress Report",
        "This report uses records saved by the website."
    ]

    lines += [
        f"- Total quiz attempts: **{summary['quiz_attempts_total']}**",
        f"- Quiz attempts in last 30 days: **{recent}**",
        f"- Average quiz score: **{str(avg) + '%' if avg is not None else 'No quiz data yet'}**",
        f"- Mind Power games recorded: **{summary['mind_games_played']}**",
        f"- Health Power activity entries: **{summary['health_activity_entries']}**",
        "### Suggested Improvement"
    ]

    if weak:
        lines.append(
            "- Subjects requiring more practice: "
            + ", ".join(f"{s} ({v}%)" for s, v in weak)
        )

    if recent == 0:
        lines.append(
            "- No quiz attempts were recorded in the last 30 days. "
            "Try short topic-wise quizzes each week."
        )

    if avg is not None and avg < 60:

        lines.append(
            "- Revisit concepts first, then solve worked examples "
            "and take a short quiz."
        )

    elif avg is not None and avg < 80:

        lines.append(
            "- Review incorrect answers and take one mixed "
            "revision quiz each week."
        )

    elif avg is not None:

        lines.append(
            "- Good progress. Maintain regular revision "
            "and mixed practice."
        )

    lines += [

        "### Simple 7-Day Study Routine",

        "- Days 1–2: Revise one weak topic and write a short summary in your own words.",

        "- Days 3–4: Solve worked examples and practise questions without looking at answers.",

        "- Day 5: Attempt a timed mixed quiz and note every mistake.",

        "- Day 6: Revise mistakes and practise writing complete exam-style answers.",

        "- Day 7: Take a short revision test and set the next week's target.",

        "For board examinations, practise clear written answers, "
        "stepwise solutions where relevant, and time management.",

        "### How Website Activities Help",

        "- AI Quiz Generator checks understanding and highlights topics requiring more practice.",

        "- Mind Power records memory, attention and reasoning game practice.",

        "- Health Power helps reflect on routines and activity; it is not a medical assessment.",

        "- Learning Dashboard visits help show which learning areas are being used."
    ]

    return "\n\n".join(lines)


# ==============================================================
# AI REPORT GENERATION
# ==============================================================

def _generate_ai_report(
    summary: dict,
    language: str,
    api_key: str | None
):

    if not api_key or genai is None:
        return _rule_based_report(summary)

    try:

        client = genai.Client(api_key=api_key)

        prompt = f"""
You are the personal academic coach inside AB SCHOOL LOOP AI.

Write a supportive and practical student progress report in English.

Use only the supplied data.
Never invent activity or claim that a student completed something
that is not recorded.

Do not diagnose health, intelligence, disability or personality.

Treat health records as optional self-entered routine data.

Include:

1. Progress snapshot
2. Student strengths
3. Subjects and topics needing practice
4. A realistic 7-day study plan
5. Next measurable goals
6. How each used website feature can help
7. Encouraging closing guidance

Keep the advice age-appropriate, constructive, specific
and non-judgmental.

DATA:
{summary}
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config={"temperature": 0.35}
        )

        answer = (response.text or "").strip()

        return (
            answer
            if answer
            else _rule_based_report(summary)
        )

    except Exception:
        return _rule_based_report(summary)


# ==============================================================
# STUDENT DASHBOARD
# ==============================================================

def _render_student(st, user, supabase_client, api_key):

    quizzes = _get_quiz_data(
        supabase_client,
        user["id"]
    )

    mind = _get_mind_data(
        user,
        supabase_client
    )

    health = _get_health_data(
        user["id"],
        supabase_client
    )

    visits = _get_page_activity(
        supabase_client,
        user["id"]
    )

    summary = _student_summary(
        user,
        quizzes,
        mind,
        health,
        visits
    )

    st.markdown(
        """
        <div class='aac-hero'>
            <div class='aac-kicker'>
                PERSONAL LEARNING INTELLIGENCE
            </div>
            <h1>✦ AI Advanced Coach</h1>
            <p>
                Your learning activity, progress and
                next-step study guidance
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Quiz Attempts",
        summary["quiz_attempts_total"]
    )

    c2.metric(
        "Average Score",
        f"{summary['average_quiz_percent']}%"
        if summary["average_quiz_percent"] is not None
        else "—"
    )

    c3.metric(
        "Mind Games",
        summary["mind_games_played"]
    )

    c4.metric(
        "Learning Visits",
        summary["website_page_visits_logged"]
    )

    # English-only report language
    language = "English"

    if (
        "aac_student_report" not in st.session_state
        or st.session_state.get("aac_report_owner") != str(user["id"])
    ):

        st.session_state["aac_student_report"] = ""
        st.session_state["aac_report_owner"] = str(user["id"])

        try:

            saved_reports = _rows(
                supabase_client,
                "ai_coach_reports",
                {
                    "user_id": int(user["id"]),
                    "report_type": "student_progress"
                },
                "created_at",
                1
            )

            if saved_reports:
                st.session_state["aac_student_report"] = (
                    saved_reports[0].get("report_content", "")
                )

        except Exception:
            pass

    if st.session_state.get("aac_answer_owner") != str(user["id"]):

        st.session_state["aac_last_answer"] = ""
        st.session_state["aac_answer_owner"] = str(user["id"])

    left, right = st.columns([1, 1])

    # ----------------------------------------------------------
    # LEARNING PATTERN
    # ----------------------------------------------------------

    with left:

        st.markdown("### Your Learning Pattern")

        if quizzes:

            qdf = pd.DataFrame(quizzes)

            qdf["Score (%)"] = qdf.apply(
                _percent,
                axis=1
            )

            by_subject = (
                qdf.groupby(
                    "subject",
                    as_index=False
                )["Score (%)"]
                .mean()
                .sort_values("Score (%)")
            )

            st.dataframe(
                by_subject,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "Complete a quiz to see your subject-wise progress here."
            )

        if summary["weakest_subjects"]:

            st.markdown("**Topics/Subjects to Revisit**")

            for name, score in summary["weakest_subjects"]:
                st.write(f"• {name}: {score}% average")

    # ----------------------------------------------------------
    # ACTIVITY SNAPSHOT
    # ----------------------------------------------------------

    with right:

        st.markdown("### Your Activity Snapshot")

        st.write(
            f"- Health Power: {summary['health_activity_entries']} "
            f"activity records, {summary['sleep_records']} sleep records, "
            f"{summary['healthy_habit_missions']} habit missions"
        )

        st.write(
            f"- Mind Power: {summary['mind_games_played']} recorded games"
        )

        st.write(
            f"- Learning pages: {summary['website_page_visits_logged']} recorded visits"
        )

        st.caption(
            "Only saved records are counted. Opening a page is not "
            "counted as completing its activity."
        )

    # ----------------------------------------------------------
    # PERSONAL AI REPORT
    # ----------------------------------------------------------

    st.markdown("### Personal AI Report")

    if st.button(
        "✨ Generate / Refresh My Full Progress Report",
        type="primary",
        use_container_width=True
    ):

        with st.spinner(
            "Your report is being generated from your saved records..."
        ):

            st.session_state["aac_student_report"] = (
                _generate_ai_report(
                    summary,
                    language,
                    api_key
                )
            )

            try:

                supabase_client.table(
                    "ai_coach_reports"
                ).insert({

                    "user_id": int(user["id"]),
                    "generated_by": int(user["id"]),
                    "report_type": "student_progress",
                    "language": "English",

                    "report_content": st.session_state[
                        "aac_student_report"
                    ],

                    "created_at": datetime.now().isoformat(
                        timespec="seconds"
                    )

                }).execute()

            except Exception as exc:

                st.warning(
                    f"Progress report could not be saved to cloud: {type(exc).__name__}"
                )

    report = st.session_state.get(
        "aac_student_report",
        ""
    )

    if report:

        st.markdown(report)

        st.download_button(
            "⬇️ Download My Report",
            report.encode("utf-8"),
            file_name=f"{user.get('username', 'student')}_progress_report.md",
            mime="text/markdown",
            use_container_width=True
        )

    else:

        st.info(
            "Click the button above to generate your report. "
            "It will be based on the records linked to your login ID."
        )

    # ----------------------------------------------------------
    # PERSONAL AI COACH
    # ----------------------------------------------------------

    st.markdown("### Ask Your Personal Coach")

    question = st.text_input(
        "What would you like help with?",
        key="aac_question"
    )

    if st.button("Ask Coach", key="aac_ask") and question.strip():

        if api_key and genai is not None:

            try:

                client = genai.Client(
                    api_key=api_key
                )

                prompt = f"""
You are a supportive school study coach.

Reply in English.

Use this student's recorded summary only where relevant:
{summary}

Give practical, age-appropriate guidance.

Student asks:
{question}
"""

                with st.spinner(
                    "Your coach is preparing guidance..."
                ):

                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=prompt
                    )

                st.session_state["aac_last_answer"] = (
                    response.text or "Please try again."
                )

            except Exception as exc:

                st.session_state["aac_last_answer"] = (
                    "AI service is temporarily unavailable. "
                    f"Please try again later. ({type(exc).__name__})"
                )

        else:

            st.session_state["aac_last_answer"] = (
                "AI key is not configured. Your progress report "
                "and rule-based suggestions are still available."
            )

        try:

            supabase_client.table(
                "ai_coach_conversations"
            ).insert({

                "user_id": int(user["id"]),
                "question": str(question)[:2000],

                "answer": str(
                    st.session_state.get("aac_last_answer", "")
                )[:12000],

                "created_at": datetime.now().isoformat(
                    timespec="seconds"
                )

            }).execute()

        except Exception as exc:

            st.warning(
                f"Coach conversation could not be saved to cloud: {type(exc).__name__}"
            )

    if st.session_state.get("aac_last_answer"):
        st.info(st.session_state["aac_last_answer"])

    # ----------------------------------------------------------
    # CONVERSATION HISTORY
    # ----------------------------------------------------------

    with st.expander(
        "Saved Coach Conversation History",
        expanded=False
    ):

        try:

            history = _rows(
                supabase_client,
                "ai_coach_conversations",
                {"user_id": int(user["id"])},
                "created_at",
                30
            )

            if history:

                for item in history:

                    st.markdown(
                        f"**You · {item.get('created_at', '')}**"
                    )

                    st.write(
                        item.get("question", "")
                    )

                    st.markdown("**AI Coach**")

                    st.write(
                        item.get("answer", "")
                    )

                    st.divider()

            else:

                st.caption(
                    "Your saved coach conversations will appear here."
                )

        except Exception as exc:

            st.caption(
                f"Conversation history is temporarily unavailable: {type(exc).__name__}"
            )


# ==============================================================
# TEACHER DASHBOARD
# ==============================================================

def _render_teacher(st, user, supabase_client, api_key):

    students = _get_students(supabase_client)

    all_quizzes = _get_quiz_data(
        supabase_client,
        None
    )

    all_mind = _get_mind_data(
        user,
        supabase_client,
        all_students=True
    )

    all_visits = _get_page_activity(
        supabase_client,
        None
    )

    st.markdown(
        """
        <div class='aac-hero'>
            <div class='aac-kicker'>
                SCHOOL LEARNING INTELLIGENCE
            </div>
            <h1>Teacher Progress Overview</h1>
            <p>
                Student participation, quiz performance
                and learning activity
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    total_attempts = len(all_quizzes)

    avg = (
        round(
            sum(_percent(x) for x in all_quizzes) / total_attempts,
            1
        )
        if total_attempts else None
    )

    a, b, c, d = st.columns(4)

    a.metric("Students", len(students))
    b.metric("Quiz Attempts", total_attempts)

    c.metric(
        "Class Average",
        f"{avg}%" if avg is not None else "—"
    )

    d.metric(
        "Mind Power Records",
        len(all_mind)
    )

    if students:

        rows = []

        for student in students:

            sq = [
                q for q in all_quizzes
                if int(q.get("user_id", -1)) == int(student["id"])
            ]

            sv = [
                v for v in all_visits
                if int(v.get("user_id", -1)) == int(student["id"])
            ]

            sm = [
                m for m in all_mind
                if (
                    str(m.get("student_id", "")) == str(student["id"])
                    or str(m.get("username", "")).lower()
                    == str(student.get("username", "")).lower()
                )
            ]

            sh = _get_health_data(
                student["id"],
                supabase_client
            )

            rows.append({

                "Student": student.get("full_name"),
                "Class": student.get("grade"),

                "Quiz Attempts": len(sq),

                "Quiz Average (%)": (
                    round(
                        sum(_percent(x) for x in sq) / len(sq),
                        1
                    )
                    if sq else None
                ),

                "Mind Power Games": len(sm),

                "Health Activity Entries": len(
                    sh.get("activity_logs", [])
                ),

                "Music Sessions": len(
                    sh.get("music_logs", [])
                ),

                "Learning Page Visits": len(sv)

            })

        # CLASS ACTIVITY TABLE

        st.markdown("### Class Activity Table")

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Download Class Overview CSV",
            pd.DataFrame(rows).to_csv(
                index=False
            ).encode("utf-8-sig"),
            "class_progress_overview.csv",
            "text/csv"
        )

        # INDIVIDUAL STUDENT SELECTION

        choices = {
            f"{s['full_name']} · {s.get('grade') or 'Class not set'} · ID {s['id']}": s
            for s in students
        }

        selected_label = st.selectbox(
            "View Individual Student",
            list(choices.keys()),
            key="aac_teacher_student"
        )

        selected = choices[selected_label]

        if (
            st.session_state.get("aac_teacher_summary_owner")
            != str(selected["id"])
        ):

            st.session_state["aac_teacher_summary"] = ""

            st.session_state["aac_teacher_summary_owner"] = (
                str(selected["id"])
            )

        sq = [
            q for q in all_quizzes
            if int(q.get("user_id", -1)) == int(selected["id"])
        ]

        sv = [
            v for v in all_visits
            if int(v.get("user_id", -1)) == int(selected["id"])
        ]

        sm = [
            m for m in all_mind
            if (
                str(m.get("student_id", "")) == str(selected["id"])
                or str(m.get("username", "")).lower()
                == str(selected.get("username", "")).lower()
            )
        ]

        st.markdown(
            f"### {selected['full_name']} — Individual Progress"
        )

        selected_health = _get_health_data(
            selected["id"],
            supabase_client
        )

        health_count = len(
            selected_health.get("activity_logs", [])
        )

        music_count = len(
            selected_health.get("music_logs", [])
        )

        x, y, z, w = st.columns(4)

        x.metric("Quiz Attempts", len(sq))

        y.metric(
            "Quiz Average",
            f"{round(sum(_percent(q) for q in sq) / len(sq), 1)}%"
            if sq else "—"
        )

        z.metric(
            "Mind Power Games",
            len(sm)
        )

        w.metric(
            "Music Sessions",
            music_count
        )

        if sq:

            qdf = pd.DataFrame(sq)

            qdf["Score (%)"] = qdf.apply(
                _percent,
                axis=1
            )

            st.dataframe(
                qdf[
                    [
                        "subject",
                        "topic",
                        "score",
                        "total",
                        "Score (%)",
                        "created_at"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

        if sv:

            st.caption(
                "Recent page visits. Visits indicate pages opened, "
                "not completed work."
            )

            st.dataframe(
                pd.DataFrame(sv)[
                    ["page_name", "visited_at"]
                ],
                use_container_width=True,
                hide_index=True
            )

        if selected_health.get("music_logs"):

            st.markdown(
                "**Health Power · Music Sessions**"
            )

            st.dataframe(
                pd.DataFrame(
                    selected_health["music_logs"]
                )[
                    [
                        "log_date",
                        "sound_type",
                        "duration_minutes",
                        "created_at"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

        if sm:

            st.markdown(
                "**Mind Power Game Records**"
            )

            mdf = pd.DataFrame(sm)

            show_cols = [
                x for x in [
                    "game",
                    "score",
                    "accuracy",
                    "level_reached",
                    "played_at"
                ]
                if x in mdf.columns
            ]

            st.dataframe(
                mdf[show_cols],
                use_container_width=True,
                hide_index=True
            )

        # TEACHER AI REPORT

        if st.button(
            "Generate Teacher Summary for Selected Student",
            key="aac_teacher_ai_report"
        ):

            # Teacher-facing AI summary uses academic
            # and learning-activity data only.

            summary = _student_summary(
                selected,
                sq,
                sm,
                {},
                sv
            )

            st.session_state["aac_teacher_summary"] = (
                _generate_ai_report(
                    summary,
                    "English",
                    api_key
                )
            )

            try:

                supabase_client.table(
                    "ai_coach_reports"
                ).insert({

                    "user_id": int(selected["id"]),
                    "generated_by": int(user["id"]),

                    "report_type": "teacher_student_summary",
                    "language": "English",

                    "report_content": st.session_state[
                        "aac_teacher_summary"
                    ],

                    "created_at": datetime.now().isoformat(
                        timespec="seconds"
                    )

                }).execute()

            except Exception as exc:

                st.warning(
                    f"Teacher summary could not be saved to cloud: {type(exc).__name__}"
                )

        if st.session_state.get("aac_teacher_summary"):
            st.markdown(
                st.session_state["aac_teacher_summary"]
            )

    else:

        st.info(
            "No student accounts have been registered yet."
        )


# ==============================================================
# MAIN RENDER FUNCTION
# ==============================================================

def render_ai_advanced_coach(
    st,
    user: dict,
    app_db_path: str,
    supabase_client=None,
    *args,
    **kwargs
):
    """Render the student personal coach or teacher class overview."""

    st.markdown(
        """
        <style>

        .aac-hero {
            padding: 25px 28px;
            border-radius: 20px;
            margin-bottom: 18px;

            background:
                radial-gradient(
                    circle at 88% 10%,
                    rgba(196,181,253,.25),
                    transparent 32%
                ),
                linear-gradient(
                    115deg,
                    #0B0B22,
                    #24205B 58%,
                    #4F46E5
                );

            border: 1px solid rgba(124,58,237,.42);

            box-shadow:
                0 12px 30px rgba(0,0,0,.18);
        }

        .aac-kicker {
            color: #C4B5FD;
            font-size: 11px;
            font-weight: 800;
            letter-spacing: 2px;
        }

        .aac-hero h1 {
            color: #f3f8ff;
            font-size: 30px;
            margin: 7px 0;
        }

        .aac-hero p {
            color: #c8d9ed;
            margin: 0;
        }

        </style>
        """,
        unsafe_allow_html=True
    )

    try:

        api_key = st.secrets.get(
            "GEMINI_API_KEY",
            os.getenv("GEMINI_API_KEY")
        )

    except Exception:

        api_key = os.getenv(
            "GEMINI_API_KEY"
        )

    if str(user.get("role", "")).lower() == "teacher":

        _render_teacher(
            st,
            user,
            supabase_client,
            api_key
        )

    else:

        _render_student(
            st,
            user,
            supabase_client,
            api_key
        )
