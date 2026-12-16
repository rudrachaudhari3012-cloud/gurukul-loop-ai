
"""AI Concept Mapper + Chapter Notebook
AB SCHOOL LOOP AI
Supports English, Gujarati and Hindi.
"""

import json
import re
import os
import streamlit as st
from google import genai


MODEL = "gemini-3.5-flash-lite"

LANG_NAMES = {
    "English": "English",
    "ગુજરાતી": "Gujarati",
    "ગુજરાતી (Gujarati)": "Gujarati",
    "ગુજરાતી": "Gujarati",
    "ગુજરાતી": "Gujarati",
    "ગુજરાતી": "Gujarati",
    "हिन्दी": "Hindi",
    "Gujarati": "Gujarati",
    "Hindi": "Hindi",
}

LANG_OPTIONS = ["English", "ગુજરાતી", "हिन्दी"]


# ---------------------------------------------------------
# GEMINI CLIENT
# ---------------------------------------------------------

def _client():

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

    return genai.Client(api_key=key)


def _json_response(prompt, system):

    response = _client().models.generate_content(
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

    return json.loads(raw)


# ---------------------------------------------------------
# AI CONCEPT MAP GENERATOR
# ---------------------------------------------------------

def make_concept_map(
    student_class,
    subject,
    chapter,
    language,
    topics,
    profile=None,
):

    system = """
    You are an expert school curriculum teacher.
    Return accurate, student-friendly JSON only.
    Never invent official syllabus claims.
    """

    prompt = f"""
Create a chapter concept map for:

Class: {student_class}
Subject: {subject}
Chapter: {chapter}

Language: {LANG_NAMES.get(language, language)}

Topics supplied:
{json.dumps(topics, ensure_ascii=False)}

Student learning profile:
{json.dumps(profile or {}, ensure_ascii=False)}

Return JSON in this structure:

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

Instructions:
- Include all supplied topics.
- Group concepts logically.
- Explain prerequisite relationships.
- Create 8-24 nodes according to chapter breadth.
- Preserve scientific terms and formulas accurately.
- Adapt explanation depth and examples to the learning profile.
- Do not infer IQ or diagnosis.
- Use curriculum-grounded content only.
- All student-facing text must be in the selected language.
"""

    data = _json_response(prompt, system)

    if not isinstance(data.get("nodes"), list) or not data["nodes"]:
        raise ValueError(
            "AI એ યોગ્ય Concept Map બનાવ્યો નથી. ફરી પ્રયાસ કરો."
        )

    return data


# ---------------------------------------------------------
# AI NOTEBOOK GENERATOR
# ---------------------------------------------------------

def make_notebook(
    student_class,
    subject,
    chapter,
    language,
    topics,
    profile=None,
):

    system = """
    You are a careful textbook-aligned school teacher.
    Create original notes, not copied textbook passages.
    Return valid JSON only.
    """

    prompt = f"""
Create a complete, original student-friendly digital notebook.

Class: {student_class}
Subject: {subject}
Chapter: {chapter}

Language: {LANG_NAMES.get(language, language)}

Topics:
{json.dumps(topics, ensure_ascii=False)}

Learning profile:
{json.dumps(profile or {}, ensure_ascii=False)}

Return JSON:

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

Instructions:
- Cover every supplied topic in order.
- Make notes comprehensive but clear.
- Use original explanations.
- Include equations only when relevant.
- Avoid unsupported facts.
- Never claim exact NCERT wording.
- All student-facing text must be in the selected language.
"""

    data = _json_response(prompt, system)

    if not isinstance(data.get("sections"), list) or not data["sections"]:
        raise ValueError(
            "Notebook યોગ્ય રીતે બની નથી. ફરી પ્રયાસ કરો."
        )

    return data


# ---------------------------------------------------------
# NOTEBOOK MARKDOWN EXPORT
# ---------------------------------------------------------

def _notebook_md(book):

    lines = [
        f"# {book.get('title', 'Chapter Notebook')}",
        book.get("intro", ""),
    ]

    for sec in book.get("sections", []):

        lines += [
            f"## {sec.get('topic', 'Topic')}",
            sec.get("explanation", ""),
        ]

        fields = [
            ("key_points", "Key points"),
            ("formula_or_terms", "Formula / Terms"),
            ("quick_recall", "Quick recall"),
            ("practice_questions", "Practice"),
        ]

        for field, label in fields:

            lines.append(f"### {label}")

            for item in sec.get(field, []):
                lines.append(f"- {item}")

        lines.append(
            f"**Worked example:** {sec.get('worked_example', '')}"
        )

        lines.append(
            f"**Common mistake:** {sec.get('common_mistake', '')}"
        )

    lines += [
        "## Summary",
        book.get("chapter_summary", ""),
        "## Revision Checklist",
    ]

    for item in book.get("revision_checklist", []):
        lines.append(f"- [ ] {item}")

    return "\n\n".join(lines)


# ---------------------------------------------------------
# MAIN CONCEPT MAPPER
# ---------------------------------------------------------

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
    Compatible with the app.py function call:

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

    event_logger and supabase_client are optional.
    """

    st.markdown(
        """
        <style>

        .cm-hero {
            background:
                radial-gradient(
                    circle at 85% 20%,
                    rgba(79,70,229,0.38),
                    transparent 35%
                ),
                linear-gradient(
                    120deg,
                    #080D27 0%,
                    #142B59 48%,
                    #34216D 100%
                );

            border: 1px solid rgba(147,197,253,0.22);
            border-radius: 22px;
            padding: 30px 28px;
            margin-bottom: 22px;
            color: white;
            position: relative;
            overflow: hidden;
        }

        .cm-hero h1 {
            color: white;
            font-size: 30px;
            font-weight: 850;
            margin-bottom: 9px;
        }

        .cm-hero p {
            color: #D9E7FF;
            font-size: 15px;
            margin-bottom: 0;
        }

        .cm-pill {
            display: inline-block;
            background: rgba(96,165,250,0.18);
            border: 1px solid rgba(147,197,253,0.35);
            color: #C7E5FF;
            border-radius: 30px;
            padding: 6px 13px;
            font-size: 12px;
            font-weight: 700;
            margin-bottom: 13px;
        }

        .cm-hero-glow {
            position: absolute;
            width: 190px;
            height: 190px;
            right: 35px;
            top: -65px;
            border-radius: 50%;
            background: rgba(59,130,246,0.20);
            filter: blur(35px);
            pointer-events: none;
        }

        </style>

        <div class="cm-hero">
            <div class="cm-hero-glow"></div>
            <div class="cm-pill">
                SMART LEARNING · AI POWERED
            </div>
            <h1>✦ AI Concept Mapper</h1>
            <p>
                Understand concepts, discover connections
                and build your personalized chapter notebook.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption(
        "Class → Subject → Chapter → Language → "
        "Personalized Concept Map + Notebook"
    )

    # -----------------------------------------------------
    # STUDENT CLASS
    # -----------------------------------------------------

    grade = user.get("grade") or "Class 9"

    if grade == "Not applicable":

        st.warning(
            "Concept Mapper માટે વિદ્યાર્થીનું ધોરણ "
            "profile માં પસંદ હોવું જરૂરી છે."
        )

        return

    # -----------------------------------------------------
    # LANGUAGE
    # -----------------------------------------------------

    if default_language not in LANG_OPTIONS:
        default_language = "English"

    if "cm_lang" not in st.session_state:
        st.session_state["cm_lang"] = default_language

    lang = st.selectbox(
        "🌐 Learning Language",
        LANG_OPTIONS,
        key="cm_lang",
    )

    # -----------------------------------------------------
    # SUBJECTS
    # -----------------------------------------------------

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

    # -----------------------------------------------------
    # LOAD CHAPTERS
    # -----------------------------------------------------

    if st.button(
        "📖 Load Complete Chapter List",
        type="primary",
        key="cm_load_chapters",
    ):

        try:

            with st.spinner("Curriculum chapters loading..."):

                chapters = chapter_fn(
                    grade,
                    subject,
                    edition=edition,
                )

                st.session_state["cm_chapters"] = chapters or []

                st.session_state.pop("cm_topics", None)
                st.session_state.pop("cm_map_result", None)
                st.session_state.pop("cm_notebook_result", None)

        except Exception as exc:

            st.error(f"Chapter loading error: {exc}")
            return

    chapters = st.session_state.get("cm_chapters", [])

    if not chapters:

        st.info("પહેલા Chapter List Load કરો.")
        return

    # -----------------------------------------------------
    # SELECT CHAPTER
    # -----------------------------------------------------

    chapter = st.selectbox(
        "📘 Choose Chapter",
        chapters,
        key="cm_chapter",
    )

    # -----------------------------------------------------
    # LOAD TOPICS
    # -----------------------------------------------------

    if st.button(
        "Load Chapter Topics",
        key="cm_load_topics",
    ):

        try:

            with st.spinner("Chapter topics loading..."):

                topics = topic_fn(
                    grade,
                    subject,
                    chapter,
                    edition=edition,
                )

                st.session_state["cm_topics"] = topics or []

                st.session_state.pop("cm_map_result", None)
                st.session_state.pop("cm_notebook_result", None)

        except Exception as exc:

            st.error(f"Topic loading error: {exc}")
            return

    topics = st.session_state.get("cm_topics", [])

    if not topics:

        st.info(
            "Chapter પસંદ કર્યા પછી Load Chapter Topics પર ક્લિક કરો."
        )

        return

    st.markdown("### Chapter Topics")

    st.write(" · ".join(topics))

    # -----------------------------------------------------
    # STUDENT PROFILE
    # -----------------------------------------------------

    profile = {}

    if profile_fn:

        try:
            profile = profile_fn(user.get("id")) or {}

        except Exception:
            profile = {}

    # -----------------------------------------------------
    # GENERATE CONCEPT MAP
    # -----------------------------------------------------

    st.divider()

    st.markdown("### 🧠 Personalized Concept Map")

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
                    f"{user.get('id')}|{grade}|"
                    f"{subject}|{chapter}|{lang}"
                )

        except Exception as exc:

            st.error(f"Concept Map Error: {exc}")

    # -----------------------------------------------------
    # DISPLAY CONCEPT MAP
    # -----------------------------------------------------

    data = st.session_state.get("cm_map_result")

    current_key = (
        f"{user.get('id')}|{grade}|"
        f"{subject}|{chapter}|{lang}"
    )

    if (
        data
        and st.session_state.get("cm_map_key") == current_key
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

            nid = str(
                node.get("id", node.get("title", "node"))
            ).replace('"', "'")

            title = str(
                node.get("title", nid)
            ).replace('"', "'")

            graph.append(
                f'"{nid}" [label="{title}"];'
            )

        for edge in data.get("connections", []):

            a = str(
                edge.get("from", "")
            ).replace('"', "'")

            b = str(
                edge.get("to", "")
            ).replace('"', "'")

            label = str(
                edge.get("label", "")
            ).replace('"', "'")

            graph.append(
                f'"{a}" -> "{b}" [label="{label}"];'
            )

        graph.append("}")

        st.graphviz_chart(
            "\n".join(graph),
            use_container_width=True,
        )

        st.markdown("### Concept Explanations")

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

    # -----------------------------------------------------
    # CHAPTER NOTEBOOK
    # -----------------------------------------------------

    st.divider()

    st.markdown("### 📒 Chapter Notebook")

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

                st.session_state["cm_notebook_result"] = book
                st.session_state["cm_notebook_key"] = current_key

        except Exception as exc:

            st.error(f"Notebook Error: {exc}")

    book = st.session_state.get("cm_notebook_result")

    if (
        book
        and st.session_state.get("cm_notebook_key") == current_key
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
                f"Page {i} · {sec.get('topic', 'Topic')}",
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

                        st.markdown(f"**{label}**")

                        for value in values:
                            st.markdown(f"- {value}")

                if sec.get("worked_example"):

                    st.markdown(
                        f"**Worked Example:** "
                        f"{sec['worked_example']}"
                    )

                if sec.get("common_mistake"):

                    st.warning(
                        sec["common_mistake"]
                    )

        st.markdown("### Chapter Summary")

        st.write(
            book.get("chapter_summary", "")
        )

        st.markdown("### Revision Checklist")

        for item in book.get("revision_checklist", []):

            st.markdown(f"- [ ] {item}")

        st.download_button(
            "⬇️ Download Notebook (Markdown)",
            _notebook_md(book).encode("utf-8"),
            file_name="chapter_notebook.md",
            mime="text/markdown",
        )
