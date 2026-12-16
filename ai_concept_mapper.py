
"""AI Concept Mapper + Notebook for AB SCHOOL LOOP AI."""

import json
import re
import streamlit as st
from google import genai


MODEL = "gemini-3.5-flash-lite"

LANG_NAMES = {
    "English": "English",
    "ગુજરાતી": "Gujarati",
    "हिन्दी": "Hindi",
    "Gujarati": "Gujarati",
    "Hindi": "Hindi"
}


# ============================================================
# GEMINI API
# ============================================================

def _client():
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = ""

    if not key:
        import os
        key = os.getenv("GEMINI_API_KEY", "")

    if not key:
        raise ValueError("GEMINI_API_KEY is missing in Streamlit Secrets.")

    return genai.Client(api_key=key)


def _json_response(prompt, system):

    response = _client().models.generate_content(
        model=MODEL,
        contents=prompt,
        config={
            "system_instruction": system,
            "temperature": 0.25,
            "response_mime_type": "application/json",
            "max_output_tokens": 8192
        }
    )

    raw = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        (response.text or "").strip(),
        flags=re.I
    )

    return json.loads(raw)


# ============================================================
# AI CONCEPT MAP GENERATOR
# ============================================================

def make_concept_map(
    student_class,
    subject,
    chapter,
    language,
    topics,
    profile=None
):

    selected_language = LANG_NAMES.get(language, language)

    system = (
        "You are an expert school curriculum teacher. "
        "Return accurate, student-friendly JSON only. "
        "Never invent official syllabus claims."
    )

    prompt = f"""
Create a chapter concept map for
{student_class}, {subject}, {chapter}.

IMPORTANT LANGUAGE RULE:
Write ALL student-facing content in {selected_language}.

This includes:
- Chapter title
- Overview
- Concept titles
- Explanations
- Examples
- Prerequisites
- Practice questions
- Connection labels

Keep scientific and mathematical terminology accurate.
Where useful, show the English scientific term in brackets.

Topics supplied:
{json.dumps(topics, ensure_ascii=False)}

Student learning profile:
{json.dumps(profile or {}, ensure_ascii=False)}

Return JSON:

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

Include all supplied topics.
Group logically.
Explain prerequisite relationships.
Create 8-24 nodes according to chapter breadth.
Preserve scientific terms and formulas accurately.
Adapt explanation depth and examples to the profile.
Do not infer IQ or diagnosis.
Use only curriculum-grounded content.
"""

    data = _json_response(prompt, system)

    if not isinstance(data.get("nodes"), list) or not data["nodes"]:
        raise ValueError(
            "AI could not create a valid concept map. Please retry."
        )

    return data


# ============================================================
# AI STUDY NOTEBOOK GENERATOR
# ============================================================

def make_notebook(
    student_class,
    subject,
    chapter,
    language,
    topics,
    profile=None
):

    selected_language = LANG_NAMES.get(language, language)

    system = (
        "You are a careful textbook-aligned school teacher. "
        "Create original notes, not copied textbook passages. "
        "Return valid JSON only."
    )

    prompt = f"""
Create a complete, original student-friendly digital notebook
for {student_class}, {subject}, chapter {chapter}.

IMPORTANT LANGUAGE RULE:
Write ALL student-facing content in {selected_language}.

This includes:
- Notebook title and introduction
- Topic explanations
- Definitions
- Key points
- Formulas and terms
- Worked examples
- Common mistakes
- Quick revision
- Practice questions and answers
- Chapter summary
- Revision checklist

Keep standard scientific terminology and formulas accurate.
Where useful, include English technical terms in brackets.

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

Cover every topic and subtopic in the supplied order.
Make notes comprehensive but clear.
Use original explanations.
Include equations only when relevant.
Never claim exact NCERT wording.
Do not invent unsupported facts.
"""

    data = _json_response(prompt, system)

    if not isinstance(data.get("sections"), list) or not data["sections"]:
        raise ValueError(
            "Notebook generation failed. Please retry."
        )

    return data


# ============================================================
# PREMIUM HERO BANNER
# ============================================================

def _render_concept_hero():

    st.markdown("""
    <style>

    .cm-hero {
        position: relative;
        overflow: hidden;
        padding: 34px 32px;
        min-height: 255px;
        border-radius: 22px;
        margin-bottom: 22px;

        border: 1px solid rgba(196,181,253,0.25);

        background:
            radial-gradient(
                circle at 88% 15%,
                rgba(124,58,237,0.48),
                transparent 32%
            ),
            radial-gradient(
                circle at 65% 100%,
                rgba(79,70,229,0.22),
                transparent 38%
            ),
            linear-gradient(
                110deg,
                #09091F 0%,
                #15113B 43%,
                #302071 75%,
                #43218B 100%
            );

        box-shadow: 0 14px 38px rgba(15,10,55,0.25);
    }

    .cm-hero::before {
        content: "";
        position: absolute;
        inset: 0;

        background-image: radial-gradient(
            rgba(255,255,255,0.18) 1px,
            transparent 1px
        );

        background-size: 23px 23px;
        opacity: 0.22;
        pointer-events: none;
    }

    .cm-orbit {
        position: absolute;
        width: 205px;
        height: 205px;

        right: 8%;
        top: 50%;
        transform: translateY(-50%);

        border: 1px solid rgba(196,181,253,0.25);
        border-radius: 50%;

        box-shadow:
            0 0 0 25px rgba(196,181,253,0.035),
            0 0 0 55px rgba(196,181,253,0.025);

        display: flex;
        align-items: center;
        justify-content: center;
        pointer-events: none;
    }

    .cm-orbit-inner {
        width: 135px;
        height: 135px;
        border-radius: 50%;
        border: 1px solid rgba(196,181,253,0.3);

        display: flex;
        align-items: center;
        justify-content: center;

        background: radial-gradient(
            circle,
            rgba(124,58,237,0.25),
            transparent 70%
        );
    }

    .cm-orbit-center {
        width: 82px;
        height: 82px;
        border-radius: 50%;

        display: flex;
        align-items: center;
        justify-content: center;

        color: white;
        font-size: 36px;

        background: linear-gradient(
            135deg,
            #312E81,
            #7C3AED
        );

        border: 2px solid rgba(196,181,253,0.5);
        box-shadow: 0 0 25px rgba(139,92,246,0.6);
    }

    .cm-light {
        position: absolute;
        width: 11px;
        height: 11px;
        border-radius: 50%;
        pointer-events: none;
    }

    .cm-light-one {
        background: #14B8A6;
        right: 29%;
        top: 48%;
        box-shadow: 0 0 14px #14B8A6;
    }

    .cm-light-two {
        background: #C4B5FD;
        right: 5%;
        top: 39%;
        box-shadow: 0 0 14px #C4B5FD;
    }

    .cm-hero-content {
        position: relative;
        z-index: 2;
        max-width: 720px;
    }

    .cm-kicker {
        display: inline-block;
        padding: 9px 16px;
        border-radius: 30px;

        color: #E0D7FF;
        background: rgba(196,181,253,0.10);
        border: 1px solid rgba(196,181,253,0.25);

        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1.7px;
        margin-bottom: 15px;
    }

    .cm-hero h1 {
        color: #FFFFFF !important;
        font-size: clamp(26px, 3.2vw, 39px);
        font-weight: 850;
        letter-spacing: -1.2px;
        margin: 0 0 12px 0;
    }

    .cm-highlight {
        margin: 12px 0;
        font-size: 19px;
        font-weight: 800;
        letter-spacing: 0.5px;
    }

    .cm-highlight span:nth-child(1) {
        color: #A5B4FC;
    }

    .cm-highlight span:nth-child(2) {
        color: #C4B5FD;
    }

    .cm-highlight span:nth-child(3) {
        color: #5EEAD4;
    }

    .cm-hero p {
        color: #D4D1ED !important;
        font-size: 15px;
        line-height: 1.8;
        margin: 0;
        max-width: 650px;
    }

    @media(max-width:700px) {
        .cm-hero {
            padding: 24px 20px;
            min-height: 220px;
        }

        .cm-orbit {
            right: -110px;
            opacity: 0.35;
        }

        .cm-hero-content {
            max-width: 100%;
        }
    }

    </style>

    <div class="cm-hero">

        <div class="cm-hero-content">

            <div class="cm-kicker">
                ✦ YOUR PERSONAL KNOWLEDGE UNIVERSE
            </div>

            <h1>🧠 AI Concept Mapper</h1>

            <div class="cm-highlight">
                <span>Explore</span> ·
                <span>Connect</span> ·
                <span>Understand</span>
            </div>

            <p>
                Transform complex chapters into connected visual concepts,
                understand important relationships and create your own
                personalized AI-powered study notebook.
            </p>

        </div>

        <div class="cm-orbit">
            <div class="cm-orbit-inner">
                <div class="cm-orbit-center">✦</div>
            </div>
        </div>

        <div class="cm-light cm-light-one"></div>
        <div class="cm-light cm-light-two"></div>

    </div>
    """, unsafe_allow_html=True)


# ============================================================
# MAIN CONCEPT MAPPER
# ============================================================

def render_concept_mapper(
    st,
    user,
    chapter_fn,
    topic_fn,
    profile_fn=None,
    default_language="English",
    event_logger=None
):

    # HERO BANNER
    _render_concept_hero()

    st.caption(
        "Class → Subject → Chapter → Language → "
        "Personalized Concept Map + Notebook"
    )

    grade = user.get("grade") or "Class 9"

    if grade == "Not applicable":
        st.warning(
            "A student class must be selected in the profile "
            "to use the Concept Mapper."
        )
        return

    # --------------------------------------------------------
    # LANGUAGE SELECTION
    # --------------------------------------------------------

    language_options = [
        "English",
        "ગુજરાતી",
        "हिन्दी"
    ]

    if default_language not in language_options:
        default_language = "English"

    lang = st.selectbox(
        "🌐 Select Your Learning Language",
        options=language_options,
        index=language_options.index(default_language),
        key="cm_learning_language"
    )

    st.caption(
        f"Your selected learning language: {lang}"
    )

    # --------------------------------------------------------
    # CURRICULUM SELECTION
    # --------------------------------------------------------

    board = st.selectbox(
        "Curriculum / Board",
        ["GSEB / GCERT", "NCERT / CBSE"],
        key="cm_board"
    )

    subjects_by_class = {

        "Class 6": [
            "Mathematics", "Science", "Social Science",
            "English", "Gujarati", "Hindi", "Sanskrit"
        ],

        "Class 7": [
            "Mathematics", "Science", "Social Science",
            "English", "Gujarati", "Hindi", "Sanskrit"
        ],

        "Class 8": [
            "Mathematics", "Science", "Social Science",
            "English", "Gujarati", "Hindi", "Sanskrit"
        ],

        "Class 9": [
            "Mathematics", "Science", "Social Science",
            "English", "Gujarati", "Hindi", "Sanskrit"
        ],

        "Class 10": [
            "Mathematics", "Science", "Social Science",
            "English", "Gujarati", "Hindi", "Sanskrit"
        ],

        "Class 11": [
            "Physics", "Chemistry", "Mathematics",
            "Biology", "English", "Gujarati",
            "Accountancy", "Economics", "Statistics",
            "Business Studies", "Computer Science"
        ],

        "Class 12": [
            "Physics", "Chemistry", "Mathematics",
            "Biology", "English", "Gujarati",
            "Accountancy", "Economics", "Statistics",
            "Business Studies", "Computer Science"
        ]
    }

    subjects = subjects_by_class.get(grade, [])

    if not subjects:
        st.warning(
            "Choose a Class 6–12 student account to use the Concept Mapper."
        )
        return

    subject = st.selectbox(
        "Choose subject",
        subjects,
        key="cm_subject"
    )

    edition = "2026-27"

    if "GSEB" in board:

        st.caption(
            "Curriculum reference: Gujarat State School Textbook Board. "
            "Confirm chapter titles with the current school textbook."
        )

        st.markdown(
            "[Official Gujarat textbook portal](https://gsbstb.online/)"
        )

    else:

        st.caption(
            "Curriculum reference: NCERT. "
            "Confirm chapter titles with the current school textbook."
        )

        st.markdown(
            "[Official NCERT textbook portal](https://ncert.nic.in/textbook.php)"
        )

    # --------------------------------------------------------
    # CHAPTER LIST
    # --------------------------------------------------------

    if st.button(
        "Load complete chapter list",
        type="primary",
        key="cm_load_chapters"
    ):

        try:

            with st.spinner("Loading curriculum chapters..."):

                chapters = chapter_fn(
                    grade,
                    subject,
                    edition=edition,
                    board=board
                )

                st.session_state["cm_chapters"] = chapters

                st.session_state["cm_chapter_context"] = (
                    f"{grade}|{board}|{subject}|{edition}"
                )

                st.session_state.pop("cm_topics", None)
                st.session_state.pop("cm_topic_context", None)

        except Exception as exc:
            st.error(f"Chapter loading error: {exc}")

    chapters = st.session_state.get("cm_chapters", [])

    if (
        st.session_state.get("cm_chapter_context")
        != f"{grade}|{board}|{subject}|{edition}"
    ):
        chapters = []

    if not chapters:
        st.info("First load the chapter list.")
        return

    chapter = st.selectbox(
        "Choose chapter",
        chapters,
        key="cm_chapter"
    )

    # --------------------------------------------------------
    # TOPIC LOADING
    # --------------------------------------------------------

    if st.button(
        "Load chapter topics",
        key="cm_load_topics"
    ):

        try:

            with st.spinner("Loading chapter topics..."):

                st.session_state["cm_topics"] = topic_fn(
                    grade,
                    subject,
                    chapter,
                    edition=edition,
                    board=board
                )

                st.session_state["cm_topic_context"] = (
                    f"{grade}|{board}|{subject}|{chapter}|{edition}"
                )

        except Exception as exc:
            st.error(f"Topic loading error: {exc}")

    topics = st.session_state.get("cm_topics", [])

    if (
        st.session_state.get("cm_topic_context")
        != f"{grade}|{board}|{subject}|{chapter}|{edition}"
    ):
        topics = []

    if not topics:
        st.info("Select a chapter and load its topics.")
        return

    st.markdown("**Chapter Topics**")
    st.write(" · ".join(topics))

    # --------------------------------------------------------
    # PERSONALIZED LEARNING PROFILE
    # --------------------------------------------------------

    try:

        profile = (
            profile_fn(user.get("id"))
            if profile_fn else {}
        )

        if not isinstance(profile, dict):
            profile = {}

    except Exception:
        profile = {}

    # --------------------------------------------------------
    # UNIQUE GENERATION KEY
    # --------------------------------------------------------

    key = (
        f"{user.get('id')}|{grade}|{board}|"
        f"{subject}|{chapter}|{lang}"
    )

    # --------------------------------------------------------
    # GENERATE CONCEPT MAP
    # --------------------------------------------------------

    if st.button(
        "✨ Generate My Personalized Concept Map",
        type="primary",
        key="cm_generate"
    ):

        try:

            with st.spinner("Creating your personalized concept map..."):

                result = make_concept_map(
                    grade,
                    subject,
                    chapter,
                    lang,
                    topics,
                    profile
                )

                st.session_state["cm_map_result"] = result
                st.session_state["cm_map_key"] = key

                if event_logger:

                    event_logger(
                        "concept_map_generated",
                        subject,
                        chapter,
                        (
                            f"Language: {lang}; nodes: "
                            f"{len(result.get('nodes', []))}"
                        )
                    )

        except Exception as exc:
            st.error(f"Concept map error: {exc}")

    # --------------------------------------------------------
    # DISPLAY CONCEPT MAP
    # --------------------------------------------------------

    data = st.session_state.get("cm_map_result")

    if (
        data
        and st.session_state.get("cm_map_key") == key
    ):

        st.subheader(
            data.get("chapter_title", chapter)
        )

        st.info(
            data.get("overview", "")
        )

        graph = [
            "digraph ConceptMap {",

            'graph [bgcolor="transparent", rankdir=TB, nodesep="0.45", ranksep="0.65"];',

            'node [shape=box, style="rounded,filled", fillcolor="#10233B", color="#36D9C5", fontcolor="white", fontname="Arial", margin="0.18,0.12"];',

            'edge [color="#168DFF", fontcolor="#9B7BFF", fontname="Arial"];'
        ]

        node_ids = set()

        for index, node in enumerate(data.get("nodes", []), 1):

            raw_id = str(
                node.get("id", f"node_{index}")
            )

            nid = re.sub(
                r"[^A-Za-z0-9_]",
                "_",
                raw_id
            ) or f"node_{index}"

            if nid in node_ids:
                nid = f"{nid}_{index}"

            node_ids.add(nid)
            node["_safe_id"] = nid

            title = str(
                node.get("title", nid)
            )

            graph.append(
                f"{json.dumps(nid)} "
                f"[label={json.dumps(title, ensure_ascii=False)}];"
            )

        raw_to_safe = {
            str(n.get("id", f"node_{i}")): n.get("_safe_id")
            for i, n in enumerate(data.get("nodes", []), 1)
        }

        for edge in data.get("connections", []):

            a = raw_to_safe.get(
                str(edge.get("from", ""))
            )

            b = raw_to_safe.get(
                str(edge.get("to", ""))
            )

            if a and b:

                label = str(
                    edge.get("label", "")
                )

                graph.append(
                    f"{json.dumps(a)} -> {json.dumps(b)} "
                    f"[label={json.dumps(label, ensure_ascii=False)}];"
                )

        graph.append("}")

        st.graphviz_chart(
            "\n".join(graph),
            use_container_width=True
        )

        # CONCEPT DETAILS

        for i, node in enumerate(data.get("nodes", []), 1):

            with st.expander(
                f"{i}. {node.get('title', 'Concept')} · "
                f"{node.get('difficulty', 'Core')}"
            ):

                st.write(
                    node.get("explanation", "")
                )

                if node.get("formula"):
                    st.markdown(
                        f"**Formula / Key terms:** {node['formula']}"
                    )

                if node.get("prerequisite"):
                    st.markdown(
                        f"**Prerequisite:** {node['prerequisite']}"
                    )

                if node.get("example"):
                    st.markdown(
                        f"**Example:** {node['example']}"
                    )

                if node.get("practice"):
                    st.markdown(
                        f"**Try this:** {node['practice']}"
                    )

    # ========================================================
    # AI CHAPTER NOTEBOOK
    # ========================================================

    st.divider()

    st.markdown("### 📒 AI Chapter Notebook")

    st.caption(
        f"Your notebook will be generated in {lang}."
    )

    if st.button(
        "✨ Create Complete Chapter Notebook",
        key="cm_make_notebook"
    ):

        try:

            with st.spinner("Preparing your study notebook..."):

                book = make_notebook(
                    grade,
                    subject,
                    chapter,
                    lang,
                    topics,
                    profile
                )

                st.session_state["cm_notebook_result"] = book
                st.session_state["cm_notebook_key"] = key

                if event_logger:

                    event_logger(
                        "chapter_notebook_generated",
                        subject,
                        chapter,
                        (
                            f"Language: {lang}; sections: "
                            f"{len(book.get('sections', []))}"
                        )
                    )

        except Exception as exc:
            st.error(f"Notebook error: {exc}")

    book = st.session_state.get("cm_notebook_result")

    # --------------------------------------------------------
    # DISPLAY NOTEBOOK
    # --------------------------------------------------------

    if (
        book
        and st.session_state.get("cm_notebook_key") == key
    ):

        st.subheader(
            book.get("title", chapter)
        )

        st.write(
            book.get("intro", "")
        )

        for i, sec in enumerate(book.get("sections", []), 1):

            with st.expander(
                f"Page {i} · {sec.get('topic', 'Topic')}",
                expanded=(i == 1)
            ):

                st.write(
                    sec.get("explanation", "")
                )

                for label, field in [
                    ("Key Points", "key_points"),
                    ("Formula / Terms", "formula_or_terms"),
                    ("Quick Recall", "quick_recall"),
                    ("Practice Questions", "practice_questions")
                ]:

                    vals = sec.get(field, [])

                    if vals:

                        st.markdown(f"**{label}**")

                        for val in vals:
                            st.markdown(f"- {val}")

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

        # MARKDOWN DOWNLOAD

        st.download_button(
            "⬇️ Download Notebook (Markdown)",
            _notebook_md(book).encode("utf-8"),
            file_name="AB_School_Loop_AI_Chapter_Notes.md",
            mime="text/markdown"
        )


# ============================================================
# NOTEBOOK MARKDOWN EXPORT
# ============================================================

def _notebook_md(book):

    lines = [
        f"# {book.get('title', 'Chapter Notebook')}",
        book.get("intro", "")
    ]

    for sec in book.get("sections", []):

        lines += [
            f"## {sec.get('topic', 'Topic')}",
            sec.get("explanation", "")
        ]

        for field, label in [
            ("key_points", "Key Points"),
            ("formula_or_terms", "Formula / Terms"),
            ("quick_recall", "Quick Recall"),
            ("practice_questions", "Practice Questions")
        ]:

            lines += [
                f"### {label}"
            ] + [
                f"- {x}"
                for x in sec.get(field, [])
            ]

        lines += [
            f"**Worked Example:** "
            f"{sec.get('worked_example', '')}",

            f"**Common Mistake:** "
            f"{sec.get('common_mistake', '')}"
        ]

    lines += [
        "## Chapter Summary",
        book.get("chapter_summary", "")
    ]

    lines += [
        "## Revision Checklist"
    ]

    lines += [
        f"- [ ] {x}"
        for x in book.get("revision_checklist", [])
    ]

    return "\n\n".join(lines)
