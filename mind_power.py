"""AB SCHOOL LOOP AI — Mind Power 2.0
Drop-in Streamlit module. Entry point: render_mind_power(user, supabase_client).
XP is awarded only by the Supabase RPC; the browser/UI never submits an XP value.
"""
from __future__ import annotations

import base64
import json
import random
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import streamlit as st

# ------------------------------ CONFIG --------------------------------------
LANGS = ["ગુજરાતી", "English", "हिन्दी"]
LANG_CODE = {"ગુજરાતી": "gu", "English": "en", "हिन्दी": "hi"}
TEXT = {
    "gu": {
        "tagline": "રમો. વિચારો. યાદ રાખો. શીખતા રહો.", "start": "ગેમ શરૂ કરો", "games": "બ્રેઇન ગેમ્સ",
        "report": "મારો રિપોર્ટ", "home": "મુખ્ય પેજ", "xp": "કુલ XP", "level": "લેવલ",
        "daily": "આજની પ્રેક્ટિસ", "play": "રમો", "submit": "જવાબ સબમિટ કરો", "next": "આગળનો પ્રશ્ન",
        "finish": "ગેમ પૂર્ણ કરો", "back": "ગેમ્સ પર પાછા જાઓ", "correct": "સાચા જવાબ", "accuracy": "ચોકસાઈ",
        "time": "બાકી સમય", "remember": "આ શબ્દો યાદ રાખો — ક્રમ પણ યાદ રાખવો.",
        "sequence": "શબ્દો એ જ ક્રમમાં લખો", "colour": "શબ્દ કયા રંગમાં લખાયો છે? શબ્દનો અર્થ અવગણો.",
        "observe": "ચિત્ર ધ્યાનથી જુઓ. 20 સેકન્ડ પછી તે છુપાશે.", "questions": "ચિત્ર પરથી પ્રશ્નો",
        "no_data": "હજુ કોઈ ગેમ રમાઈ નથી. એક ગેમથી શરૂઆત કરો.", "ai_report": "AI અભ્યાસ સૂચનો",
        "report_note": "આ રિપોર્ટ ગેમમાં દેખાયેલા પ્રદર્શનનું વિશ્લેષણ છે; IQ અથવા તબીબી નિદાન નથી.",
        "xp_note": "XP દરેક પૂર્ણ થયેલી ગેમ પછી સિસ્ટમ આપમેળે ગણશે. વિદ્યાર્થી તેને બદલી શકતો નથી.",
        "choose": "વિકલ્પ પસંદ કરો", "start_round": "રાઉન્ડ શરૂ કરો", "new_round": "નવો રાઉન્ડ",
        "done": "રાઉન્ડ પૂર્ણ!", "points": "આ રાઉન્ડના પોઇન્ટ", "strength": "સારી પ્રગતિ", "practice": "વધુ પ્રેક્ટિસ માટે",
    },
    "en": {
        "tagline": "Play. Think. Remember. Keep learning.", "start": "Start game", "games": "Brain games",
        "report": "My report", "home": "Home", "xp": "Total XP", "level": "Level",
        "daily": "Today's practice", "play": "Play", "submit": "Submit answers", "next": "Next question",
        "finish": "Finish game", "back": "Back to games", "correct": "Correct answers", "accuracy": "Accuracy",
        "time": "Time left", "remember": "Memorise these words — remember their order too.",
        "sequence": "Enter the words in the same order", "colour": "Which colour is the word printed in? Ignore the word's meaning.",
        "observe": "Study the picture carefully. It will be hidden after 20 seconds.", "questions": "Picture questions",
        "no_data": "No games played yet. Start with any game.", "ai_report": "AI practice suggestions",
        "report_note": "This report analyses in-game performance; it is not an IQ test or medical diagnosis.",
        "xp_note": "XP is calculated automatically by the system after each completed game. Students cannot edit it.",
        "choose": "Choose an option", "start_round": "Start round", "new_round": "New round",
        "done": "Round complete!", "points": "Points earned this round", "strength": "Showing progress",
        "practice": "Practice suggestion",
    },
    "hi": {
        "tagline": "खेलें। सोचें। याद रखें। सीखते रहें।", "start": "गेम शुरू करें", "games": "ब्रेन गेम्स",
        "report": "मेरी रिपोर्ट", "home": "मुख्य पेज", "xp": "कुल XP", "level": "लेवल",
        "daily": "आज का अभ्यास", "play": "खेलें", "submit": "जवाब जमा करें", "next": "अगला प्रश्न",
        "finish": "गेम पूरा करें", "back": "गेम्स पर वापस जाएँ", "correct": "सही जवाब", "accuracy": "सटीकता",
        "time": "बाकी समय", "remember": "इन शब्दों को याद रखें — उनका क्रम भी याद रखें।",
        "sequence": "शब्दों को उसी क्रम में लिखें", "colour": "शब्द किस रंग में लिखा है? उसके अर्थ को अनदेखा करें।",
        "observe": "चित्र को ध्यान से देखें। 20 सेकंड बाद यह छिप जाएगा।", "questions": "चित्र पर आधारित प्रश्न",
        "no_data": "अभी कोई गेम नहीं खेला गया। किसी भी गेम से शुरुआत करें।", "ai_report": "AI अभ्यास सुझाव",
        "report_note": "यह रिपोर्ट गेम के प्रदर्शन का विश्लेषण है; यह IQ टेस्ट या चिकित्सा निदान नहीं है।",
        "xp_note": "हर गेम के बाद XP सिस्टम अपने आप गणना करेगा। विद्यार्थी इसे बदल नहीं सकते।",
        "choose": "एक विकल्प चुनें", "start_round": "राउंड शुरू करें", "new_round": "नया राउंड",
        "done": "राउंड पूरा हुआ!", "points": "इस राउंड के अंक", "strength": "अच्छी प्रगति", "practice": "अभ्यास सुझाव",
    },
}

GAMES = [
    ("memory_flash", "Memory Flash", "🧠", "Memory & sequence recall", "યાદશક્તિ અને ક્રમ", "记忆"),
    ("color_confusion", "Color Confusion", "🎨", "Attention & inhibition", "ધ્યાન અને નિયંત્રણ", "ध्यान"),
    ("maths_ninja", "Maths Ninja", "🥷", "Mathematical reasoning", "ગાણિતિક વિચારશક્તિ", "गणितीय सोच"),
    ("knowledge_storm", "Knowledge Storm", "🌍", "General knowledge", "સામાન્ય જ્ઞાન", "सामान्य ज्ञान"),
    ("brain_builder", "Brain Builder", "🧩", "Logic & pattern reasoning", "તર્ક અને પેટર્ન", "तर्क"),
    ("picture_detective", "Picture Detective", "🔎", "Visual observation", "ચિત્ર અવલોકન", "अवलोकन"),
]

WORDS = {
    "en": ["APPLE", "RIVER", "PLANET", "GUITAR", "MIRROR", "BRIDGE", "FLOWER", "ROCKET", "CASTLE", "FOREST", "CAMERA", "ISLAND", "COMPASS", "DIAMOND", "LIBRARY", "BUTTERFLY", "LANTERN", "MOUNTAIN", "NOTEBOOK", "WATERFALL"],
    "gu": ["કમળ", "નદી", "તારો", "પુસ્તક", "પર્વત", "વરસાદ", "ચંદ્ર", "દીવો", "વૃક્ષ", "સૂરજ", "સમુદ્ર", "પતંગ", "ઘડિયાળ", "બગીચો", "વાદળ", "મોર", "ચાવી", "કિલ્લો", "સફર", "કાચ"],
    "hi": ["कमल", "नदी", "तारा", "पुस्तक", "पहाड़", "बारिश", "चाँद", "दीपक", "पेड़", "सूरज", "समुद्र", "पतंग", "घड़ी", "बगीचा", "बादल", "मोर", "चाबी", "किला", "सफ़र", "आईना"],
}
COLORS = {
    "RED": ("#F04452", "લાલ", "लाल"), "BLUE": ("#318BFF", "વાદળી", "नीला"),
    "GREEN": ("#19B879", "લીલો", "हरा"), "YELLOW": ("#F2C94C", "પીળો", "पीला"),
    "PURPLE": ("#A66BFF", "જાંબલી", "बैंगनी"), "ORANGE": ("#FF9138", "નારંગી", "नारंगी"),
}

GK = [
    ("Which planet is known as the Red Planet?", ["Venus", "Mars", "Jupiter", "Mercury"], 1, "Mars appears reddish because of iron oxide on its surface.", "લાલ ગ્રહ તરીકે કયો ગ્રહ ઓળખાય છે?", "लाल ग्रह किसे कहा जाता है?"),
    ("Which gas do plants absorb during photosynthesis?", ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], 2, "Plants use carbon dioxide, water and light to make sugars.", "પ્રકાશસંશ્લેષણ દરમિયાન છોડ કયો વાયુ લે છે?", "प्रकाश संश्लेषण में पौधे कौन-सी गैस लेते हैं?"),
    ("How many sides does a hexagon have?", ["5", "6", "7", "8"], 1, "A hexagon has six sides.", "ષટ્કોણની કેટલી બાજુ હોય છે?", "षट्भुज की कितनी भुजाएँ होती हैं?"),
    ("Which is the largest ocean on Earth?", ["Atlantic", "Indian", "Arctic", "Pacific"], 3, "The Pacific Ocean is the largest ocean.", "પૃથ્વીનો સૌથી મોટો મહાસાગર કયો છે?", "पृथ्वी का सबसे बड़ा महासागर कौन-सा है?"),
    ("What is the chemical symbol for gold?", ["Ag", "Au", "Gd", "Go"], 1, "Au comes from the Latin word aurum.", "સોનાનું રાસાયણિક ચિહ્ન શું છે?", "सोने का रासायनिक संकेत क्या है?"),
    ("Which instrument measures atmospheric pressure?", ["Thermometer", "Barometer", "Ammeter", "Hygrometer"], 1, "A barometer measures atmospheric pressure.", "વાતાવરણીય દબાણ કયું સાધન માપે છે?", "वायुमंडलीय दबाव कौन-सा यंत्र मापता है?"),
    ("Which continent has the most countries?", ["Asia", "Europe", "Africa", "South America"], 2, "Africa has the highest number of sovereign countries.", "સૌથી વધુ દેશો કયા ખંડમાં છે?", "सबसे अधिक देश किस महाद्वीप में हैं?"),
    ("What is the SI unit of electric current?", ["Volt", "Ohm", "Ampere", "Watt"], 2, "Electric current is measured in amperes.", "વિદ્યુત પ્રવાહનો SI એકમ કયો છે?", "विद्युत धारा की SI इकाई क्या है?"),
    ("Which part of a computer performs calculations?", ["Monitor", "CPU", "Keyboard", "Speaker"], 1, "The CPU executes instructions and calculations.", "કમ્પ્યુટરમાં ગણતરી કોણ કરે છે?", "कंप्यूटर में गणना कौन करता है?"),
    ("At what temperature does pure water freeze at standard pressure?", ["0°C", "10°C", "32°C", "100°C"], 0, "Pure water freezes at 0°C at standard pressure.", "સામાન્ય દબાણે શુદ્ધ પાણી કેટલા °C પર થીજે છે?", "सामान्य दाब पर शुद्ध पानी कितने °C पर जमता है?"),
]

MATHS = [
    ("If 2x + 7 = 19, what is x?", ["5", "6", "7", "8"], 1, "2x = 12, so x = 6."),
    ("The roots of x² − 5x + 6 = 0 are:", ["1, 6", "2, 3", "−2, −3", "3, 5"], 1, "Factorise as (x − 2)(x − 3) = 0."),
    ("If sin θ = 3/5 for an acute angle, cos θ = ?", ["2/5", "3/4", "4/5", "5/4"], 2, "Using sin²θ + cos²θ = 1 gives cos θ = 4/5."),
    ("The sum of first 10 natural numbers is:", ["45", "50", "55", "60"], 2, "n(n+1)/2 = 10×11/2 = 55."),
    ("If f(x) = x² + 2x, then f(−3) = ?", ["−3", "3", "9", "15"], 1, "9 − 6 = 3."),
    ("A fair die is rolled. Probability of an even number is:", ["1/6", "1/3", "1/2", "2/3"], 2, "Even outcomes are 2, 4, 6: three of six."),
    ("If log₁₀(1000) = x, then x = ?", ["2", "3", "10", "100"], 1, "10³ = 1000."),
    ("The slope of a line parallel to y = 4x + 2 is:", ["−4", "1/4", "2", "4"], 3, "Parallel non-vertical lines have equal slopes."),
    ("If the radius of a circle doubles, its area becomes:", ["2 times", "3 times", "4 times", "8 times"], 2, "Area is πr², so doubling r multiplies area by four."),
    ("For aₙ = 3n + 2, the 8th term is:", ["24", "25", "26", "27"], 2, "3(8) + 2 = 26."),
]

LOGIC = [
    ("Find the next number: 2, 6, 12, 20, 30, ?", ["36", "40", "42", "44"], 2, "Differences are 4, 6, 8, 10, then 12."),
    ("Which item does not belong?", ["Triangle", "Square", "Circle", "Cube"], 3, "Cube is three-dimensional; the others are plane shapes."),
    ("If all Bloops are Razzies and all Razzies are Lazzies, then all Bloops are:", ["Lazzies", "Not Lazzies", "Both", "Unknown"], 0, "The relationship is transitive."),
    ("A clock shows 3:00. What is the angle between its hands?", ["45°", "60°", "90°", "120°"], 2, "At 3:00 the hands are perpendicular."),
    ("Complete the pattern: AZ, BY, CX, DW, ?", ["EV", "EU", "FV", "EX"], 0, "First letters move forward; second letters move backward."),
    ("You face north, turn right, then turn around. Which way now?", ["North", "South", "East", "West"], 3, "North → East → opposite direction = West."),
    ("Which number is different?", ["16", "25", "36", "48"], 3, "16, 25 and 36 are perfect squares; 48 is not."),
    ("If yesterday was Monday, what day is the day after tomorrow?", ["Tuesday", "Wednesday", "Thursday", "Friday"], 2, "Yesterday Monday → today Tuesday → tomorrow Wednesday → day after Thursday."),
]

# ------------------------------ HELPERS -------------------------------------
def _t(lang: str, key: str) -> str:
    return TEXT.get(lang, TEXT["en"]).get(key, TEXT["en"].get(key, key))


def _user_key(user: dict) -> str:
    return str(user.get("id") or user.get("username") or "").strip()


def _set_view(view: str):
    # Update the radio widget key only from a Streamlit callback, before
    # the next script run creates the widget.
    st.session_state["mp_view"] = view
    st.session_state["mp_nav"] = view


def _open_game(gid: str):
    st.session_state["mp_game"] = gid
    _set_view("games")


def _back_to_home():
    _set_view("home")


def _load_profile(sb, student_id: str, username: str) -> dict:
    try:
        res = sb.table("mind_power_profiles").select("*").eq("student_id", student_id).limit(1).execute()
        if res.data:
            return res.data[0]
        # Profile is created by the secure RPC after the first completed game.
    except Exception:
        pass
    return {"student_id": student_id, "username": username, "total_xp": 0, "level": 1}


def _load_sessions(sb, student_id: str, limit: int = 200) -> list[dict]:
    res = (sb.table("mind_power_sessions").select("*").eq("student_id", student_id)
           .order("created_at", desc=True).limit(limit).execute())
    return res.data or []


def _award_result(sb, user: dict, game_id: str, correct: int, total: int,
                  duration_seconds: float, details: dict, attempt_id: str) -> dict:
    """The database computes XP; no XP argument is accepted from the UI."""
    payload = {
        "p_attempt_id": attempt_id,
        "p_student_id": _user_key(user),
        "p_username": str(user.get("username", "")),
        "p_full_name": str(user.get("full_name", "")),
        "p_game_id": game_id,
        "p_correct": int(max(0, correct)),
        "p_total": int(max(1, total)),
        "p_duration_seconds": float(max(0, duration_seconds)),
        "p_details": details,
    }
    result = sb.rpc("complete_mind_power_game", payload).execute()
    data = result.data
    if isinstance(data, list) and data:
        data = data[0]
    if not isinstance(data, dict):
        raise RuntimeError("Supabase XP function returned an unexpected response. Check the SQL migration.")
    return data


def _groq_client():
    try:
        api_key = str(st.secrets.get("GROQ_API_KEY", "")).strip()
    except Exception:
        api_key = ""
    if not api_key:
        return None
    try:
        from groq import Groq
        return Groq(api_key=api_key)
    except Exception:
        return None


def _ai_feedback(user: dict, sessions: list[dict], lang: str) -> str:
    if not sessions:
        return ""
    summary = []
    for row in sessions[:60]:
        summary.append({
            "game": row.get("game_id"), "accuracy": row.get("accuracy_percent"),
            "correct": row.get("correct_count"), "total": row.get("question_count"),
            "duration_seconds": row.get("duration_seconds"), "created_at": row.get("created_at"),
        })
    client = _groq_client()
    if client is None:
        return _fallback_feedback(sessions, lang)
    language = {"gu": "Gujarati", "en": "English", "hi": "Hindi"}.get(lang, "English")
    prompt = (
        "You are an educational practice coach for a school brain-game platform. "
        "Analyze only the supplied game-performance data. Do not claim to measure IQ, diagnose a condition, "
        "or prove brain development. Give 3 concise strengths/observations and 3 practical practice suggestions. "
        "Mention that trends need repeated sessions. Respond in " + language + ". Data: " + json.dumps(summary, ensure_ascii=False)
    )
    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile", messages=[{"role": "user", "content": prompt}],
            temperature=0.3, max_tokens=650,
        )
        return completion.choices[0].message.content.strip()
    except Exception:
        return _fallback_feedback(sessions, lang)


def _fallback_feedback(sessions: list[dict], lang: str) -> str:
    by_game = {}
    for row in sessions:
        g = row.get("game_id", "other")
        by_game.setdefault(g, []).append(float(row.get("accuracy_percent") or 0))
    labels = {
        "gu": ("હાલના પ્રયાસોમાં", "વધુ પ્રેક્ટિસ માટે સૌથી ઓછી ચોકસાઈ ધરાવતી ગેમ પસંદ કરો. દરેક પ્રયાસ પછી પરિણામની સરખામણી કરો."),
        "hi": ("आपके हाल के प्रयासों में", "अधिक अभ्यास के लिए सबसे कम सटीकता वाले गेम को चुनें और अगले प्रयासों से तुलना करें।"),
        "en": ("In your recent attempts", "For more practice, choose the game with the lowest accuracy and compare your next attempts."),
    }
    a, b = labels.get(lang, labels["en"])
    ranked = sorted(((sum(v)/len(v), k) for k, v in by_game.items()), reverse=True)
    best = ranked[0][1] if ranked else "—"
    needs = ranked[-1][1] if ranked else "—"
    return f"{a}, your strongest average result is {best}. Your next practice opportunity is {needs}. {b}"


def _game_intro(title: str, desc: str, icon: str):
    st.markdown(f"<div class='mp-game-head'><div class='mp-game-icon'>{icon}</div><div><div class='mp-eyebrow'>MIND POWER CHALLENGE</div><h2>{title}</h2><p>{desc}</p></div></div>", unsafe_allow_html=True)


def _finish(sb, user, game_id, correct, total, started_at, details, lang):
    elapsed = time.time() - started_at
    try:
        attempt_key = f"mp_attempt_id_{game_id}"
        attempt_id = st.session_state.setdefault(attempt_key, str(uuid.uuid4()))
        result = _award_result(sb, user, game_id, correct, total, elapsed, details, attempt_id)
        st.session_state["mp_last_result"] = result
        st.session_state["mp_last_game"] = game_id
        st.success(f"{_t(lang, 'done')}  +{result.get('xp_awarded', 0)} XP")
        st.metric(_t(lang, "xp"), result.get("total_xp", 0))
        st.metric(_t(lang, "level"), result.get("level", 1))
        if result.get("level_up"):
            st.balloons()
            st.success("🎉 Level up! A new level has been unlocked.")
        st.info("Your result has been saved to your student profile.")
        return True
    except Exception as exc:
        st.error("Could not save this game to Supabase. Your XP was not awarded. Please retry after checking the database setup.")
        st.caption(f"Technical detail: {type(exc).__name__}. Ensure the Mind Power SQL migration has been run.")
        return False

# ------------------------------ GAMES ---------------------------------------
def _memory_game(sb, user, lang):
    _game_intro("Memory Flash", "Remember the words and reproduce their exact sequence.", "🧠")
    key = "mp_memory"
    state = st.session_state.setdefault(key, {"phase": "ready", "level": 1})
    if state["phase"] == "ready":
        count = min(5 + (state["level"] - 1), 10)
        st.info(f"{_t(lang, 'remember')}  •  {count} words • 10 seconds")
        if st.button(_t(lang, "start_round"), type="primary", key="mp_mem_start"):
            previous = st.session_state.get("mp_last_words", [])
            candidates = [w for w in WORDS[lang] if w not in previous]
            chosen_words = random.sample(candidates if len(candidates) >= count else WORDS[lang], count)
            st.session_state["mp_last_words"] = chosen_words
            state.update({"phase": "show", "words": chosen_words, "started": time.time()})
            st.rerun()
    elif state["phase"] == "show":
        elapsed = time.time() - state["started"]
        remaining = max(0, 10 - int(elapsed))
        st.markdown("<div class='mp-word-grid'>" + "".join(f"<span>{w}</span>" for w in state["words"]) + "</div>", unsafe_allow_html=True)
        st.progress(remaining / 10, text=f"{_t(lang, 'time')}: {remaining}s")
        if remaining <= 0:
            state["phase"] = "answer"
            st.rerun()
        time.sleep(0.15)
        st.rerun()
    elif state["phase"] == "answer":
        st.warning(_t(lang, "sequence"))
        with st.form("mp_memory_answers"):
            answers = [st.text_input(f"{i+1}", key=f"mp_mem_ans_{state['level']}_{i}") for i in range(len(state["words"]))]
            submitted = st.form_submit_button(_t(lang, "submit"), type="primary")
        if submitted:
            normalized = [x.strip().casefold() for x in answers]
            target = [x.casefold() for x in state["words"]]
            correct = sum(a == b for a, b in zip(normalized, target))
            state.update({"phase": "result", "correct": correct, "total": len(target), "answers": answers})
            st.rerun()
    elif state["phase"] == "result":
        c, total = state["correct"], state["total"]
        st.metric(_t(lang, "correct"), f"{c}/{total}")
        st.caption("Correct sequence: " + " → ".join(state["words"]))
        if not state.get("awarded"):
            state["awarded"] = bool(_finish(sb, user, "memory_flash", c, total, state["started"], {"level": state["level"]}, lang))
        if not state.get("awarded") and st.button("Retry saving result", key="mp_mem_retry"):
            st.rerun()
        if st.button(_t(lang, "new_round"), key="mp_mem_next"):
            state.update({"phase": "ready", "level": state["level"] + 1})
            state.pop("awarded", None)
            st.session_state.pop("mp_attempt_id_memory_flash", None)
            st.rerun()


def _colour_game(sb, user, lang):
    _game_intro("Color Confusion", "Name the ink colour, not the written word.", "🎨")
    key = "mp_colour"
    state = st.session_state.setdefault(key, {"phase": "ready", "q": 0, "correct": 0, "total": 10, "answers": []})
    if state["phase"] == "ready":
        st.info("10 questions • 10 seconds per question • new word/ink combinations every round")
        if st.button(_t(lang, "start_round"), type="primary", key="mp_col_start"):
            state.update({"phase": "play", "q": 0, "correct": 0, "answers": [], "started": time.time(), "deadline": time.time()+10, "current": None})
            st.rerun()
    elif state["phase"] == "play":
        @st.fragment(run_every="250ms")
        def live():
            remaining = max(0, state["deadline"] - time.time())
            st.progress(state["q"] / state["total"], text=f"Question {state['q']+1}/{state['total']}")
            st.metric(_t(lang, "time"), f"{remaining:.1f}s")
            if remaining <= 0:
                state["answers"].append({"timeout": True})
                state["q"] += 1
                if state["q"] >= state["total"]:
                    state["phase"] = "result"
                else:
                    state["current"] = None
                    state.pop("choices", None)
                    state["deadline"] = time.time()+10
                st.rerun()
            if state["current"] is None:
                pairs = [(w, c) for w in COLORS for c in COLORS if w != c]
                previous_pair = st.session_state.get("mp_last_colour_pair")
                available = [pair for pair in pairs if pair != previous_pair]
                word, ink = random.choice(available or pairs)
                state["current"] = (word, ink)
                st.session_state["mp_last_colour_pair"] = (word, ink)
            word, ink = state["current"]
            if "choices" not in state:
                state["choices"] = random.sample(list(COLORS.keys()), len(COLORS))
            st.markdown(f"<div class='mp-stroop' style='color:{COLORS[ink][0]}'>{word}</div>", unsafe_allow_html=True)
            st.write(_t(lang, "colour"))
            cols = st.columns(3)
            for i, name in enumerate(state["choices"]):
                with cols[i % 3]:
                    color_label = name if lang == "en" else COLORS[name][1 if lang == "gu" else 2]
                    if st.button(color_label, key=f"mp_col_{state['q']}_{name}", use_container_width=True):
                        ok = name == ink
                        state["correct"] += int(ok)
                        state["answers"].append({"word": word, "ink": ink, "correct": ok})
                        state["q"] += 1
                        if state["q"] >= state["total"]:
                            state["phase"] = "result"
                        else:
                            state["current"] = None
                            state.pop("choices", None)
                            state["deadline"] = time.time()+10
                        st.rerun()
        live()
    elif state["phase"] == "result":
        c, total = state["correct"], state["total"]
        st.metric(_t(lang, "correct"), f"{c}/{total}")
        if not state.get("awarded"):
            state["awarded"] = bool(_finish(sb, user, "color_confusion", c, total, state["started"], {"answers": state["answers"]}, lang))
        if not state.get("awarded") and st.button("Retry saving result", key="mp_col_retry"):
            st.rerun()
        if st.button(_t(lang, "new_round"), key="mp_col_reset"):
            st.session_state.pop(key, None); st.session_state.pop("mp_attempt_id_color_confusion", None); st.rerun()


def _timed_mcq(sb, user, lang, game_id, title, icon, bank, seconds=10, question_count=10):
    _game_intro(title, "A fresh set of timed questions on every attempt.", icon)
    key = "mp_" + game_id
    state = st.session_state.setdefault(key, {"phase": "ready"})
    if state["phase"] == "ready":
        st.info(f"{question_count} questions • {seconds} seconds per question • timer resets for each next question")
        if st.button(_t(lang, "start_round"), type="primary", key=key+"_start"):
            pool = bank.copy(); random.shuffle(pool)
            state.update({"phase": "play", "questions": pool[:question_count], "index": 0, "correct": 0,
                          "answers": [], "started": time.time(), "deadline": time.time()+seconds})
            st.rerun()
    elif state["phase"] == "play":
        @st.fragment(run_every="250ms")
        def live():
            q = state["questions"][state["index"]]
            remaining = max(0, state["deadline"] - time.time())
            st.progress(state["index"] / len(state["questions"]), text=f"Question {state['index']+1}/{len(state['questions'])}")
            st.metric(_t(lang, "time"), f"{remaining:.1f}s")
            if remaining <= 0:
                state["answers"].append({"question": q[0], "timeout": True})
                state["index"] += 1
                if state["index"] >= len(state["questions"]):
                    state["phase"] = "result"
                else:
                    state["deadline"] = time.time() + seconds
                    state.pop("selected_options", None)
                st.rerun()
                return
            question = q[4] if game_id == "knowledge_storm" and lang == "gu" else q[5] if game_id == "knowledge_storm" and lang == "hi" else q[0]
            st.markdown(f"<div class='mp-question'>{question}</div>", unsafe_allow_html=True)
            if "selected_options" not in state or state.get("shown_index") != state["index"]:
                state["selected_options"] = list(range(len(q[1])))
                random.shuffle(state["selected_options"])
                state["shown_index"] = state["index"]
            opts = state["selected_options"]
            cols = st.columns(2)
            for i, original_idx in enumerate(opts):
                with cols[i % 2]:
                    if st.button(q[1][original_idx], key=f"{key}_q{state['index']}_o{original_idx}", use_container_width=True):
                        ok = original_idx == q[2]
                        state["correct"] += int(ok)
                        state["answers"].append({"question": q[0], "selected": original_idx, "correct": ok})
                        state["index"] += 1
                        if state["index"] >= len(state["questions"]):
                            state["phase"] = "result"
                        else:
                            state["deadline"] = time.time() + seconds
                            state.pop("selected_options", None)
                        st.rerun()
        live()
    elif state["phase"] == "result":
        c, total = state["correct"], len(state["questions"])
        st.metric(_t(lang, "correct"), f"{c}/{total}")
        st.metric(_t(lang, "accuracy"), f"{round(c/total*100)}%")
        if not state.get("awarded"):
            state["awarded"] = bool(_finish(sb, user, game_id, c, total, state["started"], {"answers": state["answers"]}, lang))
        if not state.get("awarded") and st.button("Retry saving result", key=key+"_retry"):
            st.rerun()
        if st.button(_t(lang, "new_round"), key=key+"_again"):
            st.session_state.pop(key, None); st.session_state.pop("mp_attempt_id_"+game_id, None); st.rerun()


# Picture Detective scenes are generated as SVG so the questions always match
# the actual displayed picture. A new scene is selected on every attempt.
SCENES = [
    {"name":"Sunny Park", "facts":["sun","tree","red ball","two birds","bench"], "questions":[
        ("What colour was the ball?",["Blue","Red","Green","Yellow"],1),
        ("How many birds were shown?",["One","Two","Three","Four"],1),
        ("Which object provided shade?",["Tree","Car","House","Lamp"],0),
        ("Was a bench visible?",["Yes","No"],0),
        ("What was in the sky?",["Moon","Sun","Airplane","Rainbow"],1)]},
    {"name":"School Yard", "facts":["school","clock","blue bag","three windows","flag"], "questions":[
        ("What colour was the school bag?",["Red","Blue","Black","Green"],1),
        ("How many windows were shown?",["Two","Three","Four","Five"],1),
        ("What was above the building?",["Flag","Cloud","Bird","Ball"],0),
        ("Was a clock visible?",["Yes","No"],0),
        ("Which place did the picture show?",["Hospital","School","Shop","Station"],1)]},
    {"name":"Farm Morning", "facts":["barn","cow","yellow sun","two hay bales","red tractor"], "questions":[
        ("Which vehicle was shown?",["Bus","Car","Tractor","Train"],2),
        ("What colour was the tractor?",["Red","Blue","Yellow","Green"],0),
        ("How many hay bales were shown?",["One","Two","Three","Four"],1),
        ("Which animal was visible?",["Horse","Cow","Sheep","Dog"],1),
        ("Was there a barn?",["Yes","No"],0)]},
    {"name":"City Street", "facts":["two buildings","traffic light","yellow bus","three clouds","tree"], "questions":[
        ("What colour was the bus?",["Yellow","Red","Blue","White"],0),
        ("How many clouds were shown?",["One","Two","Three","Four"],2),
        ("Which signal was visible?",["Traffic light","Rail signal","Warning sign","None"],0),
        ("How many tall buildings were shown?",["One","Two","Three","Four"],1),
        ("Was a tree visible?",["Yes","No"],0)]},
]


def _scene_svg(scene: dict) -> bytes:
    name = scene["name"]
    common = "<rect width='900' height='420' fill='#102846'/><circle cx='760' cy='75' r='42' fill='#ffd166'/><g fill='#e8f4ff' opacity='.9'><ellipse cx='140' cy='70' rx='32' ry='14'/><ellipse cx='165' cy='62' rx='25' ry='18'/><ellipse cx='190' cy='72' rx='30' ry='13'/><ellipse cx='360' cy='95' rx='28' ry='12'/><ellipse cx='382' cy='88' rx='22' ry='16'/><ellipse cx='404' cy='96' rx='27' ry='12'/><ellipse cx='540' cy='55' rx='28' ry='12'/><ellipse cx='562' cy='48' rx='22' ry='16'/><ellipse cx='585' cy='57' rx='27' ry='12'/></g><path d='M0 300 Q200 250 400 300 T900 290 V420 H0Z' fill='#174b61'/>"
    if name == "Sunny Park":
        art = "<rect x='90' y='245' width='230' height='16' rx='8' fill='#b87943'/><rect x='115' y='260' width='14' height='65' fill='#b87943'/><rect x='280' y='260' width='14' height='65' fill='#b87943'/><rect x='490' y='155' width='28' height='150' fill='#8d5a35'/><circle cx='505' cy='125' r='78' fill='#36a66b'/><circle cx='455' cy='150' r='48' fill='#36a66b'/><circle cx='550' cy='150' r='48' fill='#36a66b'/><circle cx='360' cy='315' r='23' fill='#ef4444'/><path d='M650 95 q20 -20 40 0 q20 -20 40 0' fill='none' stroke='white' stroke-width='8'/><path d='M700 125 q20 -20 40 0 q20 -20 40 0' fill='none' stroke='white' stroke-width='8'/>"
    elif name == "School Yard":
        art = "<rect x='230' y='135' width='430' height='190' fill='#d7e7f5'/><path d='M200 145 L445 35 L690 145Z' fill='#3e6e9e'/><g fill='#2c4b6a'><rect x='285' y='185' width='58' height='65'/><rect x='415' y='185' width='58' height='65'/><rect x='545' y='185' width='58' height='65'/></g><rect x='390' y='260' width='90' height='65' fill='#a36c45'/><path d='M450 35 V-5' stroke='white' stroke-width='5'/><path d='M455 0 L525 18 L455 36Z' fill='#ef4444'/><rect x='690' y='240' width='70' height='50' rx='8' fill='#2879d0'/><circle cx='600' cy='165' r='22' fill='#fff'/><path d='M600 150 V165 L612 174' stroke='#26415d' stroke-width='4' fill='none'/><circle cx='705' cy='295' r='13' fill='#101820'/><circle cx='745' cy='295' r='13' fill='#101820'/><circle cx='105' cy='100' r='28' fill='#d9e7f2'/>"
    elif name == "Farm Morning":
        art = "<rect x='90' y='180' width='220' height='145' fill='#b65b42'/><path d='M65 190 L200 85 L335 190Z' fill='#7b3440'/><rect x='155' y='245' width='85' height='80' fill='#593c36'/><g fill='#d9b36c'><rect x='400' y='270' width='80' height='45' rx='20'/><rect x='520' y='270' width='80' height='45' rx='20'/></g><rect x='650' y='255' width='145' height='55' rx='14' fill='#e5483f'/><rect x='690' y='220' width='65' height='42' fill='#e5483f'/><circle cx='685' cy='315' r='27' fill='#18212c'/><circle cx='770' cy='315' r='27' fill='#18212c'/><ellipse cx='410' cy='240' rx='55' ry='34' fill='#f4f1e8'/><circle cx='460' cy='220' r='25' fill='#f4f1e8'/><circle cx='468' cy='215' r='4' fill='#101820'/>"
    else:
        art = "<rect x='100' y='115' width='220' height='210' fill='#657f9d'/><rect x='135' y='145' width='45' height='55' fill='#bde0fe'/><rect x='230' y='145' width='45' height='55' fill='#bde0fe'/><rect x='360' y='70' width='230' height='255' fill='#526b8b'/><rect x='395' y='110' width='50' height='55' fill='#bde0fe'/><rect x='500' y='110' width='50' height='55' fill='#bde0fe'/><rect x='650' y='260' width='145' height='55' rx='12' fill='#f2c94c'/><circle cx='680' cy='318' r='22' fill='#17212b'/><circle cx='760' cy='318' r='22' fill='#17212b'/><rect x='45' y='235' width='22' height='100' fill='#2b8a57'/><circle cx='56' cy='210' r='48' fill='#2b8a57'/><rect x='825' y='180' width='12' height='100' fill='#d9e1eb'/><circle cx='831' cy='165' r='16' fill='#ef4444'/><circle cx='831' cy='195' r='16' fill='#f2c94c'/><circle cx='831' cy='225' r='16' fill='#22c55e'/>"
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' width='900' height='420' viewBox='0 0 900 420'>{common}{art}<text x='30' y='390' fill='#d9f1ff' font-size='22' font-family='Arial'>{name}</text></svg>"
    return svg.encode("utf-8")


def _picture_game(sb, user, lang):
    _game_intro("Picture Detective", "Observe the scene, then answer five questions from memory.", "🔎")
    key = "mp_picture"
    state = st.session_state.setdefault(key, {"phase": "ready"})
    if state["phase"] == "ready":
        st.info("20 seconds to observe • image disappears • 5 questions • new picture each attempt")
        if st.button(_t(lang, "start_round"), type="primary", key="mp_pic_start"):
            previous_scene = st.session_state.get("mp_last_scene")
            available_scenes = [scene for scene in SCENES if scene["name"] != previous_scene]
            chosen_scene = random.choice(available_scenes or SCENES)
            st.session_state["mp_last_scene"] = chosen_scene["name"]
            state.update({"phase": "observe", "scene": chosen_scene, "started": time.time(), "observe_start": time.time()})
            st.rerun()
    elif state["phase"] == "observe":
        elapsed = time.time() - state["observe_start"]
        remaining = max(0, 20 - int(elapsed))
        svg = base64.b64encode(_scene_svg(state["scene"])).decode("ascii")
        st.markdown(f"<img class='mp-picture' src='data:image/svg+xml;base64,{svg}' alt='Picture observation scene'/>", unsafe_allow_html=True)
        st.progress(remaining/20, text=f"Observe carefully • {remaining} seconds")
        if remaining <= 0:
            state.update({"phase":"questions", "index":0, "correct":0, "deadline":time.time()+12, "answers":[]})
            st.rerun()
        time.sleep(0.15); st.rerun()
    elif state["phase"] == "questions":
        @st.fragment(run_every="250ms")
        def picture_questions():
            idx = state["index"]
            q = state["scene"]["questions"][idx]
            remaining = max(0, state["deadline"] - time.time())
            st.progress(idx/5, text=f"{_t(lang,'questions')} {idx+1}/5")
            st.metric(_t(lang,"time"), f"{remaining:.1f}s")
            if remaining <= 0:
                state["answers"].append({"question":q[0],"timeout":True}); state["index"] += 1
                if state["index"] >= 5: state["phase"] = "result"
                else: state["deadline"] = time.time()+12; state.pop("opts",None)
                st.rerun()
                return
            st.markdown(f"<div class='mp-question'>{q[0]}</div>", unsafe_allow_html=True)
            if "opts" not in state or state.get("opts_idx") != idx:
                state["opts"] = list(range(len(q[1]))); random.shuffle(state["opts"]); state["opts_idx"] = idx
            cols = st.columns(2)
            for j, oi in enumerate(state["opts"]):
                with cols[j%2]:
                    if st.button(q[1][oi], key=f"mp_pic_{idx}_{oi}", use_container_width=True):
                        ok = oi == q[2]; state["correct"] += int(ok)
                        state["answers"].append({"question":q[0],"correct":ok})
                        state["index"] += 1
                        if state["index"] >= 5: state["phase"] = "result"
                        else: state["deadline"] = time.time()+12; state.pop("opts",None)
                        st.rerun()
        picture_questions()
    elif state["phase"] == "result":
        st.metric(_t(lang,"correct"), f"{state['correct']}/5")
        if not state.get("awarded"):
            state["awarded"] = bool(_finish(sb,user,"picture_detective",state["correct"],5,state["started"],{"scene":state["scene"]["name"],"answers":state["answers"]},lang))
        if not state.get("awarded") and st.button("Retry saving result",key="mp_pic_retry"):
            st.rerun()
        if st.button(_t(lang,"new_round"),key="mp_pic_back"):
            st.session_state.pop(key,None); st.session_state.pop("mp_attempt_id_picture_detective",None); st.rerun()


def _render_report(sb, user, student_id, lang):
    st.markdown("## 📊 " + _t(lang,"report"))
    try:
        sessions = _load_sessions(sb, student_id)
        profile = _load_profile(sb, student_id, user.get("username", ""))
    except Exception as exc:
        st.error("Could not load the Mind Power report from Supabase.")
        st.caption(type(exc).__name__); return
    if not sessions:
        st.info(_t(lang,"no_data")); return
    xp = int(profile.get("total_xp",0)); level = int(profile.get("level",1))
    a,b,c = st.columns(3)
    a.metric(_t(lang,"xp"),xp); b.metric(_t(lang,"level"),level); c.metric("Games played",len(sessions))
    totals = {}
    for row in sessions:
        gid=row.get("game_id","unknown"); totals.setdefault(gid,{"correct":0,"total":0,"attempts":0,"durations":[]})
        totals[gid]["correct"] += int(row.get("correct_count",0)); totals[gid]["total"] += int(row.get("question_count",0)); totals[gid]["attempts"] += 1
        totals[gid]["durations"].append(float(row.get("duration_seconds") or 0))
    st.markdown("### Game-wise performance")
    display_names={g[0]:g[1] for g in GAMES}
    for gid, values in totals.items():
        acc=round(values["correct"]/max(1,values["total"])*100,1)
        st.write(f"**{display_names.get(gid,gid)}** · {acc}% accuracy · {values['attempts']} attempts")
        st.progress(acc/100)
    st.caption(_t(lang,"report_note"))
    st.markdown("### 🤖 " + _t(lang,"ai_report"))
    cache_key=f"mp_ai_feedback_{student_id}_{len(sessions)}_{lang}"
    if cache_key not in st.session_state:
        with st.spinner("AI is reviewing your practice history..."):
            st.session_state[cache_key]=_ai_feedback(user,sessions,lang)
    st.write(st.session_state[cache_key])
    st.markdown("### Recent game history")
    history=[]
    for row in sessions[:30]:
        history.append({"Game":display_names.get(row.get("game_id"),row.get("game_id")),"Accuracy":f"{row.get('accuracy_percent',0)}%","Correct":f"{row.get('correct_count',0)}/{row.get('question_count',0)}","XP":row.get("xp_awarded",0),"Date":str(row.get("created_at",""))[:19].replace("T"," ")})
    st.dataframe(history,use_container_width=True,hide_index=True)
    csv_data="\ufeff"+"\n".join([",".join(history[0].keys())]+[",".join(str(v).replace(","," ") for v in x.values()) for x in history])
    st.download_button("⬇️ Download CSV report",csv_data,file_name="mind_power_report.csv",mime="text/csv")


# ------------------------------ MAIN ENTRY ----------------------------------
def render_mind_power(user: dict, supabase_client=None):
    """Called by the existing AB SCHOOL LOOP AI app: render_mind_power(user, SUPABASE)."""
    if supabase_client is None:
        st.error("Mind Power requires the existing Supabase connection."); return
    if str(user.get("role","Student")).lower() in ("teacher","editor"):
        st.info("Mind Power student games are available from a student account."); return

    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Gujarati:wght@400;500;600;700&family=Noto+Sans+Devanagari:wght@400;500;600;700&display=swap');
    /* NEUROVERSE — neural gaming lab: violet, cyan and magenta */
    .mp-shell{background:radial-gradient(ellipse at 82% 5%,#4a1d75 0%,#21133f 34%,#100d25 72%,#090817 100%);border:1px solid #7545a8;border-radius:28px;padding:28px;color:#fff7ff;margin-bottom:20px;box-shadow:0 18px 60px #080514aa,0 0 34px #9b4dff22;font-family:Inter,sans-serif;position:relative;overflow:hidden}
    .mp-shell:after{content:' ';position:absolute;width:260px;height:260px;border:1px solid #bd79ff55;border-radius:50%;right:-95px;top:-135px;box-shadow:0 0 0 24px #a855f711,0 0 0 50px #22d3ee0a;pointer-events:none}
    .mp-shell h1,.mp-shell h2,.mp-shell p{color:#fff7ff!important}.mp-shell h1{font-size:2.15rem;font-weight:900;margin:5px 0;letter-spacing:-.7px}.mp-shell p{color:#d7c8f2!important}
    .mp-eyebrow{font-size:.72rem;letter-spacing:2.4px;color:#61e8ff;font-weight:900;text-transform:uppercase}.mp-game-head{display:flex;gap:16px;align-items:center;background:linear-gradient(115deg,#25143f,#39205a 58%,#183b55);border:1px solid #8957b8;padding:18px;border-radius:20px;margin:12px 0 20px;box-shadow:inset 0 1px #ffffff12,0 10px 28px #08051588}.mp-game-icon{font-size:2.4rem;background:linear-gradient(145deg,#6e35a6,#164b68);border:1px solid #a87ad0;border-radius:17px;padding:12px;box-shadow:0 0 22px #a855f755}.mp-game-head h2{color:#fff7ff;margin:0;font-size:1.55rem}.mp-game-head p{color:#d1c1eb;margin:3px 0 0}.mp-question{background:linear-gradient(120deg,#24183f,#172d43);border:1px solid #7650a4;color:#fff8ff;border-radius:18px;padding:20px;font-size:1.25rem;font-weight:750;margin:14px 0;box-shadow:0 8px 25px #07051266}.mp-stroop{text-align:center;font-size:3.6rem;font-weight:900;letter-spacing:4px;text-shadow:0 0 24px currentColor;padding:20px}.mp-word-grid{display:flex;flex-wrap:wrap;gap:14px;justify-content:center;padding:24px;background:linear-gradient(135deg,#21143b,#142b40);border:1px solid #7650a4;border-radius:20px;box-shadow:inset 0 1px #ffffff12}.mp-word-grid span{background:linear-gradient(145deg,#63359a,#17465c);border:1px solid #9c70c5;color:#fff;padding:14px 18px;border-radius:14px;font-size:1.2rem;font-weight:800;box-shadow:0 5px 18px #07051277}.mp-picture{width:100%;border-radius:18px;border:1px solid #8a5bb5;box-shadow:0 12px 35px #02010c}.mp-card{background:linear-gradient(145deg,#281642,#182d43 72%,#173b49);border:1px solid #64458c;border-radius:20px;padding:18px;min-height:145px;box-shadow:0 10px 26px #05040e77;transition:transform .18s ease,border-color .18s ease}.mp-card:hover{transform:translateY(-3px);border-color:#51dff2;box-shadow:0 12px 30px #4e1b7b55}.mp-card .ico{font-size:1.8rem;filter:drop-shadow(0 0 8px #b46bff88)}.mp-card h3{color:#fff7ff!important;font-size:1.02rem;margin:8px 0 3px}.mp-card p{color:#d0c3e6!important;font-size:.85rem;margin:0}.mp-pill{display:inline-block;background:linear-gradient(90deg,#553080,#16495b);border:1px solid #8b65b3;color:#8ef0ff;padding:5px 10px;border-radius:30px;font-size:.72rem;font-weight:900;letter-spacing:.5px}
    /* NEUROVERSE typography upgrade only — preserve the app's existing page background. */
    .stApp, .stApp p, .stApp label, .stApp input, .stApp textarea,
    .stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stWidgetLabel"] {
      font-family:'Rajdhani','Noto Sans Gujarati','Noto Sans Devanagari',sans-serif !important;
      font-weight:600;
      letter-spacing:.15px;
    }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .mp-shell h1, .mp-game-head h2, .mp-card h3 {
      font-family:'Orbitron','Noto Sans Gujarati','Noto Sans Devanagari',sans-serif !important;
      font-weight:800 !important;
      letter-spacing:.35px;
    }
    .mp-shell h1{font-size:clamp(1.55rem,3vw,2.25rem);text-shadow:0 0 18px #b66cff66,0 0 30px #22d3ee22}
    .mp-eyebrow{font-family:'Orbitron','Noto Sans Gujarati',sans-serif!important;letter-spacing:1.6px}
    .mp-game-head h2{letter-spacing:.25px;text-shadow:0 0 14px #9b5cff55}
    .mp-card h3{letter-spacing:.15px}
    .mp-question{font-family:'Rajdhani','Noto Sans Gujarati','Noto Sans Devanagari',sans-serif!important;font-weight:700}
    .mp-pill{font-family:'Rajdhani','Noto Sans Gujarati','Noto Sans Devanagari',sans-serif!important;font-weight:800;letter-spacing:.7px}
    [data-testid="stMainBlockContainer"]{padding-top:2rem!important}
    .stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp label,
    .stApp [data-testid="stMarkdownContainer"],.stApp [data-testid="stWidgetLabel"],
    .stApp [data-testid="stCaptionContainer"] {color:#F7F2FF !important}
    .stApp [data-testid="stCaptionContainer"]{color:#CFC1E8!important}
    .stApp [data-testid="stRadio"] label,.stApp [data-testid="stSelectbox"] label{color:#F7F2FF!important}
    .stApp [data-baseweb="select"]>div{background:#211735!important;border:1px solid #7952A2!important;color:#fff!important}
    .stApp input,.stApp textarea{background:#211735!important;color:#fff!important;border-color:#7952A2!important}
    div.stButton>button{border-radius:13px;border:1px solid #8054ad;background:linear-gradient(105deg,#47236b,#17465c);color:#fff7ff;font-weight:800;transition:all .18s ease}div.stButton>button:hover{border-color:#63eaff;background:linear-gradient(105deg,#69379a,#17647a);box-shadow:0 0 22px #a855f755;color:white}
    [data-testid="stMetric"]{background:linear-gradient(145deg,#281642,#172d43);border:1px solid #64458c;border-radius:17px;padding:13px;box-shadow:0 8px 22px #05040e55}[data-testid="stMetricLabel"]{color:#c9b8e3!important}[data-testid="stMetricValue"]{color:#fff7ff!important}
    [data-testid="stSelectbox"]>div>div,[data-testid="stRadio"] label,[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input{border-color:#7952a2!important}
    hr{border-color:#563b76!important}

    /* DYNAMIC NEON TYPOGRAPHY — animated font colour only; backgrounds stay unchanged. */
    @keyframes neuroverseTextFlow {
      0% { background-position: 0% 50%; filter: drop-shadow(0 0 5px #00e5ff55); }
      50% { background-position: 100% 50%; filter: drop-shadow(0 0 9px #ff38c755); }
      100% { background-position: 0% 50%; filter: drop-shadow(0 0 5px #00e5ff55); }
    }
    .stApp .mp-shell h1,
    .stApp .mp-game-head h2,
    .stApp .mp-card h3,
    .stApp [data-testid="stMarkdownContainer"] h1,
    .stApp [data-testid="stMarkdownContainer"] h2,
    .stApp [data-testid="stMarkdownContainer"] h3 {
      background-image: linear-gradient(90deg, #00e5ff 0%, #6685ff 24%, #a855f7 50%, #ff4fd8 76%, #00e5ff 100%) !important;
      background-size: 260% 100% !important;
      background-position: 0% 50%;
      background-clip: text !important;
      -webkit-background-clip: text !important;
      color: transparent !important;
      -webkit-text-fill-color: transparent !important;
      animation: neuroverseTextFlow 7s ease-in-out infinite !important;
    }
    /* User-selected black supporting copy. A soft light halo helps it remain
       distinguishable against the existing dark NEUROVERSE surfaces. */
    .stApp .mp-shell p, .stApp .mp-game-head p, .stApp .mp-card p,
    .stApp [data-testid="stCaptionContainer"] {
      color: #000000 !important;
      -webkit-text-fill-color: #000000 !important;
      text-shadow: 0 0 2px #ffffff, 0 0 5px #ffffffcc !important;
    }
    /* Empty-state/info messages and radio-option text: black as requested. */
    .stApp [data-testid="stAlert"] p,
    .stApp [data-testid="stAlert"] span,
    .stApp [data-testid="stAlert"] div,
    .stApp [data-testid="stRadio"] label,
    .stApp [data-testid="stRadio"] label p,
    .stApp [data-testid="stRadio"] label span,
    .stApp [role="radiogroup"] label,
    .stApp [role="radiogroup"] label p,
    .stApp [role="radiogroup"] label span {
      color: #000000 !important;
      -webkit-text-fill-color: #000000 !important;
      text-shadow: 0 0 2px #ffffff, 0 0 5px #ffffffcc !important;
    }
    .stApp [data-testid="stMetricValue"] {
      background-image: linear-gradient(90deg,#00e5ff,#a855f7,#ff4fd8,#00e5ff) !important;
      background-size: 240% 100% !important;
      background-clip: text !important; -webkit-background-clip: text !important;
      color: transparent !important; -webkit-text-fill-color: transparent !important;
      animation: neuroverseTextFlow 7s ease-in-out infinite !important;
    }
    @media (prefers-reduced-motion: reduce) {
      .stApp .mp-shell h1, .stApp .mp-game-head h2, .stApp .mp-card h3,
      .stApp [data-testid="stMarkdownContainer"] h1,
      .stApp [data-testid="stMarkdownContainer"] h2,
      .stApp [data-testid="stMarkdownContainer"] h3,
      .stApp [data-testid="stMetricValue"] { animation: none !important; }
    }

    /* SAPPHIRE AURA — pure white canvas, sapphire / violet / ice-blue accents. */
    .stApp, .stApp [data-testid="stAppViewContainer"],
    .stApp [data-testid="stHeader"],
    .stApp [data-testid="stMainBlockContainer"] {
      background: #ffffff !important;
    }
    .stApp, .stApp p, .stApp label, .stApp span, .stApp li,
    .stApp [data-testid="stMarkdownContainer"],
    .stApp [data-testid="stWidgetLabel"],
    .stApp [data-testid="stCaptionContainer"] {
      color: #263653 !important;
      -webkit-text-fill-color: #263653 !important;
      text-shadow: none !important;
    }
    .mp-shell {
      background: linear-gradient(125deg,#ffffff 0%,#f2f6ff 62%,#f4f0ff 100%) !important;
      border: 1px solid #d7e1fb !important;
      color: #1d2e55 !important;
      box-shadow: 0 6px 20px #244a9a12 !important;
    }
    .mp-shell:after { display:none !important; }
    .mp-shell h1, .mp-shell h2, .mp-shell p,
    .mp-shell .mp-eyebrow { color:#233f86 !important; -webkit-text-fill-color:#233f86 !important; text-shadow:none !important; }
    .mp-eyebrow { color:#536fc0 !important; -webkit-text-fill-color:#536fc0 !important; }
    .mp-game-head {
      background: linear-gradient(110deg,#edf4ff 0%,#f1edff 100%) !important;
      border:1px solid #d3def9 !important;
      box-shadow:0 4px 14px #334c9810 !important;
    }
    .mp-game-head h2, .mp-game-head p { color:#263f83 !important; -webkit-text-fill-color:#263f83 !important; text-shadow:none !important; }
    .mp-game-icon { background:#e8edff !important; border:1px solid #cbd5ff !important; box-shadow:none !important; }
    .mp-question, .mp-word-grid {
      background:#f3f7ff !important; border:1px solid #d6e2fb !important;
      color:#263653 !important; box-shadow:none !important;
    }
    .mp-word-grid span {
      background:#ffffff !important; border:1px solid #cbd8f5 !important;
      color:#334e9b !important; box-shadow:0 2px 7px #3d56a00d !important;
    }
    .mp-card {
      background:#ffffff !important; border:1px solid #dce4f7 !important;
      box-shadow:0 5px 16px #314b9910 !important;
    }
    .mp-card:hover { transform:translateY(-2px); border-color:#9caceb !important; box-shadow:0 7px 18px #5146a018 !important; }
    .mp-card h3 { color:#334b96 !important; -webkit-text-fill-color:#334b96 !important; text-shadow:none !important; }
    .mp-card p { color:#52617c !important; -webkit-text-fill-color:#52617c !important; text-shadow:none !important; }
    .mp-pill { background:#edf0ff !important; border:1px solid #d2d7ff !important; color:#5146a0 !important; }
    .mp-stroop { text-shadow:none !important; }
    .mp-picture { border:1px solid #d4def5 !important; box-shadow:0 4px 14px #314b9910 !important; }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp [data-testid="stMarkdownContainer"] h1,
    .stApp [data-testid="stMarkdownContainer"] h2,
    .stApp [data-testid="stMarkdownContainer"] h3 {
      color:#263f83 !important; -webkit-text-fill-color:#263f83 !important;
      background:none !important; animation:none !important; filter:none !important;
      text-shadow:none !important;
    }
    .stApp [data-testid="stAlert"] p, .stApp [data-testid="stAlert"] span,
    .stApp [data-testid="stAlert"] div, .stApp [data-testid="stRadio"] label,
    .stApp [data-testid="stRadio"] label p, .stApp [data-testid="stRadio"] label span,
    .stApp [role="radiogroup"] label, .stApp [role="radiogroup"] label p,
    .stApp [role="radiogroup"] label span,
    .stApp [data-testid="stCaptionContainer"] {
      color:#263653 !important; -webkit-text-fill-color:#263653 !important;
      text-shadow:none !important;
    }
    .stApp [data-baseweb="select"]>div,
    .stApp input, .stApp textarea,
    .stApp [data-baseweb="input"] input {
      background:#ffffff !important; color:#263653 !important;
      border:1px solid #cfdaf1 !important;
    }
    div.stButton>button {
      background:linear-gradient(100deg,#3158b8,#6654c7) !important;
      color:#ffffff !important; border:1px solid #3158b8 !important;
      box-shadow:0 3px 9px #4654a018 !important;
    }
    div.stButton>button:hover { background:linear-gradient(100deg,#27499d,#5644b2) !important; border-color:#27499d !important; box-shadow:0 4px 12px #4654a022 !important; }
    [data-testid="stMetric"] {
      background:#ffffff !important; border:1px solid #dce4f7 !important;
      box-shadow:0 4px 14px #314b9910 !important;
    }
    [data-testid="stMetricLabel"] { color:#52617c !important; -webkit-text-fill-color:#52617c !important; }
    [data-testid="stMetricValue"] {
      color:#334e9b !important; -webkit-text-fill-color:#334e9b !important;
      background:none !important; animation:none !important; text-shadow:none !important;
    }
    .stProgress > div > div { background:#536fc0 !important; }
    /* White text for the Level progress label, kept readable on a sapphire pill. */
    .stProgress label, .stProgress p,
    [data-testid="stProgress"] label,
    [data-testid="stProgress"] [data-testid="stMarkdownContainer"] p {
      color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;
      background:#263f83 !important; border-radius:7px !important;
      padding:3px 9px !important; display:inline-block !important;
      text-shadow:none !important;
    }
    hr { border-color:#e0e6f4 !important; }

    /* SIMPLE, CLEAN TYPOGRAPHY — restore the familiar readable font style. */
    .stApp, .stApp *:not(svg):not(path),
    .mp-shell, .mp-game-head, .mp-card, .mp-question, .mp-pill {
      font-family: Arial, 'Noto Sans Gujarati', 'Noto Sans Devanagari', sans-serif !important;
      letter-spacing: normal !important;
      text-shadow: none !important;
      filter: none !important;
    }
    .stApp p, .stApp label, .stApp li, .stApp input, .stApp textarea,
    .stApp [data-testid="stMarkdownContainer"],
    .stApp [data-testid="stWidgetLabel"] {
      font-weight: 400 !important;
    }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .mp-shell h1, .mp-game-head h2, .mp-card h3 {
      font-weight: 600 !important;
      background: none !important;
      animation: none !important;
      -webkit-text-fill-color: currentColor !important;
    }
    .mp-eyebrow, .mp-pill { font-weight: 600 !important; }
    .mp-stroop { letter-spacing: 1px !important; text-shadow: none !important; }

    /* BGMI-INSPIRED TACTICAL ARENA THEME — clean, readable, no intense glow */
    .stApp, .stApp [data-testid="stAppViewContainer"],
    .stApp [data-testid="stHeader"],
    .stApp [data-testid="stMainBlockContainer"] {
      background: #101510 !important;
    }
    .stApp, .stApp p, .stApp span, .stApp label, .stApp li,
    .stApp [data-testid="stMarkdownContainer"],
    .stApp [data-testid="stWidgetLabel"],
    .stApp [data-testid="stCaptionContainer"] {
      color: #e8eee4 !important;
      -webkit-text-fill-color: #e8eee4 !important;
      text-shadow: none !important;
    }
    .mp-shell {
      background: linear-gradient(125deg,#202a1d 0%,#182219 58%,#29321c 100%) !important;
      border: 1px solid #596b3c !important;
      color: #f3f6ed !important;
      box-shadow: 0 8px 24px #00000055 !important;
    }
    .mp-shell:after { display:none !important; }
    .mp-shell h1, .mp-shell h2, .mp-shell p,
    .mp-shell .mp-eyebrow {
      color:#f3f6ed !important; -webkit-text-fill-color:#f3f6ed !important;
      text-shadow:none !important;
    }
    .mp-shell h1 { font-weight:700 !important; }
    .mp-eyebrow { color:#b6d66b !important; -webkit-text-fill-color:#b6d66b !important; letter-spacing:1px !important; }
    .mp-game-head {
      background:linear-gradient(110deg,#273322,#1c281e 65%,#343b20) !important;
      border:1px solid #617545 !important;
      box-shadow:0 5px 16px #00000044 !important;
    }
    .mp-game-head h2, .mp-game-head p {
      color:#f0f4e9 !important; -webkit-text-fill-color:#f0f4e9 !important;
    }
    .mp-game-icon {
      background:#394b28 !important; border:1px solid #78964b !important;
      box-shadow:none !important;
    }
    .mp-question, .mp-word-grid {
      background:#202a20 !important; border:1px solid #536641 !important;
      color:#f0f4e9 !important; box-shadow:none !important;
    }
    .mp-word-grid span {
      background:#35452a !important; border:1px solid #70864b !important;
      color:#f4f7ed !important; box-shadow:none !important;
    }
    .mp-card {
      background:linear-gradient(145deg,#222d22,#19231c) !important;
      border:1px solid #46583a !important;
      box-shadow:0 6px 16px #00000044 !important;
    }
    .mp-card:hover {
      transform:translateY(-2px); border-color:#a4c85b !important;
      box-shadow:0 8px 18px #00000055 !important;
    }
    .mp-card h3 { color:#d5ee8a !important; -webkit-text-fill-color:#d5ee8a !important; }
    .mp-card p { color:#c7d0c0 !important; -webkit-text-fill-color:#c7d0c0 !important; }
    .mp-pill {
      background:#344526 !important; border:1px solid #78964b !important;
      color:#d8f28c !important; -webkit-text-fill-color:#d8f28c !important;
    }
    .mp-stroop { text-shadow:none !important; }
    .mp-picture { border:1px solid #65794b !important; box-shadow:0 6px 18px #00000055 !important; }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp [data-testid="stMarkdownContainer"] h1,
    .stApp [data-testid="stMarkdownContainer"] h2,
    .stApp [data-testid="stMarkdownContainer"] h3 {
      color:#e7f0d7 !important; -webkit-text-fill-color:#e7f0d7 !important;
      background:none !important; animation:none !important; filter:none !important;
      text-shadow:none !important;
    }
    .stApp [data-testid="stAlert"] p, .stApp [data-testid="stAlert"] span,
    .stApp [data-testid="stAlert"] div,
    .stApp [data-testid="stRadio"] label,
    .stApp [data-testid="stRadio"] label p,
    .stApp [data-testid="stRadio"] label span,
    .stApp [role="radiogroup"] label,
    .stApp [role="radiogroup"] label p,
    .stApp [role="radiogroup"] label span,
    .stApp [data-testid="stCaptionContainer"] {
      color:#e0e8d8 !important; -webkit-text-fill-color:#e0e8d8 !important;
      text-shadow:none !important;
    }
    .stApp [data-baseweb="select"]>div,
    .stApp input, .stApp textarea,
    .stApp [data-baseweb="input"] input {
      background:#202a20 !important; color:#f0f4e9 !important;
      -webkit-text-fill-color:#f0f4e9 !important;
      border:1px solid #566a42 !important;
    }
    div.stButton>button {
      background:linear-gradient(100deg,#526b32,#718d3d) !important;
      color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;
      border:1px solid #91ad59 !important; border-radius:10px !important;
      box-shadow:none !important; font-weight:700 !important;
    }
    div.stButton>button:hover {
      background:linear-gradient(100deg,#627d3c,#829f49) !important;
      border-color:#c2df7b !important; box-shadow:0 3px 12px #00000055 !important;
    }
    [data-testid="stMetric"] {
      background:#202a20 !important; border:1px solid #4d603e !important;
      box-shadow:none !important;
    }
    [data-testid="stMetricLabel"] { color:#bdc9b3 !important; -webkit-text-fill-color:#bdc9b3 !important; }
    [data-testid="stMetricValue"] {
      color:#d8ee91 !important; -webkit-text-fill-color:#d8ee91 !important;
      background:none !important; animation:none !important; text-shadow:none !important;
    }
    .stProgress > div > div { background:#91b84d !important; }
    .stProgress label, .stProgress p,
    [data-testid="stProgress"] label,
    [data-testid="stProgress"] [data-testid="stMarkdownContainer"] p {
      color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;
      background:#465c2e !important; border-radius:6px !important;
      padding:3px 9px !important; display:inline-block !important;
      text-shadow:none !important;
    }
    hr { border-color:#3e4d35 !important; }
    /* Keep typography simple and familiar. */
    .stApp, .stApp *:not(svg):not(path),
    .mp-shell, .mp-game-head, .mp-card, .mp-question, .mp-pill {
      font-family:Arial,'Noto Sans Gujarati','Noto Sans Devanagari',sans-serif !important;
      letter-spacing:normal !important; text-shadow:none !important; filter:none !important;
    }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .mp-shell h1, .mp-game-head h2, .mp-card h3 {
      font-weight:700 !important; background:none !important;
      animation:none !important; -webkit-text-fill-color:currentColor !important;
    }
    .mp-stroop { letter-spacing:1px !important; }

    </style>
    """, unsafe_allow_html=True)

    student_id=_user_key(user); username=str(user.get("username",""))
    if not student_id:
        st.error("Student profile ID is missing. Please sign out and sign in again."); return
    try:
        profile=_load_profile(supabase_client,student_id,username)
    except Exception:
        profile={"total_xp":0,"level":1}
    lang_default=st.session_state.get("mp_language", "ગુજરાતી")
    top_left,top_right=st.columns([5,1.35])
    with top_left:
        st.markdown("<div class='mp-eyebrow'>AB SCHOOL LOOP AI · COGNITIVE PLAY STUDIO</div><div class='mp-shell'><div class='mp-eyebrow'>NEUROVERSE · MIND POWER 2.0</div><h1>🧠 Enter Your Brain Arena</h1><p>Play curious challenges. Observe your performance. Build better learning habits.</p><span class='mp-pill'>SIX INTERACTIVE CHALLENGES</span></div>",unsafe_allow_html=True)
    with top_right:
        chosen=st.selectbox("Language / ભાષા",LANGS,index=LANGS.index(lang_default) if lang_default in LANGS else 0,key="mp_language_pick")
        st.session_state["mp_language"]=chosen
    lang=LANG_CODE[chosen]
    view=st.radio("Mind Power",["home","games","report"],horizontal=True,index=["home","games","report"].index(st.session_state.get("mp_view","home")) if st.session_state.get("mp_view","home") in ["home","games","report"] else 0,format_func=lambda x:{"home":_t(lang,"home"),"games":_t(lang,"games"),"report":_t(lang,"report")}[x],key="mp_nav")
    st.session_state["mp_view"]=view

    try:
        profile=_load_profile(supabase_client,student_id,username)
        sessions=_load_sessions(supabase_client,student_id,limit=500)
    except Exception as exc:
        st.error("Mind Power database tables are not ready. Run mind_power_schema.sql in Supabase SQL Editor.")
        st.caption(f"Database detail: {type(exc).__name__}"); return
    xp=int(profile.get("total_xp",0)); level=int(profile.get("level",1)); level_xp=xp%100
    m1,m2,m3=st.columns(3)
    m1.metric(_t(lang,"xp"),xp); m2.metric(_t(lang,"level"),level); m3.metric("Next level",f"{100-level_xp} XP")
    st.progress(level_xp/100,text=f"Level {level} progress · {level_xp}/100 XP")
    st.caption(_t(lang,"xp_note"))

    if view=="home":
        st.markdown("## " + _t(lang,"games"))
        cols=st.columns(3)
        for i,(gid,title,icon,desc,gu_desc,hi_desc) in enumerate(GAMES):
            with cols[i%3]:
                translated_desc=gu_desc if lang=="gu" else hi_desc if lang=="hi" else desc
                st.markdown(f"<div class='mp-card'><div class='ico'>{icon}</div><h3>{title}</h3><p>{translated_desc}</p><br><span class='mp-pill'>PLAY · PRACTICE · IMPROVE</span></div>",unsafe_allow_html=True)
                st.button(
                    _t(lang,"play"), key=f"mp_open_{gid}", use_container_width=True,
                    on_click=_open_game, args=(gid,)
                )
        st.markdown("### Recent activity")
        if sessions:
            recent=sessions[:5]
            for row in recent:
                title=next((g[1] for g in GAMES if g[0]==row.get("game_id")),row.get("game_id"))
                st.write(f"**{title}** · {row.get('accuracy_percent',0)}% · +{row.get('xp_awarded',0)} XP")
        else:
            st.info(_t(lang,"no_data"))
    elif view=="games":
        gid=st.session_state.get("mp_game")
        if not gid:
            st.info("Choose a game from the home page.")
        else:
            game=next((g for g in GAMES if g[0]==gid),None)
            st.button("← " + _t(lang,"back"), key="mp_game_back", on_click=_back_to_home)
            if gid=="memory_flash": _memory_game(supabase_client,user,lang)
            elif gid=="color_confusion": _colour_game(supabase_client,user,lang)
            elif gid=="maths_ninja": _timed_mcq(supabase_client,user,lang,gid,"Maths Ninja","🥷",MATHS,seconds=10,question_count=10)
            elif gid=="knowledge_storm": _timed_mcq(supabase_client,user,lang,gid,"Knowledge Storm","🌍",GK,seconds=12,question_count=10)
            elif gid=="brain_builder": _timed_mcq(supabase_client,user,lang,gid,"Brain Builder","🧩",LOGIC,seconds=12,question_count=8)
            elif gid=="picture_detective": _picture_game(supabase_client,user,lang)
    else:
        _render_report(supabase_client,user,student_id,lang)
