"""FUTUREVERSE AI for AB SCHOOL LOOP AI.
Personalized, evidence-aware future pathway discovery backed by Supabase and Groq.
Only the authenticated student's own academic/learning records are queried.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from typing import Any

import streamlit as st

try:
    from groq import Groq
except Exception:  # graceful dependency message in the UI
    Groq = None

MODULE_NAME = "FUTUREVERSE AI"
DEFAULT_MODEL = "openai/gpt-oss-120b"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
    except Exception:
        value = os.getenv(name, default)
    return str(value or default).strip()


def _rows(client: Any, table: str, student_id: int, column: str = "user_id", limit: int = 100):
    """Read only rows belonging to this logged-in student."""
    return (
        client.table(table).select("*").eq(column, int(student_id))
        .order("created_at", desc=True).limit(limit).execute().data or []
    )


def _safe_text(value: Any, max_len: int = 500) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:max_len]


def _load_student_evidence(client: Any, user: dict) -> dict:
    sid = int(user["id"])
    grade = _safe_text(user.get("grade") or "Not provided", 40)
    # No name, username, password, email, or direct identifier is sent to the AI provider.
    evidence: dict[str, Any] = {"grade": grade, "board_context": "GSEB / NCERT (confirm student's actual board)",
                                "quiz_results": [], "school_marks": [], "learning_events": [],
                                "visited_sections": [], "profile": {}}
    try:
        evidence["quiz_results"] = [
            {"subject": _safe_text(x.get("subject"), 80), "topic": _safe_text(x.get("topic"), 100),
             "score": int(x.get("score") or 0), "total": int(x.get("total") or 0),
             "date": _safe_text(x.get("created_at"), 35)}
            for x in _rows(client, "quiz_results", sid, "user_id", 60)
        ]
    except Exception:
        pass
    try:
        marks = (client.table("school_exam_marks").select("subject,exam_name,marks,total_marks,remarks,updated_at")
                 .eq("student_id", sid).order("updated_at", desc=True).limit(60).execute().data or [])
        evidence["school_marks"] = [
            {"subject": _safe_text(x.get("subject"), 80), "exam": _safe_text(x.get("exam_name"), 80),
             "marks": float(x.get("marks") or 0), "total": float(x.get("total_marks") or 0),
             "date": _safe_text(x.get("updated_at"), 35)} for x in marks
        ]
    except Exception:
        pass
    try:
        evidence["learning_events"] = [
            {"type": _safe_text(x.get("event_type"), 60), "subject": _safe_text(x.get("subject"), 80),
             "chapter": _safe_text(x.get("chapter"), 100), "detail": _safe_text(x.get("detail"), 180),
             "date": _safe_text(x.get("created_at"), 35)}
            for x in _rows(client, "ai_learning_events", sid, "user_id", 60)
        ]
    except Exception:
        pass
    try:
        visits = (client.table("ai_coach_activity").select("page_name")
                  .eq("user_id", sid).order("visited_at", desc=True).limit(100).execute().data or [])
        ignored = {"FUTUREVERSE AI", "Futureverse AI", "Overview", "Dashboard"}
        counts: dict[str, int] = {}
        for row in visits:
            name = _safe_text(row.get("page_name"), 80)
            if name and name not in ignored:
                counts[name] = counts.get(name, 0) + 1
        evidence["visited_sections"] = [{"section": k, "visits": v} for k, v in sorted(counts.items(), key=lambda p: -p[1])[:12]]
    except Exception:
        pass
    try:
        profile = (client.table("futureverse_profiles").select("interests,preferred_language,goals,updated_at")
                   .eq("student_id", sid).limit(1).execute().data or [])
        if profile:
            evidence["profile"] = profile[0]
    except Exception:
        # A missing migration is surfaced in the UI separately.
        pass
    return evidence


def _fingerprint(evidence: dict) -> str:
    # Avoid timestamps so ordinary page refreshes do not regenerate recommendations.
    profile = evidence.get("profile") or {}
    compact = {"grade": evidence.get("grade"),
               "profile": {"interests": profile.get("interests", []),
                           "preferred_language": profile.get("preferred_language", "English"),
                           "goals": profile.get("goals", "")},
               "quiz": [{k: x.get(k) for k in ("subject", "topic", "score", "total")} for x in evidence.get("quiz_results", [])],
               "marks": [{k: x.get(k) for k in ("subject", "exam", "marks", "total")} for x in evidence.get("school_marks", [])],
               "events": [{k: x.get(k) for k in ("type", "subject", "chapter", "detail")} for x in evidence.get("learning_events", [])],
               "sections": evidence.get("visited_sections", [])}
    return hashlib.sha256(json.dumps(compact, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _groq_json(system: str, prompt: str, max_tokens: int = 6500) -> dict:
    if Groq is None:
        raise RuntimeError("Groq package missing. Add groq>=0.11.0 to requirements.txt and redeploy.")
    api_key = _secret("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY Streamlit Secrets માં ઉમેરો.")
    model = _secret("GROQ_MODEL", DEFAULT_MODEL)
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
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
    language = (evidence.get("profile") or {}).get("preferred_language", "English")
    language_instructions = {
        "English": "Write all student-facing text in clear, age-appropriate English.",
        "ગુજરાતી": "વિદ્યાર્થીને દેખાતું તમામ લખાણ સરળ, સ્વાભાવિક ગુજરાતી ભાષામાં લખો. ટેકનિકલ શબ્દનો જરૂરી હોય ત્યાં ગુજરાતી અર્થ સાથે English શબ્દ કૌંસમાં આપી શકો.",
        "हिन्दी": "छात्र को दिखने वाला सारा पाठ सरल, स्वाभाविक हिन्दी में लिखें। जहाँ ज़रूरी हो, तकनीकी शब्द के साथ English शब्द को कोष्ठक में दे सकते हैं।"
    }.get(language, "Write all student-facing text in clear, age-appropriate English.")
    system = f"""You are FUTUREVERSE AI, a careful student future-exploration advisor. Return only valid JSON. {language_instructions} Keep the JSON property names exactly as specified in English so the application can read them. Keep fit_level values exactly as one of: Exploration, Promising, Insufficient data. Never decide a student's future or claim certainty. Treat grades, quiz scores and page visits as limited signals, not proof of talent. Offer 4-6 diverse, age-appropriate pathways, including adjacent options. Do not infer personality, intelligence, health, wealth or protected traits. Distinguish observed evidence from hypotheses. Avoid fabricated salaries, job guarantees, admission cutoffs, scholarships, current openings or citations. If a fact changes often, say it must be verified from the official institution/authority. Output keys: intro, evidence_summary, missing_information, pathways. Each pathway: key, title, field, fit_level (Exploration/Promising/Insufficient data), why_consider, evidence_used (array), confidence_note, overview, school_subject_links (array), skills_to_build (array), roadmap (array of objects with stage, suggested_timing, actions array, outcome), project_ideas (array), higher_education_routes (array), entrance_exams_to_research (array), future_scope (array), uncertainties (array), first_30_days (array)."""
    prompt = "Create personalized exploration pathways using this anonymized student evidence. Do not overstate what the data proves. If interests are missing, explicitly say so and offer a short exploration plan instead of pretending to know the student's passion. The requested response language is " + language + ".\n\nSTUDENT EVIDENCE JSON:\n" + json.dumps(evidence, ensure_ascii=False)[:24000]
    result = _groq_json(system, prompt)
    pathways = result.get("pathways")
    if not isinstance(pathways, list) or not pathways:
        raise RuntimeError("AI did not return any usable pathways. Please retry.")
    result["pathways"] = [p for p in pathways if isinstance(p, dict) and p.get("title")][:6]
    if not result["pathways"]:
        raise RuntimeError("AI pathways were incomplete. Please retry.")
    return result


def _save_generation(client: Any, student_id: int, evidence: dict, fingerprint: str, result: dict):
    # Keep previous generations for progress/history; only mark them inactive.
    client.table("futureverse_pathways").update({"is_active": False}).eq("student_id", student_id).eq("is_active", True).execute()
    model = _secret("GROQ_MODEL", DEFAULT_MODEL)
    for index, path in enumerate(result["pathways"]):
        client.table("futureverse_pathways").insert({
            "student_id": student_id, "generation_fingerprint": fingerprint,
            "pathway_key": _safe_text(path.get("key") or f"path-{index+1}", 80),
            "title": _safe_text(path.get("title"), 160), "field": _safe_text(path.get("field"), 120),
            "fit_level": _safe_text(path.get("fit_level"), 50),
            "why_consider": _safe_text(path.get("why_consider"), 1200),
            "evidence_used": path.get("evidence_used", []), "confidence_note": _safe_text(path.get("confidence_note"), 600),
            "content": path, "is_active": True, "model_name": model, "created_at": _now()
        }).execute()
    client.table("futureverse_profiles").upsert({
        "student_id": student_id, "interests": evidence.get("profile", {}).get("interests", []),
        "preferred_language": evidence.get("profile", {}).get("preferred_language", "English"),
        "goals": evidence.get("profile", {}).get("goals", ""),
        "last_fingerprint": fingerprint, "last_generated_at": _now(), "updated_at": _now()
    }, on_conflict="student_id").execute()


def _save_preferences(client: Any, student_id: int, interests: list[str], language: str, goals: str):
    client.table("futureverse_profiles").upsert({
        "student_id": student_id, "interests": interests, "preferred_language": language,
        "goals": _safe_text(goals, 500), "updated_at": _now()
    }, on_conflict="student_id").execute()


def _active_pathways(client: Any, student_id: int):
    return (client.table("futureverse_pathways").select("*").eq("student_id", student_id)
            .eq("is_active", True).order("created_at", desc=True).limit(10).execute().data or [])


def _chat_answer(client: Any, student_id: int, pathway_row: dict, question: str, evidence: dict, history: list):
    path = pathway_row.get("content") or {}
    language = (evidence.get("profile") or {}).get("preferred_language", "English")
    language_instruction = {
        "English": "Answer in clear, age-appropriate English.",
        "ગુજરાતી": "જવાબ સરળ, સ્વાભાવિક અને ઉંમરને અનુરૂપ ગુજરાતીમાં આપો. જરૂરી ટેકનિકલ શબ્દ સાથે English શબ્દ કૌંસમાં આપી શકો.",
        "हिन्दी": "उत्तर सरल, स्वाभाविक और उम्र के अनुकूल हिन्दी में दें। ज़रूरी तकनीकी शब्द के साथ English शब्द कोष्ठक में दे सकते हैं।"
    }.get(language, "Answer in clear, age-appropriate English.")
    system = "You are the FUTUREVERSE AI pathway doubt solver for a school student. " + language_instruction + " Use the selected pathway and provided evidence. Never guarantee a career outcome, salary, admission, scholarship or job. Do not ask for sensitive personal information. For changing facts (admission rules, exam dates, fees, vacancies, scholarships), explain that the student must verify the current official source. Encourage discussing major education choices with a parent/guardian and teacher."
    context = {"grade": evidence.get("grade"), "selected_pathway": path, "student_evidence_summary": evidence.get("quiz_results", [])[:10]}
    messages = [{"role": "system", "content": system + "\nCONTEXT: " + json.dumps(context, ensure_ascii=False)[:12000]}]
    for item in history[-8:]:
        role = item.get("role")
        if role in ("user", "assistant"):
            messages.append({"role": role, "content": _safe_text(item.get("content"), 1800)})
    messages.append({"role": "user", "content": _safe_text(question, 1200)})
    if Groq is None:
        raise RuntimeError("Groq package is not installed.")
    api_key = _secret("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY Streamlit Secrets માં ઉમેરો.")
    response = Groq(api_key=api_key).chat.completions.create(
        model=_secret("GROQ_MODEL", DEFAULT_MODEL), messages=messages,
        temperature=0.35, max_tokens=1800
    )
    answer = (response.choices[0].message.content or "").strip()
    if not answer:
        raise RuntimeError("AI returned an empty answer. Please retry.")
    client.table("futureverse_chat_messages").insert([
        {"student_id": student_id, "pathway_id": pathway_row["id"], "role": "user", "content": _safe_text(question, 1200), "created_at": _now()},
        {"student_id": student_id, "pathway_id": pathway_row["id"], "role": "assistant", "content": answer[:6000], "created_at": _now()},
    ]).execute()
    return answer


def _render_pathway(st, row: dict):
    p = row.get("content") or {}
    st.markdown(f"### {p.get('title') or row.get('title')}")
    st.caption(f"{p.get('field') or row.get('field') or 'Future pathway'} · {p.get('fit_level') or row.get('fit_level') or 'Explore'}")
    st.markdown(p.get("overview", ""))
    st.info("**Why consider this?** " + str(p.get("why_consider") or row.get("why_consider") or "Explore this option and decide whether it interests you."))
    if p.get("confidence_note"):
        st.caption("Evidence note: " + str(p["confidence_note"]))
    tabs = st.tabs(["Roadmap", "Skills & subjects", "Projects", "Education", "Future scope"])
    with tabs[0]:
        for stage in p.get("roadmap", []) or []:
            with st.expander(f"{stage.get('stage', 'Learning stage')} · {stage.get('suggested_timing', 'Flexible timing')}"):
                for action in stage.get("actions", []) or []:
                    st.markdown(f"- {action}")
                if stage.get("outcome"):
                    st.success(stage["outcome"])
        if p.get("first_30_days"):
            st.markdown("**Your first 30 days**")
            for item in p["first_30_days"]:
                st.markdown(f"- {item}")
    with tabs[1]:
        st.markdown("**School subject connections**")
        for item in p.get("school_subject_links", []) or []:
            st.markdown(f"- {item}")
        st.markdown("**Skills to build**")
        for item in p.get("skills_to_build", []) or []:
            st.markdown(f"- {item}")
    with tabs[2]:
        for item in p.get("project_ideas", []) or []:
            st.markdown(f"- {item}")
    with tabs[3]:
        st.markdown("**Higher education routes**")
        for item in p.get("higher_education_routes", []) or []:
            st.markdown(f"- {item}")
        st.markdown("**Entrance exams to research**")
        for item in p.get("entrance_exams_to_research", []) or []:
            st.markdown(f"- {item}")
    with tabs[4]:
        for item in p.get("future_scope", []) or []:
            st.markdown(f"- {item}")
        if p.get("uncertainties"):
            st.warning("Things to verify\n\n" + "\n".join(f"- {x}" for x in p["uncertainties"]))
    st.caption("AI-generated exploration guidance, not a prediction or guarantee. Verify current admissions, exams, fees and opportunities with official sources.")


def render_futureverse_ai(st, user: dict, supabase_client: Any):
    """Main Streamlit entry point. Compatible with existing AB SCHOOL LOOP AI user dict."""
    if not user or user.get("role") != "Student":
        st.warning("FUTUREVERSE AI student dashboard is available after student login.")
        return
    if supabase_client is None:
        st.error("Supabase Cloud connection is required.")
        return
    student_id = int(user["id"])
    st.markdown("""
    <style>
    .fv-hero{padding:26px 28px;border-radius:22px;background:linear-gradient(120deg,#08182d,#102e4d 58%,#30245b);border:1px solid #39c8ed66;box-shadow:0 12px 35px #0b29451c;margin-bottom:18px}
    .fv-hero h1{color:#f4fbff!important;font-size:2rem;font-weight:850;margin:0}
    .fv-hero p{color:#c5e7f7!important;margin:.45rem 0 0}
    .fv-kicker{color:#55dafa;font-size:.72rem;font-weight:800;letter-spacing:2px}
    .fv-note{color:#52647b;font-size:.84rem}
    </style>
    <div class="fv-hero"><div class="fv-kicker">PERSONAL FUTURE DISCOVERY</div><h1>✦ FUTUREVERSE AI</h1><p>Discover possibilities. Build skills. Evolve your roadmap.</p></div>
    """, unsafe_allow_html=True)

    try:
        evidence = _load_student_evidence(supabase_client, user)
        fingerprint = _fingerprint(evidence)
        profile_row = (supabase_client.table("futureverse_profiles").select("*").eq("student_id", student_id).limit(1).execute().data or [])
        profile = profile_row[0] if profile_row else {}
        pathways = _active_pathways(supabase_client, student_id)
    except Exception as exc:
        st.error("FUTUREVERSE database setup is incomplete. Run the supplied futureverse_supabase.sql migration in Supabase SQL Editor. Details: " + type(exc).__name__)
        return

    with st.expander("Your interests & learning preferences", expanded=not bool(profile.get("interests"))):
        interests_options = ["Mathematics", "Physics", "Chemistry", "Biology", "Computer Science", "Artificial Intelligence", "Robotics", "Electronics", "Design", "Business", "Research", "Environment", "Healthcare", "Writing", "Teaching", "Social impact", "Not sure yet"]
        selected_interests = st.multiselect("Which subjects or fields genuinely interest you?", interests_options,
                                            default=profile.get("interests") or [], key="fv_interests")
        language = st.selectbox("Preferred guidance language", ["English", "ગુજરાતી", "हिन्दी"],
                                index=["English", "ગુજરાતી", "हिन्दी"].index(profile.get("preferred_language", "English")) if profile.get("preferred_language", "English") in ["English", "ગુજરાતી", "हिन्दी"] else 0,
                                key="fv_language")
        goals = st.text_area("What would you like to explore or achieve? (optional)", value=profile.get("goals", ""), max_chars=500, key="fv_goals")
        if st.button("Save my interests", key="fv_save_preferences"):
            try:
                _save_preferences(supabase_client, student_id, selected_interests, language, goals)
                st.success("Preferences saved. Your next recommendations and pathway doubt-solver answers will use " + language + ".")
                st.rerun()
            except Exception as exc:
                st.error("Could not save preferences: " + type(exc).__name__)

    # Re-read after preferences save / existing profile.
    evidence = _load_student_evidence(supabase_client, user)
    fingerprint = _fingerprint(evidence)
    profile_row = (supabase_client.table("futureverse_profiles").select("*").eq("student_id", student_id).limit(1).execute().data or [])
    profile = profile_row[0] if profile_row else {}
    pathways = _active_pathways(supabase_client, student_id)
    has_new_signals = bool(profile.get("last_fingerprint") and profile.get("last_fingerprint") != fingerprint)
    needs_first = not pathways

    col1, col2, col3 = st.columns(3)
    col1.metric("Learning records", len(evidence.get("quiz_results", [])) + len(evidence.get("learning_events", [])))
    col2.metric("Subjects with marks", len({x.get("subject") for x in evidence.get("school_marks", [])}))
    col3.metric("Exploration pathways", len(pathways))
    if not evidence.get("quiz_results") and not evidence.get("school_marks") and not evidence.get("learning_events"):
        st.info("હજુ પૂરતા learning records નથી. તમારી સાચી interests ઉમેરો, Quiz / Concept Mapper / School Marks જેવી activities વાપરો; વધુ evidence મળતાં suggestions વધુ સંબંધિત બનશે.")

    generate_label = "Generate my first future pathways" if needs_first else ("Update recommendations using new activity" if has_new_signals else "Refresh my future recommendations")
    if st.button(generate_label, type="primary", key="fv_generate"):
        with st.spinner("Your learning evidence is being analyzed. This may take a little time..."):
            try:
                result = _generate_pathways(evidence)
                _save_generation(supabase_client, student_id, evidence, fingerprint, result)
                st.success("Your future exploration pathways have been updated.")
                st.rerun()
            except Exception as exc:
                st.error("Recommendations could not be generated: " + str(exc)[:350])

    if pathways:
        st.markdown("## Your future pathways")
        labels = [f"{r.get('title', 'Pathway')} · {r.get('fit_level', 'Explore')}" for r in pathways]
        selected_label = st.selectbox("Choose a pathway to explore", labels, key="fv_selected_pathway")
        selected_row = pathways[labels.index(selected_label)]
        _render_pathway(st, selected_row)
        st.divider()
        st.markdown("## Ask FUTUREVERSE AI")
        st.caption("Ask questions about the selected pathway, its roadmap, subjects, projects or study options. Replies follow your saved guidance language.")
        q = st.text_area("Your question", key="fv_question", placeholder="Example: What should I learn first in Class 11 to explore this field?")
        if st.button("Ask pathway doubt solver", key="fv_ask", type="primary", disabled=not bool(q.strip())):
            with st.spinner("Preparing an explanation..."):
                try:
                    chat_history = (supabase_client.table("futureverse_chat_messages").select("role,content")
                                    .eq("student_id", student_id).eq("pathway_id", selected_row["id"])
                                    .order("created_at", desc=True).limit(12).execute().data or [])
                    chat_history.reverse()
                    answer = _chat_answer(supabase_client, student_id, selected_row, q, evidence, chat_history)
                    st.session_state["fv_last_answer"] = answer
                    st.rerun()
                except Exception as exc:
                    st.error("Doubt solver could not answer: " + str(exc)[:300])
        if st.session_state.get("fv_last_answer"):
            st.markdown("**FUTUREVERSE AI**")
            st.markdown(st.session_state["fv_last_answer"])
        with st.expander("Recent questions in this pathway"):
            try:
                chats = (supabase_client.table("futureverse_chat_messages").select("role,content,created_at")
                         .eq("student_id", student_id).eq("pathway_id", selected_row["id"])
                         .order("created_at", desc=True).limit(10).execute().data or [])
                for item in reversed(chats):
                    st.markdown(("**You:** " if item["role"] == "user" else "**FUTUREVERSE AI:** ") + item["content"])
            except Exception:
                st.caption("Chat history will appear after the first question.")
    else:
        st.markdown("## Your future pathways will appear here")
        st.write("Start by saving your interests, then generate your first personalized exploration report.")

    st.markdown("---")
    st.caption("Privacy: only this student's Supabase learning records are read. Direct identity details are not sent to Groq. Recommendations are exploratory, may be imperfect, and never determine a student's future.")
