
"""
AB SCHOOL LOOP AI
AI CONCEPT MAPPER + CHAPTER NOTEBOOK

Features:
- Premium Hero Banner
- English, Gujarati and Hindi
- Gemini AI Concept Map
- Chapter Notebook
- Concept Explanations
- Graphviz Visualization
- Markdown Download
- Fresh Gemini Client for every request
- Compatible with existing app.py arguments
"""

import os
import re
import json
import streamlit as st
from google import genai


# =========================================================
# CONFIGURATION
# =========================================================

MODEL = "gemini-3.5-flash-lite"

LANG_NAMES = {
    "English": "English",
    "ગુજરાતી": "Gujarati",
    "हिन्दी": "Hindi",
    "Gujarati": "Gujarati",
    "Hindi": "Hindi",
}

LANG_OPTIONS = [
    "English",
    "ગુજરાતી",
    "हिन्दी",
]


# =========================================================
# GEMINI API KEY
# =========================================================

def _get_gemini_api_key():

    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = ""

    if not key:
        key = os.getenv("GEMINI_API_KEY", "")

    if not key:
        raise ValueError(
            "GEMINI_API_KEY Streamlit Secrets માં ઉમેરો."
        )

    return key


# =========================================================
# GEMINI JSON RESPONSE
# =========================================================

def _json_response(prompt, system):

    api_key = _get_gemini_api_key()
    last_error = None

    for attempt in range(2):

        client = None

        try:

            # Create a fresh client for every request.
            client = genai.Client(
                api_key=api_key
            )

            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config={
                    "system_instruction": system,
                    "temperature": 0.25,
                    "response_mime_type": "application/json",
                    "max_output_tokens": 8192,
                },
            )

            raw = (response.text or "").strip()

            raw = re.sub(
                r"^```(?:json)?\s*|\s*```$",
                "",
                raw,
                flags=re.I,
            )

            if not raw:
                raise ValueError(
                    "Gemini API એ ખાલી response આપ્યો."
                )

            result = json.loads(raw)

            if not isinstance(result, dict):
                raise ValueError(
                    "Gemini API એ valid JSON object આપ્યો નથી."
                )

            return result

        except Exception as exc:

            last_error = exc
            error_text = str(exc).lower()

            # Retry only if client is closed.
            if (
                "client has been closed" in error_text
                or "client is closed" in error_text
            ):
                continue

            raise

        finally:

            if client is not None:
                try:
                    client.close()
                except Exception:
                    pass

    raise RuntimeError(
        f"Gemini request failed after retry: {last_error}"
    )


# =========================================================
# AI CONCEPT MAP GENERATOR
# =========================================================

def make_concept_map(
    student_class,
    subject,
    chapter,
    language,
    topics,
    profile=None,
):

    selected_language = LANG_NAMES.get(
        language,
        language,
    )

    system = """
You are an expert school curriculum teacher.

Create accurate, detailed and student-friendly
educational content.

Return valid JSON only.

Never invent official syllabus claims.
Use original explanations.
"""

    prompt = f"""
Create a complete chapter concept map.

CLASS: {student_class}
SUBJECT: {subject}
CHAPTER: {chapter}

OUTPUT LANGUAGE: {selected_language}

CHAPTER TOPICS:
{json.dumps(topics, ensure_ascii=False)}

STUDENT LEARNING PROFILE:
{json.dumps(profile or {}, ensure_ascii=False)}

Return JSON using this exact structure:

{{
    "chapter_title": "string",
    "overview": "string",

    "nodes": [
        {{
            "id": "string",
            "title": "string",
            "explanation": "string",
            "example": "string",
            "formula": "string",
            "prerequisite": "string",
            "practice": "string",
            "difficulty": "Foundation|Core|Advanced"
        }}
    ],

    "connections": [
        {{
            "from": "string",
            "to": "string",
            "label": "string"
        }}
    ]
}}

IMPORTANT INSTRUCTIONS:

1. Include all supplied chapter topics.
2. Organize concepts logically.
3. Explain relationships between concepts.
4. Create 8-24 nodes depending on chapter size.
5. Preserve scientific terms and formulas accurately.
6. Give useful examples.
7. Explain prerequisites.
8. Give practice suggestions.
9. Do not infer IQ or diagnose students.
10. All student-facing text must be in {selected_language}.
11. Use curriculum-grounded content.
12. Return valid JSON only.
"""

    data = _json_response(
        prompt,
        system,
    )

    if (
        not isinstance(data.get("nodes"), list)
        or not data["nodes"]
    ):
        raise ValueError(
            "AI એ યોગ્ય Concept Map બનાવ્યો નથી. ફરી પ્રયાસ કરો."
        )

    return data


# =========================================================
# AI NOTEBOOK GENERATOR
# =========================================================

def make_notebook(
    student_class,
    subject,
    chapter,
    language,
    topics,
    profile=None,
):

    selected_language = LANG_NAMES.get(
        language,
        language,
    )

    system = """
You are an expert school teacher.

Create comprehensive, original and textbook-aligned
educational notes.

Do not copy textbook passages.

Return valid JSON only.
"""

    prompt = f"""
Create a complete digital chapter notebook.

CLASS: {student_class}
SUBJECT: {subject}
CHAPTER: {chapter}

OUTPUT LANGUAGE: {selected_language}

TOPICS:
{json.dumps(topics, ensure_ascii=False)}

STUDENT LEARNING PROFILE:
{json.dumps(profile or {}, ensure_ascii=False)}

Return JSON using this structure:

{{
    "title": "string",
    "intro": "string",

    "sections": [
        {{
            "topic": "string",
            "explanation": "string",
            "key_points": ["string"],
            "formula_or_terms": ["string"],
            "worked_example": "string",
            "common_mistake": "string",
            "quick_recall": ["string"],
            "practice_questions": ["string"]
        }}
    ],

    "chapter_summary": "string",

    "revision_checklist": ["string"]
}}

IMPORTANT:

1. Cover every supplied topic in order.
2. Explain concepts clearly and completely.
3. Include relevant formulas.
4. Include worked examples where useful.
5. Include common mistakes.
6. Include quick revision points.
7. Include practice questions.
8. Avoid unsupported facts.
9. Use original explanations.
10. Do not claim exact NCERT wording.
11. All student-facing text must be in {selected_language}.
12. Return valid JSON only.
"""

    data = _json_response(
        prompt,
        system,
    )

    if (
        not isinstance(data.get("sections"), list)
        or not data["sections"]
    ):
        raise ValueError(
            "Notebook યોગ્ય રીતે બની નથી. ફરી પ્રયાસ કરો."
        )

    return data


# =========================================================
# NOTEBOOK MARKDOWN EXPORT
# =========================================================

def _notebook_md(book):

    lines = [
        f"# {book.get('title', 'Chapter Notebook')}",
        book.get("intro", ""),
    ]

    for sec in book.get("sections", []):

        lines.extend([
            f"## {sec.get('topic', 'Topic')}",
            sec.get("explanation", ""),
        ])

        fields = [
            ("key_points", "Key Points"),
            ("formula_or_terms", "Formula / Terms"),
            ("quick_recall", "Quick Recall"),
            ("practice_questions", "Practice Questions"),
        ]

        for field, label in fields:

            values = sec.get(field, [])

            if values:

                lines.append(
                    f"### {label}"
                )

                for value in values:
                    lines.append(
                        f"- {value}"
                    )

        if sec.get("worked_example"):
            lines.append(
                f"**Worked Example:** {sec['worked_example']}"
            )

        if sec.get("common_mistake"):
            lines.append(
                f"**Common Mistake:** {sec['common_mistake']}"
            )

    lines.extend([
        "## Chapter Summary",
        book.get("chapter_summary", ""),
        "## Revision Checklist",
    ])

    for item in book.get("revision_checklist", []):
        lines.append(
            f"- [ ] {item}"
        )

    return "\n\n".join(lines)


# =========================================================
# GRAPHVIZ TEXT ESCAPE
# =========================================================

def _graph_escape(value):

    value = str(value or "")

    value = value.replace("\\", "\\\\")
    value = value.replace('"', '\\"')
    value = value.replace("\n", " ")

    return value


# =========================================================
# MAIN RENDER FUNCTION
# =========================================================

def render_concept_mapper(
    st,
    user,
    chapter_fn,
    topic_fn,
    profile_fn=None,
    default_language="English",
    event_logger=None,
    supabase_client=None,
):

    """
    Compatible with existing app.py call:

    render_concept_mapper(
        st,
        user,
        _concept_chapters,
        _concept_topics,
        _concept_profile,
        default_language=...,
        event_logger=...,
        supabase_client=...
    )
    """

    # =====================================================
    # PREMIUM HERO BANNER
    # =====================================================

    st.html("""
    <style>

    .cm-hero {
        background:
            radial-gradient(
                circle at 85% 20%,
                rgba(79, 70, 229, 0.38),
                transparent 35%
            ),
            linear-gradient(
                120deg,
                #080D27 0%,
                #142B59 48%,
                #34216D 100%
            );

        border: 1px solid rgba(147, 197, 253, 0.22);
        border-radius: 22px;
        padding: 32px 30px;
        margin-bottom: 22px;
        color: #FFFFFF;
        position: relative;
        overflow: hidden;
        font-family: Arial, sans-serif;
    }

    .cm-hero h1 {
        color: #FFFFFF !important;
        font-size: 31px;
        font-weight: 850;
        margin: 12px 0 10px 0;
        line-height: 1.25;
    }

    .cm-hero p {
        color: #D9E7FF !important;
        font-size: 15px;
        line-height: 1.7;
        margin: 0;
        max-width: 650px;
    }

    .cm-pill {
        display: inline-block;
        background: rgba(96, 165, 250, 0.18);
        border: 1px solid rgba(147, 197, 253, 0.35);
        color: #C7E5FF !important;
        border-radius: 30px;
        padding: 7px 14px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1.2px;
    }

    .cm-hero-glow {
        position: absolute;
        width: 190px;
        height: 190px;
        right: 35px;
        top: -65px;
        border-radius: 50%;
        background: rgba(59, 130, 246, 0.22);
        filter: blur(35px);
        pointer-events: none;
    }

    </style>

    <div class="cm-hero">

        <div class="cm-hero-glow"></div>

        <div class="cm-pill">
            SMART LEARNING · AI POWERED
        </div>

        <h1>AI Concept Mapper</h1>

        <p>
            Understand concepts, discover connections
            and build your personalized chapter notebook.
        </p>

    </div>
    """)

    st.caption(
        "Class → Subject → Chapter → Language → "
        "Personalized Concept Map + Notebook"
    )

    # =====================================================
    # STUDENT CLASS
    # =====================================================

    grade = user.get("grade") or "Class 9"

    if grade == "Not applicable":

        st.warning(
            "Concept Mapper માટે વિદ્યાર્થીનું ધોરણ "
            "profile માં પસંદ હોવું જરૂરી છે."
        )

        return

    # =====================================================
    # LANGUAGE SELECTION
    # =====================================================

    if default_language not in LANG_OPTIONS:
        default_language = "English"

    if "cm_lang" not in st.session_state:
        st.session_state["cm_lang"] = default_language

    lang = st.selectbox(
        "🌐 Learning Language",
        LANG_OPTIONS,
        key="cm_lang",
    )

    # =====================================================
    # SUBJECT SELECTION
    # =====================================================

    subjects_by_class = {

        "Class 6": [
            "Mathematics",
            "Science",
            "Social Science",
            "English",
            "Gujarati",
            "Hindi",
        ],

        "Class 7": [
            "Mathematics",
            "Science",
            "Social Science",
            "English",
            "Gujarati",
            "Hindi",
        ],

        "Class 8": [
            "Mathematics",
            "Science",
            "Social Science",
            "English",
            "Gujarati",
            "Hindi",
        ],

        "Class 9": [
            "Mathematics",
            "Science",
            "Social Science",
            "English",
            "Gujarati",
            "Hindi",
        ],

        "Class 10": [
            "Mathematics",
            "Science",
            "Social Science",
            "English",
            "Gujarati",
            "Hindi",
        ],

        "Class 11": [
            "Physics",
            "Chemistry",
            "Mathematics",
            "Biology",
            "English",
        ],

        "Class 12": [
            "Physics",
            "Chemistry",
            "Mathematics",
            "Biology",
            "English",
        ],
    }

    subjects = subjects_by_class.get(
        grade,
        ["Mathematics", "Science", "English"],
    )

    subject = st.selectbox(
        "📚 Choose Subject",
        subjects,
        key="cm_subject",
    )

    edition = "2025-26"

    # =====================================================
    # LOAD CHAPTERS
    # =====================================================

    if st.button(
        "📖 Load Complete Chapter List",
        type="primary",
        key="cm_load_chapters",
    ):

        try:

            with st.spinner(
                "Curriculum chapters loading..."
            ):

                chapters = chapter_fn(
                    grade,
                    subject,
                    edition=edition,
                )

                st.session_state["cm_chapters"] = (
                    chapters or []
                )

                st.session_state.pop(
                    "cm_topics",
                    None,
                )

                st.session_state.pop(
                    "cm_map_result",
                    None,
                )

                st.session_state.pop(
                    "cm_notebook_result",
                    None,
                )

        except Exception as exc:

            st.error(
                f"Chapter loading error: {exc}"
            )

            return

    chapters = st.session_state.get(
        "cm_chapters",
        [],
    )

    if not chapters:

        st.info(
            "પહેલા Chapter List Load કરો."
        )

        return

    # =====================================================
    # CHAPTER SELECTION
    # =====================================================

    chapter = st.selectbox(
        "📘 Choose Chapter",
        chapters,
        key="cm_chapter",
    )

    # =====================================================
    # LOAD TOPICS
    # =====================================================

    if st.button(
        "Load Chapter Topics",
        key="cm_load_topics",
    ):

        try:

            with st.spinner(
                "Chapter topics loading..."
            ):

                topics = topic_fn(
                    grade,
                    subject,
                    chapter,
                    edition=edition,
                )

                st.session_state["cm_topics"] = (
                    topics or []
                )

                st.session_state.pop(
                    "cm_map_result",
                    None,
                )

                st.session_state.pop(
                    "cm_notebook_result",
                    None,
                )

        except Exception as exc:

            st.error(
                f"Topic loading error: {exc}"
            )

            return

    topics = st.session_state.get(
        "cm_topics",
        [],
    )

    if not topics:

        st.info(
            "Chapter પસંદ કર્યા પછી Load Chapter Topics પર ક્લિક કરો."
        )

        return

    st.markdown("### Chapter Topics")

    st.write(
        " · ".join(topics)
    )

    # =====================================================
    # STUDENT PROFILE
    # =====================================================

    profile = {}

    if profile_fn:

        try:

            profile = profile_fn(
                user.get("id")
            ) or {}

        except Exception:
            profile = {}

    # =====================================================
    # RESULT KEY
    # =====================================================

    current_key = (
        f"{user.get('id')}|{grade}|"
        f"{subject}|{chapter}|{lang}"
    )

    # =====================================================
    # GENERATE CONCEPT MAP
    # =====================================================

    st.divider()

    st.markdown(
        "### 🧠 Personalized Concept Map"
    )

    if st.button(
        "✨ Generate My Concept Map",
        type="primary",
        key="cm_generate",
    ):

        try:

            with st.spinner(
                "તમારા Concepts Map થઈ રહ્યા છે..."
            ):

                result = make_concept_map(
                    grade,
                    subject,
                    chapter,
                    lang,
                    topics,
                    profile,
                )

                st.session_state["cm_map_result"] = result

                st.session_state["cm_map_key"] = (
                    current_key
                )

                # Optional activity logging.
                if event_logger:

                    try:
                        event_logger(
                            "AI Concept Map Generated"
                        )
                    except Exception:
                        pass

        except Exception as exc:

            st.error(
                f"Concept Map Error: {exc}"
            )

    # =====================================================
    # DISPLAY CONCEPT MAP
    # =====================================================

    data = st.session_state.get(
        "cm_map_result"
    )

    if (
        data
        and st.session_state.get("cm_map_key")
        == current_key
    ):

        st.subheader(
            data.get("chapter_title", chapter)
        )

        st.info(
            data.get("overview", "")
        )

        graph = [
            "digraph ConceptMap {",

            'graph [bgcolor="transparent", '
            'rankdir=TB, nodesep="0.45", ranksep="0.65"];',

            'node [shape=box, style="rounded,filled", '
            'fillcolor="#10233B", color="#36D9C5", '
            'fontcolor="white", fontname="Arial", '
            'margin="0.18,0.12"];',

            'edge [color="#168DFF", fontcolor="#9B7BFF", '
            'fontname="Arial"];',
        ]

        for node in data.get("nodes", []):

            nid = _graph_escape(
                node.get(
                    "id",
                    node.get("title", "node"),
                )
            )

            title = _graph_escape(
                node.get("title", nid)
            )

            graph.append(
                f'"{nid}" [label="{title}"];'
            )

        for edge in data.get("connections", []):

            source = _graph_escape(
                edge.get("from", "")
            )

            target = _graph_escape(
                edge.get("to", "")
            )

            label = _graph_escape(
                edge.get("label", "")
            )

            graph.append(
                f'"{source}" -> "{target}" '
                f'[label="{label}"];'
            )

        graph.append("}")

        try:

            st.graphviz_chart(
                "\n".join(graph),
                use_container_width=True,
            )

        except Exception:

            st.warning(
                "Visual map display થઈ શક્યો નથી. "
                "નીચે Concept Explanations ઉપલબ્ધ છે."
            )

        st.markdown(
            "### Concept Explanations"
        )

        for i, node in enumerate(
            data.get("nodes", []),
            1,
        ):

            with st.expander(
                f"{i}. {node.get('title', 'Concept')} · "
                f"{node.get('difficulty', 'Core')}"
            ):

                st.write(
                    node.get("explanation", "")
                )

                if node.get("formula"):

                    st.markdown(
                        f"**Formula / Key Terms:** "
                        f"{node['formula']}"
                    )

                if node.get("prerequisite"):

                    st.markdown(
                        f"**Prerequisite:** "
                        f"{node['prerequisite']}"
                    )

                if node.get("example"):

                    st.markdown(
                        f"**Example:** "
                        f"{node['example']}"
                    )

                if node.get("practice"):

                    st.markdown(
                        f"**Try This:** "
                        f"{node['practice']}"
                    )

    # =====================================================
    # CHAPTER NOTEBOOK
    # =====================================================

    st.divider()

    st.markdown(
        "### 📒 Chapter Notebook"
    )

    if st.button(
        "📝 Create Complete Chapter Notebook",
        key="cm_make_notebook",
    ):

        try:

            with st.spinner(
                "તમારી Chapter Notebook તૈયાર થઈ રહી છે..."
            ):

                book = make_notebook(
                    grade,
                    subject,
                    chapter,
                    lang,
                    topics,
                    profile,
                )

                st.session_state[
                    "cm_notebook_result"
                ] = book

                st.session_state[
                    "cm_notebook_key"
                ] = current_key

                # Optional activity logging.
                if event_logger:

                    try:
                        event_logger(
                            "AI Chapter Notebook Generated"
                        )
                    except Exception:
                        pass

        except Exception as exc:

            st.error(
                f"Notebook Error: {exc}"
            )

    # =====================================================
    # DISPLAY NOTEBOOK
    # =====================================================

    book = st.session_state.get(
        "cm_notebook_result"
    )

    if (
        book
        and st.session_state.get("cm_notebook_key")
        == current_key
    ):

        st.subheader(
            book.get("title", chapter)
        )

        st.write(
            book.get("intro", "")
        )

        for i, sec in enumerate(
            book.get("sections", []),
            1,
        ):

            with st.expander(
                f"Page {i} · "
                f"{sec.get('topic', 'Topic')}",
                expanded=(i == 1),
            ):

                st.write(
                    sec.get("explanation", "")
                )

                fields = [
                    ("Key Points", "key_points"),
                    ("Formula / Terms", "formula_or_terms"),
                    ("Quick Recall", "quick_recall"),
                    ("Practice", "practice_questions"),
                ]

                for label, field in fields:

                    values = sec.get(field, [])

                    if values:

                        st.markdown(
                            f"**{label}**"
                        )

                        for value in values:

                            st.markdown(
                                f"- {value}"
                            )

                if sec.get("worked_example"):

                    st.markdown(
                        f"**Worked Example:** "
                        f"{sec['worked_example']}"
                    )

                if sec.get("common_mistake"):

                    st.warning(
                        sec["common_mistake"]
                    )

        st.markdown(
            "### Chapter Summary"
        )

        st.write(
            book.get("chapter_summary", "")
        )

        st.markdown(
            "### Revision Checklist"
        )

        for item in book.get(
            "revision_checklist",
            [],
        ):

            st.markdown(
                f"- [ ] {item}"
            )

        st.download_button(
            "⬇️ Download Notebook (Markdown)",
            _notebook_md(book).encode("utf-8"),
            file_name="chapter_notebook.md",
            mime="text/markdown",
        )
