"""AI Concept Mapper + Notebook for AB SCHOOL LOOP AI.
Uses the existing Gemini API secret and existing NCERT chapter/topic helpers.
"""
import json, re, time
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


def _is_temporary_api_error(exc):
    """Identify temporary Gemini throttling / availability failures."""
    message = str(exc).lower()
    markers = ("503", "429", "unavailable", "resource_exhausted",
               "too many requests", "high demand", "overloaded",
               "temporarily", "rate limit", "internal server error")
    return any(marker in message for marker in markers)


def _json_response(prompt, system, max_attempts=6):
    """
    Robust Gemini JSON call.
    Uses exponential backoff for 429/503 and retries malformed JSON separately.
    A fresh client is used per attempt to avoid stale client state.
    """
    delays = [3, 8, 15, 25, 40]
    last_error = None

    for attempt in range(max_attempts):
        client = None
        try:
            client = _client()
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config={
                    "system_instruction": system,
                    "temperature": 0.2,
                    "response_mime_type": "application/json",
                    "max_output_tokens": 8192,
                },
            )
            raw = (response.text or "").strip()
            raw = re.sub(r"^```(?:json)?\\s*|\\s*```$", "", raw, flags=re.I).strip()
            if not raw:
                raise ValueError("Gemini તરફથી ખાલી જવાબ મળ્યો.")
            try:
                return json.loads(raw)
            except json.JSONDecodeError as parse_error:
                # One compact repair request is more reliable than parsing a truncated payload.
                last_error = parse_error
                if attempt < max_attempts - 1:
                    prompt = (
                        "Return ONLY one complete valid JSON object matching the original request. "
                        "Do not use markdown fences or comments. Ensure all strings and arrays are closed.\\n\\n"
                        + prompt
                    )
                    time.sleep(delays[min(attempt, len(delays) - 1)])
                    continue
                raise ValueError(
                    "Gemini એ સંપૂર્ણ JSON આપ્યો નથી. આ request ફરીથી કરો; notebookમાં પહેલેથી બનેલા topics સાચવાયેલા રહેશે."
                ) from parse_error

        except Exception as exc:
            last_error = exc
            if attempt >= max_attempts - 1 or not _is_temporary_api_error(exc):
                raise
            time.sleep(delays[min(attempt, len(delays) - 1)])
        finally:
            if client is not None:
                try:
                    client.close()
                except Exception:
                    pass

    raise RuntimeError(f"Gemini request નિષ્ફળ ગઈ: {last_error}")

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
    return data

def make_notebook(student_class, subject, chapter, language, topics, profile=None,
                  completed_sections=None, progress_callback=None):
    """
    Generate one topic at a time so long chapters do not exceed one response limit.
    Completed sections can be passed back in after a temporary 429/503 failure.
    """
    system = (
        "You are a careful textbook-aligned school teacher. Create original notes, "
        "not copied textbook passages. Return one complete JSON object only."
    )
    sections = list(completed_sections or [])
    completed_topics = {str(x.get("topic", "")).strip() for x in sections}

    for topic in topics:
        topic_name = str(topic).strip()
        if not topic_name or topic_name in completed_topics:
            continue

        prompt = f"""Create detailed, original, student-friendly study notes for ONE topic of a chapter.
Class: {student_class}
Subject: {subject}
Chapter: {chapter}
Topic: {topic_name}
Language: {LANG_NAMES.get(language, language)}
Learning profile: {json.dumps(profile or {}, ensure_ascii=False)}

Return ONLY this JSON structure:
{{"topic": "{topic_name}", "explanation": "clear step-by-step explanation from basics to exam level", "key_points": ["..."], "formula_or_terms": ["..."], "worked_example": "fully solved example where relevant", "common_mistake": "...", "quick_recall": ["short recall fact/question"], "practice_questions": ["question with answer or answer key"]}}

Requirements:
- Explain the topic in a way a school student can understand independently.
- Include sub-concepts, definitions, logic, derivations or processes where relevant.
- Give formulas with symbol meanings and units where relevant.
- Include at least one worked example where the subject/topic allows it.
- Give 4-8 key points, 3-5 quick-recall prompts and 3-5 practice questions.
- Use original wording; never copy textbook passages or claim exact NCERT wording.
- Do not invent facts. If a detail is uncertain, say so briefly.
- Keep the JSON compact enough to be complete, but make the explanation genuinely useful."""

        result = _json_response(prompt, system, max_attempts=6)
        if not isinstance(result, dict) or not result.get("explanation"):
            raise ValueError(f"'{topic_name}' માટે યોગ્ય notes મળ્યાં નથી.")
        result["topic"] = topic_name
        sections.append(result)
        completed_topics.add(topic_name)
        if progress_callback:
            progress_callback(list(sections))

    return {
        "title": f"{chapter} — Complete Chapter Notebook",
        "intro": f"{student_class} · {subject} · Topic-wise original study notes",
        "sections": sections,
        "chapter_summary": (
            "All listed topics have been covered individually. Review the quick-recall "
            "points and practice questions for active revision."
        ),
        "revision_checklist": [
            f"Revise {str(topic)}" for topic in topics
        ],
    }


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
        with st.spinner("Curriculum chapters loading..."):
            chapters = chapter_fn(grade, subject, edition=edition, board=board)
            st.session_state["cm_chapters"] = chapters
            st.session_state["cm_chapter_context"] = f"{grade}|{board}|{subject}|{edition}"
    chapters = st.session_state.get("cm_chapters", [])
    if st.session_state.get("cm_chapter_context") != f"{grade}|{board}|{subject}|{edition}":
        chapters = []
    if not chapters:
        st.info("પહેલા chapter list load કરો.")
        return
    chapter = st.selectbox("Choose chapter", chapters, key="cm_chapter")
    if st.button("Load chapter topics", key="cm_load_topics"):
        with st.spinner("Chapter topics loading..."):
            st.session_state["cm_topics"] = topic_fn(grade, subject, chapter, edition=edition, board=board)
            st.session_state["cm_topic_context"] = f"{grade}|{board}|{subject}|{chapter}|{edition}"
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
            ["Detailed Concept Map", "⚡ Rapid Revision Map"],
            horizontal=True,
            key="cm_map_view",
            help="Rapid Revision Map compresses every generated concept into a quick visual scan for last-minute revision.",
        )
        rapid_view = map_view == "⚡ Rapid Revision Map"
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
        else:
            for i, node in enumerate(data.get("nodes", []), 1):
                with st.expander(f"{i}. {node.get('title','Concept')} · {node.get('difficulty','Core')}"):
                    st.write(node.get("explanation", ""))
                    if node.get("formula"): st.markdown(f"**Formula / Key terms:** {node['formula']}")
                    if node.get("prerequisite"): st.markdown(f"**Prerequisite:** {node['prerequisite']}")
                    if node.get("example"): st.markdown(f"**Example:** {node['example']}")
                    if node.get("practice"): st.markdown(f"**Try this:** {node['practice']}")
    st.divider()
    st.markdown("### 📒 Chapter Notebook")
    notebook_state_key = "cm_notebook_result"
    notebook_key_key = "cm_notebook_key"
    saved_book = st.session_state.get(notebook_state_key, {})
    saved_sections = saved_book.get("sections", []) if st.session_state.get(notebook_key_key) == key else []

    if saved_sections and len(saved_sections) < len(topics):
        st.info(
            f"Notebook progress: {len(saved_sections)} / {len(topics)} topics complete. "
            "જો Gemini busy થઈને અટકે, તો ફરી button દબાવો; તૈયાર થયેલા topics ફરીથી generate નહીં થાય."
        )

    if st.button("Create / Continue complete chapter notebook", key="cm_make_notebook"):
        try:
            st.session_state[notebook_key_key] = key
            with st.spinner("તમારી chapter notebook topic-by-topic તૈયાર થઈ રહી છે..."):
                def _save_notebook_progress(sections):
                    st.session_state[notebook_state_key] = {
                        "title": f"{chapter} — Complete Chapter Notebook",
                        "intro": f"{grade} · {subject} · Topic-wise original study notes",
                        "sections": sections,
                        "chapter_summary": "દરેક topic અલગથી સમજાવીને તૈયાર કરાયેલ chapter revision.",
                        "revision_checklist": [f"Revise {str(t)}" for t in topics],
                    }

                result = make_notebook(
                    grade, subject, chapter, lang, topics, profile,
                    completed_sections=saved_sections,
                    progress_callback=_save_notebook_progress,
                )
                st.session_state[notebook_state_key] = result
                st.session_state[notebook_key_key] = key
                if event_logger:
                    event_logger(
                        "chapter_notebook_generated", subject, chapter,
                        f"Language: {lang}; sections: {len(result.get('sections', []))}"
                    )
                st.success("Chapter Notebook તૈયાર થઈ ગઈ!")
        except Exception as exc:
            st.error(f"Notebook error: {exc}")
            partial = st.session_state.get(notebook_state_key, {})
            done = len(partial.get("sections", []))
            st.warning(
                f"{done} topic(s) તૈયાર છે. થોડા સમય પછી 'Create / Continue complete chapter notebook' "
                "દબાવો; તૈયાર થયેલા topics જળવાઈ રહેશે."
            )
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
