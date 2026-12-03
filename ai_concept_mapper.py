"""AI Concept Mapper + Notebook for AB SCHOOL LOOP AI.
Uses the existing Gemini API secret and existing NCERT chapter/topic helpers.
"""
import json, re
import streamlit as st
from google import genai

MODEL = "gemini-3.5-flash-lite"  # Current model specified by the Gemini API 404 response.

LANG_NAMES = {"English":"English", "ગુજરાતી":"Gujarati", "हिन्दी":"Hindi", "Gujarati":"Gujarati", "Hindi":"Hindi"}

def _get_api_key():
    """Read the Gemini key without caching a client across Streamlit reruns."""
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = ""
    if not key:
        import os
        key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("GEMINI_API_KEY Streamlit Secrets માં ઉમેરો.")
    return str(key).strip()


def _json_response(prompt, system):
    """
    Use a brand-new Gemini client for every request.
    This prevents a closed client from being reused after Streamlit reruns.
    """
    key = _get_api_key()
    try:
        model = str(st.secrets.get("GEMINI_MODEL", MODEL)).strip()
    except Exception:
        model = MODEL
    model = model or MODEL
    # Automatically replace the retired model if an old Streamlit Secret remains.
    if model == "gemini-2.5-flash":
        model = MODEL

    last_error = None
    for attempt in range(2):
        client = None
        try:
            client = genai.Client(api_key=key)
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config={
                    "system_instruction": system,
                    "temperature": 0.25,
                    "response_mime_type": "application/json",
                    "max_output_tokens": 16384,
                },
            )
            raw = (getattr(response, "text", None) or "").strip()
            if not raw:
                raise ValueError("Gemini તરફથી ખાલી જવાબ મળ્યો. ફરી પ્રયાસ કરો.")
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I).strip()
            # Recover JSON if the model adds a short sentence around it.
            if not raw.startswith("{"):
                first = raw.find("{")
                last = raw.rfind("}")
                if first >= 0 and last > first:
                    raw = raw[first:last + 1]
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("Gemini એ યોગ્ય JSON object આપ્યો નથી.")
            return data
        except Exception as exc:
            last_error = exc
            message = str(exc).lower()
            # A retry uses a completely new client, never the closed instance.
            if attempt == 0 and ("client has been closed" in message or "client is closed" in message):
                continue
            raise
        finally:
            if client is not None:
                try:
                    client.close()
                except Exception:
                    pass
    raise RuntimeError(f"Gemini request નિષ્ફળ ગઈ: {last_error}") from last_error


def make_concept_map(student_class, subject, chapter, language, topics, profile=None):
    system = "You are an expert school curriculum teacher. Return accurate, student-friendly JSON only. Never invent official syllabus claims."
    prompt = f"""Create a chapter concept map for {student_class}, {subject}, {chapter}.
Language: {LANG_NAMES.get(language, language)}. Topics supplied: {json.dumps(topics, ensure_ascii=False)}.
Student learning profile (use cautiously, do not label intelligence): {json.dumps(profile or {}, ensure_ascii=False)}.
Return JSON {{\"chapter_title\":str,\"overview\":str,\"nodes\":[{{\"id\":str,\"title\":str,\"explanation\":str,\"example\":str,\"formula\":str,\"prerequisite\":str,\"practice\":str,\"difficulty\":\"Foundation|Core|Advanced\"}}],\"connections\":[{{\"from\":str,\"to\":str,\"label\":str}}]}}.
Include all supplied topics, group logically, explain prerequisite relationships, 8-24 nodes according to chapter breadth. Preserve scientific terms and formulas accurately. Adapt explanation depth, examples and hints to profile; do not infer IQ or diagnosis. Use only curriculum-grounded content."""
    data = _json_response(prompt, system)
    if not isinstance(data.get("nodes"), list) or not data["nodes"]:
        raise ValueError("AI એ યોગ્ય concept map બનાવ્યો નથી. ફરી પ્રયાસ કરો.")
    data.setdefault("connections", [])
    if not isinstance(data["connections"], list):
        data["connections"] = []
    for node in data["nodes"]:
        if not isinstance(node, dict):
            continue
        for field in ("id", "title", "explanation", "example", "formula", "prerequisite", "practice", "difficulty"):
            node.setdefault(field, "")
    return data

def make_notebook(student_class, subject, chapter, language, topics, profile=None):
    system = "You are a careful textbook-aligned school teacher. Create original notes, not copied textbook passages. Return JSON only."
    prompt = f"""Create a complete, original student-friendly digital notebook for {student_class}, {subject}, chapter {chapter}.
Language: {LANG_NAMES.get(language, language)}. Cover every topic/subtopic in this list in order: {json.dumps(topics, ensure_ascii=False)}.
Learning profile: {json.dumps(profile or {}, ensure_ascii=False)}.
Return JSON {{\"title\":str,\"intro\":str,\"sections\":[{{\"topic\":str,\"explanation\":str,\"key_points\":[str],\"formula_or_terms\":[str],\"worked_example\":str,\"common_mistake\":str,\"quick_recall\":[str],\"practice_questions\":[str]}}],\"chapter_summary\":str,\"revision_checklist\":[str]}}.
Make notes comprehensive but clear; use original explanations, include equations only when relevant, no unsupported facts, and cover the full chapter topic list. Never claim exact NCERT wording."""
    data = _json_response(prompt, system)
    if not isinstance(data.get("sections"), list) or not data["sections"]:
        raise ValueError("Notebook યોગ્ય રીતે બની નથી. ફરી પ્રયાસ કરો.")
    for section in data["sections"]:
        if not isinstance(section, dict):
            continue
        for field in ("topic", "explanation", "worked_example", "common_mistake"):
            section.setdefault(field, "")
        for field in ("key_points", "formula_or_terms", "quick_recall", "practice_questions"):
            if not isinstance(section.get(field), list):
                section[field] = []
    if not isinstance(data.get("revision_checklist"), list):
        data["revision_checklist"] = []
    data.setdefault("chapter_summary", "")
    return data

def render_concept_mapper(st, user, chapter_fn, topic_fn, profile_fn=None, default_language="English", event_logger=None):
    st.markdown("## 🧠 AI Concept Mapper")
    st.caption("Class → Subject → Chapter → Language → Personalized Concept Map + Notebook")
    grade = user.get("grade") or "Class 9"
    if grade == "Not applicable":
        st.warning("Concept Mapper માટે વિદ્યાર્થીનું ધોરણ profile માં પસંદ હોવું જરૂરી છે.")
        return
    lang = default_language if default_language in ("English", "ગુજરાતી", "हिन्दी") else "English"
    st.caption(f"Learning language: {lang} · Set it from the website language selector.")
    board = st.selectbox("Curriculum / Board", ["GSEB / GCERT", "NCERT / CBSE"], key="cm_board")
    subjects_by_class = {
      "Class 6":["Mathematics","Science","Social Science","English","Gujarati","Hindi","Sanskrit"],
      "Class 7":["Mathematics","Science","Social Science","English","Gujarati","Hindi","Sanskrit"],
      "Class 8":["Mathematics","Science","Social Science","English","Gujarati","Hindi","Sanskrit"],
      "Class 9":["Mathematics","Science","Social Science","English","Gujarati","Hindi","Sanskrit"],
      "Class 10":["Mathematics","Science","Social Science","English","Gujarati","Hindi","Sanskrit"],
      "Class 11":["Physics","Chemistry","Mathematics","Biology","English","Gujarati","Accountancy","Economics","Statistics","Business Studies","Computer Science"],
      "Class 12":["Physics","Chemistry","Mathematics","Biology","English","Gujarati","Accountancy","Economics","Statistics","Business Studies","Computer Science"]}
    subjects = subjects_by_class.get(grade, [])
    if not subjects:
        st.warning("Choose a Class 6–12 student account to use the Concept Mapper.")
        return
    subject = st.selectbox("Choose subject", subjects, key="cm_subject")
    edition = "2026-27"
    if "GSEB" in board:
        st.caption("Curriculum reference: Gujarat State School Textbook Board. Confirm chapter titles with the current school textbook.")
        st.markdown("[Official Gujarat textbook portal](https://gsbstb.online/)")
    else:
        st.caption("Curriculum reference: NCERT. Confirm chapter titles with the current school textbook.")
        st.markdown("[Official NCERT textbook portal](https://ncert.nic.in/textbook.php)")
    if st.button("Load complete chapter list", type="primary", key="cm_load_chapters"):
        try:
            with st.spinner("Curriculum chapters loading..."):
                chapters = chapter_fn(grade, subject, edition=edition, board=board)
                if not isinstance(chapters, list):
                    chapters = []
                st.session_state["cm_chapters"] = [str(x) for x in chapters if str(x).strip()]
                st.session_state["cm_chapter_context"] = f"{grade}|{board}|{subject}|{edition}"
                st.session_state.pop("cm_topics", None)
                st.session_state.pop("cm_topic_context", None)
        except Exception as exc:
            st.session_state["cm_chapters"] = []
            st.error(f"Chapter list error: {exc}")
    chapters = st.session_state.get("cm_chapters", [])
    if st.session_state.get("cm_chapter_context") != f"{grade}|{board}|{subject}|{edition}":
        chapters = []
    if not chapters:
        st.info("પહેલા chapter list load કરો.")
        return
    chapter = st.selectbox("Choose chapter", chapters, key="cm_chapter")
    if st.button("Load chapter topics", key="cm_load_topics"):
        try:
            with st.spinner("Chapter topics loading..."):
                loaded_topics = topic_fn(grade, subject, chapter, edition=edition, board=board)
                if not isinstance(loaded_topics, list):
                    loaded_topics = []
                st.session_state["cm_topics"] = [str(x) for x in loaded_topics if str(x).strip()]
                st.session_state["cm_topic_context"] = f"{grade}|{board}|{subject}|{chapter}|{edition}"
        except Exception as exc:
            st.session_state["cm_topics"] = []
            st.error(f"Chapter topics error: {exc}")
    topics = st.session_state.get("cm_topics", [])
    if st.session_state.get("cm_topic_context") != f"{grade}|{board}|{subject}|{chapter}|{edition}":
        topics = []
    if not topics:
        st.info("Chapter પસંદ કર્યા પછી topics load કરો.")
        return
    st.markdown("**Chapter topics**")
    st.write(" · ".join(topics))
    try:
        profile = profile_fn(user.get("id")) if profile_fn else {}
        if not isinstance(profile, dict):
            profile = {}
    except Exception:
        profile = {}
    if st.button("✨ Generate my personalized concept map", type="primary", key="cm_generate"):
        try:
            with st.spinner("તમારા concepts map થઈ રહ્યા છે..."):
                st.session_state["cm_map_result"] = make_concept_map(grade, subject, chapter, lang, topics, profile)
                st.session_state["cm_map_key"] = f"{user.get('id')}|{grade}|{board}|{subject}|{chapter}|{lang}"
                if event_logger:
                    event_logger("concept_map_generated", subject, chapter, f"Language: {lang}; nodes: {len(st.session_state['cm_map_result'].get('nodes', []))}")
        except Exception as exc:
            st.error(f"Concept map error: {exc}")
    data = st.session_state.get("cm_map_result")
    key = f"{user.get('id')}|{grade}|{board}|{subject}|{chapter}|{lang}"
    if data and st.session_state.get("cm_map_key") == key:
        st.subheader(data.get("chapter_title", chapter))
        st.info(data.get("overview", ""))
        # Graphviz is native to Streamlit and creates an actual connected visual map.
        graph = ["digraph ConceptMap {", 'graph [bgcolor="transparent", rankdir=TB, nodesep="0.45", ranksep="0.65"];', 'node [shape=box, style="rounded,filled", fillcolor="#10233B", color="#36D9C5", fontcolor="white", fontname="Arial", margin="0.18,0.12"];', 'edge [color="#168DFF", fontcolor="#9B7BFF", fontname="Arial"];']
        node_ids = set()
        for index, node in enumerate(data.get("nodes", []), 1):
            raw_id = str(node.get("id", f"node_{index}"))
            nid = re.sub(r"[^A-Za-z0-9_]", "_", raw_id) or f"node_{index}"
            if nid in node_ids: nid = f"{nid}_{index}"
            node_ids.add(nid)
            node["_safe_id"] = nid
            title = str(node.get("title", nid))
            graph.append(f"{json.dumps(nid)} [label={json.dumps(title, ensure_ascii=False)}];")
        raw_to_safe = {str(n.get("id", f"node_{i}")): n.get("_safe_id") for i, n in enumerate(data.get("nodes", []), 1)}
        for edge in data.get("connections", []):
            a = raw_to_safe.get(str(edge.get("from", "")))
            b = raw_to_safe.get(str(edge.get("to", "")))
            if a and b:
                label = str(edge.get("label", ""))
                graph.append(f"{json.dumps(a)} -> {json.dumps(b)} [label={json.dumps(label, ensure_ascii=False)}];")
        graph.append("}")
        st.graphviz_chart("\n".join(graph), use_container_width=True)
        for i, node in enumerate(data.get("nodes", []), 1):
            with st.expander(f"{i}. {node.get('title','Concept')} · {node.get('difficulty','Core')}"):
                st.write(node.get("explanation", ""))
                if node.get("formula"): st.markdown(f"**Formula / Key terms:** {node['formula']}")
                if node.get("prerequisite"): st.markdown(f"**Prerequisite:** {node['prerequisite']}")
                if node.get("example"): st.markdown(f"**Example:** {node['example']}")
                if node.get("practice"): st.markdown(f"**Try this:** {node['practice']}")
    st.divider()
    st.markdown("### 📒 Chapter Notebook")
    if st.button("Create complete chapter notebook", key="cm_make_notebook"):
        try:
            with st.spinner("તમારી chapter notebook તૈયાર થઈ રહી છે..."):
                st.session_state["cm_notebook_result"] = make_notebook(grade, subject, chapter, lang, topics, profile)
                st.session_state["cm_notebook_key"] = key
                if event_logger:
                    event_logger("chapter_notebook_generated", subject, chapter, f"Language: {lang}; sections: {len(st.session_state['cm_notebook_result'].get('sections', []))}")
        except Exception as exc:
            st.error(f"Notebook error: {exc}")
    book = st.session_state.get("cm_notebook_result")
    if book and st.session_state.get("cm_notebook_key") == key:
        st.subheader(book.get("title", chapter))
        st.write(book.get("intro", ""))
        for i, sec in enumerate(book.get("sections", []), 1):
            with st.expander(f"Page {i} · {sec.get('topic','Topic')}", expanded=(i==1)):
                st.write(sec.get("explanation", ""))
                for label, field in [("Key points","key_points"),("Formula / Terms","formula_or_terms"),("Quick recall","quick_recall"),("Practice","practice_questions")]:
                    vals=sec.get(field, [])
                    if vals:
                        st.markdown(f"**{label}**")
                        for val in vals: st.markdown(f"- {val}")
                if sec.get("worked_example"): st.markdown(f"**Worked example:** {sec['worked_example']}")
                if sec.get("common_mistake"): st.warning(sec["common_mistake"])
        st.markdown("### Chapter summary")
        st.write(book.get("chapter_summary", ""))
        for item in book.get("revision_checklist", []): st.markdown(f"- [ ] {item}")
        st.download_button("Download notebook (Markdown)", _notebook_md(book).encode("utf-8"), file_name="chapter_notebook.md", mime="text/markdown")

def _notebook_md(book):
    lines=[f"# {book.get('title','Chapter Notebook')}", book.get("intro","")]
    for sec in book.get("sections", []):
        lines += [f"## {sec.get('topic','Topic')}", sec.get("explanation","")]
        for field,label in [("key_points","Key points"),("formula_or_terms","Formula / Terms"),("quick_recall","Quick recall"),("practice_questions","Practice")]:
            lines += [f"### {label}"] + [f"- {x}" for x in sec.get(field,[])]
        lines += [f"**Worked example:** {sec.get('worked_example','')}", f"**Common mistake:** {sec.get('common_mistake','')}"]
    lines += ["## Summary",book.get("chapter_summary","")]
    return "\n\n".join(lines)
