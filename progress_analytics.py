from datetime import datetime, timezone
import pandas as pd
import streamlit as st


def render_progress_analytics(st, user, supabase):
    st.title("📈 Progress Analytics")

    role = str(user.get("role", "")).lower().strip()
    current_user_id = int(user["id"])

    if role not in ("editor", "teacher", "student"):
        st.error("You do not have permission to access Progress Analytics.")
        return

    # Fetch student list for Editor and Teacher
    try:
        users = (
            supabase.table("users")
            .select("id, username, full_name, role")
            .execute()
            .data or []
        )

        students = [
            u for u in users
            if str(u.get("role", "")).lower() == "student"
        ]

    except Exception as e:
        st.error(f"Could not load students: {e}")
        return

    # Fetch saved progress
    try:
        if role == "student":
            records = (
                supabase.table("progress_analytics")
                .select("*")
                .eq("student_id", current_user_id)
                .execute()
                .data or []
            )
        else:
            records = (
                supabase.table("progress_analytics")
                .select("*")
                .order("updated_at", desc=True)
                .execute()
                .data or []
            )

    except Exception as e:
        st.error(f"Could not load saved progress: {e}")
        return

    student_map = {
        int(s["id"]): s for s in students
    }

    # ==========================================
    # EDITOR: ADD / UPDATE PROGRESS
    # ==========================================

    if role == "editor":

        st.subheader("✏️ Editor – Manage Student Progress")

        if not students:
            st.warning("No student accounts found.")
            return

        selected_student = st.selectbox(
            "Select Student",
            students,
            format_func=lambda s: (
                f'{s.get("full_name") or s.get("username")} '
                f'({s.get("username")})'
            ),
            key="progress_editor_student"
        )

        student_id = int(selected_student["id"])

        existing = next(
            (
                r for r in records
                if int(r["student_id"]) == student_id
            ),
            {}
        )

        with st.form("editor_progress_form"):

            st.markdown("### Enter Student Performance")

            quiz_score = st.number_input(
                "Quiz Score (%)",
                min_value=0,
                max_value=100,
                value=int(existing.get("quiz_score", 0))
            )

            attendance = st.number_input(
                "Attendance (%)",
                min_value=0,
                max_value=100,
                value=int(existing.get("attendance", 0))
            )

            homework = st.number_input(
                "Homework Completion (%)",
                min_value=0,
                max_value=100,
                value=int(existing.get("homework", 0))
            )

            discipline = st.number_input(
                "Discipline Score (%)",
                min_value=0,
                max_value=100,
                value=int(existing.get("discipline", 0))
            )

            submitted = st.form_submit_button(
                "💾 Save Student Progress",
                use_container_width=True
            )

        if submitted:

            overall = (
                quiz_score + attendance + homework + discipline
            ) / 4

            payload = {
                "student_id": student_id,
                "quiz_score": quiz_score,
                "attendance": attendance,
                "homework": homework,
                "discipline": discipline,
                "overall_progress": round(overall, 2),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }

            try:
                supabase.table("progress_analytics").upsert(
                    payload,
                    on_conflict="student_id"
                ).execute()

                st.success("Student progress saved successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Could not save progress: {e}")

    # ==========================================
    # STUDENT / TEACHER: VIEW ONLY
    # ==========================================

    st.divider()
    st.subheader("📊 Student Performance")

    if role == "student":

        # Student can see only their own record
        visible_records = records

    else:

        # Teacher can see all student records
        visible_records = records

    if not visible_records:
        st.info("No progress data has been added by the Editor yet.")
        return

    display_rows = []

    for record in visible_records:

        sid = int(record["student_id"])
        student = student_map.get(sid, {})

        display_rows.append({
            "Student": (
                student.get("full_name")
                or student.get("username")
                or f"Student {sid}"
            ),
            "Quiz": record.get("quiz_score", 0),
            "Attendance": record.get("attendance", 0),
            "Homework": record.get("homework", 0),
            "Discipline": record.get("discipline", 0),
            "Overall Progress": record.get("overall_progress", 0)
        })

    if role == "student":

        record = visible_records[0]

        progress = float(
            record.get("overall_progress") or 0
        )

        st.metric("🚀 Overall Progress", f"{progress:.1f}%")
        st.progress(min(100, max(0, int(progress))))

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Quiz", f'{record.get("quiz_score", 0)}%')
        c2.metric("Attendance", f'{record.get("attendance", 0)}%')
        c3.metric("Homework", f'{record.get("homework", 0)}%')
        c4.metric("Discipline", f'{record.get("discipline", 0)}%')

    else:

        df = pd.DataFrame(display_rows)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    # Chart for student and teacher
    chart_data = pd.DataFrame(
        {
            "Category": [
                "Quiz",
                "Attendance",
                "Homework",
                "Discipline"
            ],
            "Score": [
                visible_records[0].get("quiz_score", 0)
                if role == "student" else 0,
                visible_records[0].get("attendance", 0)
                if role == "student" else 0,
                visible_records[0].get("homework", 0)
                if role == "student" else 0,
                visible_records[0].get("discipline", 0)
                if role == "student" else 0
            ]
        }
    )

    if role == "student":
        st.subheader("📊 My Performance Chart")
        st.bar_chart(chart_data.set_index("Category"))

    else:
        st.subheader("📊 Class Progress Overview")
        st.bar_chart(
            pd.DataFrame(display_rows).set_index("Student")[
                ["Overall Progress"]
            ]
        )

    st.caption("Progress data is entered and managed only by the Editor.")
