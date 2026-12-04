"""AI Concept Mapper + Notebook for AB SCHOOL LOOP AI.
Uses the existing Gemini API secret and existing NCERT chapter/topic helpers.
"""
import json, re, html
import streamlit as st
from google import genai

MODEL = "gemini-3.5-flash-lite"

LANG_NAMES = {"English":"English", "ગુજરાતી":"Gujarati", "हिन्दी":"Hindi", "Gujarati":"Gujarati", "Hindi":"Hindi"}

def _client():
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = ""
    if not key:
        import os
        key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("GEMINI_API_KEY Streamlit Secrets માં ઉમેરો.")
    return genai.Client(api_key=key)

def _json_response(prompt, system):
    response = _client().models.generate_content(
        model=MODEL, contents=prompt,
        config={"system_instruction": system, "temperature": 0.25,
                "response_mime_type":"application/json", "max_output_tokens":8192})
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", (response.text or "").strip(), flags=re.I)
    return json.loads(raw)

def make_concept_map(student_class, subject, chapter, language, topics, profile=None):
    system = "You are an expert school curriculum teacher. Return accurate, student-friendly JSON only. Never invent official syllabus claims."
    prompt = f"""Create a chapter concept map for {student_class}, {subject}, {chapter}.
Language: {LANG_NAMES.get(language, language)}. Topics supplied: {json.dumps(topics, ensure_ascii=False)}.
Student learning profile (use cautiously, do not label intelligence): {json.dumps(profile or {}, ensure_ascii=False)}.
Return JSON {{\"chapter_title\":str,\"overview\":str,\"nodes\":[{{\"id\":str,\"title\":str,\"explanation\":str,\"example\":str,\"formula\":str,\"prerequisite\":str,\"practice\":str,\"difficulty\":\"Foundation|Core|Advanced\"}}],\"connections\":[{{\"from\":str,\"to\":str,\"label\":str}}]}}.
Include all supplied topics, group logically, explain prerequisite relationships, 8-24 nodes according to chapter breadth. For every node provide a short category, one suitable emoji icon, 2-4 concise key_points, and clear revision-friendly wording. Preserve scientific terms and formulas accurately. Adapt explanation depth, examples and hints to profile; do not infer IQ or diagnosis. Use only curriculum-grounded content."""
    data = _json_response(prompt, system)
    if not isinstance(data.get("nodes"), list) or not data["nodes"]:
        raise ValueError("AI એ યોગ્ય concept map બનાવ્યો નથી. ફરી પ્રયાસ કરો.")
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
    return data

def _safe(value):
    return html.escape(str(value or ""))


def _render_poster_map(data, chapter):
    # Render a colorful, poster-style chapter mind map using Streamlit HTML.
    nodes = data.get("nodes", []) if isinstance(data, dict) else []
    palette = [
        ("#1769e0", "#eaf3ff", "#0b367b"),
        ("#7c3aed", "#f3eaff", "#4c1d95"),
        ("#159447", "#eafff0", "#14532d"),
        ("#e58a00", "#fff5df", "#78350f"),
        ("#8b35d6", "#f6eaff", "#581c87"),
        ("#0f9d91", "#e4fffb", "#134e4a"),
        ("#d62958", "#fff0f4", "#881337"),
        ("#2563a6", "#eaf5ff", "#12345b"),
    ]
    cards = []
    for i, node in enumerate(nodes):
        color, pale, ink = palette[i % len(palette)]
        title = _safe(node.get("title", f"Concept {i+1}"))
        icon = _safe(node.get("icon", ["💡", "🎯", "📘", "⚖️", "📏", "🧠", "⚡", "🔬"][i % 8]))
        category = _safe(node.get("category", "KEY CONCEPT"))
        explanation = _safe(node.get("explanation", ""))
        points = node.get("key_points", []) or []
        points_html = "".join(f'<li>{_safe(x)}</li>' for x in points[:4] if str(x).strip())
        if not points_html and explanation:
            points_html = f'<li>{explanation}</li>'
        formula = _safe(node.get("formula", ""))
        example = _safe(node.get("example", ""))
        extra = f'<div class="cm-formula">✦ {formula}</div>' if formula else ""
        if example:
            extra += f'<div class="cm-example"><b>Example:</b> {example}</div>'
        cards.append(f'''<section class="cm-card" style="--accent:{color};--pale:{pale};--ink:{ink}">
          <div class="cm-card-head"><span class="cm-icon">{icon}</span><span class="cm-category">{category}</span></div>
          <h3>{title}</h3><ul>{points_html}</ul>{extra}
        </section>''')
    if not cards:
        st.info("No concept nodes were returned for this chapter.")
        return
    overview = _safe(data.get("overview", "Explore the chapter concepts and their connections."))
    title = _safe(data.get("chapter_title", chapter))
    html_map = f'''<style>
    .cm-poster{{background:radial-gradient(circle at 50% 0%,#e8f4ff 0,#f7fbff 42%,#edf4ff 100%);padding:22px;border:1px solid #cbdcf5;border-radius:26px;color:#14233d;font-family:Arial,sans-serif;}}
    .cm-hero{{max-width:760px;margin:0 auto 22px;text-align:center;background:linear-gradient(135deg,#071b3a,#123f78 58%,#081a35);color:#fff;border:3px solid #48bde9;border-radius:28px;padding:22px 18px;box-shadow:0 12px 30px #174a7b35;}}
    .cm-kicker{{font-size:12px;letter-spacing:2px;color:#8ce8ff;font-weight:800}} .cm-hero h2{{font-size:clamp(24px,4vw,38px);margin:8px 0;color:#fff;line-height:1.15}} .cm-hero p{{margin:0;color:#dcecff;font-size:15px;line-height:1.5}}
    .cm-grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;}}
    .cm-card{{background:var(--pale);border:2px solid var(--accent);border-radius:18px;padding:15px 16px;box-shadow:0 5px 15px #1b376015;min-width:0;}}
    .cm-card-head{{display:flex;align-items:center;gap:9px;margin-bottom:8px}} .cm-icon{{font-size:25px}} .cm-category{{font-size:10px;font-weight:900;letter-spacing:1.1px;color:var(--ink);text-transform:uppercase}}
    .cm-card h3{{font-size:18px;line-height:1.25;color:var(--ink);margin:4px 0 9px}} .cm-card ul{{padding-left:19px;margin:0;color:#1d2939;font-size:14px;line-height:1.48}} .cm-card li{{margin:4px 0}}
    .cm-formula{{margin-top:10px;padding:8px 10px;background:#ffffffc9;border-left:4px solid var(--accent);border-radius:8px;color:#172554;font-weight:700;font-size:13px;overflow-wrap:anywhere}}
    .cm-example{{margin-top:8px;font-size:13px;line-height:1.4;color:#344054}}
    .cm-footer{{margin-top:17px;text-align:center;padding:13px;border-radius:15px;background:#071b3a;color:white;font-weight:700;letter-spacing:.3px}}
    @media(max-width:650px){{.cm-poster{{padding:12px}}.cm-grid{{grid-template-columns:1fr}}.cm-card{{padding:13px}}}}
    </style>
    <div class="cm-poster"><div class="cm-hero"><div class="cm-kicker">CLASS-WISE LEARNING • VISUAL REVISION</div><h2>📚 {title}</h2><p>{overview}</p></div>
    <div class="cm-grid">{''.join(cards)}</div><div class="cm-footer">⭐ UNDERSTAND • CONNECT • REVISE • REMEMBER ⭐</div></div>'''
    st.markdown(html_map, unsafe_allow_html=True)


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
                if not isinstance(chapters, list) or not chapters:
                    raise ValueError("No verified chapter list was returned. Check the selected class, subject and board.")
                st.session_state["cm_chapters"] = [str(x).strip() for x in chapters if str(x).strip()]
                st.session_state["cm_chapter_context"] = f"{grade}|{board}|{subject}|{edition}"
                st.session_state.pop("cm_topics", None)
                st.session_state.pop("cm_topic_context", None)
        except Exception as exc:
            st.session_state["cm_chapters"] = []
            st.session_state.pop("cm_chapter_context", None)
            st.error(f"Chapter list could not be loaded: {exc}")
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
                if not isinstance(loaded_topics, list) or not loaded_topics:
                    raise ValueError("No topics were returned. Verify the chapter and try again.")
                st.session_state["cm_topics"] = [str(x).strip() for x in loaded_topics if str(x).strip()]
                st.session_state["cm_topic_context"] = f"{grade}|{board}|{subject}|{chapter}|{edition}"
        except Exception as exc:
            st.session_state["cm_topics"] = []
            st.session_state.pop("cm_topic_context", None)
            st.error(f"Chapter topics could not be loaded: {exc}")
    topics = st.session_state.get("cm_topics", [])
    if st.session_state.get("cm_topic_context") != f"{grade}|{board}|{subject}|{chapter}|{edition}":
        topics = []
    if not topics:
        st.info("Chapter પસંદ કર્યા પછી topics load કરો.")
        return
    st.markdown("**Chapter topics**")
    st.write(" · ".join(topics))
    profile = profile_fn(user.get("id")) if profile_fn else {}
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
        map_view = st.radio(
            "Choose your learning map",
            ["🌈 Poster Visual Map", "Detailed Concept Map", "⚡ Rapid Revision Map"],
            horizontal=True,
            key="cm_map_view",
            help="Poster Visual Map gives a colorful infographic-style overview like a chapter revision poster.",
        )
        poster_view = map_view == "🌈 Poster Visual Map"
        rapid_view = map_view == "⚡ Rapid Revision Map"
        if poster_view:
            _render_poster_map(data, chapter)
        else:
            if rapid_view:
                st.markdown("#### ⚡ One-look chapter revision")
                st.caption("Scan the connected map first, then use the quick-recall table below. It is a revision aid, not a replacement for learning the full explanation.")
            # Graphviz is native to Streamlit and creates an actual connected visual map.
            if rapid_view:
                graph = ["digraph ConceptMap {", 'graph [bgcolor="transparent", rankdir=LR, nodesep="0.28", ranksep="0.42", splines=ortho];', 'node [shape=box, style="rounded,filled", fillcolor="#10233B", color="#36D9C5", fontcolor="white", fontname="Arial", fontsize=10, margin="0.13,0.09"];', 'edge [color="#168DFF", fontcolor="#9B7BFF", fontname="Arial", fontsize=8, arrowsize=0.7];']
            else:
                graph = ["digraph ConceptMap {", 'graph [bgcolor="transparent", rankdir=TB, nodesep="0.45", ranksep="0.65"];', 'node [shape=box, style="rounded,filled", fillcolor="#10233B", color="#36D9C5", fontcolor="white", fontname="Arial", margin="0.18,0.12"];', 'edge [color="#168DFF", fontcolor="#9B7BFF", fontname="Arial"];']
            node_ids = set()
            for index, node in enumerate(data.get("nodes", []), 1):
                raw_id = str(node.get("id", f"node_{index}"))
                nid = re.sub(r"[^A-Za-z0-9_]", "_", raw_id) or f"node_{index}"
                if nid in node_ids: nid = f"{nid}_{index}"
                node_ids.add(nid)
                node["_safe_id"] = nid
                title = str(node.get("title", nid))
                if rapid_view:
                    # Keep the node short enough to scan quickly while preserving the core idea.
                    idea = re.sub(r"\s+", " ", str(node.get("explanation", ""))).strip()
                    idea = idea[:105] + ("…" if len(idea) > 105 else "")
                    formula = re.sub(r"\s+", " ", str(node.get("formula", ""))).strip()
                    formula = formula[:65] + ("…" if len(formula) > 65 else "")
                    label_parts = [title]
                    if idea:
                        label_parts.append(idea)
                    if formula:
                        label_parts.append("Key: " + formula)
                    label = "\n".join(label_parts)
                else:
                    label = title
                graph.append(f"{json.dumps(nid)} [label={json.dumps(label, ensure_ascii=False)}];")
            raw_to_safe = {str(n.get("id", f"node_{i}")): n.get("_safe_id") for i, n in enumerate(data.get("nodes", []), 1)}
            for edge in data.get("connections", []):
                a = raw_to_safe.get(str(edge.get("from", "")))
                b = raw_to_safe.get(str(edge.get("to", "")))
                if a and b:
                    label = str(edge.get("label", ""))
                    graph.append(f"{json.dumps(a)} -> {json.dumps(b)} [label={json.dumps(label, ensure_ascii=False)}];")
            graph.append("}")
            st.graphviz_chart("\n".join(graph), use_container_width=True)
        if rapid_view:
            quick_rows = []
            for node in data.get("nodes", []):
                quick_rows.append({
                    "Concept": str(node.get("title", "Concept")),
                    "Remember": re.sub(r"\s+", " ", str(node.get("explanation", ""))).strip(),
                    "Formula / Keywords": str(node.get("formula", "")),
                    "Example cue": str(node.get("example", "")),
                })
            if quick_rows:
                st.markdown("#### Quick-recall sheet")
                st.dataframe(quick_rows, use_container_width=True, hide_index=True)
                revision_lines = [f"# {data.get('chapter_title', chapter)} — Rapid Revision", str(data.get("overview", ""))]
                for row in quick_rows:
                    revision_lines.extend([f"## {row['Concept']}", f"**Remember:** {row['Remember']}", f"**Formula / Keywords:** {row['Formula / Keywords']}", f"**Example cue:** {row['Example cue']}"])
                st.download_button(
                    "Download Rapid Revision Sheet",
                    "\n\n".join(revision_lines).encode("utf-8"),
                    file_name="rapid_revision_map.md",
                    mime="text/markdown",
                    key="cm_download_rapid_revision",
                )
        elif map_view == "Detailed Concept Map":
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
