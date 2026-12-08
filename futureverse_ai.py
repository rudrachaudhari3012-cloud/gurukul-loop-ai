"""FUTUREVERSE AI — Multiverse Explorer for AB SCHOOL LOOP AI.

Compatible with the existing app.py integration:
    from futureverse_ai import render_futureverse_ai
    render_futureverse_ai(st, user, SUPABASE)

Uses the authenticated student's own Supabase records. Groq powers optional AI
analysis/simulation/chat; core exploration, missions and project saving remain
usable even when Groq is not configured.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from urllib.parse import urlparse
from datetime import datetime, timezone
from typing import Any

import streamlit as st

try:
    from groq import Groq
except Exception:  # Core UI remains usable without the optional SDK.
    Groq = None

MODULE_NAME = "FUTUREVERSE AI"
DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_RECORDS = 100

# Curated, non-prescriptive exploration catalogue. These are starting points,
# not predictions or rankings of a student's ability.
UNIVERSES: list[dict[str, Any]] = [
    {
        "key": "ai_robotics", "title": "AI & Robotics Universe", "field": "Artificial Intelligence / Robotics",
        "tagline": "Build intelligent systems that interact with the world.",
        "overview": "Explore software, mathematics, electronics and intelligent machines. This field combines computer science with physical systems and problem-solving.",
        "subjects": ["Mathematics", "Physics", "Computer Science", "Electronics"],
        "skills": ["Python programming", "Logical reasoning", "Data handling", "Electronics basics", "Teamwork"],
        "projects": ["Build a rule-based study assistant", "Create a simple sensor-data dashboard", "Make a line-following robot simulation"],
        "routes": ["Computer Science / AI degree", "Electronics / Robotics engineering", "Interdisciplinary engineering and research"],
        "challenges": ["Requires steady mathematics and programming practice", "Hardware projects may need equipment and supervision"],
    },
    {
        "key": "software", "title": "Software & Computing Universe", "field": "Software Development / Computing",
        "tagline": "Turn ideas into useful digital products.",
        "overview": "Explore programming, algorithms, databases, cybersecurity fundamentals and building reliable applications.",
        "subjects": ["Mathematics", "Computer Science", "English"],
        "skills": ["Python", "Problem decomposition", "Algorithms", "Databases", "Communication"],
        "projects": ["Build a student revision planner", "Create a quiz application", "Make a personal project portfolio"],
        "routes": ["Computer Science / IT degree", "Software-focused diploma or degree", "Self-directed projects alongside formal study"],
        "challenges": ["Requires consistent practice and debugging", "Tools and frameworks change over time"],
    },
    {
        "key": "mechanical", "title": "Mechanical & Automotive Universe", "field": "Mechanical / Automotive Engineering",
        "tagline": "Understand, design and improve machines.",
        "overview": "Explore mechanics, materials, thermodynamics, manufacturing, vehicles and machine design.",
        "subjects": ["Physics", "Mathematics", "Chemistry", "Technical drawing"],
        "skills": ["Mechanical reasoning", "CAD fundamentals", "Measurement", "Materials knowledge", "Workshop safety"],
        "projects": ["Create a labelled mechanism model", "Compare simple gear systems", "Design a basic maintenance checklist"],
        "routes": ["Mechanical engineering", "Automobile engineering", "Mechatronics / manufacturing engineering"],
        "challenges": ["Requires strong physics and mathematics foundations", "Practical workshop work needs appropriate supervision"],
    },
    {
        "key": "aerospace", "title": "Aerospace & Space Universe", "field": "Aerospace / Space Science",
        "tagline": "Explore flight, spacecraft and the science of space.",
        "overview": "Explore forces, motion, materials, control systems, astronomy and engineering used in flight and space missions.",
        "subjects": ["Physics", "Mathematics", "Chemistry", "Computer Science"],
        "skills": ["Mathematical modelling", "Physics problem-solving", "Programming", "Research literacy"],
        "projects": ["Create a paper-based flight data analysis", "Simulate projectile motion", "Build a solar-system information dashboard"],
        "routes": ["Aerospace engineering", "Mechanical / electrical engineering followed by specialization", "Physics or space-science research"],
        "challenges": ["Advanced study uses substantial mathematics and physics", "Specialized programmes and eligibility must be checked from official sources"],
    },
    {
        "key": "scientific_research", "title": "Scientific Research Universe", "field": "Physics / Chemistry / Mathematics Research",
        "tagline": "Ask questions, test ideas and explain how things work.",
        "overview": "Explore scientific investigation, experiments, mathematical reasoning, evidence and communicating discoveries.",
        "subjects": ["Physics", "Chemistry", "Mathematics", "Biology where relevant"],
        "skills": ["Scientific reasoning", "Data analysis", "Experiment design", "Technical writing"],
        "projects": ["Analyse a public science dataset", "Prepare a concept explainer with references", "Design a safe classroom demonstration"],
        "routes": ["BSc / BS programmes", "Integrated science programmes", "Engineering followed by research"],
        "challenges": ["Research questions can take time to answer", "Reliable evidence and careful documentation are essential"],
    },
    {
        "key": "electronics", "title": "Electronics & Embedded Systems Universe", "field": "Electronics / Electrical / Embedded Systems",
        "tagline": "Connect circuits, code and real-world devices.",
        "overview": "Explore circuits, sensors, digital systems, control and embedded programming.",
        "subjects": ["Physics", "Mathematics", "Computer Science"],
        "skills": ["Circuit concepts", "Programming", "Troubleshooting", "Measurement", "Documentation"],
        "projects": ["Draw a simple circuit diagram", "Build a virtual sensor dashboard", "Explore binary logic with a simulator"],
        "routes": ["Electrical engineering", "Electronics and communication engineering", "Embedded systems / instrumentation"],
        "challenges": ["Practical circuits require safe low-voltage learning kits and guidance", "Maths and physics foundations matter"],
    },
    {
        "key": "entrepreneurship", "title": "Innovation & Entrepreneurship Universe", "field": "Product Design / Entrepreneurship",
        "tagline": "Find a problem and design a useful solution.",
        "overview": "Explore user needs, product thinking, prototyping, communication, teamwork and responsible business basics.",
        "subjects": ["Mathematics", "English", "Computer Science", "Economics where available"],
        "skills": ["Creative problem-solving", "Research", "Presentation", "Planning", "Teamwork"],
        "projects": ["Interview classmates about a study problem", "Sketch a solution prototype", "Prepare a simple project cost and feature plan"],
        "routes": ["Engineering plus product development", "Design / technology programmes", "Business or entrepreneurship education"],
        "challenges": ["Ideas need testing with real users", "Business outcomes are uncertain and should not be assumed"],
    },
    {
        "key": "sustainable", "title": "Environment & Sustainable Technology Universe", "field": "Environmental / Agricultural / Sustainable Technology",
        "tagline": "Use science and engineering to solve practical challenges.",
        "overview": "Explore water, energy, climate, agriculture, machines and technologies that support sustainable systems.",
        "subjects": ["Physics", "Chemistry", "Mathematics", "Biology / Geography where relevant"],
        "skills": ["Systems thinking", "Data collection", "Engineering basics", "Research", "Communication"],
        "projects": ["Create a local water-use awareness dashboard", "Compare renewable energy concepts", "Map a simple farm-mechanisation workflow"],
        "routes": ["Environmental engineering", "Agricultural engineering", "Energy / civil / mechanical engineering"],
        "challenges": ["Solutions depend on local context and evidence", "Field studies require permission and safety planning"],
    },
]
UNIVERSE_BY_KEY = {item["key"]: item for item in UNIVERSES}

MISSIONS = [
    {"key": "mission_subject_map", "title": "Map one subject connection", "detail": "Choose one universe and identify two school subjects connected to it.", "xp": 20},
    {"key": "mission_skill_practice", "title": "Try a 20-minute skill session", "detail": "Practise one beginner skill such as coding, drawing a diagram or analysing data.", "xp": 20},
    {"key": "mission_question", "title": "Write three curiosity questions", "detail": "Write three questions you would like to investigate about a chosen field.", "xp": 20},
    {"key": "mission_project_sketch", "title": "Sketch a mini-project", "detail": "Create a small project outline with a problem, materials and expected learning.", "xp": 20},
    {"key": "mission_explain", "title": "Explain one concept", "detail": "Explain a concept you learned to a classmate, teacher or family member.", "xp": 20},
    {"key": "mission_reflect", "title": "Reflect on your exploration", "detail": "Write what you enjoyed, what was difficult and what you want to explore next.", "xp": 20},
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
    except Exception:
        value = os.getenv(name, default)
    return str(value or default).strip()


def _safe_text(value: Any, limit: int = 500) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def _number(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _read_rows(client: Any, table: str, student_id: int, owner_column: str = "user_id",
               order_column: str | None = "created_at", limit: int = MAX_RECORDS) -> list[dict]:
    query = client.table(table).select("*").eq(owner_column, int(student_id))
    if order_column:
        query = query.order(order_column, desc=True)
    return query.limit(limit).execute().data or []


def _load_student_evidence(client: Any, user: dict) -> dict[str, Any]:
    """Load evidence only for the currently authenticated student."""
    sid = int(user["id"])
    evidence: dict[str, Any] = {
        "grade": _safe_text(user.get("grade") or "Not provided", 40),
        "quiz_results": [], "school_marks": [], "learning_events": [],
        "visited_sections": [], "data_notes": [], "profile": {},
    }
    try:
        rows = _read_rows(client, "quiz_results", sid, "user_id", "created_at")
        evidence["quiz_results"] = [{
            "subject": _safe_text(r.get("subject"), 80), "topic": _safe_text(r.get("topic"), 100),
            "score": _number(r.get("score")), "total": _number(r.get("total")),
            "date": _safe_text(r.get("created_at"), 35),
        } for r in rows]
    except Exception as exc:
        evidence["data_notes"].append(f"Quiz results unavailable ({type(exc).__name__}).")
    try:
        rows = (client.table("school_exam_marks").select("subject,exam_name,marks,total_marks,updated_at,created_at")
                .eq("student_id", sid).order("updated_at", desc=True).limit(MAX_RECORDS).execute().data or [])
        evidence["school_marks"] = [{
            "subject": _safe_text(r.get("subject"), 80), "exam": _safe_text(r.get("exam_name"), 80),
            "marks": _number(r.get("marks")), "total": _number(r.get("total_marks")),
            "date": _safe_text(r.get("updated_at") or r.get("created_at"), 35),
        } for r in rows]
    except Exception as exc:
        evidence["data_notes"].append(f"School marks unavailable ({type(exc).__name__}).")
    try:
        rows = _read_rows(client, "ai_learning_events", sid, "user_id", "created_at")
        evidence["learning_events"] = [{
            "type": _safe_text(r.get("event_type"), 60), "subject": _safe_text(r.get("subject"), 80),
            "chapter": _safe_text(r.get("chapter"), 100), "detail": _safe_text(r.get("detail"), 180),
            "date": _safe_text(r.get("created_at"), 35),
        } for r in rows]
    except Exception as exc:
        evidence["data_notes"].append(f"Learning activity unavailable ({type(exc).__name__}).")
    try:
        rows = _read_rows(client, "ai_coach_activity", sid, "user_id", "visited_at")
        counts: dict[str, int] = {}
        for row in rows:
            name = _safe_text(row.get("page_name"), 80)
            if name and name.casefold() not in {"futureverse ai", "overview", "dashboard"}:
                counts[name] = counts.get(name, 0) + 1
        evidence["visited_sections"] = [
            {"section": key, "visits": value}
            for key, value in sorted(counts.items(), key=lambda item: -item[1])[:12]
        ]
    except Exception as exc:
        evidence["data_notes"].append(f"Section activity unavailable ({type(exc).__name__}).")
    try:
        rows = (client.table("futureverse_profiles").select("interests,preferred_language,goals,last_fingerprint,last_generated_at,updated_at")
                .eq("student_id", sid).limit(1).execute().data or [])
        evidence["profile"] = rows[0] if rows else {}
    except Exception as exc:
        evidence["data_notes"].append(f"FUTUREVERSE profile unavailable; run the supplied SQL migration ({type(exc).__name__}).")
    return evidence


def _academic_summary(evidence: dict) -> dict[str, Any]:
    subject_scores: dict[str, list[float]] = {}
    topic_scores: dict[str, list[float]] = {}
    for row in evidence.get("quiz_results", []):
        total = _number(row.get("total"))
        if total > 0:
            pct = 100 * _number(row.get("score")) / total
            subject_scores.setdefault(row.get("subject") or "Unspecified", []).append(pct)
            topic_scores.setdefault(row.get("topic") or "Unspecified", []).append(pct)
    for row in evidence.get("school_marks", []):
        total = _number(row.get("total"))
        if total > 0:
            pct = 100 * _number(row.get("marks")) / total
            subject_scores.setdefault(row.get("subject") or "Unspecified", []).append(pct)
    averages = {k: round(sum(v) / len(v), 1) for k, v in subject_scores.items() if v}
    topic_averages = {k: round(sum(v) / len(v), 1) for k, v in topic_scores.items() if v}
    ranked = sorted(averages.items(), key=lambda x: x[1], reverse=True)
    weakest = sorted(averages.items(), key=lambda x: x[1])
    return {
        "subject_average_percent": averages,
        "stronger_recorded_subjects": ranked[:3],
        "subjects_to_practice": weakest[:3],
        "topic_average_percent": topic_averages,
        "stronger_recorded_topics": sorted(topic_averages.items(), key=lambda x: x[1], reverse=True)[:5],
        "topics_to_practice": sorted(topic_averages.items(), key=lambda x: x[1])[:5],
        "quiz_count": len(evidence.get("quiz_results", [])),
        "school_mark_count": len(evidence.get("school_marks", [])),
        "learning_event_count": len(evidence.get("learning_events", [])),
    }


def _fingerprint(evidence: dict, language: str = "English") -> str:
    """Meaningful learning evidence only; page visits do not trigger new AI calls."""
    profile = evidence.get("profile") or {}
    compact = {
        "grade": evidence.get("grade"),
        "profile": {"interests": profile.get("interests", []),
                    "preferred_language": profile.get("preferred_language", "English"),
                    "goals": profile.get("goals", "")},
        "quiz": [{k: r.get(k) for k in ("subject", "topic", "score", "total")} for r in evidence.get("quiz_results", [])],
        "marks": [{k: r.get(k) for k in ("subject", "exam", "marks", "total")} for r in evidence.get("school_marks", [])],
        "events": [{k: r.get(k) for k in ("type", "subject", "chapter", "detail")} for r in evidence.get("learning_events", [])],
    }
    compact["output_language"] = language
    raw = json.dumps(compact, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _has_evidence(evidence: dict) -> bool:
    return bool(evidence.get("quiz_results") or evidence.get("school_marks") or evidence.get("learning_events"))


def _groq_json(system: str, prompt: str, max_tokens: int = 6500) -> dict:
    if Groq is None:
        raise RuntimeError("Groq SDK is missing. Add groq>=0.11.0 to requirements.txt.")
    api_key = _secret("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing from Streamlit Secrets.")
    response = Groq(api_key=api_key).chat.completions.create(
        model=_secret("GROQ_MODEL", DEFAULT_MODEL),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        temperature=0.25, max_tokens=max_tokens,
    )
    raw = (response.choices[0].message.content or "").strip()
    raw = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw, flags=re.I)
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        raise RuntimeError("AI did not return a valid JSON object. Please retry.")
    result = json.loads(raw[start:end + 1])
    if not isinstance(result, dict):
        raise RuntimeError("AI response was not a JSON object.")
    return result


def _generate_pathways(evidence: dict, language: str = "English") -> dict:
    summary = _academic_summary(evidence)
    anonymized = {
        "grade": evidence.get("grade"), "academic_summary": summary,
        "quiz_records": evidence.get("quiz_results", [])[:60],
        "school_marks": evidence.get("school_marks", [])[:60],
        "learning_events": evidence.get("learning_events", [])[:60],
        "optional_interests": (evidence.get("profile") or {}).get("interests", []),
        "optional_goals": _safe_text((evidence.get("profile") or {}).get("goals"), 400),
        "available_universes": [{"title": x["title"], "field": x["field"]} for x in UNIVERSES],
    }
    system = f"""You are FUTUREVERSE AI, an age-appropriate education exploration guide. Write every user-facing string value in {language}. Keep JSON keys exactly in English as specified. For Gujarati, use natural, easy-to-understand Gujarati; for Hindi, use clear, simple Hindi; for English, use clear English. Return valid JSON only. Create 4-6 diverse pathways selected from or adjacent to the supplied multiverse catalogue. Never decide the student's future or claim certainty. Treat marks and quiz scores as limited learning evidence, not proof of talent or aptitude. Do not infer IQ, personality, health, wealth or protected traits. Separate recorded facts from hypotheses. If interests are absent, state they are unknown. Never invent salary, admission cutoffs, scholarships, job guarantees, current openings or citations. Keep guidance suitable for a school student. JSON keys: intro, evidence_summary, missing_information (array), skill_exploration (array), action_plan (object with next_7_days, next_30_days, next_90_days arrays), pathways (array). Each pathway: key, title, field, fit_level (Exploration/Promising/Insufficient data), why_consider, evidence_used (array), confidence_note, overview, school_subject_links (array), skills_to_build (array), roadmap (array of objects with stage, suggested_timing, actions array, outcome), project_ideas (array), higher_education_routes (array), entrance_exams_to_research (array), future_scope (array), uncertainties (array), first_30_days (array)."""
    prompt = "Create a careful future exploration report from this anonymized evidence. Do not overstate what it proves.\n\n" + json.dumps(anonymized, ensure_ascii=False, default=str)[:24000]
    result = _groq_json(system, prompt, 7500)
    paths = result.get("pathways")
    if not isinstance(paths, list):
        raise RuntimeError("AI report did not contain a pathways list.")
    result["pathways"] = [p for p in paths if isinstance(p, dict) and p.get("title")][:6]
    if len(result["pathways"]) < 4:
        raise RuntimeError("AI returned fewer than four complete pathways. Please retry.")
    result["academic_summary"] = summary
    return result


def _save_preferences(client: Any, student_id: int, interests: list[str], language: str, goals: str) -> None:
    client.table("futureverse_profiles").upsert({
        "student_id": student_id, "interests": interests,
        "preferred_language": language, "goals": _safe_text(goals, 500), "updated_at": _now(),
    }, on_conflict="student_id").execute()


def _save_generation(client: Any, student_id: int, fingerprint: str, result: dict) -> None:
    """Insert a complete new generation before switching the active set."""
    model = _secret("GROQ_MODEL", DEFAULT_MODEL)
    inserted_ids: list[int] = []
    summary = {k: result.get(k) for k in ("intro", "evidence_summary", "missing_information", "skill_exploration", "action_plan", "academic_summary")}
    for index, pathway in enumerate(result["pathways"]):
        content = dict(pathway)
        content["generation_summary"] = summary
        inserted = client.table("futureverse_pathways").insert({
            "student_id": student_id, "generation_fingerprint": fingerprint,
            "pathway_key": _safe_text(pathway.get("key") or f"path-{index+1}", 80),
            "title": _safe_text(pathway.get("title"), 160),
            "field": _safe_text(pathway.get("field"), 120),
            "fit_level": _safe_text(pathway.get("fit_level") or "Exploration", 50),
            "why_consider": _safe_text(pathway.get("why_consider"), 1200),
            "evidence_used": pathway.get("evidence_used") if isinstance(pathway.get("evidence_used"), list) else [],
            "confidence_note": _safe_text(pathway.get("confidence_note"), 600),
            "content": content, "is_active": False, "model_name": model, "created_at": _now(),
        }).execute().data or []
        if not inserted or not inserted[0].get("id"):
            raise RuntimeError("Supabase did not return a saved pathway ID.")
        inserted_ids.append(int(inserted[0]["id"]))
    client.table("futureverse_pathways").update({"is_active": False}).eq("student_id", student_id).eq("is_active", True).execute()
    for row_id in inserted_ids:
        client.table("futureverse_pathways").update({"is_active": True}).eq("id", row_id).eq("student_id", student_id).execute()
    client.table("futureverse_profiles").upsert({
        "student_id": student_id, "last_fingerprint": fingerprint,
        "last_generated_at": _now(), "updated_at": _now(),
    }, on_conflict="student_id").execute()


def _active_pathways(client: Any, student_id: int) -> list[dict]:
    return (client.table("futureverse_pathways").select("*").eq("student_id", student_id)
            .eq("is_active", True).order("created_at", desc=True).limit(10).execute().data or [])


def _history(client: Any, student_id: int) -> list[dict]:
    return (client.table("futureverse_pathways").select("title,fit_level,created_at,generation_fingerprint")
            .eq("student_id", student_id).eq("is_active", False)
            .order("created_at", desc=True).limit(20).execute().data or [])


def _load_choices(client: Any, student_id: int) -> list[dict]:
    return (client.table("futureverse_universe_choices").select("*").eq("student_id", student_id)
            .order("selected_at", desc=True).limit(30).execute().data or [])


def _save_choice(client: Any, student_id: int, universe_key: str) -> None:
    client.table("futureverse_universe_choices").upsert({
        "student_id": student_id, "universe_key": universe_key, "selected_at": _now(),
    }, on_conflict="student_id,universe_key").execute()


def _load_scenarios(client: Any, student_id: int) -> list[dict]:
    return (client.table("futureverse_scenarios").select("*").eq("student_id", student_id)
            .order("created_at", desc=True).limit(10).execute().data or [])


def _save_scenario(client: Any, student_id: int, first: str, second: str, scenario: dict) -> None:
    client.table("futureverse_scenarios").insert({
        "student_id": student_id, "universe_a": first, "universe_b": second,
        "title": _safe_text(scenario.get("title") or "Future path comparison", 160),
        "scenario_data": scenario, "created_at": _now(),
    }).execute()


def _load_mission_progress(client: Any, student_id: int) -> dict[str, dict]:
    rows = (client.table("futureverse_mission_progress").select("*").eq("student_id", student_id)
            .limit(100).execute().data or [])
    return {str(r.get("mission_key")): r for r in rows}


def _save_mission_progress(client: Any, student_id: int, mission_key: str, completed: bool) -> None:
    client.table("futureverse_mission_progress").upsert({
        "student_id": student_id, "mission_key": mission_key,
        "status": "completed" if completed else "pending",
        "completed_at": _now() if completed else None, "updated_at": _now(),
    }, on_conflict="student_id,mission_key").execute()


def _load_projects(client: Any, student_id: int) -> list[dict]:
    return (client.table("futureverse_projects").select("*").eq("student_id", student_id)
            .order("created_at", desc=True).limit(50).execute().data or [])


def _save_project(client: Any, student_id: int, universe_key: str, project: dict) -> None:
    client.table("futureverse_projects").insert({
        "student_id": student_id, "universe_key": universe_key,
        "title": _safe_text(project.get("title"), 160),
        "description": _safe_text(project.get("description"), 1200),
        "status": "planned", "created_at": _now(), "updated_at": _now(),
    }).execute()


def _scenario_fallback(first: dict, second: dict, evidence: dict) -> dict:
    summary = _academic_summary(evidence)
    subjects = summary.get("subject_average_percent", {})
    return {
        "title": f"{first['title']} vs {second['title']}",
        "overview": "This is a structured exploration comparison, not a prediction of which career you will enter.",
        "path_a": {"name": first["title"], "what_you_would_explore": first["overview"],
                   "school_subjects": first["subjects"], "starter_skills": first["skills"],
                   "starter_project": first["projects"][0]},
        "path_b": {"name": second["title"], "what_you_would_explore": second["overview"],
                   "school_subjects": second["subjects"], "starter_skills": second["skills"],
                   "starter_project": second["projects"][0]},
        "shared_foundations": sorted(set(first["subjects"]) & set(second["subjects"])) or ["Mathematics", "Problem-solving"],
        "questions_to_test": ["Which subject-related activity do you enjoy exploring?", "Which beginner project would you actually like to try?", "What skills would you be willing to practise regularly?"],
        "next_steps": ["Try one small beginner activity from each path.", "Record what felt interesting and what was challenging.", "Discuss course and eligibility details with a teacher and verify them from official sources."],
        "evidence_note": f"Available subject records: {', '.join(subjects.keys()) if subjects else 'no subject score records yet'}. Scores are limited learning signals, not career aptitude measures.",
        "uncertainties": ["This comparison cannot predict future success or admission.", "Course names, eligibility and entrance requirements can change."],
        "generated_by": "built-in scenario engine",
    }


def _simulate_paths(first: dict, second: dict, evidence: dict, focus: str, language: str = "English") -> dict:
    fallback = _scenario_fallback(first, second, evidence)
    if Groq is None or not _secret("GROQ_API_KEY"):
        fallback["focus"] = focus
        return fallback
    system = f"You are a careful future exploration simulator for a school student. Write every user-facing string value in {language}; keep JSON keys in English. For Gujarati, use natural, simple Gujarati; for Hindi, use simple Hindi; for English, use clear English. Return valid JSON only. Do not predict guaranteed outcomes, salaries, admission or success. Compare two educational exploration routes neutrally, include uncertainties and low-risk experiments. Use age-appropriate language."
    prompt = "Compare these two possible exploration routes for a student. The scenario is hypothetical. Focus: " + focus + "\nEvidence summary: " + json.dumps(_academic_summary(evidence), ensure_ascii=False) + "\nRoute A: " + json.dumps(first, ensure_ascii=False) + "\nRoute B: " + json.dumps(second, ensure_ascii=False) + "\nReturn JSON keys: title, overview, path_a (name, what_you_would_explore, school_subjects array, starter_skills array, starter_project), path_b (same), shared_foundations (array), differences (array), questions_to_test (array), next_steps (array), evidence_note, uncertainties (array)."
    try:
        result = _groq_json(system, prompt, 2600)
        result["focus"] = focus
        result["generated_by"] = "Groq AI"
        return result
    except Exception as exc:
        fallback["focus"] = focus
        fallback["ai_note"] = f"AI comparison unavailable ({type(exc).__name__}); showing the built-in comparison instead."
        return fallback


def _mentor_answer(question: str, evidence: dict, universe: dict | None, pathways: list[dict], history: list[dict], language: str = "English") -> str:
    context = {
        "grade": evidence.get("grade"), "academic_summary": _academic_summary(evidence),
        "selected_universe": {k: universe.get(k) for k in ("title", "field", "overview", "subjects", "skills")} if universe else None,
        "pathways": [{"title": p.get("title"), "field": p.get("field"), "why_consider": p.get("why_consider")} for p in pathways[:4]],
    }
    if Groq is not None and _secret("GROQ_API_KEY"):
        system = f"You are FUTUREVERSE AI Mentor. Respond only in {language}. For Gujarati, use natural, simple Gujarati; for Hindi, use simple Hindi; for English, use clear English. You are a friendly and careful education exploration guide for a school student. Explain in clear language. Do not label intelligence or personality. Never guarantee careers, salary, admission or scholarships. Do not ask for sensitive personal information. For changing eligibility, dates, fees and admissions, direct the student to official sources and a teacher/guardian."
        messages = [{"role": "system", "content": system + "\nCONTEXT: " + json.dumps(context, ensure_ascii=False, default=str)[:10000]}]
        for item in history[-8:]:
            if item.get("role") in ("user", "assistant"):
                messages.append({"role": item["role"], "content": _safe_text(item.get("content"), 1400)})
        messages.append({"role": "user", "content": _safe_text(question, 1200)})
        response = Groq(api_key=_secret("GROQ_API_KEY")).chat.completions.create(
            model=_secret("GROQ_MODEL", DEFAULT_MODEL), messages=messages,
            temperature=0.35, max_tokens=1500,
        )
        answer = (response.choices[0].message.content or "").strip()
        if answer:
            return answer
    if language == "ગુજરાતી":
        return ("હું તમને આ વિષયને પગલું-દર-પગલું સમજવામાં મદદ કરી શકું છું. પહેલા એક નાની પ્રવૃત્તિ પસંદ કરો, "
                "તે અજમાવો અને શું શીખ્યા તે નોંધો. તમારા શાળાના વિષયોને મજબૂત આધાર બનાવો. "
                "કોર્સ અને પ્રવેશની નવીનતમ માહિતી સત્તાવાર સંસ્થાઓ પાસેથી ચકાસો. તમારો પ્રશ્ન: "
                + _safe_text(question, 500))
    if language == "हिन्दी":
        return ("मैं इस विषय को चरण-दर-चरण समझने में आपकी मदद कर सकता हूँ। पहले एक छोटी गतिविधि चुनें, "
                "उसे आज़माएँ और आपने क्या सीखा, उसे लिखें। स्कूल के विषयों को मजबूत आधार बनाएँ। "
                "कोर्स और प्रवेश की नवीनतम जानकारी आधिकारिक संस्थानों से जाँचें। आपका प्रश्न: "
                + _safe_text(question, 500))
    return ("I can help you explore this step by step. Start by choosing one small activity, "
            "try it, and note what you learned. Use your school subjects as foundations, "
            "and verify current course or admission details with official institutions. "
            "Your question was: " + _safe_text(question, 500))


def _load_global_chat(client: Any, student_id: int) -> list[dict]:
    rows = (client.table("futureverse_chat_messages").select("role,content,pathway_id,created_at")
            .eq("student_id", student_id).order("created_at", desc=True).limit(30).execute().data or [])
    return [r for r in reversed(rows) if r.get("pathway_id") is None][-12:]


def _save_global_chat(client: Any, student_id: int, question: str, answer: str) -> None:
    client.table("futureverse_chat_messages").insert([
        {"student_id": student_id, "pathway_id": None, "role": "user", "content": _safe_text(question, 1200), "created_at": _now()},
        {"student_id": student_id, "pathway_id": None, "role": "assistant", "content": _safe_text(answer, 6000), "created_at": _now()},
    ]).execute()


def _render_universe_detail(st, universe: dict, student_id: int, client: Any) -> None:
    st.markdown(f"### {universe['title']}")
    st.caption(universe["field"] + " · " + universe["tagline"])
    st.write(universe["overview"])
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Connected school subjects**")
        for item in universe["subjects"]:
            st.write("• " + item)
        st.markdown("**Starter skills**")
        for item in universe["skills"]:
            st.write("• " + item)
    with c2:
        st.markdown("**Beginner project ideas**")
        for item in universe["projects"]:
            st.write("• " + item)
        st.markdown("**Possible education routes**")
        for item in universe["routes"]:
            st.write("• " + item)
    st.markdown("**Things to understand before choosing**")
    for item in universe["challenges"]:
        st.caption("• " + item)
    if st.button("＋ Add this universe to my explored list", key=f"fv_save_universe_{universe['key']}", use_container_width=True):
        try:
            _save_choice(client, student_id, universe["key"])
            st.success("Universe saved to your exploration history.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not save this universe: {type(exc).__name__}: {str(exc)[:180]}")


def _render_pathway(st, row: dict) -> None:
    path = row.get("content") or {}
    st.markdown(f"### {path.get('title') or row.get('title')}")
    st.caption(f"{path.get('field') or row.get('field') or 'Future pathway'} · {path.get('fit_level') or row.get('fit_level') or 'Exploration'}")
    st.write(path.get("overview", ""))
    if path.get("why_consider"):
        st.info(path["why_consider"])
    if path.get("confidence_note"):
        st.caption("Evidence note: " + path["confidence_note"])
    tabs = st.tabs(["Roadmap", "Skills & subjects", "Projects", "Education", "Future scope"])
    with tabs[0]:
        for stage in path.get("roadmap", []) or []:
            with st.expander(f"{stage.get('stage', 'Learning stage')} · {stage.get('suggested_timing', 'Flexible timing')}"):
                for action in stage.get("actions", []) or []:
                    st.write("• " + str(action))
                if stage.get("outcome"):
                    st.success(stage["outcome"])
        for item in path.get("first_30_days", []) or []:
            st.write("• " + str(item))
    with tabs[1]:
        st.markdown("**School subject links**")
        for item in path.get("school_subject_links", []) or []:
            st.write("• " + str(item))
        st.markdown("**Skills to build**")
        for item in path.get("skills_to_build", []) or []:
            st.write("• " + str(item))
    with tabs[2]:
        for item in path.get("project_ideas", []) or []:
            st.write("• " + str(item))
    with tabs[3]:
        for item in path.get("higher_education_routes", []) or []:
            st.write("• " + str(item))
        st.markdown("**Entrance examinations to research**")
        for item in path.get("entrance_exams_to_research", []) or []:
            st.write("• " + str(item))
    with tabs[4]:
        for item in path.get("future_scope", []) or []:
            st.write("• " + str(item))
        if path.get("uncertainties"):
            st.warning("Details to verify:\n\n" + "\n".join("• " + str(x) for x in path["uncertainties"]))
    st.caption("Exploration guidance only — not a prediction or guarantee. Verify current course and admission details with official sources.")


def _render_explorer(st, client: Any, student_id: int, choices: list[dict], pathways: list[dict]) -> None:
    st.markdown("## Explore the Multiverse")
    st.caption("Open a universe, inspect its subjects and skills, and save the ones you want to explore.")
    choice_labels = [f"{u['title']} — {u['tagline']}" for u in UNIVERSES]
    selected_label = st.selectbox("Choose a universe", choice_labels, key="fv_universe_pick")
    universe = UNIVERSES[choice_labels.index(selected_label)]
    st.markdown(f"**{len(choices)} universes saved** · {len(UNIVERSES)} available")
    _render_universe_detail(st, universe, student_id, client)
    if choices:
        saved = [UNIVERSE_BY_KEY[x["universe_key"]]["title"] for x in choices if x.get("universe_key") in UNIVERSE_BY_KEY]
        st.markdown("### Your explored universes")
        st.write(" · ".join(saved))
    if pathways:
        st.divider()
        st.markdown("## AI-discovered pathways")
        labels = [f"{p.get('title', 'Pathway')} · {p.get('fit_level', 'Exploration')}" for p in pathways]
        selected = st.selectbox("Choose an AI pathway", labels, key="fv_pathway_pick")
        _render_pathway(st, pathways[labels.index(selected)])


def _render_simulator(st, client: Any, student_id: int, evidence: dict, scenarios: list[dict]) -> None:
    st.markdown("## Future Path Simulator")
    st.caption("Compare two possible learning routes. This is a hypothetical exploration tool, not a forecast.")
    labels = [x["title"] for x in UNIVERSES]
    keys = [x["key"] for x in UNIVERSES]
    a_col, b_col = st.columns(2)
    with a_col:
        first_label = st.selectbox("Universe A", labels, index=0, key="fv_sim_a")
    with b_col:
        second_label = st.selectbox("Universe B", labels, index=2, key="fv_sim_b")
    focus = st.selectbox("What would you like to compare?", ["School subjects and skills", "Beginner projects", "Education routes", "A balanced 30-day exploration plan"], key="fv_sim_focus")
    first, second = UNIVERSE_BY_KEY[keys[labels.index(first_label)]], UNIVERSE_BY_KEY[keys[labels.index(second_label)]]
    if first["key"] == second["key"]:
        st.info("Choose two different universes to compare.")
    elif st.button("Run Future Simulation", type="primary", key="fv_run_sim", use_container_width=True):
        with st.spinner("Comparing both exploration routes..."):
            result = _simulate_paths(first, second, evidence, focus, st.session_state.get("fv_language", "English"))
            try:
                _save_scenario(client, student_id, first["key"], second["key"], result)
                st.session_state["fv_last_scenario"] = result
                st.success("Simulation saved to your history.")
            except Exception as exc:
                st.session_state["fv_last_scenario"] = result
                st.warning(f"Simulation is ready, but cloud history could not be saved: {type(exc).__name__}")
    result = st.session_state.get("fv_last_scenario")
    if result:
        st.divider()
        st.markdown("### " + str(result.get("title", "Your comparison")))
        st.write(result.get("overview", ""))
        left, right = st.columns(2)
        for col, key in ((left, "path_a"), (right, "path_b")):
            with col:
                item = result.get(key) or {}
                st.markdown("#### " + str(item.get("name", "Path")))
                st.write(item.get("what_you_would_explore", ""))
                st.markdown("**Subjects**")
                for x in item.get("school_subjects", []) or []:
                    st.write("• " + str(x))
                st.markdown("**Starter skills**")
                for x in item.get("starter_skills", []) or []:
                    st.write("• " + str(x))
                if item.get("starter_project"):
                    st.info("Try: " + str(item["starter_project"]))
        if result.get("shared_foundations"):
            st.markdown("**Shared foundations**: " + ", ".join(result["shared_foundations"]))
        for heading, key in (("Differences", "differences"), ("Questions to test", "questions_to_test"), ("Next steps", "next_steps"), ("Uncertainties", "uncertainties")):
            if result.get(key):
                st.markdown("**" + heading + "**")
                for item in result[key]:
                    st.write("• " + str(item))
        if result.get("evidence_note"):
            st.caption(result["evidence_note"])
        if result.get("ai_note"):
            st.caption(result["ai_note"])
    if scenarios:
        with st.expander("Previous simulations"):
            scenario_labels = [f"{item.get('created_at', '')[:10]} · {item.get('title', 'Path comparison')}" for item in scenarios]
            picked = st.selectbox("Choose a saved simulation", scenario_labels, key="fv_saved_scenario_pick")
            picked_row = scenarios[scenario_labels.index(picked)]
            if st.button("Open saved simulation", key="fv_open_saved_scenario"):
                saved_data = picked_row.get("scenario_data") or {}
                if isinstance(saved_data, dict) and saved_data:
                    st.session_state["fv_last_scenario"] = saved_data
                    st.rerun()
                else:
                    st.warning("This saved simulation has no readable scenario data.")


def _render_intelligence(st, evidence: dict, pathways: list[dict], history: list[dict]) -> None:
    summary = _academic_summary(evidence)
    st.markdown("## Student Intelligence Profile")
    a, b, c, d = st.columns(4)
    a.metric("Class", evidence.get("grade") or "—")
    b.metric("Quiz records", summary["quiz_count"])
    c.metric("School marks", summary["school_mark_count"])
    d.metric("Learning events", summary["learning_event_count"])
    if summary["subject_average_percent"]:
        st.markdown("### Recorded subject signals")
        st.dataframe([{"Subject": k, "Recorded average": f"{v:.1f}%"} for k, v in summary["subject_average_percent"].items()], use_container_width=True, hide_index=True)
        left, right = st.columns(2)
        with left:
            st.markdown("**Higher recorded averages**")
            for name, value in summary["stronger_recorded_subjects"]:
                st.write(f"• {name}: {value:.1f}%")
        with right:
            st.markdown("**Topics / subjects to practise**")
            for name, value in summary["subjects_to_practice"]:
                st.write(f"• {name}: {value:.1f}%")
    else:
        st.info("There are not enough quiz or school-mark records to calculate subject signals yet.")
    if summary["topic_average_percent"]:
        st.markdown("### Quiz topic signals")
        st.dataframe([{"Topic": k, "Recorded average": f"{v:.1f}%"} for k, v in summary["topic_average_percent"].items()], use_container_width=True, hide_index=True)
    if evidence.get("learning_events"):
        st.markdown("### Recent learning activities")
        st.dataframe([{"Activity": x["type"], "Subject": x["subject"], "Chapter": x["chapter"], "Date": x["date"]} for x in evidence["learning_events"][:15]], use_container_width=True, hide_index=True)
    if pathways:
        gen = (pathways[0].get("content") or {}).get("generation_summary") or {}
        if gen.get("evidence_summary"):
            st.markdown("### AI learning analysis")
            st.write(gen["evidence_summary"])
        if gen.get("missing_information"):
            st.markdown("**Information still missing**")
            for item in gen["missing_information"]:
                st.write("• " + str(item))
        if gen.get("skill_exploration"):
            st.markdown("**Skills to explore**")
            for item in gen["skill_exploration"]:
                st.write("• " + str(item))
    if evidence.get("data_notes"):
        with st.expander("Data availability notes"):
            for item in evidence["data_notes"]:
                st.caption(item)
    if history:
        with st.expander("Previous AI pathway generations"):
            for item in history:
                st.write(f"• {item.get('created_at', '')[:10]} · {item.get('title', 'Pathway')} · {item.get('fit_level', '')}")


def _render_missions(st, client: Any, student_id: int, progress: dict[str, dict]) -> None:
    st.markdown("## Mission Control")
    st.caption("Small, optional learning challenges. Complete them at your own pace.")
    completed = sum(1 for m in MISSIONS if (progress.get(m["key"]) or {}).get("status") == "completed")
    total_xp = sum(m["xp"] for m in MISSIONS if (progress.get(m["key"]) or {}).get("status") == "completed")
    c1, c2, c3 = st.columns(3)
    c1.metric("Missions completed", f"{completed}/{len(MISSIONS)}")
    c2.metric("Exploration XP", total_xp)
    c3.metric("Next milestone", "All missions" if completed == len(MISSIONS) else f"{len(MISSIONS)-completed} to go")
    st.progress(completed / len(MISSIONS))
    for mission in MISSIONS:
        old = progress.get(mission["key"]) or {}
        key = "fv_mission_check_" + mission["key"]
        checked = st.checkbox(f"{mission['title']}  ·  +{mission['xp']} XP", value=old.get("status") == "completed", key=key, help=mission["detail"])
        st.caption(mission["detail"])
        if checked != (old.get("status") == "completed"):
            try:
                _save_mission_progress(client, student_id, mission["key"], checked)
                st.success("Mission progress saved.")
                st.rerun()
            except Exception as exc:
                st.error(f"Mission progress could not be saved: {type(exc).__name__}: {str(exc)[:180]}")


def _render_innovation_lab(st, client: Any, student_id: int, projects: list[dict]) -> None:
    st.markdown("## Innovation Lab")
    st.caption("Choose a small project to turn curiosity into practical learning.")
    labels = [u["title"] for u in UNIVERSES]
    chosen = st.selectbox("Choose a project universe", labels, key="fv_project_universe")
    universe = UNIVERSES[labels.index(chosen)]
    project_labels = universe["projects"]
    selected_project = st.selectbox("Choose a starter project", project_labels, key="fv_project_pick")
    description = st.text_area("Project notes (optional)", value=f"Explore: {selected_project}", max_chars=1200, key="fv_project_notes")
    if st.button("Save project to my lab", type="primary", key="fv_save_project"):
        try:
            _save_project(client, student_id, universe["key"], {"title": selected_project, "description": description})
            st.success("Project saved to your Innovation Lab.")
            st.rerun()
        except Exception as exc:
            st.error(f"Project could not be saved: {type(exc).__name__}: {str(exc)[:180]}")
    if projects:
        st.divider()
        st.markdown("### My saved projects")
        st.dataframe([{"Project": p.get("title"), "Universe": UNIVERSE_BY_KEY.get(p.get("universe_key"), {}).get("title", p.get("universe_key")), "Status": p.get("status"), "Saved": str(p.get("created_at", ""))[:10]} for p in projects], use_container_width=True, hide_index=True)


def _render_mentor(st, client: Any, student_id: int, evidence: dict, universe: dict | None, pathways: list[dict]) -> None:
    st.markdown("## AI Future Mentor")
    st.caption("Ask about a universe, skills, school subjects, beginner projects or possible education routes.")
    history: list[dict] = []
    try:
        history = _load_global_chat(client, student_id)
    except Exception as exc:
        st.caption(f"Chat history is unavailable ({type(exc).__name__}).")
    for item in history[-8:]:
        st.markdown(("**You:** " if item.get("role") == "user" else "**FUTUREVERSE AI:** ") + str(item.get("content", "")))
    question = st.text_area("Your question", max_chars=1200, key="fv_mentor_question", placeholder="Example: What should I learn first to explore robotics?")
    if st.button("Ask Future Mentor", type="primary", key="fv_mentor_ask", disabled=not bool(question.strip())):
        with st.spinner("Preparing your guidance..."):
            try:
                answer = _mentor_answer(question, evidence, universe, pathways, history, st.session_state.get("fv_language", "English"))
                _save_global_chat(client, student_id, question, answer)
                st.session_state["fv_mentor_last_answer"] = answer
                st.rerun()
            except Exception as exc:
                st.error(f"Mentor could not answer: {type(exc).__name__}: {str(exc)[:250]}")
    if st.session_state.get("fv_mentor_last_answer"):
        st.info(st.session_state["fv_mentor_last_answer"])



def _tavily_search(universe: dict) -> dict:
    """Optional generic official-source search; never sends private student records."""
    api_key = _secret("TAVILY_API_KEY")
    if not api_key:
        return {"available": False, "message": "Live official-source search is not configured. Add TAVILY_API_KEY to enable it.", "results": []}
    payload = {
        "api_key": api_key,
        "query": f"{universe['field']} official India courses eligibility entrance examinations institutions",
        "search_depth": "basic",
        "max_results": 8,
        "include_answer": False,
        "include_domains": ["gov.in", "ac.in", "nta.ac.in", "jeemain.nta.nic.in", "jeeadv.ac.in", "josaa.nic.in", "aicte-india.org"],
    }
    request = urllib.request.Request(
        "https://api.tavily.com/search", data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=18) as response:
            data = json.loads(response.read().decode("utf-8"))
        allowed = ("gov.in", "ac.in", "nta.ac.in", "jeemain.nta.nic.in", "jeeadv.ac.in", "josaa.nic.in", "aicte-india.org")
        results = []
        for item in data.get("results", [])[:8]:
            url = _safe_text(item.get("url"), 500)
            parsed = urlparse(url)
            host = (parsed.hostname or "").lower()
            if parsed.scheme != "https" or not any(host == d or host.endswith("." + d) for d in allowed):
                continue
            results.append({"title": _safe_text(item.get("title"), 180), "url": url, "snippet": _safe_text(item.get("content"), 500)})
        return {"available": True, "researched_at": _now(), "results": results, "message": "Search results are limited to selected official education/government domains. Verify current details on the institution's own website."}
    except Exception as exc:
        return {"available": False, "message": f"Official-source search failed ({type(exc).__name__}). Please retry later.", "results": []}


def _render_opportunity_explorer(st, universe: dict) -> None:
    st.markdown("## Global Opportunity Explorer")
    st.caption("Find official education and entrance-exam information related to the selected universe. Search uses generic field terms only, not your private marks or profile.")
    labels = [u["title"] for u in UNIVERSES]
    selected = st.selectbox("Choose a field to research", labels, key="fv_research_universe")
    chosen = UNIVERSES[labels.index(selected)]
    if not _secret("TAVILY_API_KEY"):
        st.info("Live search is optional. Add TAVILY_API_KEY in Streamlit Secrets to enable official-source lookup.")
    if st.button("Search official opportunities", key="fv_run_research", type="primary"):
        with st.spinner("Searching selected official sources..."):
            st.session_state["fv_research_result"] = _tavily_search(chosen)
    result = st.session_state.get("fv_research_result")
    if result:
        st.caption("Research time: " + str(result.get("researched_at", "Not available")))
        st.write(result.get("message", ""))
        if result.get("results"):
            for item in result["results"]:
                st.markdown(f"- [{item.get('title') or item['url']}]({item['url']})")
                st.caption(item.get("snippet", ""))
        elif result.get("available"):
            st.info("No results were returned from the selected official domains.")


def _render_timeline(st, pathways: list[dict], evidence: dict) -> None:
    st.markdown("## Future Timeline")
    st.caption("A flexible exploration plan. Adjust it with your teacher or family and your available study time.")
    summary = (pathways[0].get("content") or {}).get("generation_summary", {}) if pathways else {}
    plan = summary.get("action_plan") or {}
    default_plan = {
        "next_7_days": ["Choose one universe to explore.", "Read about two connected school subjects.", "Try one 20-minute beginner activity."],
        "next_30_days": ["Complete one small project or concept activity.", "Record what you enjoyed and what was difficult.", "Ask a teacher one question about a possible study route."],
        "next_90_days": ["Review your learning records and interests.", "Compare two education pathways using official information.", "Choose one skill to practise consistently."],
    }
    for label, key in (("Next 7 days", "next_7_days"), ("Next 30 days", "next_30_days"), ("Next 90 days", "next_90_days")):
        with st.expander(label, expanded=(key == "next_7_days")):
            for item in (plan.get(key) or default_plan[key]):
                st.write("• " + str(item))
    st.caption("Plans are suggestions, not deadlines or guarantees.")


def render_futureverse_ai(st, user: dict, supabase_client: Any) -> None:
    """Streamlit entry point used by the existing app.py."""
    if not user or user.get("role") != "Student":
        st.warning("FUTUREVERSE AI is available after student login.")
        return
    if supabase_client is None:
        st.error("Supabase Cloud connection is required.")
        return
    student_id = int(user["id"])
    st.markdown("""
    <style>
    .fv-hero{padding:27px 30px;border-radius:22px;background:radial-gradient(circle at 88% 12%,rgba(34,211,238,.18),transparent 30%),linear-gradient(120deg,#07172d,#102c4b 58%,#292052);border:1px solid rgba(72,210,255,.42);box-shadow:0 12px 35px rgba(11,41,69,.15);margin-bottom:18px}
    .fv-hero h1{color:#f4fbff!important;font-size:clamp(28px,4vw,40px);font-weight:850;margin:4px 0}
    .fv-hero p{color:#c5e7f7!important;margin:.35rem 0 0}
    .fv-kicker{color:#55dafa;font-size:.72rem;font-weight:800;letter-spacing:2px}
    </style>
    <div class="fv-hero"><div class="fv-kicker">PERSONAL FUTURE EXPLORATION ENGINE</div><h1>🌌 FUTUREVERSE ∞ AI</h1><p>Explore possible paths · Test ideas · Build your next skill</p></div>
    """, unsafe_allow_html=True)

    try:
        evidence = _load_student_evidence(supabase_client, user)
        profile = evidence.get("profile") or {}
        fingerprint = _fingerprint(evidence, st.session_state.get("fv_language", profile.get("preferred_language") or "English"))
        pathways = _active_pathways(supabase_client, student_id)
        history = _history(supabase_client, student_id)
        choices = _load_choices(supabase_client, student_id)
        scenarios = _load_scenarios(supabase_client, student_id)
        progress = _load_mission_progress(supabase_client, student_id)
        projects = _load_projects(supabase_client, student_id)
    except Exception as exc:
        st.error(f"FUTUREVERSE database error: {type(exc).__name__}: {str(exc)[:450]}")
        st.info("Run the supplied FUTUREVERSE SQL migration in Supabase, then reload the app.")
        return

    # Global language selector. The choice is stored in the student's FUTUREVERSE profile.
    language_options = ["English", "ગુજરાતી", "हिन्दी"]
    saved_language = profile.get("preferred_language") or "English"
    if saved_language not in language_options:
        saved_language = "English"
    if "fv_language" not in st.session_state:
        st.session_state["fv_language"] = saved_language
    st.selectbox("🌐 Language / ભાષા / भाषा", language_options, key="fv_language",
                 help="Choose the language for AI-generated guidance and reports.")
    if st.session_state.get("fv_last_saved_language") != st.session_state["fv_language"]:
        try:
            _save_preferences(supabase_client, student_id, profile.get("interests") or [],
                              st.session_state["fv_language"], profile.get("goals") or "")
            st.session_state["fv_last_saved_language"] = st.session_state["fv_language"]
        except Exception as exc:
            st.warning(f"Language could not be saved to your profile: {type(exc).__name__}")

    summary = _academic_summary(evidence)
    explored_count = len(choices)
    metric_cols = st.columns(4)
    metric_cols[0].metric("Class", evidence.get("grade") or "—")
    metric_cols[1].metric("Learning records", summary["quiz_count"] + summary["school_mark_count"] + summary["learning_event_count"])
    metric_cols[2].metric("Universes explored", explored_count)
    metric_cols[3].metric("AI pathways", len(pathways))

    # Optional preferences; automatic analysis never requires this form.
    with st.expander("Optional interests & preferences", expanded=False):
        interest_options = ["Mathematics", "Physics", "Chemistry", "Biology", "Computer Science", "Artificial Intelligence", "Robotics", "Electronics", "Mechanical systems", "Design", "Business", "Research", "Environment", "Not sure yet"]
        old_interests = profile.get("interests") or []
        if not isinstance(old_interests, list):
            old_interests = []
        with st.form("fv_optional_preferences_form"):
            selected_interests = st.multiselect("Fields you may want to explore", interest_options, default=[x for x in old_interests if x in interest_options])
            goals = st.text_area("Optional learning goals", value=profile.get("goals") or "", max_chars=500)
            save_preferences = st.form_submit_button("Save preferences")
        if save_preferences:
            try:
                _save_preferences(supabase_client, student_id, selected_interests, st.session_state.get("fv_language", "English"), goals)
                st.success("Preferences saved.")
                st.rerun()
            except Exception as exc:
                st.error(f"Preferences could not be saved: {type(exc).__name__}: {str(exc)[:180]}")

    # Re-read profile after preference changes only on the next rerun.
    profile = evidence.get("profile") or {}
    has_evidence = _has_evidence(evidence)
    previous_fingerprint = profile.get("last_fingerprint") or (pathways[0].get("generation_fingerprint") if pathways else "")
    changed = bool(previous_fingerprint and previous_fingerprint != fingerprint)
    should_auto_generate = has_evidence and (not pathways or changed)
    auto_attempt_key = "fv_auto_attempt_fingerprint"
    if should_auto_generate and st.session_state.get(auto_attempt_key) != fingerprint:
        # Attempt once per evidence fingerprint in this session. A missing key or
        # temporary provider error must not trigger repeated API calls on every rerun.
        st.session_state[auto_attempt_key] = fingerprint
        with st.spinner("FUTUREVERSE is analysing your available learning evidence..."):
            try:
                report = _generate_pathways(evidence, st.session_state.get("fv_language", "English"))
                _save_generation(supabase_client, student_id, fingerprint, report)
                st.success("Your Multiverse pathways have been updated from your learning records.")
                st.rerun()
            except Exception as exc:
                st.warning(f"Automatic AI analysis could not finish: {type(exc).__name__}: {str(exc)[:220]}")
    elif should_auto_generate:
        st.info("Your learning data is ready for an AI pathway report.")
        if st.button("Retry AI analysis", key="fv_retry_analysis"):
            st.session_state.pop(auto_attempt_key, None)
            st.rerun()
    elif not has_evidence and not pathways:
        st.info("Explore all universes now. Your first personalized AI report will be generated after quiz results, school marks or completed learning activities are available.")

    if has_evidence and pathways:
        if st.button("Refresh AI pathways now", key="fv_manual_refresh"):
            with st.spinner("Generating an updated exploration report..."):
                try:
                    refreshed = _generate_pathways(evidence, st.session_state.get("fv_language", "English"))
                    _save_generation(supabase_client, student_id, fingerprint, refreshed)
                    st.success("Your AI pathways have been refreshed.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not refresh pathways: {type(exc).__name__}: {str(exc)[:220]}")

    # The current selection is used by Mentor and Innovation Lab context.
    universe_labels = [u["title"] for u in UNIVERSES]
    mentor_universe_title = st.session_state.get("fv_universe_pick")
    mentor_universe = next((u for u in UNIVERSES if f"{u['title']} — {u['tagline']}" == mentor_universe_title), UNIVERSES[0])

    ui_labels = {
        "English": ["🌌 Multiverse Explorer", "🔀 Future Simulator", "🧠 Intelligence", "🎯 Missions", "🛠️ Innovation Lab", "🌐 Opportunities", "🤖 AI Mentor", "🗓️ Timeline"],
        "ગુજરાતી": ["🌌 મલ્ટિવર્સ એક્સપ્લોરર", "🔀 ભવિષ્ય સિમ્યુલેટર", "🧠 વિદ્યાર્થી વિશ્લેષણ", "🎯 મિશન્સ", "🛠️ ઇનોવેશન લેબ", "🌐 તકો", "🤖 AI માર્ગદર્શક", "🗓️ સમયરેખા"],
        "हिन्दी": ["🌌 मल्टीवर्स एक्सप्लोरर", "🔀 भविष्य सिम्युलेटर", "🧠 विद्यार्थी विश्लेषण", "🎯 मिशन", "🛠️ इनोवेशन लैब", "🌐 अवसर", "🤖 AI मेंटर", "🗓️ टाइमलाइन"],
    }
    tabs = st.tabs(ui_labels.get(st.session_state.get("fv_language", "English"), ui_labels["English"]))
    with tabs[0]:
        _render_explorer(st, supabase_client, student_id, choices, pathways)
    with tabs[1]:
        _render_simulator(st, supabase_client, student_id, evidence, scenarios)
    with tabs[2]:
        _render_intelligence(st, evidence, pathways, history)
    with tabs[3]:
        _render_missions(st, supabase_client, student_id, progress)
    with tabs[4]:
        _render_innovation_lab(st, supabase_client, student_id, projects)
    with tabs[5]:
        _render_opportunity_explorer(st, mentor_universe)
    with tabs[6]:
        _render_mentor(st, supabase_client, student_id, evidence, mentor_universe, pathways)
    with tabs[7]:
        _render_timeline(st, pathways, evidence)

    st.divider()
    st.caption("Privacy: FUTUREVERSE reads learning records for the signed-in student only. Names, usernames, passwords and email addresses are not sent to Groq. Career pathways are exploratory possibilities, not predictions or guarantees.")
