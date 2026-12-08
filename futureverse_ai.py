"""FUTUREVERSE AI — evidence-based student pathway discovery.

Uses only the authenticated student's own records. Existing AB SCHOOL LOOP AI
navigation and render signature are preserved:
    render_futureverse_ai(st, user, supabase_client)

Verified source tables/columns are based on the supplied project modules.
Optional live research uses Tavily only when TAVILY_API_KEY is configured.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

import streamlit as st

try:
    from groq import Groq
except Exception:
    Groq = None

MODULE_NAME = "FUTUREVERSE AI"
DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_RECORDS = 100


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
    except Exception:
        value = os.getenv(name, default)
    return str(value or default).strip()


def _safe_text(value: Any, max_len: int = 500) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:max_len]


def _safe_list(value: Any, limit: int = 30) -> list:
    return value[:limit] if isinstance(value, list) else []


def _rows(client: Any, table: str, student_id: int, column: str = "user_id",
          order_col: str | None = "created_at", limit: int = MAX_RECORDS) -> list:
    """Read rows scoped to one authenticated student; errors are raised to caller."""
    query = client.table(table).select("*").eq(column, int(student_id))
    if order_col:
        query = query.order(order_col, desc=True)
    return query.limit(limit).execute().data or []


def _load_student_evidence(client: Any, user: dict) -> dict:
    """Load only table/column combinations evidenced by supplied project code."""
    sid = int(user["id"])
    evidence: dict[str, Any] = {
        "grade": _safe_text(user.get("grade") or "Not provided", 40),
        "quiz_results": [],
        "school_marks": [],
        "learning_events": [],
        "visited_sections": [],
        "data_notes": [],
        "profile": {},
    }

    # quiz_results: user_id, subject, topic, score, total, created_at
    try:
        rows = _rows(client, "quiz_results", sid, "user_id", "created_at")
        evidence["quiz_results"] = [
            {
                "subject": _safe_text(r.get("subject"), 80),
                "topic": _safe_text(r.get("topic"), 100),
                "score": _number(r.get("score")),
                "total": _number(r.get("total")),
                "date": _safe_text(r.get("created_at"), 35),
            } for r in rows
        ]
    except Exception as exc:
        evidence["data_notes"].append(f"Quiz records unavailable ({type(exc).__name__}).")

    # school_marks.py confirms student_id, subject, exam_name, marks,
    # total_marks, updated_at / created_at.
    try:
        rows = (
            client.table("school_exam_marks")
            .select("subject,exam_name,marks,total_marks,updated_at,created_at")
            .eq("student_id", sid)
            .order("updated_at", desc=True)
            .limit(MAX_RECORDS).execute().data or []
        )
        evidence["school_marks"] = [
            {
                "subject": _safe_text(r.get("subject"), 80),
                "exam": _safe_text(r.get("exam_name"), 80),
                "marks": _number(r.get("marks")),
                "total": _number(r.get("total_marks")),
                "date": _safe_text(r.get("updated_at") or r.get("created_at"), 35),
            } for r in rows
        ]
    except Exception as exc:
        evidence["data_notes"].append(f"School marks unavailable ({type(exc).__name__}).")

    # ai_advanced_coach.py confirms ai_learning_events with user_id,
    # event_type, subject, chapter, detail, created_at.
    try:
        rows = _rows(client, "ai_learning_events", sid, "user_id", "created_at")
        evidence["learning_events"] = [
            {
                "type": _safe_text(r.get("event_type"), 60),
                "subject": _safe_text(r.get("subject"), 80),
                "chapter": _safe_text(r.get("chapter"), 100),
                "detail": _safe_text(r.get("detail"), 180),
                "date": _safe_text(r.get("created_at"), 35),
            } for r in rows
        ]
    except Exception as exc:
        evidence["data_notes"].append(f"Learning events unavailable ({type(exc).__name__}).")

    # ai_advanced_coach.py confirms ai_coach_activity.user_id and visited_at.
    try:
        rows = _rows(client, "ai_coach_activity", sid, "user_id", "visited_at")
        ignored = {"FUTUREVERSE AI", "Futureverse AI", "Overview", "Dashboard"}
        counts: dict[str, int] = {}
        for row in rows:
            name = _safe_text(row.get("page_name"), 80)
            if name and name not in ignored:
                counts[name] = counts.get(name, 0) + 1
        evidence["visited_sections"] = [
            {"section": k, "visits": v}
            for k, v in sorted(counts.items(), key=lambda item: -item[1])[:12]
        ]
    except Exception as exc:
        evidence["data_notes"].append(f"Section activity unavailable ({type(exc).__name__}).")

    # Existing migration defines futureverse_profiles.student_id.
    try:
        rows = (
            client.table("futureverse_profiles")
            .select("interests,preferred_language,goals,updated_at,last_fingerprint,last_generated_at")
            .eq("student_id", sid).limit(1).execute().data or []
        )
        if rows:
            evidence["profile"] = rows[0]
    except Exception as exc:
        evidence["data_notes"].append(
            f"FUTUREVERSE profile table unavailable; run supplied SQL migration ({type(exc).__name__})."
        )
    return evidence


def _number(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _fingerprint(evidence: dict) -> str:
    """Hash meaningful evidence only; timestamps and page refreshes do not trigger AI."""
    profile = evidence.get("profile") or {}
    compact = {
        "grade": evidence.get("grade"),
        "profile": {
            "interests": profile.get("interests", []),
            "preferred_language": profile.get("preferred_language", "English"),
            "goals": profile.get("goals", ""),
        },
        "quiz": [
            {k: row.get(k) for k in ("subject", "topic", "score", "total")}
            for row in evidence.get("quiz_results", [])
        ],
        "marks": [
            {k: row.get(k) for k in ("subject", "exam", "marks", "total")}
            for row in evidence.get("school_marks", [])
        ],
        "events": [
            {k: row.get(k) for k in ("type", "subject", "chapter", "detail")}
            for row in evidence.get("learning_events", [])
        ],
        "sections": evidence.get("visited_sections", []),
    }
    raw = json.dumps(compact, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _has_sufficient_evidence(evidence: dict) -> bool:
    # Page visits alone are not academic evidence and cannot trigger career inference.
    return bool(
        evidence.get("quiz_results")
        or evidence.get("school_marks")
        or evidence.get("learning_events")
    )


def _academic_summary(evidence: dict) -> dict:
    subject_values: dict[str, list[float]] = {}
    topic_values: dict[str, list[float]] = {}
    for row in evidence.get("quiz_results", []):
        total = _number(row.get("total"))
        if total <= 0:
            continue
        pct = 100 * _number(row.get("score")) / total
        subject = row.get("subject") or "Unspecified"
        topic = row.get("topic") or "Unspecified"
        subject_values.setdefault(subject, []).append(pct)
        topic_values.setdefault(topic, []).append(pct)
    for row in evidence.get("school_marks", []):
        total = _number(row.get("total"))
        if total <= 0:
            continue
        pct = 100 * _number(row.get("marks")) / total
        subject_values.setdefault(row.get("subject") or "Unspecified", []).append(pct)

    subject_avg = {
        k: round(sum(v) / len(v), 1)
        for k, v in subject_values.items() if v
    }
    topic_avg = {
        k: round(sum(v) / len(v), 1)
        for k, v in topic_values.items() if v
    }
    ranked = sorted(subject_avg.items(), key=lambda item: item[1], reverse=True)
    topic_ranked = sorted(topic_avg.items(), key=lambda item: item[1], reverse=True)
    all_scores = [v for values in subject_values.values() for v in values]
    return {
        "subject_average_percent": subject_avg,
        "stronger_recorded_subjects": ranked[:3],
        "subjects_to_practice": sorted(subject_avg.items(), key=lambda item: item[1])[:3],
        "topic_average_percent": topic_avg,
        "stronger_recorded_topics": topic_ranked[:5],
        "topics_to_practice": sorted(topic_avg.items(), key=lambda item: item[1])[:5],
        "overall_recorded_average": round(sum(all_scores) / len(all_scores), 1) if all_scores else None,
        "quiz_count": len(evidence.get("quiz_results", [])),
        "school_mark_count": len(evidence.get("school_marks", [])),
        "learning_event_count": len(evidence.get("learning_events", [])),
    }


def _groq_json(system: str, prompt: str, max_tokens: int = 7500) -> dict:
    if Groq is None:
        raise RuntimeError("Groq package missing. Add groq>=0.11.0 to requirements.txt and redeploy.")
    api_key = _secret("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY Streamlit Secrets માં ઉમેરો.")
    model = _secret("GROQ_MODEL", DEFAULT_MODEL)
    response = Groq(api_key=api_key).chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        temperature=0.25,
        max_tokens=max_tokens,
    )
    content = (response.choices[0].message.content or "").strip()
    if not content:
        raise RuntimeError("Groq returned an empty response. Please retry.")
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.I)
    start, end = content.find("{"), content.rfind("}")
    if start < 0 or end <= start:
        raise RuntimeError("AI response was not valid JSON. Please retry.")
    parsed = json.loads(content[start:end + 1])
    if not isinstance(parsed, dict):
        raise RuntimeError("AI response format was not a JSON object.")
    return parsed


def _generate_pathways(evidence: dict) -> dict:
    summary = _academic_summary(evidence)
    # Do not send names, usernames, passwords, emails, IDs, or the full profile row.
    anonymized = {
        "grade": evidence.get("grade"),
        "academic_summary": summary,
        "quiz_records": evidence.get("quiz_results", [])[:60],
        "school_marks": evidence.get("school_marks", [])[:60],
        "learning_events": evidence.get("learning_events", [])[:60],
        "optional_interests": _safe_list((evidence.get("profile") or {}).get("interests")),
        "optional_goals": _safe_text((evidence.get("profile") or {}).get("goals"), 400),
    }
    system = """You are FUTUREVERSE AI, an age-appropriate education exploration guide.
Return only valid JSON. Never decide a student's future or claim certainty. Treat marks,
quiz results and section visits as limited evidence, not proof of talent or aptitude.
Do not infer IQ, personality, health, wealth, protected traits, or family circumstances.
Separate recorded facts from hypotheses. Produce 4 to 6 diverse pathways, not a generic
identical list. If interests are absent, state that they are unknown and suggest low-risk
ways to explore them. Never invent salary, admission cutoffs, scholarships, job guarantees,
current openings or citations. Keep all guidance suitable for a school student.
JSON keys: intro, evidence_summary, missing_information, skill_exploration (array),
action_plan (object with next_7_days, next_30_days, next_90_days arrays),
pathways (array). Each pathway must contain: key, title, field, fit_level
(Exploration/Promising/Insufficient data), why_consider, evidence_used (array),
confidence_note, overview, school_subject_links (array), skills_to_build (array),
roadmap (array of objects: stage, suggested_timing, actions array, outcome),
project_ideas (array), higher_education_routes (array), entrance_exams_to_research
(array), future_scope (array), uncertainties (array), first_30_days (array)."""
    prompt = (
        "Create personalized future exploration using this anonymized evidence. "
        "Do not overstate what it proves. Use the actual recorded data and identify "
        "missing evidence. Do not claim to measure intelligence or personality.\n\n"
        + json.dumps(anonymized, ensure_ascii=False, default=str)[:26000]
    )
    result = _groq_json(system, prompt)
    paths = result.get("pathways")
    if not isinstance(paths, list):
        raise RuntimeError("AI did not return a pathways list.")
    result["pathways"] = [
        path for path in paths if isinstance(path, dict) and path.get("title")
    ][:6]
    if len(result["pathways"]) < 4:
        raise RuntimeError("AI returned fewer than four complete pathways. Please retry.")
    result["academic_summary"] = summary
    return result


def _tavily_research(pathways: list[dict]) -> dict:
    """Optional independent web search; no private student records are sent."""
    api_key = _secret("TAVILY_API_KEY")
    if not api_key:
        return {
            "available": False,
            "researched_at": _now(),
            "message": "Live web research is unavailable: TAVILY_API_KEY is not configured.",
            "results": [],
        }

    results = []
    # Search generic field/education queries only, never student marks or profile data.
    for path in pathways[:6]:
        field = _safe_text(path.get("field") or path.get("title"), 120)
        query = f"{field} official India university courses entrance examination eligibility"
        payload = {
            "api_key": api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": 5,
            "include_answer": False,
            "include_domains": [
                "gov.in", "ac.in", "nta.ac.in", "jeemain.nta.nic.in",
                "jeeadv.ac.in", "josaa.nic.in", "aicte-india.org",
            ],
        }
        request = urllib.request.Request(
            "https://api.tavily.com/search",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=18) as response:
                data = json.loads(response.read().decode("utf-8"))
            for item in data.get("results", [])[:5]:
                url = _safe_text(item.get("url"), 500)
                if not url.startswith("https://"):
                    continue
                results.append({
                    "pathway": _safe_text(path.get("title"), 120),
                    "title": _safe_text(item.get("title"), 200),
                    "url": url,
                    "snippet": _safe_text(item.get("content"), 450),
                    "source": _safe_text(item.get("url"), 200),
                })
        except Exception as exc:
            results.append({
                "pathway": _safe_text(path.get("title"), 120),
                "error": f"Research request failed ({type(exc).__name__}).",
            })
    return {
        "available": True,
        "researched_at": _now(),
        "message": "Search results are leads for verification; check current details on the official institution website.",
        "results": results,
    }


def _save_generation(client: Any, student_id: int, evidence: dict,
                     fingerprint: str, result: dict, research: dict) -> None:
    """Preserve old pathway rows; insert the new generation as the active set."""
    stamp = _now()
    model = _secret("GROQ_MODEL", DEFAULT_MODEL)
    payloads = []
    for index, path in enumerate(result["pathways"]):
        content = dict(path)
        content["generation_summary"] = {
            "intro": result.get("intro", ""),
            "evidence_summary": result.get("evidence_summary", ""),
            "missing_information": result.get("missing_information", []),
            "skill_exploration": result.get("skill_exploration", []),
            "action_plan": result.get("action_plan", {}),
            "academic_summary": result.get("academic_summary", {}),
        }
        content["web_research"] = research
        payloads.append({
            "student_id": student_id,
            "generation_fingerprint": fingerprint,
            "pathway_key": _safe_text(path.get("key") or f"path-{index+1}", 80),
            "title": _safe_text(path.get("title"), 160),
            "field": _safe_text(path.get("field"), 120),
            "fit_level": _safe_text(path.get("fit_level"), 50),
            "why_consider": _safe_text(path.get("why_consider"), 1200),
            "evidence_used": _safe_list(path.get("evidence_used"), 20),
            "confidence_note": _safe_text(path.get("confidence_note"), 600),
            "content": content,
            "is_active": True,
            "model_name": model,
            "created_at": stamp,
        })

    # Mark old records inactive, then insert the new set. Old rows remain for history.
    client.table("futureverse_pathways").update({"is_active": False}).eq(
        "student_id", student_id
    ).eq("is_active", True).execute()
    client.table("futureverse_pathways").insert(payloads).execute()
    profile = evidence.get("profile") or {}
    client.table("futureverse_profiles").upsert({
        "student_id": student_id,
        "interests": _safe_list(profile.get("interests")),
        "preferred_language": _safe_text(profile.get("preferred_language") or "English", 30),
        "goals": _safe_text(profile.get("goals"), 500),
        "last_fingerprint": fingerprint,
        "last_generated_at": stamp,
        "updated_at": stamp,
    }, on_conflict="student_id").execute()


def _save_preferences(client: Any, student_id: int, interests: list[str],
                      language: str, goals: str) -> None:
    client.table("futureverse_profiles").upsert({
        "student_id": student_id,
        "interests": interests,
        "preferred_language": language,
        "goals": _safe_text(goals, 500),
        "updated_at": _now(),
    }, on_conflict="student_id").execute()


def _active_pathways(client: Any, student_id: int) -> list:
    return (
        client.table("futureverse_pathways").select("*")
        .eq("student_id", student_id).eq("is_active", True)
        .order("created_at", desc=True).limit(10).execute().data or []
    )


def _history(client: Any, student_id: int) -> list:
    return (
        client.table("futureverse_pathways").select("title,fit_level,created_at,generation_fingerprint")
        .eq("student_id", student_id).eq("is_active", False)
        .order("created_at", desc=True).limit(20).execute().data or []
    )


def _chat_answer(client: Any, student_id: int, pathway_row: dict,
                 question: str, evidence: dict, history: list) -> str:
    path = pathway_row.get("content") or {}
    context = {
        "grade": evidence.get("grade"),
        "selected_pathway": path,
        "academic_summary": _academic_summary(evidence),
    }
    system = (
        "You are FUTUREVERSE AI, a friendly education exploration guide for a school student. "
        "Explain clearly and age-appropriately. Use only supplied evidence and pathway context. "
        "Never guarantee career outcomes, salary, admission, scholarships or jobs. Do not ask "
        "for sensitive personal information. For changing admission rules, fees, dates and "
        "eligibility, direct the student to official sources and say details must be verified."
    )
    messages = [{
        "role": "system",
        "content": system + "\nCONTEXT: " + json.dumps(context, ensure_ascii=False, default=str)[:14000],
    }]
    for item in history[-8:]:
        if item.get("role") in ("user", "assistant"):
            messages.append({
                "role": item["role"],
                "content": _safe_text(item.get("content"), 1800),
            })
    messages.append({"role": "user", "content": _safe_text(question, 1200)})
    if Groq is None:
        raise RuntimeError("Groq package is not installed.")
    api_key = _secret("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY Streamlit Secrets માં ઉમેરો.")
    response = Groq(api_key=api_key).chat.completions.create(
        model=_secret("GROQ_MODEL", DEFAULT_MODEL),
        messages=messages,
        temperature=0.35,
        max_tokens=1800,
    )
    answer = (response.choices[0].message.content or "").strip()
    if not answer:
        raise RuntimeError("AI returned an empty answer. Please retry.")
    client.table("futureverse_chat_messages").insert([
        {
            "student_id": student_id, "pathway_id": pathway_row["id"],
            "role": "user", "content": _safe_text(question, 1200), "created_at": _now(),
        },
        {
            "student_id": student_id, "pathway_id": pathway_row["id"],
            "role": "assistant", "content": answer[:6000], "created_at": _now(),
        },
    ]).execute()
    return answer


def _render_pathway(st, row: dict) -> None:
    path = row.get("content") or {}
    st.markdown(f"### {path.get('title') or row.get('title')}")
    st.caption(
        f"{path.get('field') or row.get('field') or 'Future pathway'} · "
        f"{path.get('fit_level') or row.get('fit_level') or 'Explore'}"
    )
    st.write(path.get("overview", ""))
    st.info("**Why consider this?** " + str(
        path.get("why_consider") or row.get("why_consider") or "Explore this option."
    ))
    if path.get("evidence_used"):
        st.markdown("**Recorded evidence considered**")
        for item in _safe_list(path.get("evidence_used"), 12):
            st.markdown(f"- {item}")
    if path.get("confidence_note"):
        st.caption("Evidence note: " + str(path["confidence_note"]))

    tabs = st.tabs(["Roadmap", "Skills & subjects", "Projects", "Education", "Research"])
    with tabs[0]:
        for stage in path.get("roadmap", []) or []:
            if not isinstance(stage, dict):
                continue
            with st.expander(
                f"{stage.get('stage', 'Learning stage')} · "
                f"{stage.get('suggested_timing', 'Flexible timing')}"
            ):
                for action in stage.get("actions", []) or []:
                    st.markdown(f"- {action}")
                if stage.get("outcome"):
                    st.write(stage["outcome"])
        if path.get("first_30_days"):
            st.markdown("**First 30 days**")
            for item in path["first_30_days"]:
                st.markdown(f"- {item}")
    with tabs[1]:
        st.markdown("**School subject connections**")
        for item in path.get("school_subject_links", []) or []:
            st.markdown(f"- {item}")
        st.markdown("**Skills to build**")
        for item in path.get("skills_to_build", []) or []:
            st.markdown(f"- {item}")
    with tabs[2]:
        for item in path.get("project_ideas", []) or []:
            st.markdown(f"- {item}")
    with tabs[3]:
        st.markdown("**Higher education routes**")
        for item in path.get("higher_education_routes", []) or []:
            st.markdown(f"- {item}")
        st.markdown("**Entrance examinations to research**")
        for item in path.get("entrance_exams_to_research", []) or []:
            st.markdown(f"- {item}")
    with tabs[4]:
        research = path.get("web_research") or {}
        if not research.get("available"):
            st.info(research.get("message", "Live web research is not configured."))
        else:
            st.caption("Research date: " + str(research.get("researched_at", "")))
            st.write(research.get("message", ""))
            matched = [
                item for item in research.get("results", [])
                if item.get("pathway") == (path.get("title") or row.get("title"))
            ]
            if not matched:
                st.info("No matching official search results were returned.")
            for item in matched:
                if item.get("url"):
                    st.markdown(f"- [{item.get('title') or item['url']}]({item['url']})")
                    st.caption(item.get("snippet", ""))
                elif item.get("error"):
                    st.warning(item["error"])
        if path.get("uncertainties"):
            st.warning("Details to verify\n\n" + "\n".join(
                f"- {item}" for item in path["uncertainties"]
            ))
    st.caption(
        "AI-generated exploration guidance, not a prediction or guarantee. "
        "Verify current admissions, exams, fees and opportunities with official sources."
    )


def _render_dashboard(st, evidence: dict, pathways: list, history: list) -> None:
    summary = _academic_summary(evidence)
    st.markdown("## Student learning profile")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Class", evidence.get("grade") or "—")
    c2.metric("Quiz records", summary["quiz_count"])
    c3.metric("School marks", summary["school_mark_count"])
    c4.metric("Learning activities", summary["learning_event_count"])

    if evidence.get("school_marks"):
        st.markdown("### School examination marks")
        st.dataframe(
            [
                {"Subject": r["subject"], "Exam": r["exam"],
                 "Marks": f'{r["marks"]:g}/{r["total"]:g}', "Date": r["date"]}
                for r in evidence["school_marks"][:20]
            ],
            use_container_width=True, hide_index=True,
        )
    if summary["subject_average_percent"]:
        st.markdown("### Academic performance signals")
        st.caption("Percentages combine available quiz and school-mark records; attempts may not be equally weighted.")
        st.dataframe(
            [{"Subject": k, "Recorded average": f"{v:.1f}%"}
             for k, v in summary["subject_average_percent"].items()],
            use_container_width=True, hide_index=True,
        )
        left, right = st.columns(2)
        with left:
            st.markdown("**Higher recorded averages**")
            for name, value in summary["stronger_recorded_subjects"]:
                st.write(f"- {name}: {value:.1f}%")
        with right:
            st.markdown("**Areas to practise**")
            for name, value in summary["subjects_to_practice"]:
                st.write(f"- {name}: {value:.1f}%")
    if summary["topic_average_percent"]:
        st.markdown("### Topic-level quiz signals")
        st.dataframe(
            [{"Topic": k, "Average": f"{v:.1f}%"}
             for k, v in summary["topic_average_percent"].items()],
            use_container_width=True, hide_index=True,
        )
    if evidence.get("visited_sections"):
        st.markdown("### Learning sections visited")
        st.dataframe(evidence["visited_sections"], use_container_width=True, hide_index=True)
    if evidence.get("data_notes"):
        with st.expander("Data availability notes"):
            for note in evidence["data_notes"]:
                st.caption(note)

    if pathways:
        generation = (pathways[0].get("content") or {}).get("generation_summary") or {}
        st.markdown("## AI academic analysis")
        if generation.get("evidence_summary"):
            st.write(generation["evidence_summary"])
        if generation.get("missing_information"):
            st.markdown("**Evidence still missing**")
            for item in generation["missing_information"]:
                st.write(f"- {item}")
        if generation.get("skill_exploration"):
            st.markdown("## Skill exploration")
            for item in generation["skill_exploration"]:
                st.write(f"- {item}")
        plan = generation.get("action_plan") or {}
        if plan:
            st.markdown("## Future action plan")
            p1, p2, p3 = st.tabs(["Next 7 days", "Next 30 days", "Next 90 days"])
            for tab, key in ((p1, "next_7_days"), (p2, "next_30_days"), (p3, "next_90_days")):
                with tab:
                    for item in plan.get(key, []) or []:
                        st.markdown(f"- {item}")
    if history:
        with st.expander("Previous pathway generations"):
            for item in history:
                st.write(
                    f"- {item.get('created_at', '')[:10]} · "
                    f"{item.get('title', 'Pathway')} · {item.get('fit_level', '')}"
                )


def render_futureverse_ai(st, user: dict, supabase_client: Any) -> None:
    """Main Streamlit entry point; matches app.py's existing call signature."""
    if not user or user.get("role") != "Student":
        st.warning("FUTUREVERSE AI student dashboard is available after student login.")
        return
    if supabase_client is None:
        st.error("Supabase Cloud connection is required.")
        return

    student_id = int(user["id"])
    st.markdown("""
    <style>
    .fv-hero{padding:26px 28px;border-radius:22px;
      background:linear-gradient(120deg,#08182d,#102e4d 58%,#30245b);
      border:1px solid #39c8ed66;box-shadow:0 12px 35px #0b29451c;margin-bottom:18px}
    .fv-hero h1{color:#f4fbff!important;font-size:2rem;font-weight:850;margin:0}
    .fv-hero p{color:#c5e7f7!important;margin:.45rem 0 0}
    .fv-kicker{color:#55dafa;font-size:.72rem;font-weight:800;letter-spacing:2px}
    </style>
    <div class="fv-hero"><div class="fv-kicker">PERSONAL FUTURE DISCOVERY</div>
    <h1>✦ FUTUREVERSE AI</h1>
    <p>Discover possibilities. Build skills. Evolve your roadmap.</p></div>
    """, unsafe_allow_html=True)

    try:
        evidence = _load_student_evidence(supabase_client, user)
        fingerprint = _fingerprint(evidence)
        pathways = _active_pathways(supabase_client, student_id)
        history = _history(supabase_client, student_id)
    except Exception as exc:
        st.error(f"FUTUREVERSE database error: {type(exc).__name__}: {str(exc)[:500]}")
        return

    profile = evidence.get("profile") or {}
    has_evidence = _has_sufficient_evidence(evidence)
    previous_fingerprint = profile.get("last_fingerprint") or (
        pathways[0].get("generation_fingerprint") if pathways else ""
    )
    changed = bool(previous_fingerprint and previous_fingerprint != fingerprint)
    needs_generation = has_evidence and (not pathways or changed)

    # Optional preferences; first analysis never depends on filling this form.
    with st.expander("Optional interests & learning preferences", expanded=False):
        interest_options = [
            "Mathematics", "Physics", "Chemistry", "Biology", "Computer Science",
            "Artificial Intelligence", "Robotics", "Electronics", "Design",
            "Business", "Research", "Environment", "Healthcare", "Writing",
            "Teaching", "Social impact", "Not sure yet",
        ]
        old_interests = profile.get("interests") or []
        selected = st.multiselect(
            "Fields you may want to explore", interest_options,
            default=[x for x in old_interests if x in interest_options],
            key="fv_interests",
        )
        langs = ["English", "ગુજરાતી", "हिन्दી"]
        old_lang = profile.get("preferred_language") or "English"
        language = st.selectbox(
            "Preferred guidance language", langs,
            index=langs.index(old_lang) if old_lang in langs else 0,
            key="fv_language",
        )
        goals = st.text_area(
            "Optional goals", value=profile.get("goals") or "",
            max_chars=500, key="fv_goals",
        )
        if st.button("Save optional preferences", key="fv_save_preferences"):
            try:
                _save_preferences(supabase_client, student_id, selected, language, goals)
                st.success("Preferences saved. Your next analysis will consider them.")
                st.rerun()
            except Exception as exc:
                st.error(f"Preferences could not be saved: {type(exc).__name__}: {str(exc)[:250]}")

    # Preferences can change the fingerprint, so reload after the expander interaction.
    try:
        evidence = _load_student_evidence(supabase_client, user)
        fingerprint = _fingerprint(evidence)
        pathways = _active_pathways(supabase_client, student_id)
        history = _history(supabase_client, student_id)
        profile = evidence.get("profile") or {}
        has_evidence = _has_sufficient_evidence(evidence)
        previous_fingerprint = profile.get("last_fingerprint") or (
            pathways[0].get("generation_fingerprint") if pathways else ""
        )
        changed = bool(previous_fingerprint and previous_fingerprint != fingerprint)
        needs_generation = has_evidence and (not pathways or changed)
    except Exception as exc:
        st.error(f"Could not refresh FUTUREVERSE data: {type(exc).__name__}: {str(exc)[:350]}")
        return

    if not has_evidence:
        st.info(
            "તમારા account માં હજી પૂરતા academic learning records નથી. "
            "Quiz attempt, School Marks અથવા Concept Mapper learning activity ઉમેર્યા પછી "
            "FUTUREVERSE આપમેળે analysis બનાવશે. Interests ભરવા જરૂરી નથી."
        )
    elif needs_generation:
        with st.spinner("New learning evidence detected. FUTUREVERSE is preparing your first/updated report..."):
            try:
                result = _generate_pathways(evidence)
                research = _tavily_research(result["pathways"])
                _save_generation(
                    supabase_client, student_id, evidence, fingerprint, result, research
                )
                st.success("Your evidence-based FUTUREVERSE report has been generated.")
                st.rerun()
            except Exception as exc:
                st.error(
                    "Automatic analysis could not be completed. "
                    f"{type(exc).__name__}: {str(exc)[:450]}"
                )
                st.caption("Your existing reports have not been intentionally deleted.")
    else:
        st.caption("Your report is up to date. No unnecessary Groq request was made.")

    # Explicit refresh is available, but automatic generation remains the default.
    if has_evidence and st.button("Refresh analysis now", type="secondary", key="fv_manual_refresh"):
        with st.spinner("Refreshing your report..."):
            try:
                result = _generate_pathways(evidence)
                research = _tavily_research(result["pathways"])
                _save_generation(
                    supabase_client, student_id, evidence, fingerprint, result, research
                )
                st.success("FUTUREVERSE report refreshed.")
                st.rerun()
            except Exception as exc:
                st.error(f"Refresh failed: {type(exc).__name__}: {str(exc)[:400]}")

    # Reload after any successful generation or current active-state changes.
    try:
        pathways = _active_pathways(supabase_client, student_id)
        history = _history(supabase_client, student_id)
    except Exception as exc:
        st.error(f"Could not load saved pathways: {type(exc).__name__}")
        return

    _render_dashboard(st, evidence, pathways, history)

    if pathways:
        st.markdown("## Your future pathways")
        labels = [
            f"{row.get('title', 'Pathway')} · {row.get('fit_level', 'Explore')}"
            for row in pathways
        ]
        selected_label = st.selectbox(
            "Choose a pathway to explore", labels, key="fv_selected_pathway"
        )
        selected_row = pathways[labels.index(selected_label)]
        _render_pathway(st, selected_row)

        st.divider()
        st.markdown("## Ask FUTUREVERSE AI")
        st.caption("Ask about the selected pathway, its skills, projects or education routes.")
        question = st.text_area(
            "Your question", key="fv_question",
            placeholder="Example: What can I start learning in Class 11?",
        )
        if st.button(
            "Ask pathway doubt solver", key="fv_ask", type="primary",
            disabled=not bool(question.strip()),
        ):
            with st.spinner("Preparing an explanation..."):
                try:
                    chats = (
                        supabase_client.table("futureverse_chat_messages")
                        .select("role,content").eq("student_id", student_id)
                        .eq("pathway_id", selected_row["id"])
                        .order("created_at", desc=True).limit(12).execute().data or []
                    )
                    chats.reverse()
                    answer = _chat_answer(
                        supabase_client, student_id, selected_row,
                        question, evidence, chats,
                    )
                    st.session_state["fv_last_answer"] = answer
                    st.rerun()
                except Exception as exc:
                    st.error(f"Doubt solver failed: {type(exc).__name__}: {str(exc)[:350]}")
        if st.session_state.get("fv_last_answer"):
            st.markdown("**FUTUREVERSE AI**")
            st.markdown(st.session_state["fv_last_answer"])
        with st.expander("Recent questions in this pathway"):
            try:
                chats = (
                    supabase_client.table("futureverse_chat_messages")
                    .select("role,content,created_at").eq("student_id", student_id)
                    .eq("pathway_id", selected_row["id"])
                    .order("created_at", desc=True).limit(10).execute().data or []
                )
                for item in reversed(chats):
                    prefix = "**You:** " if item["role"] == "user" else "**FUTUREVERSE AI:** "
                    st.markdown(prefix + item["content"])
            except Exception as exc:
                st.warning(f"Chat history unavailable: {type(exc).__name__}")
    else:
        st.markdown("## Your future pathways will appear here")
        st.caption("A report will be generated automatically when sufficient learning records exist.")

    st.caption(
        "Privacy: only this student's records are queried. Direct identity details are not "
        "sent to Groq or Tavily. Recommendations are exploratory, not predictions or guarantees."
    )
