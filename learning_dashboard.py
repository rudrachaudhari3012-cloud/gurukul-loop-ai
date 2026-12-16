# ============================================================
# AB SCHOOL LOOP AI — LEARNING DASHBOARD
# School Marks integrated | Learning Portfolio
# ============================================================

from datetime import datetime
import pandas as pd
import streamlit as st
from school_marks import summarize_student_marks


BG = "#F8F7FF"
CARD = "#FFFFFF"
CYAN = "#4F46E5"
MINT = "#14B8A6"
PURPLE = "#7C3AED"
GOLD = "#F59E0B"


def _date_label(value):
    if not value:
        return "Date not available"
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).strftime("%d %b %Y")
    except Exception:
        return str(value)[:10]


def _render_academic_overview(user, supabase_client):
    """Read-only academic view sourced from School Marks in Supabase."""
    st.markdown('<div class="section-title">🏫 School Marks & Academic Overview</div>', unsafe_allow_html=True)

    if not user or not user.get("id"):
        st.warning("Please sign in to view your learning dashboard.")
        return

    role = str(user.get("role", "")).strip().lower()
    if role != "student":
        st.info("Student academic performance is shown in the student's own account. Teachers and Editors can manage marks in the School Marks section.")
        return

    if supabase_client is None:
        st.error("Supabase connection is required to load your school marks.")
        return

    try:
        subject_rows, exam_rows = summarize_student_marks(supabase_client, int(user["id"]))
    except Exception as exc:
        st.error(f"Could not load School Marks from Supabase ({type(exc).__name__}).")
        return

    if not exam_rows:
        st.info("Your school marks have not been entered yet. Once your Editor adds marks in School Marks, your academic dashboard will update automatically.")
        return

    total_marks = sum(float(r.get("marks") or 0) for r in exam_rows)
    total_possible = sum(float(r.get("total_marks") or 0) for r in exam_rows)
    overall = (100 * total_marks / total_possible) if total_possible else 0
    subjects_count = len(subject_rows)
    exams_count = len(exam_rows)
    best_subject = max(subject_rows, key=lambda x: x.get("percentage", 0)) if subject_rows else None
    focus_subject = min(subject_rows, key=lambda x: x.get("percentage", 0)) if subject_rows else None

    a, b, c, d = st.columns(4)
    a.metric("Overall Marks", f"{overall:.1f}%")
    b.metric("Exams Recorded", exams_count)
    c.metric("Subjects", subjects_count)
    d.metric("Total Marks", f"{total_marks:g}/{total_possible:g}")

    if best_subject or focus_subject:
        left, right = st.columns(2)
        with left:
            if best_subject:
                st.success(f"⭐ Strongest subject: **{best_subject['subject']}** · {best_subject['percentage']:.1f}%")
        with right:
            if focus_subject:
                st.info(f"📌 Revision opportunity: **{focus_subject['subject']}** · {focus_subject['percentage']:.1f}%")

    st.markdown("### 📊 Subject-wise Performance")
    if subject_rows:
        chart_df = pd.DataFrame([
            {"Subject": row["subject"], "Percentage": float(row["percentage"])}
            for row in subject_rows
        ]).set_index("Subject")
        st.bar_chart(chart_df, use_container_width=True)
        display_df = pd.DataFrame([
            {
                "Subject": row["subject"],
                "Marks Obtained": round(row["marks"], 2),
                "Total Marks": round(row["total"], 2),
                "Exams": row["exams"],
                "Average": f"{row['percentage']:.1f}%"
            }
            for row in subject_rows
        ])
        st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("### 🗓️ Recent Examination History")
    recent = sorted(
        exam_rows,
        key=lambda row: str(row.get("updated_at") or row.get("created_at") or ""),
        reverse=True
    )
    for row in recent[:8]:
        marks = float(row.get("marks") or 0)
        total = float(row.get("total_marks") or 0)
        pct = (100 * marks / total) if total else 0
        with st.container(border=True):
            col1, col2, col3 = st.columns([2, 2, 1])
            col1.markdown(f"**{row.get('exam_name') or 'School Exam'}**")
            col1.caption(_date_label(row.get("updated_at") or row.get("created_at")))
            col2.write(str(row.get("subject") or "Subject"))
            col2.caption(f"{marks:g} / {total:g} marks")
            col3.metric("Score", f"{pct:.1f}%")
            if row.get("remarks"):
                st.caption(f"Editor remark: {row['remarks']}")

    # Milestones are derived from actual saved marks; no manual score entry.
    st.markdown("### 🏅 Academic Milestones")
    milestones = []
    if exams_count >= 1:
        milestones.append(("📝", "First exam recorded", "Your School Marks profile has started."))
    if exams_count >= 5:
        milestones.append(("📚", "Consistent exam record", f"{exams_count} exams are recorded."))
    if overall >= 85:
        milestones.append(("🌟", "Excellent overall result", f"Your recorded overall average is {overall:.1f}%."))
    if best_subject and best_subject["percentage"] >= 90:
        milestones.append(("🏆", f"{best_subject['subject']} strength", f"You have a {best_subject['percentage']:.1f}% recorded average in this subject."))
    if focus_subject and focus_subject["percentage"] < 50:
        milestones.append(("🎯", "Revision focus identified", f"{focus_subject['subject']} may benefit from extra revision."))
    if not milestones:
        milestones.append(("🌱", "Learning journey started", "Keep adding exam results to see more academic milestones."))
    for icon, title, description in milestones:
        st.markdown(f"{icon} **{title}** — {description}")


def _render_learning_portfolio():
    st.markdown('<div class="section-title">🏆 Learning Portfolio</div>', unsafe_allow_html=True)
    st.caption("Create a showcase of projects, skills and achievements from your learning journey.")

    defaults = {
        "portfolio_projects": [],
        "portfolio_skills": [],
        "portfolio_achievements": [],
    }
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default.copy()

    tab1, tab2, tab3, tab4 = st.tabs(["🚀 Projects", "🧠 Skills", "⭐ Achievements", "📖 My Showcase"])

    with tab1:
        with st.form("portfolio_project_form", clear_on_submit=True):
            name = st.text_input("Project name")
            description = st.text_area("What did you create or learn?")
            submitted = st.form_submit_button("Add project")
        if submitted:
            if name.strip():
                st.session_state.portfolio_projects.append({
                    "name": name.strip(), "description": description.strip(),
                    "date": datetime.now().strftime("%d %b %Y")
                })
                st.success("Project added to this session's portfolio.")
            else:
                st.warning("Enter a project name.")
        if st.session_state.portfolio_projects:
            for item in reversed(st.session_state.portfolio_projects):
                st.markdown(f"**{item['name']}** · {item['date']}")
                if item.get("description"):
                    st.write(item["description"])
        else:
            st.caption("Your completed projects will appear here.")

    with tab2:
        with st.form("portfolio_skill_form", clear_on_submit=True):
            skill = st.text_input("Skill name")
            level = st.selectbox("Current level", ["Beginner", "Developing", "Confident", "Advanced"])
            submitted = st.form_submit_button("Add skill")
        if submitted:
            if skill.strip():
                st.session_state.portfolio_skills.append({
                    "name": skill.strip(), "level": level,
                    "date": datetime.now().strftime("%d %b %Y")
                })
                st.success("Skill added to this session's portfolio.")
            else:
                st.warning("Enter a skill name.")
        if st.session_state.portfolio_skills:
            st.dataframe(pd.DataFrame(st.session_state.portfolio_skills), use_container_width=True, hide_index=True)
        else:
            st.caption("Your learned skills will appear here.")

    with tab3:
        with st.form("portfolio_achievement_form", clear_on_submit=True):
            achievement = st.text_input("Achievement or concept")
            note = st.text_area("What did you understand or achieve?")
            submitted = st.form_submit_button("Add achievement")
        if submitted:
            if achievement.strip():
                st.session_state.portfolio_achievements.append({
                    "name": achievement.strip(), "note": note.strip(),
                    "date": datetime.now().strftime("%d %b %Y")
                })
                st.success("Achievement added to this session's portfolio.")
            else:
                st.warning("Enter an achievement.")
        if st.session_state.portfolio_achievements:
            for item in reversed(st.session_state.portfolio_achievements):
                st.markdown(f"**⭐ {item['name']}** · {item['date']}")
                if item.get("note"):
                    st.caption(item["note"])
        else:
            st.caption("Your achievements will appear here.")

    with tab4:
        total_items = sum(len(st.session_state[k]) for k in defaults)
        x, y, z = st.columns(3)
        x.metric("Projects", len(st.session_state.portfolio_projects))
        y.metric("Skills", len(st.session_state.portfolio_skills))
        z.metric("Achievements", len(st.session_state.portfolio_achievements))
        st.caption(f"{total_items} portfolio entries added in this session.")


def show_learning_dashboard(user, supabase_client):
    """Main Learning Dashboard. Academic scores are read only from School Marks."""
    st.markdown("""
    <style>
    .learning-hero {
        background:
            radial-gradient(circle at 88% 18%, rgba(124,58,237,.13), transparent 34%),
            radial-gradient(circle at 8% 92%, rgba(20,184,166,.10), transparent 32%),
            linear-gradient(115deg, #F1EDFF 0%, #FFFFFF 52%, #F3EEFF 100%);
        padding:32px 28px;
        border-radius:22px;
        border:1px solid #E7E0FA;
        box-shadow:0 10px 30px rgba(79,70,229,.08);
        margin-bottom:22px;
    }
    .learning-hero h1 {
        color:#17133B;
        font-size:36px;
        font-weight:850;
        margin:0 0 6px 0;
    }
    .learning-hero p {
        color:#625B82;
        font-size:14px;
    }
    .eyebrow {
        color:#6D28D9;
        font-size:11px;
        letter-spacing:2px;
        font-weight:800;
    }
    .section-title { color:#0F0F2D; font-size:23px; font-weight:800; margin:22px 0 14px; }
    </style>
    <div class="learning-hero">
      <div class="eyebrow">AB SCHOOL LOOP AI · LEARNING INTELLIGENCE</div>
      <h1>🎓 Learning Dashboard</h1>
      <p>School performance · Learning portfolio · Academic growth</p>
      <strong>Learn • Apply • Improve • Achieve</strong>
    </div>
    """, unsafe_allow_html=True)

    _render_academic_overview(user, supabase_client)
    st.divider()
    _render_learning_portfolio()
    st.markdown("""
    <div style="text-align:center;padding:22px;color:#4F46E5;border-top:1px solid #ECEAF8;margin-top:28px;">
      <strong>∞ AB SCHOOL LOOP AI</strong><br>
      <span style="color:#77758F;">Learn • Grow • Thrive</span>
    </div>
    """, unsafe_allow_html=True)
