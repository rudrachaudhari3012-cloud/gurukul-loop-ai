"""Role-checked school examination marks module backed by Supabase Cloud."""
from datetime import datetime
import pandas as pd

def _rows(client, table, filters=None, order_by="updated_at", limit=5000, columns="*"):
    if client is None:
        raise RuntimeError("Supabase client is required for school marks.")
    query = client.table(table).select(columns)
    for key, value in (filters or {}).items():
        query = query.eq(key, value)
    if order_by:
        query = query.order(order_by, desc=True)
    return query.limit(limit).execute().data or []

def get_student_marks(supabase_client, student_id):
    return _rows(supabase_client, "school_exam_marks", {"student_id": int(student_id)}, "updated_at")

def summarize_student_marks(supabase_client, student_id):
    rows = get_student_marks(supabase_client, student_id)
    grouped = {}
    for row in rows:
        subject = str(row.get("subject") or "Other").strip() or "Other"
        item = grouped.setdefault(subject, {"subject": subject, "marks": 0.0, "total": 0.0, "exams": 0, "latest": ""})
        item["marks"] += float(row.get("marks") or 0)
        item["total"] += float(row.get("total_marks") or 0)
        item["exams"] += 1
        item["latest"] = max(item["latest"], str(row.get("updated_at") or row.get("created_at") or ""))
    result = []
    for item in grouped.values():
        item["percentage"] = round(100 * item["marks"] / item["total"], 1) if item["total"] else 0.0
        result.append(item)
    return sorted(result, key=lambda x: x["subject"].casefold()), rows

def render_school_marks(st, user, supabase_client):
    role = user.get("role")
    if role not in ("Student", "Teacher", "Editor"):
        st.error("આ account ને marks access નથી.")
        return
    if supabase_client is None:
        st.error("Supabase connection is required for School Marks.")
        return
    st.markdown("## 🏫 School Examination Marks")
    try:
        if role == "Editor":
            st.caption("Editor access · School marks can be entered and edited here.")
            students = _rows(supabase_client, "users", {"role": "Student"}, "full_name", columns="id,username,full_name,role,grade,created_at")
            students = sorted(students, key=lambda x: str(x.get("full_name", "")).casefold())
            if not students:
                st.info("હજુ કોઈ student account નથી.")
                return
            labels = {f"{r['full_name']} · {r.get('grade') or '—'} · ID {r['id']}": r for r in students}
            st.markdown("### Student Profile Management")
            profile_pick = st.selectbox("Choose student profile", list(labels), key="editor_profile_pick")
            profile = labels[profile_pick]
            with st.form("editor_student_profile_form"):
                new_name = st.text_input("Student full name", value=profile.get("full_name", ""))
                grade_options = [f"Class {n}" for n in range(6, 13)]
                current_grade = profile.get("grade") if profile.get("grade") in grade_options else "Class 9"
                new_grade = st.selectbox("Student class", grade_options, index=grade_options.index(current_grade))
                update_profile = st.form_submit_button("Update student profile")
            if update_profile:
                if not new_name.strip():
                    st.error("Student name જરૂરી છે.")
                else:
                    supabase_client.table("users").update({"full_name": new_name.strip(), "grade": new_grade}).eq("id", profile["id"]).eq("role", "Student").execute()
                    st.success("Student profile updated.")
                    st.rerun()
            st.divider()
            st.markdown("### School Examination Marks Entry")
            with st.form("school_marks_entry"):
                selected = st.selectbox("Student", list(labels))
                exam = st.text_input("Exam name", placeholder="Unit Test 1 / Semester Exam")
                subject = st.text_input("Subject")
                total = st.number_input("Total marks", min_value=1.0, max_value=1000.0, value=100.0)
                marks = st.number_input("Marks obtained", min_value=0.0, max_value=1000.0, value=0.0)
                remarks = st.text_input("Remarks (optional)")
                save = st.form_submit_button("Save school marks", type="primary")
            if save:
                if not exam.strip() or not subject.strip():
                    st.error("Exam અને subject જરૂરી છે.")
                elif marks > total:
                    st.error("Obtained marks total marks કરતાં વધારે ન હોઈ શકે.")
                else:
                    now = datetime.now().isoformat(timespec="seconds")
                    sid = int(labels[selected]["id"])
                    inserted = supabase_client.table("school_exam_marks").insert({
                        "student_id": sid, "exam_name": exam.strip(), "subject": subject.strip(),
                        "marks": float(marks), "total_marks": float(total), "remarks": remarks,
                        "entered_by": int(user["id"]), "created_at": now, "updated_at": now,
                    }).execute().data or []
                    mark_id = inserted[0]["id"] if inserted else None
                    supabase_client.table("school_marks_audit").insert({
                        "mark_id": mark_id, "action": "CREATE", "editor_id": int(user["id"]),
                        "old_values": "", "new_values": f"{exam}|{subject}|{marks}/{total}|{remarks}", "created_at": now,
                    }).execute()
                    st.success("Marks saved in Supabase.")
                    st.rerun()
            all_marks = _rows(supabase_client, "school_exam_marks", order_by="updated_at")
            users_by_id = {int(x["id"]): x for x in students}
            enriched = []
            for row in all_marks:
                profile_data = users_by_id.get(int(row.get("student_id", -1)), {})
                enriched.append({**row, "full_name": profile_data.get("full_name", ""), "grade": profile_data.get("grade", "")})
            if enriched:
                options = {f"{r['full_name']} · {r['exam_name']} · {r['subject']} · {r['marks']}/{r['total_marks']} · #{r['id']}": r for r in enriched}
                pick = st.selectbox("Select an existing entry to edit", list(options), key="school_marks_edit_pick")
                row = options[pick]
                with st.form("school_marks_edit_form"):
                    e = st.text_input("Exam", row.get("exam_name", ""))
                    subj = st.text_input("Subject", row.get("subject", ""))
                    t = st.number_input("Total", min_value=1.0, max_value=1000.0, value=float(row.get("total_marks", 100)))
                    m = st.number_input("Obtained", min_value=0.0, max_value=1000.0, value=float(row.get("marks", 0)))
                    rm = st.text_input("Remarks", row.get("remarks") or "")
                    upd = st.form_submit_button("Update marks")
                if upd:
                    if m > t or not e.strip() or not subj.strip():
                        st.error("Marks/fields ચકાસો.")
                    else:
                        now = datetime.now().isoformat(timespec="seconds")
                        old = f"{row.get('exam_name')}|{row.get('subject')}|{row.get('marks')}/{row.get('total_marks')}|{row.get('remarks')}"
                        new = f"{e}|{subj}|{m}/{t}|{rm}"
                        supabase_client.table("school_exam_marks").update({"exam_name": e, "subject": subj, "marks": float(m), "total_marks": float(t), "remarks": rm, "updated_at": now}).eq("id", row["id"]).execute()
                        supabase_client.table("school_marks_audit").insert({"mark_id": row["id"], "action": "UPDATE", "editor_id": int(user["id"]), "old_values": old, "new_values": new, "created_at": now}).execute()
                        st.success("Marks updated in Supabase.")
                        st.rerun()
            if enriched:
                st.dataframe(pd.DataFrame(enriched)[["full_name", "grade", "exam_name", "subject", "marks", "total_marks", "updated_at"]], use_container_width=True, hide_index=True)
        else:
            if role == "Student":
                rows = _rows(supabase_client, "school_exam_marks", {"student_id": int(user["id"])}, "updated_at")
            else:
                rows = _rows(supabase_client, "school_exam_marks", order_by="updated_at")
                student_rows = _rows(supabase_client, "users", {"role": "Student"}, "full_name", columns="id,username,full_name,role,grade,created_at")
                users_by_id = {int(x["id"]): x for x in student_rows}
                for row in rows:
                    profile_data = users_by_id.get(int(row.get("student_id", -1)), {})
                    row["full_name"] = profile_data.get("full_name", "")
                    row["grade"] = profile_data.get("grade", "")
            if rows:
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            else:
                st.info("હજુ school exam marks દાખલ થયા નથી.")
            if role == "Student":
                st.caption("આ marks ફક્ત જોઈ શકાય છે. Student account માં edit કરવાની સુવિધા નથી.")
    except Exception as exc:
        st.error(f"School Marks cloud operation failed: {type(exc).__name__}")
