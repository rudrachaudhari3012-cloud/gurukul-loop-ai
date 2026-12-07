
import os
import json
import re
import time
from google import genai


# ==========================================
# CONFIGURATION
# ==========================================

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

SYSTEM_PROMPT = """
You are AB SCHOOL LOOP AI Coach.
You are a friendly, intelligent school assistant.
Help students understand school subjects, explain difficult topics simply,
help with homework step by step, generate practice questions, give study tips,
and encourage independent thinking. Support Gujarati, English, Hindi and other
languages the student uses. Keep all responses suitable for school students.
"""

QUIZ_SYSTEM_PROMPT = """
You are the private assessment engine inside AB SCHOOL LOOP AI.
Create accurate, curriculum-appropriate quizzes using the student's class,
subject, chapter and selected topic.

When student notes are not supplied, use established NCERT textbook knowledge.

Match the language of the supplied topic/content.

Return ONLY valid JSON with this exact structure:
{
  "title": "short quiz title",
  "language": "language name",
  "questions": [
    {
      "type": "mcq | true_false | multiple_select",
      "question": "question text",
      "options": ["option A", "option B", "option C", "option D"],
      "correct_answers": [0],
      "explanation": "clear explanation",
      "difficulty": "Easy | Medium | Hard",
      "concept": "concept tested"
    }
  ]
}

Rules:
- Normally generate 10 questions for short topics,
  15 for medium and 20 for long topics.
- Never pad a short topic with repetitive questions.
- Mix Easy, Medium and Hard questions.
- Include MCQ, true/false, multiple-select and reasoning questions.
- True/false must have exactly two options.
- MCQ must have four options.
- Multiple-select must have four options.
- correct_answers uses zero-based indexes.
- Every question must have an unambiguous answer.
- Explanations must teach the concept.
- Avoid duplicate questions.
- Do not invent facts outside supplied source material.
"""


# ==========================================
# GEMINI CLIENT
# ==========================================

def _get_client(api_key=None):

    key = api_key or os.getenv("GEMINI_API_KEY")

    if not key:
        raise ValueError(
            "GEMINI_API_KEY is missing. "
            "Add it to Streamlit Secrets."
        )

    return genai.Client(api_key=key)


# ==========================================
# SAFE JSON PARSER
# ==========================================

def _extract_json(response):

    if response is None:
        raise ValueError("Gemini returned an empty response object.")

    # First try structured parsed response
    parsed = getattr(response, "parsed", None)

    if isinstance(parsed, dict):
        return parsed

    if parsed is not None and hasattr(parsed, "model_dump"):
        parsed_data = parsed.model_dump()

        if isinstance(parsed_data, dict):
            return parsed_data

    # Then try normal text response
    try:
        raw = response.text
    except Exception:
        raw = None

    if not raw or not str(raw).strip():
        raise ValueError(
            "Gemini returned an empty response. "
            "The response may have been blocked or truncated."
        )

    raw = str(raw).strip()

    # Remove BOM
    raw = raw.lstrip("\ufeff")

    # Remove Markdown code fences
    raw = re.sub(
        r"^\s*```(?:json)?\s*",
        "",
        raw,
        flags=re.IGNORECASE
    )

    raw = re.sub(
        r"\s*```\s*$",
        "",
        raw
    )

    raw = raw.strip()

    # Direct JSON parsing
    try:
        data = json.loads(raw)

        if isinstance(data, dict):
            return data

    except json.JSONDecodeError:
        pass

    # Recover JSON object if extra text exists
    start = raw.find("{")
    end = raw.rfind("}")

    if start != -1 and end > start:

        json_part = raw[start:end + 1]

        try:
            data = json.loads(json_part)

            if isinstance(data, dict):
                return data

        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Gemini returned invalid JSON: {exc}"
            ) from exc

    raise ValueError(
        "Gemini did not return a valid JSON object."
    )


# ==========================================
# AI CHAT
# ==========================================

def create_ai_chat(api_key=None):

    client = _get_client(api_key)

    return client.chats.create(
        model=GEMINI_MODEL,
        config={
            "system_instruction": SYSTEM_PROMPT,
            "temperature": 0.7
        }
    )


# ==========================================
# AI QUIZ GENERATOR
# ==========================================

def generate_ai_quiz(
    api_key,
    student_class,
    subject,
    topic,
    content,
    previous_questions=None,
    previous_performance=None
):

    client = _get_client(api_key)

    previous_questions = previous_questions or []
    previous_performance = previous_performance or {}

    prompt = f"""
{QUIZ_SYSTEM_PROMPT}

STUDENT CLASS: {student_class}
SUBJECT: {subject}
TOPIC TITLE: {topic}

NCERT STUDY CONTEXT:
{content}

PREVIOUS PERFORMANCE:
{json.dumps(previous_performance, ensure_ascii=False)}

RECENT QUESTIONS TO AVOID:
{json.dumps(previous_questions[-50:], ensure_ascii=False)}

Generate a fresh quiz now.

Return ONLY valid JSON.
Generate 10 questions for a focused topic,
15 for a broad topic and more only when justified.
"""

    last_error = None

    for attempt in range(3):

        try:

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config={
                    "system_instruction": QUIZ_SYSTEM_PROMPT,
                    "temperature": 0.7,
                    "response_mime_type": "application/json"
                }
            )

            data = _extract_json(response)

            if not isinstance(data.get("questions"), list):
                raise ValueError(
                    "Quiz response does not contain a questions list."
                )

            cleaned = []

            for item in data["questions"]:

                if not isinstance(item, dict):
                    continue

                qtype = str(
                    item.get("type", "mcq")
                ).lower().strip()

                if qtype not in {
                    "mcq",
                    "true_false",
                    "multiple_select"
                }:
                    qtype = "mcq"

                question = str(
                    item.get("question", "")
                ).strip()

                options = item.get("options", [])
                correct = item.get("correct_answers", [])

                if not question:
                    continue

                if not isinstance(options, list) or len(options) < 2:
                    continue

                try:
                    correct = sorted({
                        int(x) for x in correct
                    })
                except (TypeError, ValueError):
                    continue

                if not correct:
                    continue

                if any(
                    x < 0 or x >= len(options)
                    for x in correct
                ):
                    continue

                if qtype != "multiple_select" and len(correct) != 1:
                    continue

                if qtype == "true_false" and len(options) != 2:
                    continue

                if qtype == "mcq" and len(options) != 4:
                    continue

                if qtype == "multiple_select" and len(options) != 4:
                    continue

                cleaned.append({
                    "type": qtype,
                    "question": question,
                    "options": [str(x) for x in options],
                    "correct_answers": correct,
                    "explanation": str(
                        item.get(
                            "explanation",
                            "Explanation not provided."
                        )
                    ).strip(),
                    "difficulty": str(
                        item.get("difficulty", "Medium")
                    ).title(),
                    "concept": str(
                        item.get("concept", topic)
                    ).strip()
                })

            if len(cleaned) < 10:
                raise ValueError(
                    f"Only {len(cleaned)} valid questions generated."
                )

            data["questions"] = cleaned

            return data

        except Exception as exc:

            last_error = str(exc)

            if attempt < 2:
                time.sleep(2 * (attempt + 1))

    raise ValueError(
        f"Quiz generation failed after retries: {last_error}"
    )


# ==========================================
# CURRICULUM LIST GENERATOR
# ==========================================

def _generate_curriculum_list(
    prompt,
    api_key=None,
    field_name="items"
):

    client = _get_client(api_key)

    delays = (2, 4, 8, 12)

    retry_markers = (
        "429",
        "500",
        "502",
        "503",
        "504",
        "unavailable",
        "resource_exhausted",
        "resource exhausted",
        "too many requests",
        "rate limit",
        "quota",
        "high demand",
        "overloaded",
        "deadline exceeded",
        "temporarily",
        "internal error",
        "invalid json",
        "empty response",
        "truncated",
        "did not return"
    )

    last_error = "Unknown Gemini error"

    current_prompt = prompt

    for attempt in range(len(delays) + 1):

        try:

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=current_prompt,
                config={
                    "temperature": 0.05,
                    "response_mime_type": "application/json",
                    "max_output_tokens": 8192
                }
            )

            data = _extract_json(response)

            if not isinstance(data, dict):
                raise ValueError(
                    "Gemini response is not a JSON object."
                )

            values = data.get(field_name)

            if not isinstance(values, list):
                raise ValueError(
                    f"Gemini response does not contain "
                    f"a valid {field_name} list."
                )

            cleaned = []
            seen = set()

            for value in values:

                if isinstance(value, str):

                    item = value.strip()

                elif isinstance(value, dict):

                    item = str(
                        value.get("title", "")
                    ).strip()

                else:
                    continue

                if not item:
                    continue

                key = item.casefold()

                if key not in seen:

                    cleaned.append(item)
                    seen.add(key)

            # Empty list is valid when the curriculum
            # cannot be reliably identified.
            return cleaned

        except Exception as exc:

            last_error = (
                str(exc) or exc.__class__.__name__
            )

            lowered = last_error.lower()

            is_retryable = any(
                marker in lowered
                for marker in retry_markers
            )

            if not is_retryable:
                break

            if attempt < len(delays):

                # Ask Gemini to repair the previous response.
                current_prompt = prompt + """

IMPORTANT RETRY INSTRUCTION:
Your previous response was empty or invalid.
Return a complete valid JSON object only.
Do not use Markdown code fences.
Do not include explanations outside JSON.
Do not truncate the list.
"""

                time.sleep(delays[attempt])

    raise ValueError(
        "Could not load the curriculum list after retrying. "
        f"Last Gemini error: {last_error}. "
        "Check GEMINI_API_KEY, model availability and API quota."
    )


# ==========================================
# NCERT / GSEB CHAPTER GENERATOR
# ==========================================

def generate_ncert_chapters(
    student_class,
    subject,
    api_key=None,
    edition="2025-26",
    board="NCERT"
):

    board_name = str(
        board or "NCERT"
    ).strip()

    if (
        "GSEB" in board_name.upper()
        or "GUJARAT" in board_name.upper()
    ):

        curriculum = (
            "Gujarat State Board (GSEB/GCERT) textbook"
        )

    else:

        curriculum = "NCERT textbook"

    prompt = f"""
You are building a complete school curriculum navigation list.

Return ONLY valid JSON in this exact shape:
{{"chapters":["Chapter 1 title","Chapter 2 title"]}}

TASK:
List EVERY chapter in the official {curriculum}
for academic session {edition},
class {student_class},
subject {subject}.

REQUIREMENTS:

- Enumerate the entire textbook from first chapter to last chapter.
- Do NOT return sample chapters or only popular chapters.
- Do NOT truncate the list.
- Preserve official chapter titles and textbook order.
- Include chapter numbers when useful.
- Do not mix chapters from another class or subject.
- Do not invent chapters.
- If the subject is not offered or cannot be identified reliably,
  return {{"chapters":[]}}.
- If the official textbook cannot be verified,
  return an empty list rather than guessing.
- Check the final chapter against the textbook contents.
- Return JSON only without Markdown.
"""

    return _generate_curriculum_list(
        prompt=prompt,
        api_key=api_key,
        field_name="chapters"
    )


# ==========================================
# NCERT / GSEB TOPIC GENERATOR
# ==========================================

def generate_ncert_topics(
    student_class,
    subject,
    chapter,
    api_key=None,
    edition="2025-26",
    board="NCERT"
):

    board_name = str(
        board or "NCERT"
    ).strip()

    if (
        "GSEB" in board_name.upper()
        or "GUJARAT" in board_name.upper()
    ):

        curriculum = "Gujarat State Board (GSEB/GCERT)"

    else:

        curriculum = "NCERT"

    prompt = f"""
You are building a complete chapter topic navigation list.

Return ONLY valid JSON in this exact shape:
{{"topics":["Topic 1","Topic 2"]}}

TEXTBOOK:
{curriculum} {edition}

CLASS: {student_class}
SUBJECT: {subject}
CHAPTER: {chapter}

REQUIREMENTS:

- List all meaningful main topics and subtopics.
- Include teachable concepts and section headings.
- Follow the natural textbook order.
- Do not stop after only three topics.
- Keep each item concise for a student selection menu.
- Do not include topics from other chapters.
- Do not invent unsupported headings.
- If the exact chapter cannot be identified reliably,
  return {{"topics":[]}}.
- If the textbook contents cannot be verified,
  return an empty list rather than guessing.
- Check that topics cover the entire chapter.
- Return valid JSON only without Markdown.
"""

    return _generate_curriculum_list(
        prompt=prompt,
        api_key=api_key,
        field_name="topics"
    )
