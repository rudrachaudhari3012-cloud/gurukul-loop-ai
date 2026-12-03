"""Role-checked school examination marks module. Quiz scores remain in app.py tables."""
import sqlite3
from datetime import datetime
import pandas as pd

def _db(path):
    con=sqlite3.connect(path, timeout=20)
    con.row_factory=sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("""CREATE TABLE IF NOT EXISTS school_exam_marks(
      id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER NOT NULL,
      exam_name TEXT NOT NULL, subject TEXT NOT NULL, marks REAL NOT NULL,
      total_marks REAL NOT NULL, remarks TEXT DEFAULT '', entered_by INTEGER NOT NULL,
      created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
      FOREIGN KEY(student_id) REFERENCES users(id))""")
    con.execute("""CREATE TABLE IF NOT EXISTS school_marks_audit(
      id INTEGER PRIMARY KEY AUTOINCREMENT, mark_id INTEGER NOT NULL,
      action TEXT NOT NULL, editor_id INTEGER NOT NULL, old_values TEXT,
      new_values TEXT NOT NULL, created_at TEXT NOT NULL)""")
    con.commit()
    return con


def get_student_marks(db_path, student_id):
    """Return a student's school examination marks; never exposes write operations."""
    con = _db(db_path)
    try:
        rows = con.execute(
            "SELECT id,student_id,exam_name,subject,marks,total_marks,remarks,created_at,updated_at "
            "FROM school_exam_marks WHERE student_id=? ORDER BY updated_at DESC, id DESC",
            (int(student_id),),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        con.close()


def summarize_student_marks(db_path, student_id):
    """Calculate weighted subject percentages from editor-entered school marks."""
    rows = get_student_marks(db_path, student_id)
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


def render_school_marks(st, user, db_path):
    role=user.get("role")
    if role not in ("Student","Teacher","Editor"):
        st.error("આ account ને marks access નથી."); return
    con=_db(db_path)
    try:
        st.markdown("## 🏫 School Examination Marks")
        if role=="Editor":
            st.caption("Editor access · School marks can be entered and edited here.")
            students=con.execute("SELECT id,full_name,username,grade FROM users WHERE role='Student' ORDER BY full_name").fetchall()
            if not students:
                st.info("હજુ કોઈ student account નથી."); return
            labels={f"{r['full_name']} · {r['grade']} · ID {r['id']}":r['id'] for r in students}
            st.markdown("### Student Profile Management")
            profile_pick = st.selectbox("Choose student profile", list(labels), key="editor_profile_pick")
            profile_id = labels[profile_pick]
            profile_row = con.execute("SELECT full_name,grade FROM users WHERE id=? AND role='Student'", (profile_id,)).fetchone()
            with st.form("editor_student_profile_form"):
                new_name = st.text_input("Student full name", value=profile_row['full_name'])
                grade_options = [f"Class {n}" for n in range(6, 13)]
                current_grade = profile_row['grade'] if profile_row['grade'] in grade_options else "Class 9"
                new_grade = st.selectbox("Student class", grade_options, index=grade_options.index(current_grade))
                update_profile = st.form_submit_button("Update student profile")
            if update_profile:
                if not new_name.strip(): st.error("Student name જરૂરી છે.")
                else:
                    con.execute("UPDATE users SET full_name=?,grade=? WHERE id=? AND role='Student'", (new_name.strip(), new_grade, profile_id)); con.commit()
                    st.success("Student profile updated."); st.rerun()
            st.divider()
            st.markdown("### School Examination Marks Entry")
            with st.form("school_marks_entry"):
                selected=st.selectbox("Student",list(labels))
                exam=st.text_input("Exam name",placeholder="Unit Test 1 / Semester Exam")
                subject=st.text_input("Subject")
                total=st.number_input("Total marks",min_value=1.0,max_value=1000.0,value=100.0)
                marks=st.number_input("Marks obtained",min_value=0.0,max_value=1000.0,value=0.0)
                remarks=st.text_input("Remarks (optional)")
                save=st.form_submit_button("Save school marks",type="primary")
            if save:
                if not exam.strip() or not subject.strip(): st.error("Exam અને subject જરૂરી છે.")
                elif marks>total: st.error("Obtained marks total marks કરતાં વધારે ન હોઈ શકે.")
                else:
                    now=datetime.now().isoformat(timespec="seconds")
                    sid=labels[selected]
                    cur=con.execute("INSERT INTO school_exam_marks(student_id,exam_name,subject,marks,total_marks,remarks,entered_by,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",(sid,exam.strip(),subject.strip(),marks,total,remarks,user['id'],now,now))
                    con.execute("INSERT INTO school_marks_audit(mark_id,action,editor_id,old_values,new_values,created_at) VALUES(?,?,?,?,?,?)",(cur.lastrowid,"CREATE",user['id'],"",f"{exam}|{subject}|{marks}/{total}|{remarks}",now)); con.commit()
                    st.success("Marks saved."); st.rerun()
            # Edit only marks entered into the school marks table.
            rows=con.execute("SELECT m.*,u.full_name,u.grade FROM school_exam_marks m JOIN users u ON u.id=m.student_id ORDER BY m.updated_at DESC").fetchall()
            if rows:
                options={f"{r['full_name']} · {r['exam_name']} · {r['subject']} · {r['marks']}/{r['total_marks']} · #{r['id']}":r for r in rows}
                pick=st.selectbox("Select an existing entry to edit",list(options),key="school_marks_edit_pick")
                row=options[pick]
                with st.form("school_marks_edit_form"):
                    e=st.text_input("Exam",row['exam_name']); s=st.text_input("Subject",row['subject'])
                    t=st.number_input("Total",min_value=1.0,max_value=1000.0,value=float(row['total_marks']))
                    m=st.number_input("Obtained",min_value=0.0,max_value=1000.0,value=float(row['marks']))
                    rm=st.text_input("Remarks",row['remarks'] or "")
                    upd=st.form_submit_button("Update marks")
                if upd:
                    if m>t or not e.strip() or not s.strip(): st.error("Marks/fields ચકાસો.")
                    else:
                        now=datetime.now().isoformat(timespec="seconds")
                        old=f"{row['exam_name']}|{row['subject']}|{row['marks']}/{row['total_marks']}|{row['remarks']}"
                        new=f"{e}|{s}|{m}/{t}|{rm}"
                        con.execute("UPDATE school_exam_marks SET exam_name=?,subject=?,marks=?,total_marks=?,remarks=?,updated_at=? WHERE id=?",(e,s,m,t,rm,now,row['id']))
                        con.execute("INSERT INTO school_marks_audit(mark_id,action,editor_id,old_values,new_values,created_at) VALUES(?,?,?,?,?,?)",(row['id'],"UPDATE",user['id'],old,new,now)); con.commit()
                        st.success("Marks updated."); st.rerun()
            if rows: st.dataframe(pd.DataFrame([dict(r) for r in rows])[['full_name','grade','exam_name','subject','marks','total_marks','updated_at']],use_container_width=True,hide_index=True)
        else:
            if role=="Student":
                rows=con.execute("SELECT exam_name,subject,marks,total_marks,remarks,updated_at FROM school_exam_marks WHERE student_id=? ORDER BY updated_at DESC",(user['id'],)).fetchall()
            else:
                rows=con.execute("SELECT m.exam_name,m.subject,m.marks,m.total_marks,m.remarks,m.updated_at,u.full_name,u.grade FROM school_exam_marks m JOIN users u ON u.id=m.student_id ORDER BY m.updated_at DESC").fetchall()
            if rows: st.dataframe(pd.DataFrame([dict(r) for r in rows]),use_container_width=True,hide_index=True)
            else: st.info("હજુ school exam marks દાખલ થયા નથી.")
            if role=="Student": st.caption("આ marks ફક્ત જોઈ શકાય છે. Student account માં edit કરવાની સુવિધા નથી.")
    finally: con.close()
