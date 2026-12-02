# MIND POWER GAMING
# Run: pip install streamlit numpy
# Then: streamlit run mind_power.py

import streamlit as st
import sqlite3
import hashlib
import secrets
import random
import time
import json
import csv
import io
from datetime import datetime
import numpy as np

st.set_page_config(page_title="MIND POWER GAMING", page_icon="🧠", layout="wide")

DB_FILE = "mind_power.db"
GAMES = [
    "WORD MEMORY GAME",
    "COLOUR STRATEGY GAME",
    "3D BRAIN ROTATOR",
    "DETECTIVE MIND",
    "MATH NINJA",
]

# ------------------------- DATABASE & LOGIN -------------------------

def db():
    con = sqlite3.connect(DB_FILE, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS students (
            username TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            game TEXT NOT NULL,
            score INTEGER NOT NULL,
            correct INTEGER NOT NULL,
            total INTEGER NOT NULL,
            accuracy REAL NOT NULL,
            level_reached INTEGER NOT NULL,
            details TEXT,
            played_at TEXT NOT NULL,
            FOREIGN KEY(username) REFERENCES students(username)
        )""")

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 150000).hex()

def register_student(full_name, username, password):
    salt = secrets.token_hex(16)
    try:
        with db() as con:
            con.execute(
                "INSERT INTO students VALUES (?, ?, ?, ?, ?)",
                (username.strip().lower(), full_name.strip(), salt,
                 hash_password(password, salt), datetime.now().isoformat(timespec="seconds"))
            )
        return True, "Account successfully created. Please login."
    except sqlite3.IntegrityError:
        return False, "This Login ID is already registered. Please choose another."

def verify_login(username, password):
    with db() as con:
        row = con.execute("SELECT * FROM students WHERE username=?",
                          (username.strip().lower(),)).fetchone()
    if not row:
        return None
    if secrets.compare_digest(hash_password(password, row["salt"]), row["password_hash"]):
        return {"username": row["username"], "full_name": row["full_name"]}
    return None

def save_result(game, score, correct, total, level, details=None):
    accuracy = round((correct / total) * 100, 1) if total else 0.0
    with db() as con:
        con.execute("""INSERT INTO results
            (username, game, score, correct, total, accuracy, level_reached, details, played_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (st.session_state.user["username"], game, int(score), int(correct), int(total),
             accuracy, int(level), json.dumps(details or {}, ensure_ascii=False),
             datetime.now().isoformat(timespec="seconds")))
    return accuracy

def get_results(username):
    with db() as con:
        return con.execute(
            "SELECT * FROM results WHERE username=? ORDER BY played_at DESC",
            (username,)
        ).fetchall()

init_db()

# ------------------------- PAGE STYLE -------------------------

# Visual styling uses native Streamlit components only (no HTML/CSS/JavaScript).

# ------------------------- COMMON HELPERS -------------------------

def header():
    st.markdown("# 🧠 MIND POWER GAMING")
    st.caption("TRAIN YOUR BRAIN • IMPROVE YOUR MEMORY • CHALLENGE YOURSELF")

def record_and_finish(game, score, correct, total, level, details=None):
    saved_key = "saved_" + game
    if not st.session_state.get(saved_key, False):
        accuracy = save_result(game, score, correct, total, level, details)
        st.session_state[saved_key] = True
    else:
        accuracy = round((correct / total) * 100, 1) if total else 0.0
    st.success(f"Game completed! Your accuracy: {accuracy}%")
    st.metric("Your score", score)
    st.info("તમારો પરિણામ તમારા Student Report માં સાચવવામાં આવ્યો છે.")
    if st.button("🏠 Back to Dashboard", key=f"back_{game}"):
        reset_game_states()
        st.session_state.page = "dashboard"
        st.rerun()

def reset_game_states():
    for key in list(st.session_state.keys()):
        if key.startswith(("wm_", "cs_", "br_", "dm_", "mn_", "saved_")):
            del st.session_state[key]

def option_grid(options, key_prefix, columns=2):
    cols = st.columns(columns)
    chosen = None
    for i, option in enumerate(options):
        with cols[i % columns]:
            if st.button(str(option), key=f"{key_prefix}_{i}"):
                chosen = i
    return chosen

# ------------------------- WORD MEMORY GAME -------------------------

WORD_BANK = [
    "APPLE","RIVER","PLANET","WINDOW","GUITAR","ORANGE","MIRROR","BRIDGE",
    "FLOWER","ROCKET","CASTLE","POCKET","CANDLE","FOREST","LADDER","BOTTLE",
    "MARKET","SILVER","TIGER","CLOUD","ANCHOR","CAMERA","PUZZLE","LANTERN",
    "ISLAND","COMPASS","THUNDER","DIAMOND","JOURNEY","LIBRARY","ELEPHANT",
    "MOUNTAIN","KEYBOARD","WATERFALL","NOTEBOOK","BUTTERFLY"
]

def word_memory_game():
    st.subheader("🧠 WORD MEMORY GAME")
    st.write("શબ્દો 10 સેકન્ડ યાદ રાખો. પછી તે ગાયબ થશે. શબ્દો એ જ ક્રમમાં લખો.")
    if "wm_level" not in st.session_state:
        st.session_state.wm_level = 1
        st.session_state.wm_score = 0
        st.session_state.wm_correct = 0
        st.session_state.wm_total = 0
        st.session_state.wm_phase = "ready"

    level = st.session_state.wm_level
    count = min(5 + (level - 1), 12)
    st.progress(min((level-1)/15, 1.0), text=f"Level {level} • યાદ રાખવાના શબ્દો: {count}")
    st.metric("Score", st.session_state.wm_score)

    if st.session_state.wm_phase == "ready":
        st.info(f"Level {level}: {count} શબ્દો 10 સેકન્ડ માટે બતાવવામાં આવશે.")
        if st.button("▶️ Start Memory Test", key="wm_start"):
            st.session_state.wm_words = random.sample(WORD_BANK, count)
            st.session_state.wm_phase = "show"
            st.rerun()

    elif st.session_state.wm_phase == "show":
        st.markdown("### યાદ રાખો!")
        st.markdown(" • ".join(f"**{w}**" for w in st.session_state.wm_words))
        timer = st.empty()
        for remaining in range(10, 0, -1):
            timer.warning(f"⏳ {remaining} seconds remaining")
            time.sleep(1)
        timer.empty()
        st.session_state.wm_phase = "answer"
        st.rerun()

    elif st.session_state.wm_phase == "answer":
        st.success("શબ્દો ગાયબ થઈ ગયા છે. હવે એ જ ક્રમમાં લખો.")
        with st.form("wm_answer_form"):
            answers = []
            cols = st.columns(2)
            for i in range(len(st.session_state.wm_words)):
                with cols[i % 2]:
                    answers.append(st.text_input(f"Word {i+1}", key=f"wm_input_{level}_{i}").strip().upper())
            submitted = st.form_submit_button("Submit Answers")
        if submitted:
            target = st.session_state.wm_words
            correct_positions = sum(1 for a, b in zip(answers, target) if a == b)
            perfect = correct_positions == len(target)
            st.session_state.wm_total += len(target)
            st.session_state.wm_correct += correct_positions
            gained = correct_positions * 5
            st.session_state.wm_score += gained
            st.session_state.wm_last = (correct_positions, len(target), gained, perfect)
            st.session_state.wm_phase = "result"
            st.rerun()

    elif st.session_state.wm_phase == "result":
        c, t, gained, perfect = st.session_state.wm_last
        st.metric("Correct positions", f"{c}/{t}")
        st.write(f"આ રાઉન્ડના પોઈન્ટ: **{gained}**")
        if perfect:
            st.success("Excellent! સંપૂર્ણ ક્રમ સાચો છે.")
        else:
            st.info("સાચો ક્રમ: " + " → ".join(st.session_state.wm_words))
        a, b = st.columns(2)
        with a:
            if st.button("➡️ Next Level", key="wm_next"):
                st.session_state.wm_level += 1
                st.session_state.wm_phase = "ready"
                st.rerun()
        with b:
            if st.button("🏁 Finish & Save", key="wm_finish"):
                record_and_finish("WORD MEMORY GAME", st.session_state.wm_score,
                                  st.session_state.wm_correct, st.session_state.wm_total,
                                  st.session_state.wm_level)

# ------------------------- COLOUR STRATEGY GAME -------------------------

COLOR_MAP = {
    "RED": "#ff3333", "BLUE": "#258cff", "GREEN": "#20d878",
    "YELLOW": "#ffe34d", "PURPLE": "#bd68ff", "ORANGE": "#ff982e"
}

def colour_game():
    st.subheader("🎨 COLOUR STRATEGY GAME")
    st.write("શબ્દ શું કહે છે તે નહીં, પરંતુ શબ્દ કયા રંગમાં લખાયેલો છે તે પસંદ કરો.")
    if "cs_started" not in st.session_state:
        st.session_state.cs_started = False
        st.session_state.cs_q = 0
        st.session_state.cs_score = 0
        st.session_state.cs_correct = 0
        st.session_state.cs_answers = []
        st.session_state.cs_end = False

    if not st.session_state.cs_started:
        st.info("કુલ 10 પ્રશ્નો • કુલ સમય 20 સેકન્ડ • દરેક સાચા જવાબના 10 પોઈન્ટ.")
        if st.button("▶️ Start Colour Quiz", key="cs_start"):
            st.session_state.cs_started = True
            st.session_state.cs_deadline = time.time() + 20
            st.session_state.cs_q = 0
            st.session_state.cs_score = 0
            st.session_state.cs_correct = 0
            st.session_state.cs_answers = []
            st.session_state.cs_end = False
            st.rerun()
        return

    remaining = max(0, int(st.session_state.cs_deadline - time.time()))
    st.progress(st.session_state.cs_q / 10, text=f"Question {min(st.session_state.cs_q+1,10)} of 10")
    st.metric("⏱️ Time remaining (updates after each action)", f"{remaining} sec")
    st.metric("Score", st.session_state.cs_score)

    if remaining <= 0 or st.session_state.cs_q >= 10:
        st.session_state.cs_end = True

    if st.session_state.cs_end:
        st.success("Colour Strategy Quiz પૂર્ણ થયું!")
        record_and_finish("COLOUR STRATEGY GAME", st.session_state.cs_score,
                          st.session_state.cs_correct, 10, 1,
                          {"answers": st.session_state.cs_answers})
        return

    if "cs_current" not in st.session_state or st.session_state.cs_current is None:
        word = random.choice(list(COLOR_MAP.keys()))
        ink = random.choice(list(COLOR_MAP.keys()))
        while ink == word:
            ink = random.choice(list(COLOR_MAP.keys()))
        st.session_state.cs_current = (word, ink)

    word, ink = st.session_state.cs_current
    st.markdown("### આ શબ્દ કયા રંગમાં લખાયો છે?")
    colour_names = {"RED":"red", "BLUE":"blue", "GREEN":"green", "YELLOW":"orange", "PURPLE":"violet", "ORANGE":"orange"}
    st.markdown(f"# :{colour_names[ink]}[{word}]")
    st.write("લખાણના રંગનો જવાબ પસંદ કરો:")
    choice = option_grid(list(COLOR_MAP.keys()), f"cs_{st.session_state.cs_q}", 3)
    if choice is not None:
        selected = list(COLOR_MAP.keys())[choice]
        is_correct = selected == ink
        if is_correct:
            st.session_state.cs_score += 10
            st.session_state.cs_correct += 1
        st.session_state.cs_answers.append({"question": word, "ink": ink,
                                             "selected": selected, "correct": is_correct})
        st.session_state.cs_q += 1
        st.session_state.cs_current = None
        if st.session_state.cs_q >= 10 or time.time() >= st.session_state.cs_deadline:
            st.session_state.cs_end = True
        st.rerun()

# ------------------------- 3D BRAIN ROTATOR -------------------------

SHAPES = [
    np.array([[1,0,0],[1,1,1],[0,0,1]]),
    np.array([[1,1,0],[0,1,0],[0,1,1]]),
    np.array([[1,0,1],[1,1,1],[0,1,0]]),
    np.array([[1,1,1],[1,0,0],[1,1,0]]),
    np.array([[0,1,0],[1,1,1],[1,0,1]]),
    np.array([[1,0,0],[1,1,0],[1,1,1]]),
    np.array([[1,1,0],[1,0,1],[0,1,1]]),
    np.array([[0,1,1],[1,1,0],[1,0,0]])
]

def rotate_matrix(matrix, angle):
    return np.rot90(matrix, k=-(angle // 90))

def draw_matrix(matrix, title):
    st.markdown(f"**{title}**")
    st.dataframe(matrix, hide_index=True, use_container_width=True)

def brain_rotator():
    st.subheader("🧊 3D BRAIN ROTATOR")
    st.write("Reference pattern ને જુઓ અને યોગ્ય રીતે ફેરવાયેલો pattern પસંદ કરો.")
    if "br_level" not in st.session_state:
        st.session_state.br_level = 1
        st.session_state.br_score = 0
        st.session_state.br_correct = 0
        st.session_state.br_total = 0
        st.session_state.br_done = False

    level = st.session_state.br_level
    st.progress((level-1)/15, text=f"Level {level}/15")
    st.metric("Score", st.session_state.br_score)

    if level > 15:
        record_and_finish("3D BRAIN ROTATOR", st.session_state.br_score,
                          st.session_state.br_correct, st.session_state.br_total, 15)
        return

    if "br_puzzle" not in st.session_state:
        base = random.choice(SHAPES).copy()
        angles = [90, 180, 270]
        target_angle = random.choice(angles)
        correct_matrix = rotate_matrix(base, target_angle)
        options = [correct_matrix.copy()]
        while len(options) < 4:
            candidate = rotate_matrix(base, random.choice([0,90,180,270]))
            if not any(np.array_equal(candidate, old) for old in options):
                options.append(candidate.copy())
        # If symmetry reduces unique rotations, use flips as extra distractors.
        while len(options) < 4:
            candidate = np.fliplr(rotate_matrix(base, random.choice([0,90,180,270])))
            if not any(np.array_equal(candidate, old) for old in options):
                options.append(candidate.copy())
        random.shuffle(options)
        correct_index = next(i for i, m in enumerate(options) if np.array_equal(m, correct_matrix))
        st.session_state.br_puzzle = {
            "base": base, "angle": target_angle, "options": options,
            "correct": correct_index
        }

    puzzle = st.session_state.br_puzzle
    left, right = st.columns(2)
    with left:
        draw_matrix(puzzle["base"], "REFERENCE SHAPE")
    with right:
        st.info(f"કયો વિકલ્પ {puzzle['angle']}° clockwise rotation છે?")
    cols = st.columns(4)
    selected = None
    for i, matrix in enumerate(puzzle["options"]):
        with cols[i]:
            st.markdown(f"**Option {chr(65+i)}**")
            st.dataframe(matrix, hide_index=True, use_container_width=True)
            if st.button(f"Choose {chr(65+i)}", key=f"br_choose_{level}_{i}"):
                selected = i
    if selected is not None:
        st.session_state.br_total += 1
        if selected == puzzle["correct"]:
            st.session_state.br_correct += 1
            st.session_state.br_score += 20
            st.success("સાચો જવાબ! +20 points")
        else:
            st.error("ખોટો જવાબ. આગળના પ્રશ્નમાં ફરી પ્રયાસ કરો.")
        st.session_state.br_puzzle = None
        if level == 15:
            st.session_state.br_level = 16
        else:
            st.session_state.br_level += 1
        st.rerun()
    if st.button("🔄 Restart Game", key="br_restart"):
        for k in ["br_level","br_score","br_correct","br_total","br_puzzle"]:
            st.session_state.pop(k, None)
        st.rerun()

# ------------------------- DETECTIVE MIND: 20 CASES -------------------------

CASES = [
("The Missing Trophy","The school trophy disappeared just before assembly. The trophy room was locked from inside. Three people were nearby.",
 ["The cleaner had a wet mop and was cleaning the corridor.","The coach said he was in the library, but the library register shows no entry.","A student had glitter on their hands; the trophy stand also had fresh glitter.","The window was dusty and had no fresh marks."],
 ["The cleaner","The coach","The student with glitter","A visitor"],2,"easy",
 "The glitter on the student's hands matches the fresh glitter on the trophy stand."),
("The Silent Alarm","A shop alarm rang at midnight, but nothing was stolen. The owner found the back door open.",
 ["There was rain outside and the floor near the back door was completely dry.","The alarm battery was removed before the alarm rang.","A neighbour heard a delivery van at 11:50 PM.","The front shutter was still locked."],
 ["A real burglar","The owner staged it","A delivery driver accidentally triggered it","A power failure"],1,"easy",
 "The removed battery and dry floor suggest the alarm story was staged."),
("The Broken Window","A classroom window broke during lunch. Four students gave statements.",
 ["A ball was found inside the room.","One student said the ball was outside all lunch.","Dust on the inside sill was undisturbed.","A football team was practising in the courtyard."],
 ["The football team","A student threw a ball from inside","A storm broke it","The cleaner"],0,"easy",
 "The ball and courtyard practice point to an accidental football hit."),
("The Library Note","A rare book was moved from its shelf. A note was left behind.",
 ["The note was written with a blue pen.","Only the librarian uses the blue inventory pen.","The librarian's desk log shows the book was checked out.","The shelf label was changed last week."],
 ["The librarian moved it for inventory","A visitor stole it","A student hid it","The book vanished"],0,"easy",
 "The desk log confirms the librarian checked it out for inventory."),
("The Garden Footprints","Fresh footprints crossed a wet garden after a school event.",
 ["The prints start at the gate and end at the tool shed.","The shed key was signed out by the gardener.","No prints lead away from the shed.","A flower pot was moved beside the shed."],
 ["The gardener moved the pot","A guest stole flowers","A dog ran through","The principal"],0,"easy",
 "The gardener had the key and the tracks lead directly to the shed."),
("The Clock Mystery","The office clock was 20 minutes slow during an important meeting.",
 ["The clock stopped when its battery became loose.","The wall socket clock showed the correct time.","A student had replaced the battery yesterday.","The clock restarted after being tapped."],
 ["The clock battery was loose","The meeting started early","The wall clock was stolen","The principal changed it"],0,"easy",
 "The loose battery explains why the clock stopped and lost time."),
("The Vanishing Lunch","A lunchbox disappeared from the staff room.",
 ["A food wrapper was found in the recycling bin.","The lunchbox owner's name was on the wrapper.","The room camera shows nobody entered after lunch began.","The owner had moved tables."],
 ["A colleague stole it","The owner ate lunch and forgot","A visitor took it","The camera failed"],1,"easy",
 "The named wrapper and camera evidence show the owner had eaten it."),
("The Wet Painting","A painting in the art room was wet though no one admitted touching it.",
 ["A water cup was knocked over beside the painting.","The paint is water-soluble.","The window was closed and the roof was dry.","A brush was lying in the spill."],
 ["Rain came through the roof","A student splashed water while painting","A pipe burst","The painting was washed"],1,"easy",
 "The spilled water cup and brush are the direct evidence."),
("The Missing Key","The science lab key went missing during a practical lesson.",
 ["The key was last seen beside the attendance register.","The register was carried to the office.","The office clerk found a key inside the register.","No lock was damaged."],
 ["A thief broke in","The key travelled inside the register","A student copied the key","The key was never missing"],1,"easy",
 "The key was found inside the register that was taken to the office."),
("The Strange Footsteps","Footsteps were heard on the roof at night.",
 ["The roof inspection found tiny muddy paw prints.","A nearby tree touches the roof edge.","A cat was seen near the tree.","The roof door was locked."],
 ["A burglar","A cat climbed from the tree","A teacher walked there","A machine made the sound"],1,"easy",
 "The paw prints and tree provide a clear route for the cat."),
("The Switched Labels","Two science jars had their labels switched.",
 ["Both labels were wet with glue.","One jar contained salt crystals, the other sugar.","The lab assistant had prepared both jars.","The assistant's notebook lists the correct positions."],
 ["The assistant accidentally swapped labels","A student drank the contents","The jars changed naturally","A visitor entered"],0,"medium",
 "The preparation notes and wet glue point to an accidental label swap."),
("The Last Train Ticket","A ticket disappeared from a desk before a trip.",
 ["A ticket-shaped paper cut-out was in the waste bin.","The real ticket was still in the owner's bag.","The desk drawer was locked.","A friend had made a paper model for a game."],
 ["A thief took the ticket","The ticket was mistaken for the paper model","The owner lost it outdoors","The train company cancelled it"],1,"medium",
 "The real ticket remained in the bag; only the paper model was discarded."),
("The Frozen Fountain","The garden fountain stopped working overnight.",
 ["The pump switch was on.","The water filter was packed with fallen leaves.","There was no power outage.","A gardener had trimmed the nearby trees."],
 ["The pump was stolen","Leaves blocked the filter","The fountain froze","Someone unplugged it"],1,"medium",
 "The blocked filter explains why the running pump could not circulate water."),
("The Duplicate Drawing","A design drawing appeared twice in a competition folder.",
 ["Both copies have the same tiny pencil mark.","The scanner creates exact copies.","The folder log shows one scan session.","Two students submitted similar ideas."],
 ["One drawing was scanned twice","Two students copied each other","A judge duplicated it","The original was replaced"],0,"medium",
 "The identical mark and single scan session show it was duplicated digitally."),
("The Empty Aquarium","The aquarium was empty in the morning, but there was no broken glass.",
 ["The drain tap was open.","The floor was wet only near the tank stand.","The fish net was dry.","The aquarium had been cleaned the previous evening."],
 ["Fish jumped out","The tank drained through its open tap","A cat took the fish","The glass evaporated"],1,"medium",
 "An open drain tap explains the missing water without broken glass."),
("The Puzzle Contest","A puzzle answer was known before the contest began.",
 ["The answer sheet was printed the night before.","The printer history shows one extra copy.","The extra copy was in the organiser's folder.","Contestants entered after the doors opened."],
 ["A contestant guessed it","The organiser had an extra printout","The puzzle was too easy","A judge announced it"],1,"hard",
 "The extra copy in the organiser's folder is the strongest evidence."),
("The Museum Shadow","A shadow was seen moving in a closed museum gallery.",
 ["The motion sensor log shows no door opening.","A rotating display light was switched on.","The shadow moved in a regular circle.","The windows were covered."],
 ["A thief was hiding","A rotating display light made the shadow","A guard walked through","A window reflection"],1,"hard",
 "The regular circular motion matches the rotating display light."),
("The Code on the Board","A secret code appeared on a classroom board.",
 ["The symbols match the first letters of the timetable subjects.","The timetable was pinned beside the board.","The writing was made with the teacher's marker.","No one entered after class."],
 ["A random prank","A timetable-based reminder","A secret password from outside","A cleaning note"],1,"hard",
 "The symbols correspond to the timetable's subject initials."),
("The Disappearing Model","A model bridge disappeared from the exhibition table.",
 ["The table cloth has a rectangular dust-free outline.","A storage box has the same rectangular shape.","The caretaker signed out the storage box.","The exit camera shows no large object leaving."],
 ["A visitor stole it","The caretaker stored it in the box","The model collapsed","A student hid it outside"],1,"hard",
 "The matching outline and signed-out box show it was stored safely."),
("The Final Riddle","A locked drawer opened without damage, and a note was inside.",
 ["The drawer uses a four-digit code.","The note says 'use the year the club began'.","The club record shows it began in 2018.","The code log shows 2018 was entered once."],
 ["A lock was forced","The club's founding year was the code","The drawer was already open","A duplicate key was used"],1,"hard",
 "The note, club record and code log all point to 2018.")
]

def detective_game():
    st.subheader("🕵️ DETECTIVE MIND")
    st.write("દરેક કેસની વાર્તા અને Clues વાંચો. પુરાવાના આધારે સાચો જવાબ પસંદ કરો.")
    if "dm_index" not in st.session_state:
        st.session_state.dm_index = 0
        st.session_state.dm_score = 0
        st.session_state.dm_correct = 0
        st.session_state.dm_solved = []
        st.session_state.dm_hint_used = []
        st.session_state.dm_answered = False
        st.session_state.dm_total = 20

    idx = st.session_state.dm_index
    if idx >= len(CASES):
        st.markdown("### 🏆 Detective Performance Report")
        st.metric("Solved cases", f"{st.session_state.dm_correct}/20")
        st.metric("Total score", st.session_state.dm_score)
        record_and_finish("DETECTIVE MIND", st.session_state.dm_score,
                          st.session_state.dm_correct, 20, 20,
                          {"solved_cases": st.session_state.dm_solved,
                           "hints_used": st.session_state.dm_hint_used})
        return

    case = CASES[idx]
    title, story, clues, answers, correct, difficulty, hint = case
    st.progress(idx/20, text=f"Case {idx+1}/20 • {difficulty.upper()}")
    a,b,c = st.columns(3)
    a.metric("Score", st.session_state.dm_score)
    b.metric("Solved", st.session_state.dm_correct)
    c.metric("Remaining", 20-idx)
    with st.container(border=True):
        st.markdown(f"### CASE {idx+1}: {title}")
        st.write(story)
    st.markdown("#### 🔎 Investigation Clues")
    for n, clue in enumerate(clues, 1):
        with st.expander(f"Clue {n}"):
            st.write(clue)

    hint_key = f"dm_hint_{idx}"
    if idx not in st.session_state.dm_hint_used:
        if st.button("💡 Show Hint (−5 points)", key=hint_key):
            st.session_state.dm_hint_used.append(idx)
            st.session_state.dm_score = max(0, st.session_state.dm_score - 5)
            st.info(hint)
    else:
        st.info(hint)

    if not st.session_state.dm_answered:
        choice = st.radio("તમારો આરોપી / સાચો જવાબ પસંદ કરો:", answers,
                          key=f"dm_answer_{idx}")
        if st.button("🔐 Solve Case", key=f"dm_solve_{idx}"):
            selected = answers.index(choice)
            if selected == correct:
                st.session_state.dm_score += 25
                st.session_state.dm_correct += 1
                st.success("સાચું! Case solved. +25 points")
            else:
                st.error(f"ખોટો જવાબ. સાચો જવાબ: {answers[correct]}")
            st.session_state.dm_solved.append({"case": title, "correct": selected == correct})
            st.session_state.dm_answered = True
            st.rerun()
    else:
        if st.button("➡️ Next Mystery Case", key=f"dm_next_{idx}"):
            st.session_state.dm_index += 1
            st.session_state.dm_answered = False
            st.rerun()

# ------------------------- MATH NINJA -------------------------

def make_math_question(level):
    operations = ["+", "-"]
    if level >= 3:
        operations.append("*")
    if level >= 6:
        operations.append("/")
    op = random.choice(operations)
    max_num = min(10 + level * 4, 150)
    a = random.randint(2, max_num)
    b = random.randint(2, max_num)
    if op == "+":
        answer = a+b
    elif op == "-":
        if b > a:
            a,b = b,a
        answer = a-b
    elif op == "*":
        a = random.randint(2, min(20, level+4))
        b = random.randint(2, min(15, level+3))
        answer = a*b
    else:
        answer = random.randint(2, max(3, min(20, level+4)))
        b = random.randint(2, max(3, min(15, level+3)))
        a = answer*b
    return f"{a} {op} {b} = ?", answer

def math_ninja():
    st.subheader("🥷 MATH NINJA")
    st.write("દરેક પ્રશ્ન માટે 15 સેકન્ડ. સાચા જવાબે 10 પોઈન્ટ અને સતત સાચા જવાબે Combo Bonus.")
    if "mn_level" not in st.session_state:
        st.session_state.mn_level = 1
        st.session_state.mn_score = 0
        st.session_state.mn_correct = 0
        st.session_state.mn_total = 0
        st.session_state.mn_combo = 0
        st.session_state.mn_question = None
        st.session_state.mn_done = False

    level = st.session_state.mn_level
    if level > 30 or st.session_state.mn_done:
        st.markdown("### 🏆 MATH NINJA PERFORMANCE")
        st.metric("Final Score", st.session_state.mn_score)
        st.metric("Accuracy", f"{round(st.session_state.mn_correct/max(1,st.session_state.mn_total)*100,1)}%")
        record_and_finish("MATH NINJA", st.session_state.mn_score,
                          st.session_state.mn_correct, st.session_state.mn_total, 30)
        return

    st.progress((level-1)/30, text=f"Level {level}/30")
    a,b,c = st.columns(3)
    a.metric("Score", st.session_state.mn_score)
    b.metric("Combo", st.session_state.mn_combo)
    c.metric("Correct", st.session_state.mn_correct)

    if st.session_state.mn_question is None:
        q, answer = make_math_question(level)
        st.session_state.mn_question = {"text": q, "answer": answer,
                                        "options": None, "deadline": time.time()+15}
        wrongs = set()
        while len(wrongs) < 3:
            delta = random.randint(1, max(5, level*3))
            candidate = answer + random.choice([-delta, delta])
            if candidate != answer and candidate >= 0:
                wrongs.add(candidate)
        options = list(wrongs) + [answer]
        random.shuffle(options)
        st.session_state.mn_question["options"] = options

    question = st.session_state.mn_question
    remaining = max(0, int(question["deadline"]-time.time()))
    st.metric("⏱️ Time remaining (checked on answer)", f"{remaining} seconds")
    with st.container(border=True):
        st.markdown(f"## {question['text']}")
    selected = option_grid(question["options"], f"mn_{level}", 4)
    if selected is not None:
        chosen = question["options"][selected]
        st.session_state.mn_total += 1
        if time.time() > question["deadline"]:
            st.warning("સમય પૂરો થયો!")
            st.session_state.mn_combo = 0
        elif chosen == question["answer"]:
            st.session_state.mn_correct += 1
            st.session_state.mn_combo += 1
            bonus = min(st.session_state.mn_combo-1, 5) * 2
            st.session_state.mn_score += 10 + bonus
            st.success(f"Correct! +{10+bonus} points")
        else:
            st.error(f"Wrong! Correct answer: {question['answer']}")
            st.session_state.mn_combo = 0
        st.session_state.mn_question = None
        if level >= 30:
            st.session_state.mn_done = True
        else:
            st.session_state.mn_level += 1
        st.rerun()

    if st.button("🏁 Finish Game & Save Report", key="mn_finish"):
        st.session_state.mn_done = True
        st.rerun()

# ------------------------- STUDENT REPORT -------------------------

def report_page():
    st.subheader("📊 MY MIND POWER REPORT")
    user = st.session_state.user
    rows = get_results(user["username"])
    st.write(f"Student: **{user['full_name']}**  |  Login ID: **{user['username']}**")
    if not rows:
        st.info("હજુ કોઈ ગેમ રમાઈ નથી. ગેમ રમ્યા પછી તમારો રિપોર્ટ અહીં દેખાશે.")
        return

    total_score = sum(r["score"] for r in rows)
    total_correct = sum(r["correct"] for r in rows)
    total_questions = sum(r["total"] for r in rows)
    overall = round(total_correct/total_questions*100, 1) if total_questions else 0
    x,y,z = st.columns(3)
    x.metric("Total Score", total_score)
    y.metric("Overall Accuracy", f"{overall}%")
    z.metric("Games Played", len(rows))

    # Latest result for each game is used for recommendations.
    latest = {}
    for row in rows:
        if row["game"] not in latest:
            latest[row["game"]] = row

    st.markdown("### 🎯 Game-wise Performance")
    for game in GAMES:
        if game in latest:
            r = latest[game]
            st.write(f"**{game}** — Score: {r['score']} | Accuracy: {r['accuracy']}% | Level: {r['level_reached']}")
            st.progress(min(r["accuracy"]/100, 1.0))
        else:
            st.write(f"**{game}** — Not played yet")

    st.markdown("### 💡 Personal Suggestions")
    suggestions = []
    for game in GAMES:
        if game not in latest:
            suggestions.append(f"{game}: આ ગેમ હજુ રમાઈ નથી. એક વાર રમીને તમારી કુશળતા ચકાસો.")
        elif latest[game]["accuracy"] < 50:
            suggestions.append(f"{game}: તમારો સ્કોર ઓછો છે. આ ગેમ દરરોજ 10–15 મિનિટ પ્રેક્ટિસ કરો.")
        elif latest[game]["accuracy"] < 75:
            suggestions.append(f"{game}: સારી શરૂઆત! વધુ ચોકસાઈ માટે આ ગેમની નિયમિત પ્રેક્ટિસ કરો.")
        else:
            suggestions.append(f"{game}: ખૂબ સરસ પ્રદર્શન! હવે વધુ લેવલ અને ઝડપનો પડકાર લો.")
    for item in suggestions:
        st.info(item)

    st.markdown("### 🧠 Overall Performance")
    if overall >= 85:
        st.success("Excellent performance! તમે આ ગેમ્સમાં ખૂબ સારું પ્રદર્શન કર્યું છે.")
    elif overall >= 65:
        st.info("Good performance. નિયમિત પ્રેક્ટિસથી તમે વધુ સુધારો કરી શકો છો.")
    elif overall >= 45:
        st.warning("તમારે વધુ પ્રેક્ટિસની જરૂર છે. ઓછી Accuracy ધરાવતી ગેમથી શરૂઆત કરો.")
    else:
        st.warning("હાલનો સ્કોર સુધારવાની તક બતાવે છે. ધીમે ધીમે પ્રેક્ટિસ કરો અને ફરી પ્રયાસ કરો.")

    st.caption("આ રિપોર્ટ ગેમમાં આપેલા જવાબો પર આધારિત છે. તે કોઈ મેડિકલ અથવા IQ નિદાન નથી.")
    st.markdown("### 📅 Recent Game History")
    history = [{
        "Game": r["game"], "Score": r["score"], "Correct": f"{r['correct']}/{r['total']}",
        "Accuracy": f"{r['accuracy']}%", "Level": r["level_reached"],
        "Date": r["played_at"].replace("T", " ")
    } for r in rows]
    st.dataframe(history, use_container_width=True, hide_index=True)

    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=list(history[0].keys()))
    writer.writeheader()
    writer.writerows(history)
    st.download_button("⬇️ Download My Report (CSV)", csv_buffer.getvalue(),
                       file_name=f"{user['username']}_mind_power_report.csv",
                       mime="text/csv")

# ------------------------- LOGIN / REGISTRATION -------------------------

def auth_page():
    header()
    st.markdown("### Welcome, Brain Champion! 🚀")
    login_tab, register_tab = st.tabs(["🔐 Student Login", "📝 New Student Registration"])
    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Login ID")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login")
        if submit:
            user = verify_login(username, password)
            if user:
                st.session_state.user = user
                st.session_state.page = "dashboard"
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Login ID અથવા Password ખોટો છે.")
    with register_tab:
        with st.form("register_form"):
            full_name = st.text_input("Student Full Name")
            username = st.text_input("Create Login ID")
            password = st.text_input("Create Password", type="password")
            confirm = st.text_input("Confirm Password", type="password")
            submit_reg = st.form_submit_button("Create Student Account")
        if submit_reg:
            if not full_name.strip() or not username.strip() or not password:
                st.error("બધી વિગતો ભરવી જરૂરી છે.")
            elif len(username.strip()) < 3:
                st.error("Login ID ઓછામાં ઓછું 3 અક્ષરનું હોવું જોઈએ.")
            elif len(password) < 6:
                st.error("Password ઓછામાં ઓછા 6 અક્ષરનો હોવો જોઈએ.")
            elif password != confirm:
                st.error("બંને Password સરખા નથી.")
            else:
                ok, message = register_student(full_name, username, password)
                (st.success if ok else st.error)(message)

# ------------------------- MAIN APP -------------------------

if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "login"

if st.session_state.user is None:
    auth_page()
else:
    with st.sidebar:
        st.markdown("## 🧠 MIND POWER")
        st.write(f"Welcome, **{st.session_state.user['full_name']}**")
        st.caption(f"ID: {st.session_state.user['username']}")
        st.divider()
        page = st.radio("Navigation", ["Dashboard", "Play Games", "My Report"],
                        index=["dashboard","games","report"].index(st.session_state.page)
                        if st.session_state.page in ["dashboard","games","report"] else 0)
        st.session_state.page = {"Dashboard":"dashboard","Play Games":"games","My Report":"report"}[page]
        if st.button("🚪 Logout"):
            reset_game_states()
            st.session_state.user = None
            st.session_state.page = "login"
            st.rerun()

    header()
    if st.session_state.page == "dashboard":
        st.markdown(f"## Welcome back, {st.session_state.user['full_name']}! 👋")
        st.write("તમારી યાદશક્તિ, ધ્યાન, ગણિત અને તાર્કિક વિચારશક્તિની પ્રેક્ટિસ શરૂ કરો.")
        rows = get_results(st.session_state.user["username"])
        st.metric("Games Played", len(rows))
        st.markdown("### 🎮 Choose Your Challenge")
        cards = [
            ("🧠 WORD MEMORY GAME","શબ્દોનો ક્રમ યાદ રાખો."),
            ("🎨 COLOUR STRATEGY GAME","રંગ ઓળખવાની ઝડપ વધારો."),
            ("🧊 3D BRAIN ROTATOR","આકારોનું Rotation ઓળખો."),
            ("🕵️ DETECTIVE MIND","Clues પરથી રહસ્ય ઉકેલો."),
            ("🥷 MATH NINJA","ઝડપથી ગણિતના જવાબ આપો.")
        ]
        cols = st.columns(2)
        for i,(name,desc) in enumerate(cards):
            with cols[i%2]:
                with st.container(border=True):
                    st.markdown(f"### {name}")
                    st.write(desc)
        if st.button("🚀 Start Playing"):
            st.session_state.page = "games"
            st.rerun()

    elif st.session_state.page == "games":
        game = st.selectbox("Select a game", GAMES)
        st.divider()
        if game == "WORD MEMORY GAME":
            word_memory_game()
        elif game == "COLOUR STRATEGY GAME":
            colour_game()
        elif game == "3D BRAIN ROTATOR":
            brain_rotator()
        elif game == "DETECTIVE MIND":
            detective_game()
        elif game == "MATH NINJA":
            math_ninja()

    elif st.session_state.page == "report":
        report_page()

st.markdown("---")
st.caption("MIND POWER GAMING • Practice your mind, one game at a time.")
