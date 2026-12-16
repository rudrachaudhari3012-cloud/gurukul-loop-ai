
"""
AB SCHOOL LOOP AI
AI CONCEPT MAPPER + CHAPTER NOTEBOOK

Features:
- Premium Hero Banner
- English / Gujarati / Hindi
- Gemini AI Concept Map
- Chapter Notebook
- Connected Concept Visualization
- PDF Notebook Download
- Safe JSON parsing for mathematical formulas
- Fresh Gemini Client for every request
- Existing chapter/topic/profile callbacks
- Compatible with app.py integration
"""

import os
import re
import json
import io
import streamlit as st

from google import genai

from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
)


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
        key = st.secrets.get(
            "GEMINI_API_KEY",
            "",
        )
    except Exception:
        key = ""

    if not key:
        key = os.getenv(
            "GEMINI_API_KEY",
            "",
        )

    if not key:
        raise ValueError(
            "GEMINI_API_KEY Streamlit Secrets માં ઉમેરો."
        )

    return key


# =========================================================
# SAFE JSON PARSER
# =========================================================

def _safe_json_loads(raw):

    raw = (raw or "").strip()

    # Remove Markdown code fences.
    raw = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        raw,
        flags=re.I,
    ).strip()

    # Extract JSON object.
    start = raw.find("{")
    end = raw.rfind("}")

    if start == -1 or end == -1 or end <= start:

        raise ValueError(
            "Gemini response માં valid JSON object મળ્યો નથી."
        )

    raw = raw[start:end + 1]

    # Fix invalid backslash escapes.
    # Examples:
    # \frac  -> \\frac
    # \alpha -> \\alpha
    #
    # Valid JSON escapes are preserved:
    # \n, \t, \", \\, \/, \b, \f, \r, \uXXXX

    raw = re.sub(
        r'\\(?!["\\/bfnrtu])',
        r'\\\\',
        raw,
    )

    try:

        return json.loads(raw)

    except json.JSONDecodeError as exc:

        raise ValueError(
            f"Gemini JSON parsing failed: {exc}"
        ) from exc


# =========================================================
# GEMINI JSON RESPONSE
# =========================================================

def _json_response(prompt, system):

    api_key = _get_gemini_api_key()

    last_error = None

    for attempt in range(2):

        client = None

        try:

            # Fresh client for each request.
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

            raw = (
                response.text or ""
            ).strip()

            if not raw:

                raise ValueError(
                    "Gemini API એ ખાલી response આપ્યો."
                )

            data = _safe_json_loads(raw)

            if not isinstance(data, dict):

                raise ValueError(
                    "Gemini એ valid JSON object આપ્યો નથી."
                )

            return data

        except Exception as exc:

            last_error = exc

            error_text = str(exc).lower()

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
        f"Gemini request failed: {last_error}"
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

Return accurate, student-friendly JSON only.

Never invent official syllabus claims.
Use original explanations.
Preserve mathematical and scientific accuracy.
"""

    prompt = f"""
Create a chapter concept map for:

CLASS: {student_class}
SUBJECT: {subject}
CHAPTER: {chapter}

OUTPUT LANGUAGE:
{selected_language}

TOPICS SUPPLIED:
{json.dumps(topics, ensure_ascii=False)}

STUDENT LEARNING PROFILE:
{json.dumps(profile or {}, ensure_ascii=False)}

Return a JSON object with this structure:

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

INSTRUCTIONS:

1. Include all supplied topics.
2. Group concepts logically.
3. Explain prerequisite relationships.
4. Create 8-24 nodes according to chapter breadth.
5. Preserve scientific terms and formulas accurately.
6. Give useful examples.
7. Give practice suggestions.
8. Do not infer IQ or diagnose students.
9. Use curriculum-grounded content.
10. All student-facing text must be in {selected_language}.
11. Escape all backslashes correctly in JSON strings.
12. Never return invalid JSON escape sequences.
13. Return valid JSON without Markdown code fences.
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
            "AI એ યોગ્ય concept map બનાવ્યો નથી. ફરી પ્રયાસ કરો."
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
You are a careful textbook-aligned school teacher.

Create original notes, not copied textbook passages.

Return valid JSON only.
Preserve mathematical formulas accurately.
"""

    prompt = f"""
Create a complete, original student-friendly digital notebook.

CLASS: {student_class}
SUBJECT: {subject}
CHAPTER: {chapter}

OUTPUT LANGUAGE:
{selected_language}

TOPICS:
{json.dumps(topics, ensure_ascii=False)}

STUDENT LEARNING PROFILE:
{json.dumps(profile or {}, ensure_ascii=False)}

Return a JSON object with this structure:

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

INSTRUCTIONS:

1. Cover every supplied topic in order.
2. Explain concepts clearly and completely.
3. Include relevant formulas.
4. Include worked examples where useful.
5. Include common mistakes.
6. Include quick revision points.
7. Include practice questions.
8. Avoid unsupported facts.
9. Use original explanations.
10. Never claim exact NCERT wording.
11. All student-facing text must be in {selected_language}.
12. Escape all backslashes correctly in JSON strings.
13. Write mathematical formulas using JSON-safe notation.
14. Never return invalid JSON escape sequences.
15. Return valid JSON without Markdown code fences.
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
# PDF FONT REGISTRATION
# =========================================================

def _register_pdf_font(language):

    font_dir = os.path.join(
        os.path.dirname(
            os.path.abspath(__file__)
        ),
        "assets",
        "fonts",
    )

    font_files = {
        "English": (
            "NotoSans-Regular.ttf",
            "NotoSans-Bold.ttf",
        ),

        "ગુજરાતી": (
            "NotoSansGujarati-Regular.ttf",
            "NotoSansGujarati-Bold.ttf",
        ),

        "हिन्दी": (
            "NotoSansDevanagari-Regular.ttf",
            "NotoSansDevanagari-Bold.ttf",
        ),
    }

    regular_file, bold_file = font_files.get(
        language,
        font_files["English"],
    )

    regular_path = os.path.join(
        font_dir,
        regular_file,
    )

    bold_path = os.path.join(
        font_dir,
        bold_file,
    )

    if not os.path.exists(regular_path):

        raise FileNotFoundError(
            f"Missing PDF font: {regular_file}"
        )

    if not os.path.exists(bold_path):

        raise FileNotFoundError(
            f"Missing PDF font: {bold_file}"
        )

    regular_name = "CMNotebookRegular"
    bold_name = "CMNotebookBold"

    registered = pdfmetrics.getRegisteredFontNames()

    if regular_name not in registered:

        pdfmetrics.registerFont(
            TTFont(
                regular_name,
                regular_path,
            )
        )

    if bold_name not in registered:

        pdfmetrics.registerFont(
            TTFont(
                bold_name,
                bold_path,
            )
        )

    pdfmetrics.registerFontFamily(
        regular_name,
        normal=regular_name,
        bold=bold_name,
        italic=regular_name,
        boldItalic=bold_name,
    )

    return regular_name, bold_name


# =========================================================
# NOTEBOOK PDF GENERATOR
# =========================================================

def _notebook_pdf(
    book,
    language="English",
):

    buffer = io.BytesIO()

    regular_font, bold_font = _register_pdf_font(
        language
    )

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=book.get(
            "title",
            "Chapter Notebook",
        ),
        author="AB SCHOOL LOOP AI",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CMTitle",
        parent=styles["Title"],
        fontName=bold_font,
        fontSize=21,
        leading=28,
        textColor=colors.HexColor("#172554"),
        alignment=1,
        spaceAfter=16,
    )

    heading_style = ParagraphStyle(
        "CMHeading",
        parent=styles["Heading2"],
        fontName=bold_font,
        fontSize=15,
        leading=21,
        textColor=colors.HexColor("#3730A3"),
        spaceBefore=14,
        spaceAfter=8,
    )

    subheading_style = ParagraphStyle(
        "CMSubheading",
        parent=styles["Heading3"],
        fontName=bold_font,
        fontSize=11,
        leading=16,
        textColor=colors.HexColor("#0F766E"),
        spaceBefore=9,
        spaceAfter=5,
    )

    body_style = ParagraphStyle(
        "CMBody",
        parent=styles["BodyText"],
        fontName=regular_font,
        fontSize=9.5,
        leading=15,
        textColor=colors.HexColor("#263247"),
        spaceAfter=7,
    )

    story = []

    def add_text(value, style=body_style):

        safe_text = escape(
            str(value or "")
        )

        safe_text = safe_text.replace(
            "\n",
            "<br/>",
        )

        story.append(
            Paragraph(
                safe_text,
                style,
            )
        )

        story.append(
            Spacer(1, 4)
        )

    def add_list(items):

        for item in items or []:

            add_text(
                "• " + str(item)
            )

    # Title
    add_text(
        book.get(
            "title",
            "Chapter Notebook",
        ),
        title_style,
    )

    # Introduction
    add_text(
        book.get("intro", "")
    )

    # Topic sections
    for index, sec in enumerate(
        book.get("sections", []),
        1,
    ):

        add_text(
            f"{index}. {sec.get('topic', 'Topic')}",
            heading_style,
        )

        add_text(
            sec.get("explanation", "")
        )

        if sec.get("key_points"):

            add_text(
                "Key Points",
                subheading_style,
            )

            add_list(
                sec.get("key_points", [])
            )

        if sec.get("formula_or_terms"):

            add_text(
                "Formula / Important Terms",
                subheading_style,
            )

            add_list(
                sec.get("formula_or_terms", [])
            )

        if sec.get("worked_example"):

            add_text(
                "Worked Example",
                subheading_style,
            )

            add_text(
                sec.get("worked_example", "")
            )

        if sec.get("common_mistake"):

            add_text(
                "Common Mistake",
                subheading_style,
            )

            add_text(
                sec.get("common_mistake", "")
            )

        if sec.get("quick_recall"):

            add_text(
                "Quick Recall",
                subheading_style,
            )

            add_list(
                sec.get("quick_recall", [])
            )

        if sec.get("practice_questions"):

            add_text(
                "Practice Questions",
                subheading_style,
            )

            add_list(
                sec.get("practice_questions", [])
            )

    # Chapter summary
    add_text(
        "Chapter Summary",
        heading_style,
    )

    add_text(
        book.get("chapter_summary", "")
    )

    # Revision checklist
    add_text(
        "Revision Checklist",
        heading_style,
    )

    add_list(
        book.get("revision_checklist", [])
    )

    # Footer
    def add_page_number(canvas, document):

        canvas.saveState()

        canvas.setFont(
            regular_font,
            8,
        )

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawCentredString(
            A4[0] / 2,
            10 * mm,
            f"AB SCHOOL LOOP AI | Page {document.page}",
        )

        canvas.restoreState()

    doc.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    buffer.seek(0)

    return buffer.getvalue()


# =========================================================
# GRAPHVIZ ESCAPE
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

        border: 1px solid rgba(147,197,253,0.22);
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
        background: rgba(96,165,250,0.18);
        border: 1px solid rgba(147,197,253,0.35);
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
        background: rgba(59,130,246,0.22);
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
    # LANGUAGE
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
    # SUBJECT
    # =====================================================

    subjects_by_class = {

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
        [
            "Mathematics",
            "Science",
            "English",
        ],
    )

    subject = st.selectbox(
        "Choose subject",
        subjects,
        key="cm_subject",
    )

    edition = "2025-26"

    # =====================================================
    # LOAD CHAPTERS
    # =====================================================

    if st.button(
        "Load complete chapter list",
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
            "પહેલા chapter list load કરો."
        )

        return

    # =====================================================
    # CHAPTER SELECTION
    # =====================================================

    chapter = st.selectbox(
        "Choose chapter",
        chapters,
        key="cm_chapter",
    )

    # =====================================================
    # LOAD TOPICS
    # =====================================================

    if st.button(
        "Load chapter topics",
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
            "Chapter પસંદ કર્યા પછી topics load કરો."
        )

        return

    st.markdown(
        "**Chapter topics**"
    )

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
    # ACTIVITY LOGGER
    # =====================================================

    def log_activity(activity):

        if event_logger:

            try:
                event_logger(activity)
            except Exception:
                pass

    # =====================================================
    # GENERATE CONCEPT MAP
    # =====================================================

    st.divider()

    st.markdown(
        "### 🧠 Personalized Concept Map"
    )

    if st.button(
        "✨ Generate my personalized concept map",
        type="primary",
        key="cm_generate",
    ):

        try:

            with st.spinner(
                "તમારા concepts map થઈ રહ્યા છે..."
            ):

                result = make_concept_map(
                    grade,
                    subject,
                    chapter,
                    lang,
                    topics,
                    profile,
                )

                st.session_state[
                    "cm_map_result"
                ] = result

                st.session_state[
                    "cm_map_key"
                ] = current_key

                log_activity(
                    "AI Concept Map Generated"
                )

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
            data.get(
                "chapter_title",
                chapter,
            )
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

        except Exception as exc:

            st.warning(
                f"Concept visualization error: {exc}"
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
                        f"**Formula / Key terms:** "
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
                        f"**Try this:** "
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
        "Create complete chapter notebook",
        key="cm_make_notebook",
    ):

        try:

            with st.spinner(
                "તમારી chapter notebook તૈયાર થઈ રહી છે..."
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

                log_activity(
                    "AI Chapter Notebook Generated"
                )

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
            book.get(
                "title",
                chapter,
            )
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
                    ("Key points", "key_points"),
                    ("Formula / Terms", "formula_or_terms"),
                    ("Quick recall", "quick_recall"),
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
                        f"**Worked example:** "
                        f"{sec['worked_example']}"
                    )

                if sec.get("common_mistake"):

                    st.warning(
                        sec["common_mistake"]
                    )

        st.markdown(
            "### Chapter summary"
        )

        st.write(
            book.get("chapter_summary", "")
        )

        st.markdown(
            "### Revision checklist"
        )

        for item in book.get(
            "revision_checklist",
            [],
        ):

            st.markdown(
                f"- [ ] {item}"
            )

        # =================================================
        # PDF DOWNLOAD
        # =================================================

        try:

            pdf_data = _notebook_pdf(
                book,
                lang,
            )

            st.download_button(
                "📄 Download Chapter Notebook (PDF)",
                data=pdf_data,
                file_name="AB_School_Chapter_Notebook.pdf",
                mime="application/pdf",
                key="cm_download_pdf",
                type="primary",
            )

        except Exception as exc:

            st.error(
                f"PDF generation error: {exc}"
            )
