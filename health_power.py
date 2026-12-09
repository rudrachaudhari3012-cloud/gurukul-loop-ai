# ============================================================
# AB SCHOOL LOOP AI - HEALTH POWER AI
# Student wellness learning dashboard (sensor-free, non-diagnostic)
# Compatible integration: render_health_power(st, student_id=...)
# ============================================================
from pathlib import Path
from datetime import date, datetime, timedelta
import io
import csv
import math
import random
import struct
import wave
import os
import json
import urllib.request
import urllib.error
import streamlit as st
import pandas as pd

_SUPABASE = None
ASSETS_DIR = Path(__file__).with_name("assets")


def _ensure_builtin_audio():
    """Create short, original, royalty-free ambient WAV tracks on first run."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    sample_rate = 16000
    seconds = 18
    total = sample_rate * seconds
    tracks = {
        "memory_booster_ambient.wav": (220.0, 277.18, 329.63, "calm"),
        "soft_nature.wav": (174.61, 220.0, 261.63, "nature"),
        "focus_background.wav": (196.0, 246.94, 293.66, "focus"),
    }
    for filename, (f1, f2, f3, style) in tracks.items():
        path = ASSETS_DIR / filename
        if path.is_file():
            continue
        rng = random.Random(filename)
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            frames = bytearray()
            for i in range(total):
                t = i / sample_rate
                fade = min(1.0, t / 1.5, (seconds - t) / 1.5)
                slow = 0.72 + 0.18 * math.sin(2 * math.pi * 0.07 * t)
                pad = (0.48 * math.sin(2 * math.pi * f1 * t)
                       + 0.27 * math.sin(2 * math.pi * f2 * t)
                       + 0.16 * math.sin(2 * math.pi * f3 * t))
                if style == "nature":
                    # Soft synthesized breeze/rain texture, kept deliberately quiet.
                    texture = (rng.random() * 2 - 1) * 0.055
                    value = 0.15 * pad + texture
                elif style == "focus":
                    value = 0.30 * pad * (0.92 + 0.08 * math.sin(2 * math.pi * 0.11 * t))
                else:
                    value = 0.32 * pad * slow
                sample = int(max(-1.0, min(1.0, value * fade)) * 32767)
                frames.extend(struct.pack("<h", sample))
            wav.writeframes(frames)


def _insert(table, payload):
    if _SUPABASE is None:
        raise RuntimeError("Supabase connection is required. Health Power does not use local SQLite.")
    try:
        return _SUPABASE.table(table).insert(payload).execute().data or []
    except Exception as exc:
        st.error(f"Could not save {table} in Supabase. Please retry.")
        raise RuntimeError(f"Supabase save failed for {table}.") from exc

def _recent(sid, table, columns, days=7, order="log_date DESC"):
    if _SUPABASE is None:
        return pd.DataFrame(columns=[x.strip() for x in columns.split(",")])
    start = (date.today() - timedelta(days=days-1)).isoformat()
    query = (_SUPABASE.table(table).select("*")
             .eq("student_id", str(sid)).gte("log_date", start)
             .order("log_date", desc=True).limit(3000))
    if "id DESC" in order:
        query = query.order("id", desc=True)
    rows = query.execute().data or []
    frame = pd.DataFrame(rows)
    wanted = [x.strip() for x in columns.split(",")]
    if frame.empty:
        return pd.DataFrame(columns=wanted)
    for col in wanted:
        if col not in frame.columns:
            frame[col] = None
    return frame[wanted]


def _inject_css():
    st.markdown("""<style>
    .hp-hero{padding:26px;border-radius:22px;background:radial-gradient(circle at 88% 8%,rgba(196,181,253,.28),transparent 32%),linear-gradient(120deg,#0B0B22,#24205B 62%,#4F46E5);border:1px solid rgba(124,58,237,.42);margin-bottom:14px}
    .hp-hero h1{color:#f4f8ff!important;font-size:30px;margin:5px 0}
    .hp-hero p{color:#d3e7f6!important;margin:0}
    .hp-kicker{color:#C4B5FD;font-weight:800;letter-spacing:2px;font-size:11px}
    .hp-note{background:#22d3ee12;border:1px solid #22d3ee35;padding:12px;border-radius:12px;margin:8px 0}
    [data-testid="stSegmentedControl"]{background:rgba(54,217,197,.08);border:1px solid rgba(54,217,197,.35);padding:5px;border-radius:14px}
    [data-testid="stSegmentedControl"] button{border-radius:10px!important;font-weight:650!important}
    div[data-testid="stMetric"]{background:#FFFFFF;border:1px solid #ECEAF8;padding:12px;border-radius:14px}
    </style>""", unsafe_allow_html=True)



FOOD_LIBRARY = {
    "Lentils / Beans": ("Protein and fibre", "Lentils and beans are sources of protein and fibre.", "Learn about different types of beans."),
    "Milk / Yogurt": ("Calcium and protein", "Milk and yogurt can provide calcium and protein.", "Food choices can vary from person to person."),
    "Fruits": ("Vitamins and fibre", "Fruits contain different vitamins, minerals, and fibre.", "Learn about seasonal fruits."),
    "Vegetables": ("Vitamins, minerals and fibre", "Vegetables provide different nutrients.", "Learn about different vegetables."),
    "Grains / Bread": ("Energy-giving carbohydrates", "Grains are a source of carbohydrates.", "Learn about different types of grains."),
    "Nuts / Seeds": ("Nutrients and fats", "Nuts and seeds contain different nutrients.", "Be careful if you have allergies."),
    "Water": ("Hydration", "Water is needed for normal body functions.", "Keep water available throughout the day."),
}


MIND_QUESTIONS = [
    ("Logic", "All roses are flowers. Some flowers fade quickly. Which statement must be true?", ["All roses fade quickly", "All roses are flowers", "No flowers are roses", "All flowers are roses"], 1),
    ("Logic", "If today is Wednesday, what day is 3 days later?", ["Friday", "Saturday", "Sunday", "Monday"], 1),
    ("Logic", "A is taller than B, and B taller than C. Who is shortest?", ["A", "B", "C", "Cannot tell"], 2),
    ("Logic", "Which is the odd one out?", ["Square", "Triangle", "Circle", "Cube"], 3),
    ("Pattern Recognition", "2, 4, 8, 16, __", ["18", "24", "32", "30"], 2),
    ("Pattern Recognition", "A, C, E, G, __", ["H", "I", "J", "K"], 1),
    ("Pattern Recognition", "1, 4, 9, 16, __", ["20", "24", "25", "26"], 2),
    ("Pattern Recognition", "Which shape has 3 sides?", ["Circle", "Triangle", "Square", "Pentagon"], 1),
    ("Memory", "Remember this sequence: 5 – 2 – 9. Which number was in the middle?", ["5", "2", "9", "7"], 1),
    ("Memory", "Which word was shown? (Imagine remembering: ORBIT)", ["ORBIT", "ORANGE", "OBJECT", "OCEAN"], 0),
    ("Memory", "A list has: red, blue, green. Which was NOT included?", ["Red", "Blue", "Yellow", "Green"], 2),
    ("Memory", "Remember: 12, 7, 4. What was the last number?", ["12", "7", "4", "14"], 2),
    ("Reasoning", "If 3 notebooks cost ₹30, what is the cost of 1 at the same rate?", ["₹5", "₹10", "₹15", "₹30"], 1),
    ("Reasoning", "A clock shows 3:00. What is the angle between its hands?", ["30°", "60°", "90°", "180°"], 2),
    ("Reasoning", "Which is heavier: 1 kg cotton or 1 kg iron?", ["Cotton", "Iron", "Both equal", "Cannot tell"], 2),
    ("Reasoning", "If you rearrange LISTEN, which word can be made?", ["SILENT", "LITTLE", "STONE", "LINES"], 0),
]






def _groq_api_key():
    """Read the Groq key from Streamlit secrets or the environment; never display it."""
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        key = ""
    return str(key or os.getenv("GROQ_API_KEY", "")).strip()


def _mind_history_summary(history):
    """Summarise prior practice records without treating them as an IQ measure."""
    categories = {
        "Logic": "logic_score",
        "Pattern Recognition": "pattern_score",
        "Memory": "memory_score",
        "Reasoning": "reasoning_score",
    }
    summary = {"attempts": 0, "category_averages": {}, "latest": {}}
    if history is None or history.empty:
        return summary
    summary["attempts"] = int(len(history))
    for label, column in categories.items():
        if column in history.columns:
            values = pd.to_numeric(history[column], errors="coerce").dropna()
            if not values.empty:
                summary["category_averages"][label] = round(float(values.head(10).mean()), 2)
                summary["latest"][label] = int(values.iloc[0])
    return summary


def _generate_mind_questions(history):
    """Ask Groq for a fresh balanced practice quiz, adapting gently to past results."""
    api_key = _groq_api_key()
    if not api_key:
        # Safe offline fallback: preserve the quiz functionality if Groq is unavailable.
        fallback = [
            {"category": c, "question": q, "options": list(opts), "answer_index": int(correct)}
            for c, q, opts, correct in MIND_QUESTIONS
        ]
        random.shuffle(fallback)
        return fallback, "Offline question bank (Groq key not configured)"

    profile = _mind_history_summary(history)
    prompt = f"""Create a fresh educational reasoning practice quiz for a school student.
Use this previous practice history only to choose a suitable level and focus: {json.dumps(profile)}
Return exactly 16 NEW questions, 4 in each category: Logic, Pattern Recognition, Memory, Reasoning.
Adapt difficulty gently: categories with lower recent average should get clear foundational questions;
categories with higher recent average can get moderately more challenging questions. Do not label
the student as intelligent/unintelligent and do not estimate IQ. Do not repeat common examples.
Each question must have exactly four distinct options and exactly one correct answer.
For Memory questions, include all information needed in the question itself (no hidden timed recall).
Return ONLY valid JSON in this exact shape:
{{"questions":[{{"category":"Logic","question":"...","options":["...","...","...","..."],"answer_index":0}}]}}
answer_index is zero-based. Use age-appropriate, non-sensitive school-level content."""
    body = {
        "model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        "temperature": 0.85,
        "max_tokens": 5000,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "You create accurate, original, age-appropriate educational practice questions. Follow the requested JSON schema exactly."},
            {"role": "user", "content": prompt},
        ],
    }
    request = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.loads(response.read().decode("utf-8"))
        content = payload["choices"][0]["message"]["content"]
        generated = json.loads(content)
        questions = generated.get("questions", [])
        allowed = {"Logic", "Pattern Recognition", "Memory", "Reasoning"}
        valid = []
        for item in questions:
            category = str(item.get("category", "")).strip()
            question = str(item.get("question", "")).strip()
            options = item.get("options")
            answer_index = item.get("answer_index")
            if (category in allowed and question and isinstance(options, list) and len(options) == 4
                    and all(isinstance(x, str) and x.strip() for x in options)
                    and isinstance(answer_index, int) and 0 <= answer_index < 4):
                valid.append({"category": category, "question": question,
                              "options": [x.strip() for x in options],
                              "answer_index": answer_index})
        counts = {category: sum(q["category"] == category for q in valid) for category in allowed}
        if len(valid) != 16 or any(counts[c] != 4 for c in allowed):
            raise ValueError("Groq returned an incomplete or invalid quiz")
        return valid, "Fresh questions generated by Groq AI"
    except Exception as exc:
        # Keep the test usable if the API is temporarily unavailable.
        fallback = [
            {"category": c, "question": q, "options": list(opts), "answer_index": int(correct)}
            for c, q, opts, correct in MIND_QUESTIONS
        ]
        random.shuffle(fallback)
        return fallback, f"Offline question bank (Groq temporarily unavailable: {type(exc).__name__})"


def _make_insights(activity, sleep, food, bmi, music, mind):
    tips = []
    if activity.empty:
        tips.append(("Active Body", "Add a record of an activity you enjoy. Both movement and rest are important."))
    else:
        tips.append(("Active Body", f"You recorded {int(activity.minutes.sum())} minutes of activity in the last 7 days. Take regular breaks and move in a way that feels comfortable."))
    if sleep.empty:
        tips.append(("Sleep", "Recording your bedtime and wake-up time can help you understand your routine."))
    else:
        avg = float(sleep.duration.mean())
        tips.append(("Sleep", f"Your recorded average is {avg:.1f} hours. Try to keep a regular sleep routine."))
    tips.append(("Smart Food", "Keep learning about different foods and nutrients. Do not label one food as always good or bad." if not food.empty else "Choose a food from the Food Library, read its nutrition information, and add a note."))
    tips.append(("BMI", "BMI is only a calculation. For children and teens, it must be understood with age and other context. This is not a diagnosis." if not bmi.empty else "BMI calculation is optional. This app does not interpret BMI for teens."))
    tips.append(("Memory Music", "If you listen to audio, keep the volume comfortable and take breaks." if not music.empty else "If audio is available, you can try a short, relaxing listening session."))
    if mind.empty:
        tips.append(("Mind Skills", "Try the Mind Skills practice test. It is a learning activity, not a standardized IQ test."))
    else:
        last = int(mind.iloc[0].total_score)
        tips.append(("Mind Skills", f"You got {last}/16 correct in your latest Mind Skills practice. Comparing attempts can help you track learning."))
    return tips



def _activity_next_steps(activity):
    """Create transparent, supportive next-step suggestions from saved activity logs."""
    if activity is None or activity.empty:
        return [
            "Save your first activity record to receive suggestions based on your own routine.",
            "Start with an activity you enjoy, such as walking, cycling, stretching, dance, or a sport.",
            "Begin comfortably and take breaks whenever needed."
        ]

    frame = activity.copy()
    if "minutes" in frame.columns:
        frame["minutes"] = pd.to_numeric(frame["minutes"], errors="coerce").fillna(0)
    else:
        frame["minutes"] = 0

    total = int(frame["minutes"].sum())
    count = len(frame)
    suggestions = []

    if total < 60:
        suggestions.append(
            f"You have saved {total} minutes across {count} activity record(s) in the last 7 days. "
            "If it feels comfortable, try adding a short session of an activity you enjoy on another day."
        )
    elif total < 150:
        suggestions.append(
            f"You have saved {total} activity minutes this week. Keep a comfortable routine and try a different enjoyable activity for variety."
        )
    else:
        suggestions.append(
            f"You have saved {total} activity minutes this week. Keep listening to your body; variety, recovery, and rest days are important too."
        )

    if "activity" in frame.columns:
        kinds = frame["activity"].dropna().astype(str)
        if not kinds.empty:
            common = kinds.value_counts()
            favourite = common.index[0]
            suggestions.append(
                f"Your most-recorded activity is {favourite}. You can continue it if you enjoy it, or gently try another option such as stretching, cycling, dance, or a sport."
            )
            if len(common) == 1:
                suggestions.append(
                    "Your saved records show one activity type so far. Trying different enjoyable movements can help add variety."
                )

    if "outdoor" in frame.columns:
        outdoor_values = pd.to_numeric(frame["outdoor"], errors="coerce").fillna(0)
        if len(outdoor_values) and int(outdoor_values.sum()) == 0:
            suggestions.append(
                "No outdoor activity is marked in these records. If it is safe and convenient, you could try a short outdoor walk or game."
            )
        elif len(outdoor_values) and int(outdoor_values.sum()) > 0:
            suggestions.append(
                "You have recorded outdoor movement too. Choose a safe place, suitable weather, and comfortable conditions."
            )

    suggestions.append("Do not try to make up missed activity all at once. Comfort, enjoyment, and regular rest matter.")
    return suggestions


def _bmi_growth_report(age):
    """Safe, non-diagnostic age-context and supportive steps."""
    age = int(age)
    if age < 20:
        age_note = "For children and teens, BMI is understood using age, sex-specific growth charts, and measurements over time. BMI alone cannot determine a growth category."
    else:
        age_note = "BMI is a screening calculation. It cannot determine health on its own."
    steps = [
        "• Eat regular meals and include a variety of foods such as grains, beans, vegetables, and fruits.",
        "• Avoid skipping meals; pay attention to hunger and your body’s needs.",
        "• Enjoy walking, sports, dancing, or other activities you like. Rest is important too.",
        "• Get enough sleep for your age and try to keep a regular sleep routine.",
        "• If you have concerns about growth, talk with a trusted adult and ask a health professional to review your growth chart."
    ]
    return age_note, steps


def _mind_practice_profile(total, scores):
    """Practice profile for this short quiz, not an IQ estimate."""
    if total >= 13:
        profile = "Strong performance on this practice set"
    elif total >= 9:
        profile = "Developing practice performance"
    else:
        profile = "More practice may help on this set"
    tips = {
        "Logic": "Try short deduction puzzles and write each step in your own words.",
        "Pattern Recognition": "Practise number, letter and shape patterns; explain the rule you spotted.",
        "Memory": "Use short recall games, then revisit information after a break.",
        "Reasoning": "Work through everyday maths and explain why the answer makes sense.",
    }
    weakest = min(scores, key=scores.get) if scores else None
    focus = f"Practice focus: {weakest}. {tips[weakest]}" if weakest else "Practice one skill at a time."
    return profile, focus, tips


def _mind_history_profile(total, total_questions=16):
    pct = (int(total) / max(1, int(total_questions))) * 100
    if pct >= 80:
        return "Strong practice result"
    if pct >= 55:
        return "Developing practice result"
    return "Practice opportunity"

def render_health_power(st, student_id=None, supabase_client=None):
    """Render Health Power inside the authenticated AB SCHOOL LOOP AI app."""
    global _SUPABASE
    _SUPABASE = supabase_client
    if _SUPABASE is None:
        st.error("Supabase connection is required for Health Power. No local SQLite fallback is enabled.")
        return
    if student_id is None or not str(student_id).strip():
        st.warning("A valid logged-in student ID is required to open Health Power.")
        return
    sid = str(student_id).strip()[:100]
    _ensure_builtin_audio()
    _inject_css()
    today = date.today().isoformat()
    st.markdown(f"""<div class="hp-hero"><div class="hp-kicker">AB SCHOOL LOOP AI · STUDENT WELL-BEING</div><h1>🧬 HEALTH POWER AI</h1><p>Active Body · Sleep · Smart Food · Mind Skills · Growth</p></div>""", unsafe_allow_html=True)
    st.markdown('<div class="hp-note">Student-entered wellness information only. This is an educational prototype, not a medical device or diagnosis tool.</div>', unsafe_allow_html=True)

    activity = _recent(sid, "activity_logs", "log_date, activity, minutes, outdoor")
    sleep = _recent(sid, "sleep_logs", "log_date, sleep_time, wake_time, duration")
    food = _recent(sid, "food_logs", "log_date, food_name, meal_type")
    bmi = _recent(sid, "bmi_logs", "log_date, age, height_cm, weight_kg, bmi")
    music = _recent(sid, "music_logs", "log_date, sound_type, duration_minutes")
    mind = _recent(sid, "mind_skill_logs", "log_date, logic_score, pattern_score, memory_score, reasoning_score, total_score, total_questions", order="log_date DESC, id DESC")
    mind_history = _recent(sid, "mind_skill_logs", "log_date, logic_score, pattern_score, memory_score, reasoning_score, total_score, total_questions", days=3650, order="log_date DESC, id DESC")
    activity_total = int(activity.minutes.sum()) if not activity.empty else 0
    sleep_avg = float(sleep.duration.mean()) if not sleep.empty else None
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("🏃 Activity", f"{activity_total} min", "Last 7 days")
    m2.metric("🌙 Avg Sleep", f"{sleep_avg:.1f} hrs" if sleep_avg is not None else "—", "Self-reported")
    m3.metric("🧠 Mind Tests", str(len(mind)), "Attempts")
    m4.metric("🎵 Music Sessions", str(len(music)), "Saved sessions")

    tabs = st.tabs(["🏃 Active Body", "🌙 Sleep", "🥗 Smart Food", "📊 BMI Calculator", "🎵 Memory Booster Music", "🧠 Mind Skills Test", "✨ AI Insights", "📈 Growth Report"])

    # Active Body
    with tabs[0]:
        st.subheader("🏃 Active Body")
        st.write("Record your daily movement. No sensor is needed.")
        with st.form("hp_activity_form", clear_on_submit=True):
            d = st.date_input("Activity date", date.today(), key="hp_act_date")
            kind = st.selectbox("Choose activity", ["Walking", "Cycling", "Outdoor play", "Stretching", "Dance", "Yoga", "Sports", "Other"], key="hp_act_kind", index=0)
            mins = st.number_input("Duration (minutes)", 1, 300, 15, 5, key="hp_act_mins")
            outdoors = st.checkbox("Outdoor activity", key="hp_act_out")
            submit = st.form_submit_button("Save Activity", use_container_width=True)
            if submit:
                _insert("activity_logs", {"student_id":sid,"log_date":d.isoformat(),"activity":kind,"minutes":int(mins),"outdoor":int(outdoors),"created_at":datetime.now().isoformat(timespec="seconds")})
                st.success("Activity record saved!"); st.rerun()
        if not activity.empty:
            st.dataframe(activity.rename(columns={"log_date":"Date","activity":"Activity","minutes":"Minutes","outdoor":"Outdoor"}), use_container_width=True, hide_index=True)
            st.bar_chart(activity.groupby("log_date").minutes.sum())
        else: st.info("No activity records yet. Add one above.")

        st.markdown("### ✨ Your Next Activity Suggestions")
        st.caption("Suggestions are generated from your saved activity records from the last 7 days.")
        for suggestion in _activity_next_steps(activity):
            st.info(suggestion)

    # Sleep
    with tabs[1]:
        st.subheader("🌙 Sleep Tracker")
        with st.form("hp_sleep_form", clear_on_submit=True):
            sd = st.date_input("Sleep date (bedtime date)", date.today(), key="hp_sleep_date")
            c1,c2 = st.columns(2)
            with c1: bed = st.time_input("Bedtime", datetime.strptime("22:00","%H:%M").time(), key="hp_bed")
            with c2: wake = st.time_input("Wake-up time", datetime.strptime("06:00","%H:%M").time(), key="hp_wake")
            save_sleep = st.form_submit_button("Save Sleep", use_container_width=True)
            if save_sleep:
                bm=bed.hour*60+bed.minute; wm=wake.hour*60+wake.minute
                dur=((wm-bm)%(24*60))/60
                if dur<=0 or dur>18: st.error("Please check the time again. The entered duration is not valid.")
                else:
                    _insert("sleep_logs", {"student_id":sid,"log_date":sd.isoformat(),"sleep_time":bed.strftime("%H:%M"),"wake_time":wake.strftime("%H:%M"),"duration":round(dur,2),"created_at":datetime.now().isoformat(timespec="seconds")})
                    st.success(f"Sleep entry saved: {dur:.1f} hours"); st.rerun()
        if not sleep.empty:
            st.dataframe(sleep.rename(columns={"log_date":"Date","sleep_time":"Bedtime","wake_time":"Wake-up","duration":"Hours"}),use_container_width=True,hide_index=True)
            st.line_chart(sleep.set_index("log_date")[["duration"]])
        else: st.info("Add your first sleep entry.")
        st.caption("General guidance: Teens aged 13–18 are usually advised to get 8–10 hours of sleep, though individual needs may vary.")

    # Smart Food
    with tabs[2]:
        st.subheader("🥗 Smart Food Learning")
        selected = st.selectbox("Explore food category", list(FOOD_LIBRARY), key="hp_food_select", index=0)
        group, detail, tip = FOOD_LIBRARY[selected]
        st.markdown(f"### {selected}"); st.info(f"**Nutrient group:** {group}\n\n{detail}\n\n**Learning tip:** {tip}")
        with st.form("hp_food_form", clear_on_submit=True):
            fd = st.date_input("Entry date", date.today(), key="hp_food_date")
            meal = st.selectbox("Meal", ["Breakfast","Lunch","Snack","Dinner"], key="hp_food_meal", index=0)
            note = st.text_input("Optional learning note", max_chars=300, key="hp_food_note")
            sf = st.form_submit_button("Save Food Learning", use_container_width=True)
            if sf:
                food_label = selected + (" — " + note.strip() if note.strip() else "")
                _insert("food_logs", {"student_id":sid,"log_date":fd.isoformat(),"food_name":food_label,"meal_type":meal,"created_at":datetime.now().isoformat(timespec="seconds")})
                st.success("Food learning record saved."); st.rerun()
        if not food.empty: st.dataframe(food.rename(columns={"log_date":"Date","food_name":"Food / Note","meal_type":"Meal"}),use_container_width=True,hide_index=True)
        else: st.info("Food learning records will appear here.")

    # BMI Calculator
    with tabs[3]:
        st.subheader("📊 BMI Calculator")
        st.warning("BMI is only a calculation. For children and teens, it is understood using age and sex-specific growth references. This prototype does not provide a category, diagnosis, or weight advice.")
        with st.form("hp_bmi_form", clear_on_submit=True):
            bd = st.date_input("Record date", date.today(), key="hp_bmi_date")
            age = st.number_input("Age (years)", min_value=2, max_value=100, value=16, step=1, key="hp_bmi_age")
            height = st.number_input("Height (cm)", min_value=50.0, max_value=250.0, value=160.0, step=0.5, key="hp_bmi_height")
            weight = st.number_input("Weight (kg)", min_value=5.0, max_value=300.0, value=50.0, step=0.5, key="hp_bmi_weight")
            calc = st.form_submit_button("Calculate & Save BMI", use_container_width=True)
            if calc:
                hm=height/100.0
                val=weight/(hm**2)
                _insert("bmi_logs", {"student_id":sid,"log_date":bd.isoformat(),"age":int(age),"height_cm":float(height),"weight_kg":float(weight),"bmi":round(val,1),"created_at":datetime.now().isoformat(timespec="seconds")})
                st.success(f"BMI calculation saved: {val:.1f}")
                age_note, bmi_steps = _bmi_growth_report(int(age))
                st.markdown("### Growth context")
                st.info(age_note)
                st.markdown("### Suggestions")
                for step in bmi_steps:
                    st.markdown(step)
                st.caption("Formula: weight (kg) ÷ [height (m)]². BMI is not a diagnosis or a target number.")
        if not bmi.empty:
            st.markdown("#### BMI History")
            st.dataframe(bmi.rename(columns={"log_date":"Date","age":"Age","height_cm":"Height (cm)","weight_kg":"Weight (kg)","bmi":"BMI calculation"}),use_container_width=True,hide_index=True)
            st.caption("BMI entries are calculation history only; growth interpretation requires age-appropriate chart context.")

    # Memory Booster Music
    with tabs[4]:
        st.subheader("🎵 Memory Booster Music")
        st.write("Optional original background audio for a quiet study or relaxation session. Music is not guaranteed to improve memory.")
        st.caption("All three audio tracks are created automatically when the app is opened for the first time. No separate audio download is needed.")
        sound_options = {"Calm Ambient":"memory_booster_ambient.wav", "Soft Nature":"soft_nature.wav", "Focus Background":"focus_background.wav"}
        available = {label: ASSETS_DIR / fname for label,fname in sound_options.items() if (ASSETS_DIR/fname).is_file()}
        if available:
            chosen = st.selectbox("Choose your audio", list(available), key="hp_music_sound", index=0)
            st.audio(str(available[chosen]))
            st.caption("Use a comfortable volume and take breaks. Start a session before listening, then finish it to save the elapsed time to your report.")
            music_session_key = f"hp_music_session_{sid}"
            running_session = st.session_state.get(music_session_key)
            if not running_session:
                if st.button("▶ Start Listening Session", use_container_width=True, key=f"hp_music_start_{sid}"):
                    st.session_state[music_session_key] = {"sound": chosen, "started_at": datetime.now().isoformat(timespec="seconds")}
                    st.success("Session started. Finish the session when you are done listening.")
                    st.rerun()
            else:
                st.info(f"Session running · {running_session.get('sound', 'Audio')}")
                if st.button("■ Finish & Auto-save Session", type="primary", use_container_width=True, key=f"hp_music_finish_{sid}"):
                    try:
                        started = datetime.fromisoformat(running_session["started_at"])
                        elapsed_seconds = max(0, (datetime.now() - started).total_seconds())
                        elapsed_minutes = max(1, int(round(elapsed_seconds / 60)))
                        _insert("music_logs", {"student_id":sid,"log_date":date.today().isoformat(),"sound_type":running_session.get("sound", chosen),"duration_minutes":elapsed_minutes,"created_at":datetime.now().isoformat(timespec="seconds")})
                        st.session_state.pop(music_session_key, None)
                        st.success(f"Listening session saved automatically: {elapsed_minutes} minute(s).")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not save listening session: {exc}")
        else:
            st.warning("Audio files could not be generated. Reload the app or check the deployment logs.")
        if not music.empty: st.dataframe(music.rename(columns={"log_date":"Date","sound_type":"Sound","duration_minutes":"Minutes"}),use_container_width=True,hide_index=True)
        else: st.caption("Listening history will appear here after you save a session.")

    # Mind Skills
    with tabs[5]:
        st.subheader("🧠 Mind Skills Practice Test")
        st.caption("A fresh 16-question practice set is generated for each attempt. Results show practice progress only; they are not an IQ score or a measure of intelligence.")
        if "hp_mind_attempt" not in st.session_state:
            st.session_state.hp_mind_attempt = 0
        attempt = st.session_state.hp_mind_attempt
        already_saved = st.session_state.get("hp_mind_saved_attempt") == attempt

        # Generate once per attempt; retain questions across Streamlit reruns.
        question_key = f"hp_mind_questions_{sid}"
        source_key = f"hp_mind_question_source_{sid}"
        attempt_key = f"hp_mind_questions_attempt_{sid}"
        if st.session_state.get(attempt_key) != attempt or question_key not in st.session_state:
            with st.spinner("Preparing your new Mind Skills quiz..."):
                generated_questions, generated_source = _generate_mind_questions(mind_history)
            st.session_state[question_key] = generated_questions
            st.session_state[source_key] = generated_source
            st.session_state[attempt_key] = attempt
        quiz_questions = st.session_state[question_key]
        st.caption(st.session_state.get(source_key, "Practice questions"))

        history_profile = _mind_history_summary(mind_history)
        if history_profile["attempts"]:
            st.info(f"Your quiz level is selected using {history_profile['attempts']} previous saved attempt(s). The category-wise history helps choose what to practise next.")
        else:
            st.info("This is your starting practice attempt. Future quizzes will use your saved results to adjust question difficulty.")

        with st.form(f"hp_mind_test_form_{sid}_{attempt}"):
            answers = []
            for i, item in enumerate(quiz_questions):
                st.markdown(f"**Q{i+1}. ({item['category']}) {item['question']}**")
                answers.append(st.selectbox(
                    "Choose an answer", options=item["options"], index=None,
                    placeholder="Select an answer", key=f"hp_mind_answer_{sid}_{attempt}_{i}",
                    label_visibility="collapsed"
                ))
            submit_test = st.form_submit_button("Submit Practice Test", use_container_width=True, disabled=already_saved)

        if submit_test:
            if any(answer is None for answer in answers):
                st.warning("Please select answers for all 16 questions before submitting.")
            else:
                scores = {"Logic": 0, "Pattern Recognition": 0, "Memory": 0, "Reasoning": 0}
                for answer, item in zip(answers, quiz_questions):
                    if item["options"].index(answer) == item["answer_index"]:
                        scores[item["category"]] += 1
                total = sum(scores.values())
                st.session_state.hp_mind_result = {"scores": scores, "total": total, "answers": answers}
                st.session_state.hp_mind_saved_attempt = attempt
                _insert("mind_skill_logs", {
                    "student_id": sid, "log_date": today,
                    "logic_score": scores["Logic"],
                    "pattern_score": scores["Pattern Recognition"],
                    "memory_score": scores["Memory"],
                    "reasoning_score": scores["Reasoning"],
                    "total_score": total, "total_questions": len(quiz_questions),
                    "created_at": datetime.now().isoformat(timespec="seconds")
                })
                st.rerun()

        result = st.session_state.get("hp_mind_result")
        if result and st.session_state.get("hp_mind_saved_attempt") == attempt:
            st.markdown("### Your Practice Result")
            st.metric("Correct Answers", f"{result['total']}/16", f"{result['total']/16*100:.0f}%")
            cols = st.columns(4)
            for col, (category, score) in zip(cols, result["scores"].items()):
                col.metric(category, f"{score}/4")
            st.markdown("#### What to practise next")
            tips = {
                "Logic": "Try short deduction puzzles and explain each step in your own words.",
                "Pattern Recognition": "Practise number, letter and shape patterns; describe the rule you notice.",
                "Memory": "Try short recall exercises and review information after a break.",
                "Reasoning": "Work through everyday maths and explain why each answer makes sense.",
            }
            weakest = min(result["scores"], key=result["scores"].get)
            st.info(f"Suggested focus: {weakest}. {tips[weakest]}")
            for category, score in result["scores"].items():
                st.write(f"**{category}: {score}/4** — {tips[category]}")
            st.caption("This result reflects only this practice set. It does not measure IQ, intelligence, or a person's overall ability.")

        if not mind_history.empty:
            st.markdown("#### Previous practice progress")
            recent_history = mind_history.head(10).copy()
            recent_history["total_score"] = pd.to_numeric(recent_history["total_score"], errors="coerce")
            st.line_chart(recent_history.iloc[::-1].set_index("log_date")[["total_score"]])
            st.dataframe(recent_history.rename(columns={
                "log_date": "Date", "logic_score": "Logic /4",
                "pattern_score": "Patterns /4", "memory_score": "Memory /4",
                "reasoning_score": "Reasoning /4", "total_score": "Total /16",
                "total_questions": "Questions"
            }), use_container_width=True, hide_index=True)

        if already_saved:
            if st.button("Generate a New Quiz", key=f"hp_new_mind_attempt_{sid}", use_container_width=True):
                st.session_state.hp_mind_attempt = attempt + 1
                st.session_state.pop("hp_mind_result", None)
                st.rerun()


    # AI Insights
    with tabs[6]:
        st.subheader("✨ AI Insights")
        st.write("Transparent rule-based insights from your own recent records (not a trained ML model).")
        for heading,message in _make_insights(activity,sleep,food,bmi,music,mind):
            st.markdown(f"**{heading}**"); st.info(message)
        st.markdown("### 🏃 What should you do next?")
        for suggestion in _activity_next_steps(activity):
            st.info(suggestion)
        st.caption("Suggestions are educational and non-diagnostic. Only the current student's records are used.")

    # Growth Report - last tab
    with tabs[7]:
        st.subheader("📈 Growth Report")
        st.caption("Student-specific report for the last 7 days. BMI section lists saved calculations only.")
        a_all=_recent(sid,"activity_logs","log_date, activity, minutes, outdoor")
        s_all=_recent(sid,"sleep_logs","log_date, sleep_time, wake_time, duration")
        f_all=_recent(sid,"food_logs","log_date, food_name, meal_type")
        b_all=_recent(sid,"bmi_logs","log_date, age, height_cm, weight_kg, bmi")
        mu_all=_recent(sid,"music_logs","log_date, sound_type, duration_minutes")
        m_all=_recent(sid,"mind_skill_logs","log_date, logic_score, pattern_score, memory_score, reasoning_score, total_score, total_questions",order="log_date DESC, id DESC")
        r1,r2,r3,r4=st.columns(4); r1.metric("Activity records",len(a_all)); r2.metric("Sleep records",len(s_all)); r3.metric("Food entries",len(f_all)); r4.metric("Mind test attempts",len(m_all))
        if not a_all.empty: st.markdown("#### Activity by date"); st.bar_chart(a_all.groupby("log_date").minutes.sum())
        if not s_all.empty: st.markdown("#### Sleep duration"); st.line_chart(s_all.set_index("log_date")[["duration"]])
        if not m_all.empty: st.markdown("#### Mind Skills score history"); st.line_chart(m_all.set_index("log_date")[["total_score"]])
        if not a_all.empty: st.markdown("**Activity records**"); st.dataframe(a_all,use_container_width=True,hide_index=True)
        if not s_all.empty: st.markdown("**Sleep records**"); st.dataframe(s_all,use_container_width=True,hide_index=True)
        if not f_all.empty: st.markdown("**Food learning records**"); st.dataframe(f_all,use_container_width=True,hide_index=True)
        if not b_all.empty: st.markdown("**BMI calculations (number only; no categories)**"); st.dataframe(b_all,use_container_width=True,hide_index=True)
        if not mu_all.empty: st.markdown("**Music sessions**"); st.dataframe(mu_all,use_container_width=True,hide_index=True)
        if not m_all.empty: st.markdown("**Mind Skills attempts**"); st.dataframe(m_all,use_container_width=True,hide_index=True)
        report_lines=["AB SCHOOL LOOP AI — HEALTH POWER AI WEEKLY REPORT",f"Student ID: {sid}",f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}","Period: Last 7 days",f"Activity minutes: {int(a_all.minutes.sum()) if not a_all.empty else 0}",f"Sleep average hours: {float(s_all.duration.mean()):.2f}" if not s_all.empty else "Sleep average hours: No records",f"Food learning entries: {len(f_all)}",f"BMI calculations: {len(b_all)} (growth category not assigned)",f"Music sessions: {len(mu_all)}",f"Mind Skills attempts: {len(m_all)}"]
        report_text="\n".join(report_lines)
        st.download_button("⬇ Download TXT Report",report_text,"health_power_weekly_report.txt","text/plain",use_container_width=True)
        csv_buffer=io.StringIO(); writer=csv.writer(csv_buffer); writer.writerow(["Student ID",sid]); writer.writerow(["Generated",datetime.now().isoformat(timespec="minutes")]); writer.writerow([]); writer.writerow(["Section","Date","Details"])
        for _,row in a_all.iterrows(): writer.writerow(["Activity",row.log_date,f"{row.activity}: {row.minutes} min; outdoor={row.outdoor}"])
        for _,row in s_all.iterrows(): writer.writerow(["Sleep",row.log_date,f"{row.sleep_time}-{row.wake_time}: {row.duration} hours"])
        for _,row in f_all.iterrows(): writer.writerow(["Food",row.log_date,f"{row.food_name}; meal={row.meal_type}"])
        for _,row in b_all.iterrows(): writer.writerow(["BMI",row.log_date,f"BMI number={row.bmi}; age={row.age}; height={row.height_cm} cm; weight={row.weight_kg} kg"])
        for _,row in mu_all.iterrows(): writer.writerow(["Music",row.log_date,f"{row.sound_type}: {row.duration_minutes} min"])
        for _,row in m_all.iterrows(): writer.writerow(["Mind Skills",row.log_date,f"{row.total_score}/{row.total_questions}; Practice profile={_mind_history_profile(row.total_score,row.total_questions)}; Logic={row.logic_score}; Patterns={row.pattern_score}; Memory={row.memory_score}; Reasoning={row.reasoning_score}"])
        st.download_button("⬇ Download CSV Report",csv_buffer.getvalue(),"health_power_weekly_report.csv","text/csv",use_container_width=True)
        st.caption("Report data is filtered to this student's ID. Legacy habit records are preserved in the database but Habit Games is not displayed.")



def render_health_teacher_report(st, students, supabase_client=None):
    """Read-only cloud summary for authorized school staff."""
    st.markdown("### Health Power · Student Activity Overview")
    if not students:
        st.info("No student accounts are available yet.")
        return
    if supabase_client is None:
        st.warning("Supabase is not connected; Health Power report is unavailable.")
        return
    tables = ["activity_logs", "sleep_logs", "food_logs", "music_logs", "mind_skill_logs"]
    all_rows = {}
    try:
        for table in tables:
            all_rows[table] = supabase_client.table(table).select("*").order("created_at", desc=True).limit(10000).execute().data or []
        summaries = []
        for student in students:
            sid = str(student.get("id", ""))
            mine = {name: [r for r in rows if str(r.get("student_id", "")) == sid] for name, rows in all_rows.items()}
            activity = mine["activity_logs"]
            dates = [r.get("created_at", "") for rows in mine.values() for r in rows if r.get("created_at")]
            summaries.append({
                "Student": student.get("full_name", "Student"),
                "Class": student.get("grade", ""),
                "Activity entries": len(activity),
                "Activity minutes": sum(int(r.get("minutes") or 0) for r in activity),
                "Sleep entries": len(mine["sleep_logs"]),
                "Food learning": len(mine["food_logs"]),
                "Music sessions saved": len(mine["music_logs"]),
                "Mind practice attempts": len(mine["mind_skill_logs"]),
                "Last saved activity": max(dates) if dates else "—",
            })
        if summaries:
            st.dataframe(pd.DataFrame(summaries), use_container_width=True, hide_index=True)
            st.caption("Read-only summary of saved Health Power records. Music duration is based on the student's recorded session.")
        else:
            st.info("No Health Power records are available.")
    except Exception as exc:
        st.warning(f"Health Power cloud report unavailable: {type(exc).__name__}")


if __name__ == "__main__":
    render_health_power(st, student_id="local_demo_user")
