import os
import json
import re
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
NCERT STUDY CONTEXT (no student notes are required):\n{content}

PREVIOUS PERFORMANCE (use only to tune difficulty):
