"""AI Concept Mapper + Notebook for AB SCHOOL LOOP AI.
Uses the existing Gemini API secret and existing NCERT chapter/topic helpers.
"""
import json, re, time
import streamlit as st
from google import genai

MODEL = "gemini-3.5-flash-lite"  # Current model specified by the Gemini API 404 response.

LANG_NAMES = {"English":"English", "Gujarati":"Gujarati", "हिन्दी":"Hindi", "Hindi":"Hindi"}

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
        raise ValueError("Add GEMINI_API_KEY to Streamlit Secrets.")
    return str(key).strip()


def _extract_json_object(raw):
    """Parse a JSON object from Gemini output, tolerating common formatting slips."""
    raw = (raw or "").strip().lstrip("\ufeff")
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I).strip()
    first = raw.find("{")
    if first < 0:
        raise ValueError("Gemini response did not contain a JSON object.")
    # Decode the first complete object; this safely ignores any trailing commentary.
    decoder = json.JSONDecoder()
    try:
        data, _ = decoder.raw_decode(raw[first:])
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    # Common model slip: trailing commas before } or ].
    candidate = raw[first:]
    candidate = re.sub(r",\s*([}\]])", r"\1", candidate)
    data = json.loads(candidate)
    if not isinstance(data, dict):
        raise ValueError("Gemini did not return a JSON object.")
    return data


def _json_response(prompt, system):
    """Call Gemini with retries for temporary errors and malformed JSON output."""
    key = _get_api_key()
    try:
        model = str(st.secrets.get("GEMINI_MODEL", MODEL)).strip()
    except Exception:
        model = MODEL
    model = model or MODEL
    if model == "gemini-2.5-flash":
        model = MODEL

    last_error = None
    max_attempts = 3
    current_prompt = prompt
    for attempt in range(max_attempts):
        client = None
        try:
            client = genai.Client(api_key=key)
            response = client.models.generate_content(
                model=model,
                contents=current_prompt,
                config={
                    "system_instruction": system,
                    "temperature": 0.15,
                    "response_mime_type": "application/json",
                    "max_output_tokens": 16384,
                },
            )
            raw = (getattr(response, "text", None) or "").strip()
            if not raw:
                raise ValueError("Gemini returned an empty response. Please try again.")
            try:
                return _extract_json_object(raw)
            except (json.JSONDecodeError, ValueError) as parse_error:
                last_error = parse_error
                if attempt < max_attempts - 1:
                    current_prompt = (
                        prompt
                        + "\n\nIMPORTANT RETRY: Your previous response was invalid JSON. "
                          "Return exactly one complete valid JSON object. Escape all newlines "
                          "inside strings, do not use markdown fences, do not add commentary, "
                          "and do not leave trailing commas. Keep the response concise enough "
                          "to finish the JSON object."
                    )
                    time.sleep(1 + attempt)
                    continue
                raise RuntimeError(
                    "Gemini did not return valid JSON after three attempts. "
                    "Generate the notebook again; for long chapters, create topics in smaller batches."
                ) from parse_error
        except Exception as exc:
            if isinstance(exc, RuntimeError) and "valid JSON" in str(exc):
                raise
            last_error = exc
            message = str(exc).lower()
            transient = any(token in message for token in (
                "503", "unavailable", "high demand", "429", "resource_exhausted",
                "500", "internal server error", "temporarily", "client has been closed",
                "client is closed",
            ))
            if transient and attempt < max_attempts - 1:
                time.sleep(2 ** (attempt + 1))
                continue
            if transient:
                raise RuntimeError(
                    "The Gemini server is currently busy (temporary 503/429). "
                    "Please generate the notebook again after a few minutes."
                ) from exc
            raise
        finally:
            # Do not explicitly close the SDK transport here. Streamlit reruns can
            # overlap/retry requests; closing a shared underlying transport can leave
            # the next request with "Cannot send a request, as the client has been closed".
            client = None
    raise RuntimeError(f"Gemini request failed: {last_error}") from last_error


def make_concept_map(student_class, subject, chapter, language, topics, profile=None):
    system = "You are an expert school curriculum teacher. Return accurate, student-friendly JSON only. Never invent official syllabus claims."
    prompt = f"""Create a chapter concept map for {student_class}, {subject}, {chapter}.
Language: {LANG_NAMES.get(language, language)}. Topics supplied: {json.dumps(topics, ensure_ascii=False)}.
Student learning profile (use cautiously, do not label intelligence): {json.dumps(profile or {}, ensure_ascii=False)}.
Return JSON {{\"chapter_title\":str,\"overview\":str,\"nodes\":[{{\"id\":str,\"title\":str,\"explanation\":str,\"example\":str,\"formula\":str,\"prerequisite\":str,\"practice\":str,\"difficulty\":\"Foundation|Core|Advanced\"}}],\"connections\":[{{\"from\":str,\"to\":str,\"label\":str}}]}}.
Include all supplied topics, group logically, explain prerequisite relationships, 8-24 nodes according to chapter breadth. Preserve scientific terms and formulas accurately. Adapt explanation depth, examples and hints to profile; do not infer IQ or diagnosis. Use only curriculum-grounded content."""
    data = _json_response(prompt, system)
    if not isinstance(data.get("nodes"), list) or not data["nodes"]:
        raise ValueError("AI did not create a valid concept map. Please try again.")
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
    """Build detailed, original notes in small topic batches to avoid truncation."""
    lang = LANG_NAMES.get(language, language)
    system = "You are an excellent NCERT-aligned school teacher and textbook-note author. Return valid JSON only. Write original explanations; never copy textbook passages."
    sections = []
    # Two topics per call: detailed explanations remain readable and are less likely to truncate.
    batches = [topics[i:i + 2] for i in range(0, len(topics), 2)]
    for batch_no, batch in enumerate(batches, 1):
        prompt = f'''Create detailed, easy-to-study notes for these topics from {student_class} {subject}, chapter {chapter}.
Curriculum edition: NCERT 2025-26. Language: {lang}. Topics in exact order: {json.dumps(batch, ensure_ascii=False)}.
Student learning context: {json.dumps(profile or {}, ensure_ascii=False)}.
Return JSON only with {{"sections":[{{"topic":str,"learning_goals":[str],"simple_explanation":str,"detailed_explanation":str,"definitions":[str],"key_points":[str],"formula_or_terms":[str],"step_by_step_method":[str],"worked_examples":[{{"question":str,"solution_steps":[str],"final_answer":str}}],"real_life_connection":str,"common_mistakes":[str],"exam_focus":[str],"practice_questions":[{{"question":str,"answer":str,"difficulty":"Basic|Standard|Challenge"}}],"quick_recall":[str]}}]}}.
For EACH topic: teach from basics to the expected class level, explain every important idea in simple words, define terms, show formula meaning and units where relevant, show stepwise derivations/methods where appropriate, include at least 2 fully worked examples for numerical/problem-solving topics (otherwise 1 meaningful example), 5 practice questions with answers, common mistakes and quick revision. Use headings/paragraphs/bullets in string fields. Do not pad with repetition. Do not invent syllabus topics or facts. If a field is not relevant, use an empty list/string. Preserve the topic order.'''
        result = _json_response(prompt, system)
        got = result.get("sections", [])
        if not isinstance(got, list) or not got:
            raise ValueError(f"Notebook topic batch {batch_no} was incomplete. Please retry.")
        sections.extend(got)
    return {
        "title": f"{student_class} {subject} | {chapter} — Study Notebook",
        "intro": f"NCERT 2025-26 aligned original study notes. Topics are explained in sequence, from basic understanding to exam practice. These are learning notes, not reproduced textbook pages.",
        "sections": sections,
        "chapter_summary": "\n\n".join([f"{x.get('topic','Topic')}: " + "; ".join(x.get('quick_recall', [])[:3]) for x in sections]),
        "revision_checklist": [f"I can explain {x.get('topic','this topic')} in my own words" for x in sections] + ["I have revised the key terms and formulas", "I have attempted the practice questions"]
    }

def _save_notebook_to_cloud(supabase_client, student_id, notebook_key, book):
    if supabase_client is None:
        return False
    try:
        supabase_client.table("generated_notebooks").upsert({
            "student_id": str(student_id),
            "notebook_key": str(notebook_key),
            "payload": book,
        }, on_conflict="student_id,notebook_key").execute()
        return True
    except Exception as exc:
        st.warning(f"Notebook cloud save unavailable: {exc}")
        return False


def _load_notebook_from_cloud(supabase_client, student_id, notebook_key):
    if supabase_client is None:
        return None
    try:
        result = (supabase_client.table("generated_notebooks")
                  .select("payload")
                  .eq("student_id", str(student_id))
                  .eq("notebook_key", str(notebook_key))
                  .limit(1).execute())
        rows = getattr(result, "data", None) or []
        return rows[0].get("payload") if rows else None
    except Exception:
        return None


def _save_concept_map_to_cloud(supabase_client, student_id, map_key, data):
    if supabase_client is None:
        return False
    try:
        supabase_client.table("generated_concept_maps").upsert({
            "student_id": str(student_id), "map_key": str(map_key),
            "payload": data, "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }, on_conflict="student_id,map_key").execute()
        return True
    except Exception as exc:
        st.warning(f"Concept map cloud save unavailable: {type(exc).__name__}")
        return False

def _load_concept_map_from_cloud(supabase_client, student_id, map_key):
    if supabase_client is None:
        return None
    try:
        result = (supabase_client.table("generated_concept_maps").select("payload")
                  .eq("student_id", str(student_id)).eq("map_key", str(map_key))
                  .limit(1).execute())
        rows = result.data or []
        return rows[0].get("payload") if rows else None
    except Exception:
        return None


def render_concept_mapper(st, user, chapter_fn, topic_fn, profile_fn=None, default_language="English", event_logger=None, supabase_client=None):
    st.markdown("## 🧠 AI Concept Mapper")
    st.caption("Class → Subject → Chapter → Language → Personalized Concept Map + Notebook")
    grade = user.get("grade") or "Class 9"
    if grade == "Not applicable":
        st.warning("The student grade must be selected in the profile to use the Concept Mapper.")
        return
    lang = default_language if default_language in ("English", "Gujarati", "हिन्दी") else "English"
    st.caption(f"Learning language: {lang} · Set it from the website language selector.")
    board = st.selectbox("Curriculum / Board", ["GSEB / NCERT", "NCERT / CBSE"], key="cm_board")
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
    edition = "2025-26"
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
        st.info("Please load the chapter list first.")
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
        st.info("Please select a chapter and then load its topics.")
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
            with st.spinner("Your concepts are being mapped..."):
                st.session_state["cm_map_result"] = make_concept_map(grade, subject, chapter, lang, topics, profile)
                st.session_state["cm_map_key"] = f"{user.get('id')}|{grade}|{board}|{subject}|{chapter}|{lang}"
                map_saved = _save_concept_map_to_cloud(supabase_client, user.get("id"), st.session_state["cm_map_key"], st.session_state["cm_map_result"])
                if map_saved:
                    st.success("Concept map saved to your private cloud account.")
                if event_logger:
                    event_logger("concept_map_generated", subject, chapter, f"Language: {lang}; nodes: {len(st.session_state['cm_map_result'].get('nodes', []))}")
        except Exception as exc:
            st.error(f"Concept map error: {exc}")
    key = f"{user.get('id')}|{grade}|{board}|{subject}|{chapter}|{lang}"
    if st.session_state.get("cm_map_loaded_key") != key:
        saved_map = _load_concept_map_from_cloud(supabase_client, user.get("id"), key)
        if saved_map:
            st.session_state["cm_map_result"] = saved_map
            st.session_state["cm_map_key"] = key
        st.session_state["cm_map_loaded_key"] = key
    data = st.session_state.get("cm_map_result")
    if data and st.session_state.get("cm_map_key") == key:
        st.subheader(data.get("chapter_title", chapter))
        st.info(data.get("overview", ""))
        # Graphviz is native to Streamlit and creates an actual connected visual map.
        graph = ["digraph ConceptMap {", 'graph [bgcolor="transparent", rankdir=TB, nodesep="0.45", ranksep="0.65"];', 'node [shape=box, style="rounded,filled", fillcolor="#FFFFFF", color="#4F46E5", fontcolor="#0F0F2D", fontname="Arial", margin="0.18,0.12"];', 'edge [color="#7C3AED", fontcolor="#7C3AED", fontname="Arial"];']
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
    st.markdown("### 📒 AI Generated Study Notebook")
    st.caption("AI-generated topic-wise notes for reading, presented in a student-friendly handwritten-style study layout.")
    if st.session_state.get("cm_notebook_loaded_key") != key:
        saved_book = _load_notebook_from_cloud(supabase_client, user.get("id"), key)
        if saved_book:
            st.session_state["cm_notebook_result"] = saved_book
            st.session_state["cm_notebook_key"] = key
        st.session_state["cm_notebook_loaded_key"] = key
    if st.button("✨ Generate complete study notebook", key="cm_make_notebook"):
        try:
            with st.spinner("Your chapter notebook is being prepared..."):
                st.session_state["cm_notebook_result"] = make_notebook(grade, subject, chapter, lang, topics, profile)
                st.session_state["cm_notebook_key"] = key
                cloud_saved = _save_notebook_to_cloud(supabase_client, user.get("id"), key, st.session_state["cm_notebook_result"])
                if cloud_saved:
                    st.success("Notebook saved to your private cloud account.")
                if event_logger:
                    event_logger("chapter_notebook_generated", subject, chapter, f"Language: {lang}; sections: {len(st.session_state['cm_notebook_result'].get('sections', []))}")
        except Exception as exc:
            st.error(f"Notebook error: {exc}")
    book = st.session_state.get("cm_notebook_result")
    if book and st.session_state.get("cm_notebook_key") == key:
        st.markdown("<div style='padding:22px;border-radius:18px;background:radial-gradient(circle at 88% 8%,rgba(196,181,253,.24),transparent 34%),linear-gradient(120deg,#0B0B22,#24205B 62%,#4F46E5);border:1px solid #7C3AED;color:#f5f8ff'><div style='font-size:12px;letter-spacing:2px;color:#C4B5FD'>AB SCHOOL LOOP AI · DIGITAL STUDY EDITION</div><h2 style='margin:8px 0;color:#fff'>📘 {}</h2><div style='color:#d5e7ff'>AI-generated study notes · Topic-wise detailed learning notes · {} topics</div></div>".format(book.get("title", chapter), len(book.get("sections", []))), unsafe_allow_html=True)
        st.caption(book.get("intro", ""))
        st.progress(1.0, text=f"Notebook ready · {len(book.get('sections', []))} topic sections")
        for i, sec in enumerate(book.get("sections", []), 1):
            with st.expander(f"📖 {i:02d} · {sec.get('topic','Topic')}", expanded=(i == 1)):
                if sec.get("learning_goals"):
                    st.markdown("#### 🎯 What you will learn")
                    for v in sec["learning_goals"]: st.markdown(f"- {v}")
                st.markdown("#### 💡 Understand it simply")
                st.write(sec.get("simple_explanation", ""))
                st.markdown("#### 📚 Detailed explanation")
                st.write(sec.get("detailed_explanation", ""))
                for label, field in [("Definitions & important terms","definitions"),("Key points","key_points"),("Formula / symbols / units","formula_or_terms"),("Step-by-step method / derivation","step_by_step_method")]:
                    vals = sec.get(field, [])
                    if vals:
                        st.markdown(f"#### {label}")
                        for val in vals: st.markdown(f"- {val}")
                for j, ex in enumerate(sec.get("worked_examples", []), 1):
                    st.markdown(f"#### ✍️ Worked example {j}")
                    st.markdown(f"**Question:** {ex.get('question','')}")
                    for step in ex.get("solution_steps", []): st.markdown(f"- {step}")
                    st.success(f"Answer: {ex.get('final_answer','')}")
                if sec.get("real_life_connection"):
                    st.info(f"🌍 Real-life connection: {sec['real_life_connection']}")
                for label, field in [("⚠️ Common mistakes","common_mistakes"),("🎓 Exam focus","exam_focus"),("⚡ Quick recall","quick_recall")]:
                    vals = sec.get(field, [])
                    if vals:
                        st.markdown(f"#### {label}")
                        for val in vals: st.markdown(f"- {val}")
                if sec.get("practice_questions"):
                    st.markdown("#### 📝 Practice with answers")
                    for j, q in enumerate(sec["practice_questions"], 1):
                        with st.container(border=True):
                            st.markdown(f"**Q{j}. {q.get('question','')}**")
                            st.caption(f"{q.get('difficulty','Standard')} · Answer: {q.get('answer','')}")
        st.markdown("### 🧠 Complete chapter recap")
        st.write(book.get("chapter_summary", ""))
        st.markdown("### ✅ Revision checklist")
        for item in book.get("revision_checklist", []): st.markdown(f"- [ ] {item}")
        st.download_button("⬇️ Download complete notebook (Markdown)", _notebook_md(book).encode("utf-8"), file_name="AB_School_Loop_AI_Chapter_Notes.md", mime="text/markdown", use_container_width=True)
        try:
            pdf_bytes = _notebook_pdf(book, grade, subject, chapter)
            st.download_button("📄 Download premium PDF notebook", pdf_bytes, file_name="AB_School_Loop_AI_Chapter_Notes.pdf", mime="application/pdf", use_container_width=True)
        except Exception as pdf_error:
            st.caption(f"PDF export unavailable: {pdf_error}. Markdown download is available.")

def _notebook_md(book):
    lines = [f"# {book.get('title','Chapter Notebook')}", book.get("intro", "")]
    for sec in book.get("sections", []):
        lines += [f"## {sec.get('topic','Topic')}", "### Learning goals"] + [f"- {x}" for x in sec.get("learning_goals", [])]
        lines += ["### Simple explanation", sec.get("simple_explanation", ""), "### Detailed explanation", sec.get("detailed_explanation", "")]
        for field, label in [("definitions","Definitions"),("key_points","Key points"),("formula_or_terms","Formula / terms"),("step_by_step_method","Step-by-step method"),("common_mistakes","Common mistakes"),("exam_focus","Exam focus"),("quick_recall","Quick recall")]:
            lines += [f"### {label}"] + [f"- {x}" for x in sec.get(field, [])]
        for j, ex in enumerate(sec.get("worked_examples", []), 1):
            lines += [f"### Worked example {j}", f"**Question:** {ex.get('question','')}"] + [f"- {x}" for x in ex.get("solution_steps", [])] + [f"**Answer:** {ex.get('final_answer','')}"]
        if sec.get("real_life_connection"): lines += ["### Real-life connection", sec["real_life_connection"]]
        lines += ["### Practice questions"] + [f"- {q.get('question','')}\n  Answer: {q.get('answer','')}" for q in sec.get("practice_questions", [])]
    lines += ["## Complete chapter recap", book.get("chapter_summary", ""), "## Revision checklist"] + [f"- [ ] {x}" for x in book.get("revision_checklist", [])]
    return "\n\n".join(lines)


def _notebook_pdf(book, grade, subject, chapter):
    """Create a clean, multi-page A4 PDF; pages flow naturally with topic headings."""
    from io import BytesIO
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, KeepTogether
    from xml.sax.saxutils import escape
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=20*mm, bottomMargin=18*mm, title=book.get("title", chapter), author="AB SCHOOL LOOP AI")
    base = getSampleStyleSheet()
    styles = {
      "cover": ParagraphStyle("Cover", parent=base["Title"], fontName="Helvetica-Bold", fontSize=23, leading=29, textColor=colors.HexColor("#142B50"), alignment=TA_CENTER, spaceAfter=14),
      "sub": ParagraphStyle("Sub", parent=base["Normal"], fontSize=10, leading=15, textColor=colors.HexColor("#52647A"), alignment=TA_CENTER, spaceAfter=8),
      "h1": ParagraphStyle("H1x", parent=base["Heading1"], fontSize=17, leading=22, textColor=colors.HexColor("#145B91"), spaceBefore=12, spaceAfter=9),
      "h2": ParagraphStyle("H2x", parent=base["Heading2"], fontSize=11, leading=15, textColor=colors.HexColor("#087F80"), spaceBefore=8, spaceAfter=4),
      "body": ParagraphStyle("Bodyx", parent=base["BodyText"], fontSize=9.5, leading=14, textColor=colors.HexColor("#26364A"), spaceAfter=6),
      "small": ParagraphStyle("Smallx", parent=base["BodyText"], fontSize=8.5, leading=12, textColor=colors.HexColor("#42536A"), spaceAfter=4),
    }
    story = [Spacer(1, 30*mm), Paragraph("AB SCHOOL LOOP AI", styles["sub"]), Paragraph(escape(book.get("title", "Chapter Notebook")), styles["cover"]), Paragraph(f"{escape(grade)} · {escape(subject)} · {escape(chapter)}", styles["sub"]), Spacer(1, 8*mm), Paragraph("NCERT 2025-26 aligned · Original topic-wise study notes", styles["sub"]), Spacer(1, 12*mm), Paragraph(escape(book.get("intro", "")), styles["body"]), PageBreak()]
    def add(label, value, style="body"):
        if value:
            story.append(Paragraph(escape(str(label)), styles["h2"]))
            story.append(Paragraph(escape(str(value)).replace("\n", "<br/>"), styles[style]))
    def bullets(label, vals):
        if vals:
            story.append(Paragraph(escape(label), styles["h2"]))
            for val in vals: story.append(Paragraph("• " + escape(str(val)).replace("\n", "<br/>"), styles["body"]))
    for i, sec in enumerate(book.get("sections", []), 1):
        story.append(Paragraph(f"Topic {i:02d}: {escape(str(sec.get('topic','Topic')))}", styles["h1"]))
        add("Simple explanation", sec.get("simple_explanation")); add("Detailed explanation", sec.get("detailed_explanation"))
        bullets("Learning goals", sec.get("learning_goals", [])); bullets("Definitions", sec.get("definitions", [])); bullets("Key points", sec.get("key_points", [])); bullets("Formula / terms", sec.get("formula_or_terms", [])); bullets("Step-by-step method", sec.get("step_by_step_method", []))
        for j, ex in enumerate(sec.get("worked_examples", []), 1):
            add(f"Worked example {j} · Question", ex.get("question")); bullets("Solution steps", ex.get("solution_steps", [])); add("Final answer", ex.get("final_answer"))
        add("Real-life connection", sec.get("real_life_connection")); bullets("Common mistakes", sec.get("common_mistakes", [])); bullets("Exam focus", sec.get("exam_focus", [])); bullets("Practice questions", [f"{q.get('question','')} | Answer: {q.get('answer','')}" for q in sec.get("practice_questions", [])]); bullets("Quick recall", sec.get("quick_recall", []))
    story.append(Paragraph("Complete chapter recap", styles["h1"])); add("Summary", book.get("chapter_summary")); bullets("Revision checklist", book.get("revision_checklist", []))
    def footer(canvas, document):
        canvas.saveState(); w, h = A4
        canvas.setStrokeColor(colors.HexColor("#D9E5F2")); canvas.line(18*mm, 13*mm, w-18*mm, 13*mm)
        canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(18*mm, 8*mm, "AB SCHOOL LOOP AI · Study Notebook")
        canvas.drawRightString(w-18*mm, 8*mm, f"Page {document.page}")
        canvas.restoreState()
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
