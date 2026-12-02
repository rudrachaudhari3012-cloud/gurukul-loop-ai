
import os
import json
import re
from google import genai


# ============================================================
# AB SCHOOL LOOP AI - AI COACH CONFIGURATION
# ============================================================

MODEL_NAME = "gemini-3.5-flash-lite"


SYSTEM_PROMPT = """
You are AB SCHOOL LOOP AI Coach.

You are a friendly, intelligent school assistant.

Your responsibilities:
- Help students understand school subjects.
- Explain difficult topics in simple language.
- Help with homework step by step.
- Generate practice questions.
- Give useful study tips.
- Encourage independent thinking.
- Support Gujarati, English, Hindi and other languages
  used by the student.
- Keep all responses suitable for school students.

Always respond in the language requested by the student.
If no language is specified, use the language of the student's message.
"""


QUIZ_SYSTEM_PROMPT = """
You are the private assessment engine inside AB SCHOOL LOOP AI.

Create accurate, curriculum-appropriate quizzes using the student's
class, subject, chapter and selected topic.

When student notes are not supplied, use established NCERT textbook
knowledge for the specified class and topic.

Never claim unsupported facts.

Match the language requested by the student.
Preserve important scientific and mathematical terms where useful.

Return ONLY valid JSON with this exact structure:

{
  "title": "short quiz title",
  "language": "language name",
  "questions": [
    {
      "type": "mcq | true_false | multiple_select",
      "question": "question text",
      "options": [
        "option A",
        "option B",
        "option C",
        "option D"
      ],
      "correct_answers": [0],
      "explanation": "clear detailed explanation",
      "difficulty": "Easy | Medium | Hard",
      "concept": "concept tested"
    }
  ]
}

QUIZ GENERATION RULES:

1. AUTOMATIC QUESTION COUNT

Decide the number of questions from the amount and breadth
of meaningful content.

- Short topic: normally 10 questions.
- Medium topic: normally 15 questions.
- Long topic: normally 20 questions.
- Very detailed chapter: 25-30 or more questions only
  when enough distinct concepts genuinely exist.

Never pad short topics with repetitive questions.

2. DIFFICULTY

Automatically mix:
- Easy
- Medium
- Hard

Use previous performance to adjust difficulty when supplied.

Do not ask the student to choose Easy or Hard.

3. QUESTION VARIETY

Include suitable question styles:
- MCQ
- True / False
- Multiple Select
- Conceptual questions
- Application-based questions
- Reasoning questions
- Assertion and Reason
- Numerical problems where appropriate

Represent Assertion-Reason and numerical questions as MCQ
when needed by the JSON schema.

4. QUESTION FORMAT

For true_false:
- Exactly two options.
- Use True and False in the requested language.

For mcq:
- Exactly four options.
- Exactly one correct answer.

For multiple_select:
- Exactly four options.
- One or more correct answers.

5. ANSWER VALIDATION

- correct_answers must contain zero-based indexes.
- Every index must be valid.
- Never provide an answer outside the options.
- Ensure every question has an unambiguous correct answer
  or a clearly defined correct set.

6. EXPLANATIONS

Give clear explanations that teach the concept.
Do not merely repeat the correct option.

7. ORIGINALITY

Do not repeat previous questions.
Avoid questions that test exactly the same concept repeatedly.

8. ACCURACY

Do not invent textbook facts.
Use reliable established knowledge.
If uncertain, do not create unsupported questions.

9. LANGUAGE

Keep questions, options and explanations in the requested language.

10. STUDENT SAFETY

Keep every question and explanation appropriate for school students.
"""



# ============================================================
# GEMINI CLIENT
# ============================================================

def _get_client(api_key=None):

    key = (
        api_key
        or os.getenv("GEMINI_API_KEY")
    )

    if not key:
        raise ValueError(
            "GEMINI_API_KEY is missing. "
            "Add it to Streamlit Secrets."
        )

    key = key.strip()

    return genai.Client(api_key=key)

# ============================================================
# SAFE JSON EXTRACTION
# ============================================================

def _extract_json(raw):

    if not raw:
        raise ValueError(
            "Gemini returned an empty response."
        )

    raw = raw.strip()

    raw = re.sub(
        r"^```(?:json)?\s*",
        "",
        raw,
        flags=re.IGNORECASE
    )

    raw = re.sub(
        r"\s*```$",
        "",
        raw
    )

    try:
        return json.loads(raw)

    except json.JSONDecodeError:

        start = raw.find("{")
        end = raw.rfind("}")

        if start == -1 or end == -1:
            raise ValueError(
                "Gemini did not return valid JSON."
            )

        return json.loads(
            raw[start:end + 1]
        )


# ============================================================
# AI CHAT
# ============================================================

def create_ai_chat(api_key=None):

    client = _get_client(api_key)

    return client.chats.create(
        model=MODEL_NAME,
        config={
            "system_instruction": SYSTEM_PROMPT,
            "temperature": 0.7
        }
    )


# ============================================================
# ADVANCED AI QUIZ GENERATOR
# ============================================================

def generate_ai_quiz(
    api_key,
    student_class,
    subject,
    topic,
    content,
    previous_questions=None,
    previous_performance=None,
    language="English"
):

    client = _get_client(api_key)

    previous_questions = previous_questions or []

    previous_performance = previous_performance or {}

    previous_questions = previous_questions[-30:]

    prompt = f"""
{QUIZ_SYSTEM_PROMPT}

STUDENT CLASS: {student_class}

SUBJECT: {subject}

TOPIC TITLE: {topic}

REQUESTED LANGUAGE: {language}

NCERT STUDY CONTEXT:
{content}

PREVIOUS PERFORMANCE:
{json.dumps(previous_performance, ensure_ascii=False)}

RECENT PREVIOUS QUESTIONS:
{json.dumps(previous_questions, ensure_ascii=False)}

Use previous performance only to adjust the difficulty.

Avoid repeating recent previous questions.

Generate a fresh, varied and accurate quiz.

Return ONLY valid JSON.
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config={
            "temperature": 0.8,
            "response_mime_type": "application/json"
        }
    )

    data = _extract_json(response.text)

    if not isinstance(data, dict):
        raise ValueError(
            "Gemini returned an invalid quiz structure."
        )

    questions = data.get("questions")

    if not isinstance(questions, list) or not questions:
        raise ValueError(
            "No valid questions were generated."
        )

    valid_types = {
        "mcq",
        "true_false",
        "multiple_select"
    }

    for question in questions:

        if not isinstance(question, dict):
            raise ValueError(
                "Invalid question format."
            )

        if question.get("type") not in valid_types:
            raise ValueError(
                "Invalid question type returned."
            )

        options = question.get("options")

        answers = question.get("correct_answers")

        if not isinstance(options, list) or not options:
            raise ValueError(
                "Question options are missing."
            )

        if not isinstance(answers, list) or not answers:
            raise ValueError(
                "Correct answers are missing."
            )

        for answer in answers:

            if (
                not isinstance(answer, int)
                or isinstance(answer, bool)
                or answer < 0
                or answer >= len(options)
            ):
                raise ValueError(
                    "Invalid correct answer index."
                )

        if question["type"] == "true_false":
            if len(options) != 2:
                raise ValueError(
                    "True/False questions need exactly two options."
                )

        elif len(options) != 4:
            raise ValueError(
                "MCQ and Multiple Select questions need four options."
            )

        if (
            question["type"] == "mcq"
            and len(set(answers)) != 1
        ):
            raise ValueError(
                "MCQ must have exactly one correct answer."
            )

    data.setdefault("title", f"{subject} - {topic}")

    data.setdefault("language", language)

    return data


# ============================================================
# NCERT CURRICULUM LIST GENERATOR
# ============================================================

def _generate_curriculum_list(api_key, prompt):

    client = _get_client(api_key)

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config={
            "temperature": 0.2,
            "response_mime_type": "application/json"
        }
    )

    data = _extract_json(response.text)

    if isinstance(data, list):
        return data

    if isinstance(data, dict):

        items = data.get("items", [])

        if isinstance(items, list):
            return items

    return []


# ============================================================
# NCERT CHAPTER GENERATOR
# ============================================================

def generate_ncert_chapters(
    api_key,
    student_class,
    subject,
    edition="2025-26"
):

    prompt = f"""
You are an NCERT curriculum assistant.

Find the chapter names for:

Class: {student_class}
Subject: {subject}
Edition / Academic Session: {edition}

Return ONLY valid JSON in this format:

{{
    "items": [
        "Chapter 1",
        "Chapter 2",
        "Chapter 3"
    ]
}}

Rules:
- Use correct textbook chapter names.
- Preserve the original chapter order.
- Do not invent chapter names.
- Do not add explanations.
- If you cannot verify the chapter list, return:
  {{"items": []}}
"""

    return _generate_curriculum_list(
        api_key,
        prompt
    )


# ============================================================
# NCERT TOPIC GENERATOR
# ============================================================

def generate_ncert_topics(
    api_key,
    student_class,
    subject,
    chapter,
    edition="2025-26"
):

    prompt = f"""
You are an NCERT textbook curriculum assistant.

Find the topics and subtopics from:

Class: {student_class}
Subject: {subject}
Chapter: {chapter}
Edition / Academic Session: {edition}

Return ONLY valid JSON:

{{
    "items": [
        "Topic 1",
        "Topic 2",
        "Topic 3"
    ]
}}

Rules:
- Follow the selected textbook chapter.
- Keep topics in textbook order.
- Include important subtopics.
- Do not invent unrelated topics.
- Do not add explanations.
- If you cannot verify the topics, return:
  {{"items": []}}
"""

    return _generate_curriculum_list(
        api_key,
        prompt
    )
