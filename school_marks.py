
"""Supabase-backed school examination marks module."""
from datetime import datetime, timezone
import pandas as pd


def _data(response):
    return response.data or []


def get_student_marks(supabase, student_id):
    response = (
        supabase.table("school_exam_marks")
        .select("*")
        .eq("student_id", int(student_id))
        .order("updated_at", desc=True)
        .execute()
    )
    return _data(response)


def summarize_student_marks(supabase, student_id):
    rows = get_student_marks(supabase, student_id)
    grouped = {}

    for row in rows:
        subject = str(row.get("subject") or "Other").strip() or "Other"
        item = grouped.setdefault(subject, {
            "subject": subject,
            "marks": 0.0,
            "total": 0.0,
            "exams": 0,
            "latest": ""
        })
        item["marks"] += float(row.get("marks") or 0)
        item["total"] += float(row.get("total_marks") or 0)
        item["exams"] += 1
        item["latest"] = max(
            item["latest"],
            str(row.get("updated_at") or row.get("created_at") or "")
        )

    result = []
    for item in grouped.values():
        item["percentage"] = (
            round(100 * item["marks"] / item["total"], 1)
            if item["total"] else 0.0
        )
        result.append(item)

    return sorted(result, key=lambda x: x["subject"].casefold()), rows


def _audit(supabase, mark_id, action, editor_id,
           old_values, new_values):
    supabase.table("school_marks_audit").insert({
        "mark_id": int(mark_id),
        "action": action,
        "editor_id": int(editor_id),
        "old_values": old_values,
        "new_values": new_values,
        "created_at": datetime.now(timezone.utc).isoformat()
    }).execute()


def render_school_marks(st, user, supabase):
    role = user.get("role")

    if role not in ("Student", "Teacher", "Editor"):
        st.error("આ account ને marks access નથી.")
        return

    if supabase is None:
        st.error("Supabase connection ઉપલબ્ધ નથી.")
        return

    st.markdown("## 🏫 School Examination Marks")

    # ---------------- EDITOR ----------------
    if role == "Editor":
        st.caption("Editor access · School marks management")

        students = _data(
            supabase.table("users")
            .select("id,full_name,username,grade")
            .eq("role", "Student")
            .order("full_name")
            .execute()
        )

        if not students:
            st.info("હજુ કોઈ student account નથી.")
            return

        labels = {
            f"{r['full_name']} · {r.get('grade') or ''} · ID {r['id']}": r["id"]
            for r in students
        }

        st.markdown("### Student Profile Management")
        profile_pick = st.selectbox(
            "Choose student profile", list(labels),
            key="editor_profile_pick"
        )
        profile_id = labels[profile_pick]

        profile_row = next(
            (r for r in students if int(r["id"]) == int(profile_id)),
            None
        )

        if profile_row:
            with st.form("editor_student_profile_form"):
                new_name = st.text_input(
                    "Student full name",
                    value=profile_row.get("full_name") or ""
                )
                grade_options = [f"Class {n}" for n in range(6, 13)]
                current_grade = profile_row.get("grade")
                if current_grade not in grade_options:
                    current_grade = "Class 9"

                new_grade = st.selectbox(
                    "Student class",
                    grade_options,
                    index=grade_options.index(current_grade)
                )
                update_profile = st.form_submit_button(
                    "Update student profile"
                )

            if update_profile:
                if not new_name.strip():
                    st.error("Student name જરૂરી છે.")
                else:
                    supabase.table("users").update({
                        "full_name": new_name.strip(),
                        "grade": new_grade
                    }).eq("id", int(profile_id)).eq(
                        "role", "Student"
                    ).execute()

                    st.success("Student profile updated.")
                    st.rerun()

        st.divider()
        st.markdown("### School Examination Marks Entry")

        with st.form("school_marks_entry"):
            selected = st.selectbox("Student", list(labels))
            exam = st.text_input(
                "Exam name",
                placeholder="Unit Test 1 / Semester Exam"
            )
            subject = st.text_input("Subject")
            total = st.number_input(
                "Total marks", min_value=1.0,
                max_value=1000.0, value=100.0
            )
            marks = st.number_input(
                "Marks obtained", min_value=0.0,
                max_value=1000.0, value=0.0
            )
            remarks = st.text_input("Remarks (optional)")
            save = st.form_submit_button(
                "Save school marks", type="primary"
            )

        if save:
            if not exam.strip() or not subject.strip():
                st.error("Exam અને subject જરૂરી છે.")
            elif marks > total:
                st.error("Obtained marks total marks કરતાં વધારે ન હોઈ શકે.")
            else:
                now = datetime.now(timezone.utc).isoformat()
                sid = int(labels[selected])

                response = supabase.table(
                    "school_exam_marks"
                ).insert({
                    "student_id": sid,
                    "exam_name": exam.strip(),
                    "subject": subject.strip(),
                    "marks": marks,
                    "total_marks": total,
                    "remarks": remarks,
                    "entered_by": int(user["id"]),
                    "created_at": now,
                    "updated_at": now
                }).execute()

                inserted = _data(response)
                if inserted:
                    mark_id = inserted[0]["id"]
                    _audit(
                        supabase, mark_id, "CREATE", user["id"],
                        "",
                        f"{exam}|{subject}|{marks}/{total}|{remarks}"
                    )
                    st.success("Marks saved.")
                    st.rerun()
                else:
                    st.error("Marks save થઈ શક્યા નથી.")

        # Existing entries
        st.markdown("### Edit Existing Marks")

        rows = _data(
            supabase.table("school_exam_marks")
            .select("*")
            .order("updated_at", desc=True)
            .execute()
        )

        student_names = {
            int(r["id"]): r["full_name"] for r in students
        }
        student_grades = {
            int(r["id"]): r.get("grade") or "" for r in students
        }

        if rows:
            options = {
                (
                    f"{student_names.get(int(r['student_id']), 'Student')} · "
                    f"{r['exam_name']} · {r['subject']} · "
                    f"{r['marks']}/{r['total_marks']} · #{r['id']}"
                ): r
                for r in rows
            }

            pick = st.selectbox(
                "Select an existing entry to edit",
                list(options),
                key="school_marks_edit_pick"
            )
            row = options[pick]

            with st.form("school_marks_edit_form"):
                e = st.text_input("Exam", row["exam_name"])
                s = st.text_input("Subject", row["subject"])
                t = st.number_input(
                    "Total", min_value=1.0, max_value=1000.0,
                    value=float(row["total_marks"])
                )
                m = st.number_input(
                    "Obtained", min_value=0.0, max_value=1000.0,
                    value=float(row["marks"])
                )
                rm = st.text_input("Remarks", row.get("remarks") or "")
                upd = st.form_submit_button("Update marks")

            if upd:
                if m > t or not e.strip() or not s.strip():
                    st.error("Marks/fields ચકાસો.")
                else:
                    now = datetime.now(timezone.utc).isoformat()
                    old = (
                        f"{row['exam_name']}|{row['subject']}|"
                        f"{row['marks']}/{row['total_marks']}|"
                        f"{row.get('remarks') or ''}"
                    )
                    new = f"{e}|{s}|{m}/{t}|{rm}"

                    supabase.table("school_exam_marks").update({
                        "exam_name": e.strip(),
                        "subject": s.strip(),
                        "marks": m,
                        "total_marks": t,
                        "remarks": rm,
                        "updated_at": now
                    }).eq("id", int(row["id"])).execute()

                    _audit(
                        supabase, row["id"], "UPDATE",
                        user["id"], old, new
                    )
                    st.success("Marks updated.")
                    st.rerun()

            display_rows = []
            for r in rows:
                item = dict(r)
                item["full_name"] = student_names.get(
                    int(r["student_id"]), "Unknown"
                )
                item["grade"] = student_grades.get(
                    int(r["student_id"]), ""
                )
                display_rows.append(item)

            st.dataframe(
                pd.DataFrame(display_rows)[[
                    "full_name", "grade", "exam_name", "subject",
                    "marks", "total_marks", "updated_at"
                ]],
                use_container_width=True,
                hide_index=True
            )

    # ---------------- STUDENT / TEACHER ----------------
    else:
        if role == "Student":
            rows = _data(
                supabase.table("school_exam_marks")
                .select(
                    "exam_name,subject,marks,total_marks,remarks,updated_at"
                )
                .eq("student_id", int(user["id"]))
                .order("updated_at", desc=True)
                .execute()
            )
        else:
            rows = _data(
                supabase.table("school_exam_marks")
                .select("*")
                .order("updated_at", desc=True)
                .execute()
            )

            if rows:
                student_ids = list({
                    int(r["student_id"]) for r in rows
                })
                users = _data(
                    supabase.table("users")
                    .select("id,full_name,grade")
                    .in_("id", student_ids)
                    .execute()
                )
                user_map = {
                    int(u["id"]): u for u in users
                }
                for r in rows:
                    student = user_map.get(int(r["student_id"]), {})
                    r["full_name"] = student.get("full_name", "")
                    r["grade"] = student.get("grade", "")

        if rows:
            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("હજુ school exam marks દાખલ થયા નથી.")

        if role == "Student":
            st.caption(
                "આ marks ફક્ત જોઈ શકાય છે. "
                "Student account માં edit કરવાની સુવિધા નથી."
            )
