
import os
import json
import re
import time
import random
from functools import lru_cache
from google import genai
import streamlit as st
from favicon_helper import get_favicon

st.set_page_config(page_icon=get_favicon(), layout="wide")

# =====================================================
# CONFIGURATION
# =====================================================

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
).strip()

# Optional comma-separated fallback models.
# Configure GEMINI_FALLBACK_MODELS in Streamlit Secrets.
FALLBACK_MODELS = [
    x.strip()
    for x in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",")
    if x.strip()
]

MAX_RETRIES = 4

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

Match the language selected by the student.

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
- Include MCQ, true/false and multiple-select.
- True/false must have exactly two options.
- MCQ must have four options.
- Multiple-select must have four options.
- correct_answers uses zero-based indexes.
- Every question must have an unambiguous answer.
- Explanations must teach the concept.
- Avoid duplicate questions.
- Do not invent facts outside supplied source material.
"""


# =====================================================
# MODEL MANAGEMENT
# =====================================================

def _get_model_list():

    models = [GEMINI_MODEL] + FALLBACK_MODELS

    unique = []

    for model in models:
        if model and model not in unique:
            unique.append(model)

    return unique


def _get_client(api_key=None):

    key = api_key or os.getenv("GEMINI_API_KEY")

    if not key:
        raise ValueError(
            "GEMINI_API_KEY is missing. "
            "Add it to Streamlit Secrets."
        )

    return genai.Client(api_key=key)


# =====================================================
# ERROR HANDLING AND RETRIES
# =====================================================

def _is_retryable_error(exc):

    message = str(exc).lower()

    permanent_markers = (
        "api_key_invalid",
        "invalid api key",
        "api key not valid",
        "permission_denied",
        "unauthenticated",
        "authentication",
        "model not found",
        "not_found",
        "unsupported model",
        "invalid_argument",
        "billing account",
    )

    if any(x in message for x in permanent_markers):
        return False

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
        "timeout",
        "timed out",
        "connection",
    )

    return any(x in message for x in retry_markers)


def _generate_with_retry(
    client,
    contents,
    config=None,
    models=None,
    retries=MAX_RETRIES
):
    """
    Tries the primary model first.
    Retries temporary failures.
    Automatically moves to configured fallback models.
    """

    models = models or _get_model_list()

    errors = []

    for model in models:

        model_error = None

        for attempt in range(retries):

            try:

                return client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config
                )

            except Exception as exc:

                model_error = exc

                if not _is_retryable_error(exc):
                    break

                if attempt < retries - 1:

                    delay = min(
                        2 ** attempt + random.uniform(0.5, 1.5),
                        30
                    )

                    time.sleep(delay)

        errors.append(
            f"{model}: {model_error}"
        )

    raise RuntimeError(
        "All configured Gemini models failed. "
        + " | ".join(errors)
    )


# =====================================================
# SAFE JSON PARSER
# =====================================================

def _extract_json(response):

    if response is None:
        raise ValueError("Gemini returned an empty response.")

    parsed = getattr(response, "parsed", None)

    if isinstance(parsed, dict):
        return parsed

    if parsed is not None and hasattr(parsed, "model_dump"):

        parsed_data = parsed.model_dump()

        if isinstance(parsed_data, dict):
            return parsed_data

    try:
        raw = response.text
    except Exception:
        raw = None

    if not raw or not str(raw).strip():
        raise ValueError(
            "Gemini returned an empty response. "
            "The response may have been blocked or truncated."
        )

    raw = str(raw).strip().lstrip("\ufeff")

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

    try:

        data = json.loads(raw)

        if isinstance(data, dict):
            return data

    except json.JSONDecodeError:
        pass

    start = raw.find("{")
    end = raw.rfind("}")

    if start != -1 and end > start:

        try:

            data = json.loads(raw[start:end + 1])

            if isinstance(data, dict):
                return data

        except json.JSONDecodeError as exc:

            raise ValueError(
                f"Gemini returned invalid JSON: {exc}"
            ) from exc

    raise ValueError(
        "Gemini did not return a valid JSON object."
    )


# =====================================================
# AI CHAT
# =====================================================

def create_ai_chat(api_key=None):

    client = _get_client(api_key)

    errors = []

    for model in _get_model_list():

        try:

            return client.chats.create(
                model=model,
                config={
                    "system_instruction": SYSTEM_PROMPT,
                    "temperature": 0.7
                }
            )

        except Exception as exc:

            errors.append(f"{model}: {exc}")

            if not _is_retryable_error(exc):
                continue

    raise RuntimeError(
        "Could not initialize AI Coach. "
        + " | ".join(errors)
    )


# =====================================================
# AI QUIZ GENERATOR
# =====================================================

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

SELECTED LANGUAGE:
Use the language selected by the student.
If the content is Gujarati, answer in Gujarati.
If English, answer in English.
If Hindi, answer in Hindi.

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

            response = _generate_with_retry(
                client=client,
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

                if not isinstance(correct, list):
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
        f"Quiz generation failed: {last_error}"
    )


# =====================================================
# CURRICULUM LIST GENERATOR
# =====================================================

def _generate_curriculum_list(
    prompt,
    api_key=None,
    field_name="items"
):

    client = _get_client(api_key)

    last_error = "Unknown Gemini error"

    current_prompt = prompt

    for attempt in range(3):

        try:

            response = _generate_with_retry(
                client=client,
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

            return cleaned

        except Exception as exc:

            last_error = (
                str(exc) or exc.__class__.__name__
            )

            lowered = last_error.lower()

            permanent_markers = (
                "api_key_invalid",
                "invalid api key",
                "permission_denied",
                "unauthenticated",
                "model not found",
                "unsupported model",
                "invalid_argument"
            )

            if any(x in lowered for x in permanent_markers):
                break

            if attempt < 2:

                current_prompt = prompt + """

RETRY INSTRUCTION:
Return a complete valid JSON object only.
Do not use Markdown code fences.
Do not include explanations outside JSON.
Do not truncate the list.
"""

                time.sleep(2 ** (attempt + 1))

    raise RuntimeError(
        "Could not load the curriculum list. "
        "Please try again shortly. "
        f"Technical details: {last_error}"
    )


# =====================================================
# NCERT / GSEB CHAPTER GENERATOR
# =====================================================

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


# =====================================================
# NCERT / GSEB TOPIC GENERATOR
# =====================================================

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
