
import os
import json
import re
import time
from google import genai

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
Create accurate, curriculum-appropriate quizzes using the student's class, subject,
chapter and selected topic. When student notes are not supplied, use established
NCERT textbook knowledge for the specified class and topic. Never claim unsupported facts.
Match the language of the supplied topic/content. If it mixes languages, use the
main language; preserve important scientific/mathematical terms where useful.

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
      "explanation": "clear, detailed explanation in the same language",
      "difficulty": "Easy | Medium | Hard",
      "concept": "concept tested"
    }
  ]
}

Rules:
- Decide the number of questions from the amount and breadth of meaningful
  content: normally 10 for short content, 15 for medium, 20 for long, and 25-30
  or more only when the content genuinely contains enough distinct concepts.
- Never pad a short topic with repetitive or unrelated questions.
- Automatically mix Easy, Medium and Hard questions. Adjust the mix to the
  student's previous performance if supplied; do not ask the student to choose.
- Include varied suitable question styles: MCQ, true/false, multiple-select,
  conceptual, application, reasoning, assertion-reason and numerical problems
  where appropriate for the subject. Represent assertion/reason and numerical
  questions as MCQ when needed by the schema.
- For true_false, use exactly two options equivalent to True and False in the
  requested language. For mcq, provide 4 options. For multiple_select, provide
  4 options and one or more correct_answers indices.
- correct_answers contains zero-based option indexes only.
- Every question must have one unambiguous correct answer (or a clearly defined
  set for multiple_select). Ensure the answer index is valid.
- Explanations must teach the concept, not merely repeat the correct option.
- Do not include answers in the question wording. Avoid duplicate questions.
- Exclude or substantially vary the student's recent previous questions listed
  below. Do not invent facts outside the provided material for source-based tasks.
"""


def _get_client(api_key=None):
    key = api_key or os.getenv("GEMINI_API_KEY")
    if not key:
        raise ValueError("GEMINI_API_KEY is missing. Add it to Streamlit Secrets.")
    return genai.Client(api_key=key)


def create_ai_chat(api_key=None):
    client = _get_client(api_key)
    return client.chats.create(
        model="gemini-3.5-flash-lite",
        config={
            "system_instruction": SYSTEM_PROMPT,
            "temperature": 0.7
        }
    )


def generate_ai_quiz(api_key, student_class, subject, topic, content,
                     previous_questions=None, previous_performance=None):
    """Generate a fresh structured quiz using the existing Gemini API key."""
    client = _get_client(api_key)
    previous_questions = previous_questions or []
    previous_performance = previous_performance or {}

    prompt = f"""{QUIZ_SYSTEM_PROMPT}

STUDENT CLASS: {student_class}
SUBJECT: {subject}
TOPIC TITLE: {topic}
NCERT STUDY CONTEXT (no student notes are required):
{content}

PREVIOUS PERFORMANCE (use only to tune difficulty):
{json.dumps(previous_performance, ensure_ascii=False)}

RECENT QUESTIONS TO AVOID REPEATING:
{json.dumps(previous_questions[-50:], ensure_ascii=False)}

Create a fresh quiz now. Return JSON only. Use 10 questions for a focused topic, 15 for a broad topic, and 20 or more only when the selected chapter/topic genuinely supports that many distinct questions.
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={
            "system_instruction": QUIZ_SYSTEM_PROMPT,
            "temperature": 0.85,
            "response_mime_type": "application/json"
        }
    )

    raw = (response.text or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE)
    data = json.loads(raw)

    if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
        raise ValueError("The quiz response had an invalid format. Please generate again.")

    cleaned = []

    for item in data["questions"]:
        if not isinstance(item, dict):
            continue

        qtype = str(item.get("type", "mcq")).lower().strip()

        if qtype not in {"mcq", "true_false", "multiple_select"}:
            qtype = "mcq"

        question = str(item.get("question", "")).strip()
        options = item.get("options", [])
        correct = item.get("correct_answers", [])

        if not question or not isinstance(options, list) or len(options) < 2:
            continue

        try:
            correct = sorted({int(x) for x in correct})
        except (TypeError, ValueError):
            continue

        if not correct or any(x < 0 or x >= len(options) for x in correct):
            continue

        if qtype != "multiple_select" and len(correct) != 1:
            continue

        if qtype == "true_false" and len(options) != 2:
            continue

        cleaned.append({
            "type": qtype,
            "question": question,
            "options": [str(x) for x in options],
            "correct_answers": correct,
            "explanation": str(
                item.get("explanation", "Explanation not provided.")
            ).strip(),
            "difficulty": str(item.get("difficulty", "Medium")).title(),
            "concept": str(item.get("concept", topic)).strip()
        })

    if len(cleaned) < 10:
        raise ValueError(
            f"Only {len(cleaned)} valid questions were generated. "
            "Add more topic content and try again."
        )

    data["questions"] = cleaned
    return data


def _generate_curriculum_list(prompt, api_key=None, field_name="items"):
    """Return a complete, de-duplicated curriculum list with safe retries."""

    delays = (2, 5, 10, 20, 30)

    retry_markers = (
        "429", "503", "500", "502", "504", "unavailable",
        "resource_exhausted", "resource exhausted", "too many requests",
        "rate limit", "quota", "high demand", "overloaded",
        "deadline exceeded", "temporarily", "internal error"
    )

    last_error = None

    for attempt in range(len(delays) + 1):
        try:
            client = _get_client(api_key)

            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config={
                    "temperature": 0.05,
                    "response_mime_type": "application/json",
                    "max_output_tokens": 8192
                }
            )

            raw = (response.text or "").strip()
            raw = re.sub(
                r"^```(?:json)?\s*|\s*```$",
                "",
                raw,
                flags=re.IGNORECASE
            )

            data = json.loads(raw)
            values = data.get(field_name, []) if isinstance(data, dict) else []

            if not isinstance(values, list):
                raise ValueError(
                    f"Gemini response did not contain a valid {field_name} list."
                )

            cleaned = []
            seen = set()

            for value in values:
                if isinstance(value, str):
                    item = value.strip()
                elif isinstance(value, dict):
                    item = str(value.get("title", "")).strip()
                else:
                    continue

                if item and item.casefold() not in seen:
                    cleaned.append(item)
                    seen.add(item.casefold())

            if cleaned:
                return cleaned

            raise ValueError(
                f"Gemini returned an empty {field_name} list. "
                "Check the class, subject and chapter."
            )

        except json.JSONDecodeError as exc:
            last_error = f"Gemini returned invalid JSON: {exc}"

            if attempt >= 2:
                break

        except Exception as exc:
            last_error = str(exc) or exc.__class__.__name__
            lowered = last_error.lower()

            is_retryable = any(
                marker in lowered for marker in retry_markers
            )

            if not is_retryable:
                break

        if attempt < len(delays):
            time.sleep(delays[attempt])

    raise ValueError(
        "Could not load the curriculum list after retrying. "
        f"Last Gemini error: {last_error}. "
        "Please retry in a few minutes; if it continues, "
        "check the GEMINI_API_KEY and Gemini API quota."
    )


def generate_ncert_chapters(
    student_class,
    subject,
    api_key=None,
    edition="2025-26",
    board="NCERT"
):
    """Return the complete ordered chapter list for the requested NCERT class/subject."""

    board_name = str(board or "NCERT").strip()

    if "GSEB" in board_name.upper() or "GUJARAT" in board_name.upper():
        curriculum = "Gujarat State Board (GSEB/GCERT) textbook"
    else:
        curriculum = "NCERT textbook"

    prompt = f"""You are building a complete school curriculum navigation list.
Return ONLY valid JSON in this exact shape: {{"chapters":["Chapter 1 title","Chapter 2 title"]}}.
Task: list EVERY chapter in the official {curriculum} for academic session {edition}, {student_class}, subject {subject}.
Requirements:
- Enumerate the entire textbook from the first chapter to the last chapter.
- Do NOT return only sample chapters, popular chapters, selected chapters, or the first three chapters.
- Do NOT truncate the list. Include every chapter that appears in the contents/index for this class, subject and edition.
- Preserve official chapter titles and textbook order. Include chapter numbers in the strings when useful to preserve order.
- Do not mix chapters from another class, subject, board, or academic session.
- Do not invent chapters. If this subject is not offered for this class/session or cannot be identified reliably, return {{"chapters":[]}}.
- If the official book cannot be verified, return an empty list rather than guessing.
- Before returning JSON, check that the list reaches the final chapter in the book's contents.
"""

    return _generate_curriculum_list(prompt, api_key, "chapters")


def generate_ncert_topics(
    student_class,
    subject,
    chapter,
    api_key=None,
    edition="2025-26",
    board="NCERT"
):
    """Return all meaningful section/topic headings for one selected chapter."""

    board_name = str(board or "NCERT").strip()

    if "GSEB" in board_name.upper() or "GUJARAT" in board_name.upper():
        curriculum = "Gujarat State Board (GSEB/GCERT)"
    else:
        curriculum = "NCERT"

    prompt = f"""You are building a complete chapter topic navigation list for students.
Return ONLY valid JSON in this exact shape: {{"topics":["Topic 1","Topic 2"]}}.
Textbook: {curriculum} {edition}; {student_class}; subject {subject}; chapter {chapter}.
Requirements:
- List ALL main topics, subtopics, section headings and teachable concepts that belong to this chapter.
- Follow the chapter's natural textbook order from beginning to end; do not stop after a few examples.
- Do NOT return only three topics or a short sample.
- Keep each item concise and suitable for a student selection menu.
- Do not include topics from other chapters or invent unsupported headings.
- If the exact chapter cannot be identified reliably, return {{"topics":[]}}.
- If the official textbook contents cannot be verified, return an empty list rather than guessing.
- Check that the final topics cover the complete chapter, not just its opening section.
"""

    return _generate_curriculum_list(prompt, api_key, "topics")
