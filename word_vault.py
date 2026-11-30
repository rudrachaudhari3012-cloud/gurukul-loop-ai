
import streamlit as st
import random
import time
import sqlite3
import os
from datetime import datetime

# ==========================================================
# AB SCHOOL LOOP AI - WORD VAULT INFINITE RECALL
# Standalone module | Memory training | Infinite levels
# ==========================================================

BG = "#08111F"
CARD = "#101F34"
CYAN = "#22D3EE"
MINT = "#5EEAD4"
WHITE = "#F4F8FF"
MUTED = "#A8B8CC"
PURPLE = "#9B8CFF"

DB_FILE = "word_vault_data.db"

WORD_BANK = [
    "APPLE", "RIVER", "CLOCK", "PLANET", "CHAIR", "GARDEN",
    "SILVER", "BRIDGE", "CASTLE", "FOREST", "CAMERA", "WINDOW",
    "OCEAN", "POCKET", "ROCKET", "SHADOW", "LANTERN", "MIRROR",
    "THUNDER", "JOURNEY", "DIAMOND", "MOUNTAIN", "COMPASS",
    "NOTEBOOK", "ELEPHANT", "RAINBOW", "WHISPER", "TREASURE",
    "KEYBOARD", "BUTTERFLY", "ASTRONAUT", "WATERFALL",
    "LIGHTNING", "TELESCOPE", "ADVENTURE", "CHOCOLATE",
    "UNIVERSE", "BLUEPRINT", "DISCOVERY", "WILDLIFE",
    "SATELLITE", "HORIZON", "EQUATION", "MYSTERY",
    "ARCHITECT", "GALAXY", "INFINITY", "ENGINE",
    "OXYGEN", "VELOCITY", "PHOTON", "ENERGY",
    "CRYSTAL", "DYNAMICS", "QUANTUM", "NEBULA",
    "STRATEGY", "COORDINATE", "FREQUENCY", "INTELLIGENCE",
    "OBSERVATION", "EXPERIMENT", "REFLECTION", "PERCEPTION",
    "CALCULATION", "TECHNOLOGY", "CREATIVITY", "PRECISION"
]


# ---------------- DATABASE ----------------

def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS word_vault_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT,
            level INTEGER,
            word_count INTEGER,
            correct_words INTEGER,
            accuracy REAL,
            score INTEGER,
            xp INTEGER,
            duration REAL,
            played_at TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_result(student_id, level, word_count, correct_words,
                accuracy, score, xp, duration):
    init_db()
    conn = sqlite3.connect(DB_FILE)

    conn.execute("""
        INSERT INTO word_vault_history
        (student_id, level, word_count, correct_words,
         accuracy, score, xp, duration, played_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        str(student_id),
        int(level),
        int(word_count),
        int(correct_words),
        float(accuracy),
        int(score),
        int(xp),
        float(duration),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


def get_history(student_id):
    init_db()
    conn = sqlite3.connect(DB_FILE)

    rows = conn.execute("""
        SELECT level, word_count, correct_words, accuracy,
               score, xp, duration, played_at
        FROM word_vault_history
        WHERE student_id = ?
        ORDER BY id DESC
    """, (str(student_id),)).fetchall()

    conn.close()
    return rows


# ---------------- LEVEL ENGINE ----------------

def get_level_settings(level):
    """
    Gradual progression:
    Level 1 begins with 5 words.
    Word count grows gradually up to 20.
    Timer increases gradually to support harder levels.
    """

    level = max(1, int(level))

    word_count = min(20, 5 + ((level - 1) // 3))

    memorize_seconds = min(30, 10 + ((level - 1) // 10) * 2)

    return word_count, memorize_seconds


def get_rank(level):
    if level >= 100:
        return "INFINITY"
    elif level >= 75:
        return "NEURAL ELITE"
    elif level >= 50:
        return "QUANTUM MASTER"
    elif level >= 30:
        return "ARCHITECT"
    elif level >= 15:
        return "STRATEGIST"
    elif level >= 5:
        return "EXPLORER"
    return "INITIATE"


def create_sequence(count):
    count = min(count, len(WORD_BANK))
    return random.sample(WORD_BANK, count)


# ---------------- PREMIUM UI ----------------

def inject_style():
    st.markdown("""
    <style>
    .wv-title {
        font-size: 38px;
        font-weight: 900;
        letter-spacing: 3px;
        text-align: center;
        color: #22D3EE;
        margin-bottom: 0;
    }

    .wv-subtitle {
        text-align: center;
        letter-spacing: 4px;
        color: #A8B8CC;
        font-size: 12px;
    }

    .wv-card {
        background: linear-gradient(145deg, #101F34, #142941);
        border: 1px solid rgba(34,211,238,.20);
        border-radius: 18px;
        padding: 22px;
        margin: 8px 0;
    }

    .wv-word {
        font-size: 28px;
        font-weight: 900;
        color: #5EEAD4;
        text-align: center;
        padding: 14px;
        letter-spacing: 2px;
    }

    .wv-small {
        color: #A8B8CC;
        font-size: 13px;
    }

    .wv-highlight {
        font-size: 32px;
        font-weight: 900;
        color: #22D3EE;
    }

    div.stButton > button {
        border-radius: 12px;
        min-height: 44px;
        font-weight: 700;
    }
    </style>
    """, unsafe_allow_html=True)


def header():
    st.markdown("""
    <div class="wv-title">WORD VAULT ∞</div>
    <div class="wv-subtitle">INFINITE RECALL ENGINE</div>
    """, unsafe_allow_html=True)

    st.write("")


def metric_card(title, value, subtitle=""):
    st.markdown(f"""
    <div class="wv-card">
        <div class="wv-small">{title}</div>
        <div class="wv-highlight">{value}</div>
        <div class="wv-small">{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)


# ---------------- GAME RESET ----------------

def reset_game(student_id):
    keys = [
        "wv_sequence",
        "wv_level",
        "wv_words",
        "wv_timer",
        "wv_started",
        "wv_result",
        "wv_answers",
        "wv_score",
        "wv_xp",
        "wv_duration",
        "wv_correct",
        "wv_playing",
        "wv_phase",
        "wv_round_id"
    ]

    for key in keys:
        if key in st.session_state:
            del st.session_state[key]

    st.session_state.wv_level = 1
    st.session_state.wv_phase = "ready"
    st.session_state.wv_playing = False
    st.session_state.wv_student_id = str(student_id)


# ---------------- GAME START ----------------

def start_round():
    level = st.session_state.wv_level

    count, timer = get_level_settings(level)
    sequence = create_sequence(count)

    st.session_state.wv_sequence = sequence
    st.session_state.wv_words = count
    st.session_state.wv_timer = timer
    st.session_state.wv_phase = "memorize"
    st.session_state.wv_started = time.time()
    st.session_state.wv_result = None
    st.session_state.wv_answers = []
    st.session_state.wv_playing = True
    st.session_state.wv_round_id = (
        st.session_state.get("wv_round_id", 0) + 1
    )


# ---------------- MEMORIZATION PHASE ----------------

def memorization_phase():
    sequence = st.session_state.wv_sequence
    timer = st.session_state.wv_timer

    st.markdown("### 🧠 Memorize the sequence")
    st.info("Words યાદ રાખો. શબ્દોનો ક્રમ પણ યાદ રાખવો.")

    word_count = len(sequence)

    # Display words
    cols = st.columns(2)

    for i, word in enumerate(sequence):
        with cols[i % 2]:
            st.markdown(
                f"""
                <div class="wv-card">
                    <div class="wv-small">WORD {i + 1}</div>
                    <div class="wv-word">{word}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.write("")

    # Countdown
    timer_box = st.empty()
    progress_box = st.progress(0)

    start = time.time()
    deadline = start + timer

    while True:
        remaining = deadline - time.time()

        if remaining <= 0:
            break

        timer_box.markdown(
            f"""
            <div class="wv-card" style="text-align:center">
                <div class="wv-small">MEMORIZATION TIME</div>
                <div style="font-size:46px;font-weight:900;color:#22D3EE">
                    {remaining:.1f}s
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        progress_box.progress(
            max(0.0, min(1.0, (timer - remaining) / timer))
        )

        time.sleep(0.1)

    timer_box.markdown(
        """
        <div class="wv-card" style="text-align:center">
            <div style="font-size:28px;color:#5EEAD4;font-weight:900">
                MEMORY LOCKED 🔐
            </div>
            <div class="wv-small">Now recall the words in order.</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    progress_box.progress(1.0)

    # Hide sequence after countdown
    st.session_state.wv_phase = "recall"
    st.rerun()


# ---------------- RECALL PHASE ----------------

def recall_phase():
    sequence = st.session_state.wv_sequence
    count = len(sequence)

    st.markdown("### 🔐 Recall the words")
    st.write("સાચા ક્રમમાં બધા શબ્દો લખો.")

    st.markdown(
        f"""
        <div class="wv-card">
            <div class="wv-small">WORDS TO RECALL</div>
            <div class="wv-highlight">{count}</div>
            <div class="wv-small">Sequence order matters</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Unique form key per level/session
    round_id = st.session_state.get("wv_round_id", 1)

    with st.form(key=f"wv_recall_form_{round_id}"):
        answers = []

        for i in range(count):
            answer = st.text_input(
                f"Word {i + 1}",
                key=f"wv_input_{round_id}_{i}",
                placeholder="Enter remembered word..."
            )
            answers.append(answer)

        submitted = st.form_submit_button(
            "🔓 SUBMIT RECALL",
            use_container_width=True
        )

    if submitted:
        finish_round(answers)


# ---------------- RESULT CALCULATION ----------------

def finish_round(answers):
    sequence = st.session_state.wv_sequence
    level = st.session_state.wv_level
    student_id = st.session_state.wv_student_id

    count = len(sequence)

    normalized_answers = [
        str(answer).strip().upper() for answer in answers
    ]

    # Exact word in exact position
    correct_positions = sum(
        1 for i in range(count)
        if normalized_answers[i] == sequence[i]
    )

    # Word recall independent of position
    recalled_words = sum(
        1 for answer in normalized_answers
        if answer in sequence
    )

    accuracy = (correct_positions / count) * 100 if count else 0

    score = correct_positions * 100

    # XP rewards
    xp = correct_positions * 10
    xp += int(accuracy // 10)

    if correct_positions == count:
        xp += 50  # Perfect sequence bonus

    duration = time.time() - st.session_state.wv_started

    save_result(
        student_id=student_id,
        level=level,
        word_count=count,
        correct_words=correct_positions,
        accuracy=accuracy,
        score=score,
        xp=xp,
        duration=duration
    )

    st.session_state.wv_result = {
        "sequence": sequence,
        "answers": normalized_answers,
        "correct_positions": correct_positions,
        "recalled_words": recalled_words,
        "count": count,
        "accuracy": accuracy,
        "score": score,
        "xp": xp,
        "duration": duration,
        "perfect": correct_positions == count
    }

    st.session_state.wv_phase = "result"
    st.session_state.wv_playing = False


# ---------------- RESULT SCREEN ----------------

def result_phase():
    result = st.session_state.wv_result
    level = st.session_state.wv_level

    st.markdown("## 🏆 Memory Report")

    if result["perfect"]:
        st.success("PERFECT RECALL! બધા શબ્દો સાચા ક્રમમાં!")
    elif result["accuracy"] >= 70:
        st.success("Great performance! તારી sequence memory સારી રહી.")
    elif result["accuracy"] >= 40:
        st.info("Good effort! Practice સાથે વધુ સુધારો થઈ શકે.")
    else:
        st.warning("Challenge complete. ફરી practice કરી શકીશ.")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Sequence Accuracy",
        f"{result['accuracy']:.0f}%"
    )

    c2.metric(
        "Correct Positions",
        f"{result['correct_positions']}/{result['count']}"
    )

    c3.metric(
        "XP Earned",
        f"+{result['xp']}"
    )

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Words Recalled",
        f"{result['recalled_words']}/{result['count']}"
    )

    c5.metric(
        "Score",
        result["score"]
    )

    c6.metric(
        "Duration",
        f"{result['duration']:.1f}s"
    )

    st.markdown("### 🔍 Sequence Analysis")

    for i, word in enumerate(result["sequence"]):
        answer = result["answers"][i] if i < len(result["answers"]) else ""

        is_correct = answer == word

        st.markdown(
            f"""
            <div class="wv-card">
                <div class="wv-small">POSITION {i + 1}</div>
                <div class="wv-word">{word}</div>
                <div style="text-align:center;color:{'#5EEAD4' if is_correct else '#FFB86C'}">
                    Your answer: {answer if answer else 'EMPTY'}
                    {' ✓' if is_correct else ' ✗'}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("### 📈 Level Progress")

    if result["perfect"]:
        st.success("Perfect sequence! Level bonus unlocked.")
        next_level = level + 1
    else:
        st.info("આ level ફરી practice કરી શકાય છે.")
        next_level = level

    st.markdown(
        f"""
        <div class="wv-card">
            <div class="wv-small">CURRENT RANK</div>
            <div class="wv-highlight">{get_rank(level)}</div>
            <div class="wv-small">Level {level}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔁 Retry Level", use_container_width=True):
            start_round()
            st.rerun()

    with col2:
        if st.button("🚀 Next Level", use_container_width=True):
            st.session_state.wv_level = next_level
            start_round()
            st.rerun()

    if st.button("🏠 Mind Power Home", use_container_width=True):
        st.session_state.wv_phase = "ready"
        st.session_state.wv_result = None
        st.rerun()


# ---------------- HISTORY ----------------

def history_phase(student_id):
    st.markdown("## 📊 Memory History")

    rows = get_history(student_id)

    if not rows:
        st.info("હજી કોઈ Word Vault session save થયેલ નથી.")
        return

    total_games = len(rows)
    best_accuracy = max(row[3] for row in rows)
    total_xp = sum(row[5] for row in rows)
    highest_level = max(row[0] for row in rows)

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Sessions", total_games)
    c2.metric("Best Accuracy", f"{best_accuracy:.0f}%")
    c3.metric("Highest Level", highest_level)

    st.metric("Total XP", total_xp)

    st.markdown("### Recent Sessions")

    for row in rows[:20]:
        level, words, correct, accuracy, score, xp, duration, played_at = row

        with st.expander(
            f"Level {level} • {accuracy:.0f}% • {played_at}"
        ):
            st.write(f"Words: {words}")
            st.write(f"Correct positions: {correct}/{words}")
            st.write(f"Score: {score}")
            st.write(f"XP: {xp}")
            st.write(f"Duration: {duration:.1f} sec")


# ---------------- MAIN MODULE ----------------

def render_word_vault(st_module=None, student_id="guest"):
    """
    Call from another Streamlit module:

        from word_vault import render_word_vault
        render_word_vault(st, student_id=user["id"])

    Or run this file directly:
        streamlit run word_vault.py
    """

    init_db()
    inject_style()
    header()

    if "wv_student_id" not in st.session_state:
        st.session_state.wv_student_id = str(student_id)

    # New student/session protection
    if str(st.session_state.wv_student_id) != str(student_id):
        reset_game(student_id)

    if "wv_level" not in st.session_state:
        st.session_state.wv_level = 1

    if "wv_phase" not in st.session_state:
        st.session_state.wv_phase = "ready"

    if "wv_playing" not in st.session_state:
        st.session_state.wv_playing = False

    if "wv_result" not in st.session_state:
        st.session_state.wv_result = None

    count, timer = get_level_settings(st.session_state.wv_level)
    level = st.session_state.wv_level

    # Top information
    c1, c2, c3 = st.columns(3)

    c1.metric("LEVEL", level)
    c2.metric("WORDS", count)
    c3.metric("TIME", f"{timer}s")

    st.markdown(
        f"""
        <div class="wv-card">
            <div class="wv-small">CURRENT RANK</div>
            <div class="wv-highlight">{get_rank(level)}</div>
            <div class="wv-small">
                Memorization: {timer} seconds • Word count: {count}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    tab1, tab2 = st.tabs(["🧠 PLAY", "📊 HISTORY"])

    with tab1:

        phase = st.session_state.wv_phase

        if phase == "ready":
            st.markdown("## Ready for your challenge?")

            st.write("""
            1. બધા words ધ્યાનથી જુઓ.
            2. 10 seconds અથવા level પ્રમાણે સમય મળશે.
            3. Words hide થયા પછી સાચા sequenceમાં લખો.
            4. Result, score અને XP મેળવો.
            """)

            st.markdown(
                """
                <div class="wv-card">
                    <div class="wv-word">MEMORIZE → RECALL → MASTER</div>
                </div>
                """,
                unsafe_allow_html=True
            )

            if st.button(
                "🚀 START MEMORY MISSION",
                use_container_width=True
            ):
                start_round()
                st.rerun()

        elif phase == "memorize":
            memorization_phase()

        elif phase == "recall":
            recall_phase()

        elif phase == "result":
            result_phase()

    with tab2:
        history_phase(student_id)


# ==========================================================
# STANDALONE MODE
# ==========================================================

if __name__ == "__main__":
    st.set_page_config(
        page_title="Word Vault | AB SCHOOL LOOP AI",
        page_icon="🧠",
        layout="wide"
    )

    render_word_vault(st, student_id="demo_student")
