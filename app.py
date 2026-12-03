
import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3
import hashlib
import secrets
import io
import html
import os
from ai_coach import create_ai_chat, generate_ai_quiz, generate_ncert_chapters, generate_ncert_topics
import base64
from pathlib import Path
import base64

def get_base64_image(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()

logo_base64 = get_base64_image("logo.png") if Path("logo.png").exists() else ""
from botpress_chat import show_chatbot
from supabase import create_client
from health_power import render_health_power, render_health_teacher_report
from datetime import date, datetime
from mind_power import render_mind_power
from ai_advanced_coach import render_ai_advanced_coach, log_page_visit, log_learning_event, render_learning_activity_report
from ai_concept_mapper import render_concept_mapper
from school_marks import render_school_marks, get_student_marks, summarize_student_marks
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

APP_TITLE = "AB SCHOOL LOOP AI"
DB_PATH = "ab_school_loop_ai.db"
# =====================================================
# SUPABASE CONNECTION
# =====================================================

@st.cache_resource
def get_supabase_client():
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_SERVICE_ROLE_KEY"]

        return create_client(url, key)

    except Exception as e:
        st.warning("Supabase cloud storage is not configured. Mind Power reports will use local SQLite storage until SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are added to Streamlit Secrets.")
        return None

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
) 

# ==========================================
# AB SCHOOL LOOP AI - PREMIUM CLEAR THEME
# ==========================================

from pathlib import Path
import base64
import streamlit as st

bg_path = Path(__file__).parent / "background.png"

if bg_path.exists():
    bg = base64.b64encode(bg_path.read_bytes()).decode()

    st.markdown(f"""
    <style>

    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {{
        --text: #FFFFFF;
        --muted: #D6E4F5;
        --cyan: #48E5FF;
        --blue: #168DFF;
    }}

    /* BACKGROUND */
    .stApp {{
        background:
            linear-gradient(
                rgba(3, 9, 27, 0.82),
                rgba(3, 9, 27, 0.88)
            ),
            url("data:image/png;base64,{bg}");

        background-size: cover !important;
        background-position: center !important;
        background-attachment: fixed !important;
        font-family: 'Inter', sans-serif !important;
    }}

    /* MAIN CONTENT */
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    .main,
    .block-container {{
        background: transparent !important;
    }}

    /* HEADINGS */
    .stApp h1,
    .stApp h2,
    .stApp h3,
    .stApp h4 {{
        color: #FFFFFF !important;
        font-weight: 800 !important;
        text-shadow: 0 2px 10px rgba(0,0,0,0.5);
    }}

    /* ALL TEXT */
    .stApp p,
    .stApp li,
    .stApp label,
    .stApp span,
    .stMarkdown,
    [data-testid="stWidgetLabel"] {{
        color: #F4F8FF !important;
    }}

    /* SECONDARY TEXT */
    [data-testid="stCaptionContainer"] {{
        color: #D6E4F5 !important;
    }}

    /* SIDEBAR */
    [data-testid="stSidebar"] {{
        background: linear-gradient(
            180deg,
            #061329,
            #0B2043,
            #101633
        ) !important;

        border-right: 1px solid #168DFF;
    }}

    [data-testid="stSidebar"] * {{
        color: #FFFFFF !important;
    }}

    /* GLASS CARDS */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: rgba(7, 22, 48, 0.97) !important;
        border: 1px solid rgba(72, 229, 255, 0.55) !important;
        border-radius: 18px !important;
        box-shadow: 0 8px 24px rgba(0,0,0,0.3);
    }}

    /* METRICS */
    [data-testid="stMetric"] {{
        background: #0B2043 !important;
        border: 1px solid #168DFF !important;
        border-radius: 16px !important;
        padding: 18px !important;
    }}

    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p {{
        color: #D6E4F5 !important;
    }}

    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] * {{
        color: #FFFFFF !important;
        font-weight: 800 !important;
    }}

    /* BUTTONS */
    .stButton > button,
    .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] > button {{
        background: linear-gradient(
            100deg,
            #087EFF,
            #6848D9
        ) !important;

        color: #FFFFFF !important;
        border: 1px solid #48E5FF !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        min-height: 44px;
    }}

    /* INPUTS */
    .stTextInput input,
    .stTextArea textarea,
    [data-baseweb="select"] > div {{
        background: #102443 !important;
        color: #FFFFFF !important;
        border: 1px solid #48A9FF !important;
        border-radius: 10px !important;
    }}

    input::placeholder,
    textarea::placeholder {{
        color: #C5D5E9 !important;
        opacity: 1 !important;
    }}

    /* TABS */
    .stTabs [data-baseweb="tab-list"] {{
        background: #0B1C38 !important;
        border-radius: 12px;
    }}

    .stTabs [data-baseweb="tab"] {{
        color: #FFFFFF !important;
    }}

    .stTabs [aria-selected="true"] {{
        color: #48E5FF !important;
    }}

    /* ALERTS */
    [data-testid="stAlert"] {{
        background: #102443 !important;
    }}

    [data-testid="stAlert"] * {{
        color: #FFFFFF !important;
    }}

    /* HEADER */
    [data-testid="stHeader"] {{
        background: transparent !important;
    }}

    /* DIVIDERS */
    hr {{
        border-color: rgba(72,229,255,0.3) !important;
    }}

    </style>
    """, unsafe_allow_html=True)

else:
    st.error("background.png not found!")

# =====================================================
# LANGUAGE
# =====================================================

TEXT = {
    "English": {
        "tagline": "Smart Learning · Healthy Life · Bright Future",
        "intro": "A student growth and learning support studio.",
        "login": "Login",
        "register": "Create account",
        "username": "Username",
        "password": "Password",
        "name": "Student / Teacher name",
        "role": "Account type",
        "student": "Student",
        "teacher": "Teacher",
        "class": "Class / Grade",
        "enter": "Enter dashboard",
        "cancel": "Cancel / Clear",
        "logout": "Log out",
        "overview": "Overview",
        "mind": "Mind Power",
        "learning": "Learning Dashboard",
        "quiz": "AI Quiz Generator",
        "coach": "Advanced AI Coach",
        "analytics": "Performance Analytics",
        "health":"Health",
        "concept_mapper": "AI Concept Mapper",
        "school_marks": "School Marks",
        "editor_dash": "Editor Dashboard",
        "teacher_dash": "Teacher Dashboard",
        "values": "Values & Reflection",
        "transparent": "Transparent Prototype",
        "showcase": "Project Showcase",
        "roadmap": "Roadmap & Team",
        "judge": "Judge Q&A",
        "download": "Download PDF report",
        "goal_options": [
            "Understand difficult concepts",
            "Improve memory and recall",
            "Improve exam performance",
            "Build a balanced routine"
        ],
        "energy_options": ["Low", "Okay", "Good", "High"]
    },
    "ગુજરાતી": {
        "tagline": "સ્માર્ટ લર્નિંગ · સ્વસ્થ જીવન · ઉજ્જવળ ભવિષ્ય",
        "intro": "વિદ્યાર્થી વિકાસ અને અભ્યાસ માટેનું સહાયક પ્લેટફોર્મ.",
        "login": "લૉગિન",
        "register": "એકાઉન્ટ બનાવો",
        "username": "યુઝરનેમ",
        "password": "પાસવર્ડ",
        "name": "વિદ્યાર્થી / શિક્ષકનું નામ",
        "role": "એકાઉન્ટનો પ્રકાર",
        "student": "વિદ્યાર્થી",
        "teacher": "શિક્ષક",
        "class": "ધોરણ",
        "enter": "ડેશબોર્ડ ખોલો",
        "cancel": "રદ કરો / સાફ કરો",
        "logout": "લૉગઆઉટ",
        "overview": "ઝાંખી",
        "mind": "માઇન્ડ પાવર",
        "learning": "લર્નિંગ ડેશબોર્ડ",
        "quiz": "AI ક્વિઝ જનરેટર",
        "coach": "એડવાન્સ્ડ AI કોચ",
        "analytics": "પરફોર્મન્સ એનાલિટિક્સ",
        "health": "હેલ્થ",
        "concept_mapper": "AI કોન્સેપ્ટ મેપર",
        "school_marks": "શાળાના ગુણ",
        "editor_dash": "એડિટર ડેશબોર્ડ",
        "teacher_dash": "ટીચર ડેશબોર્ડ",
        "values": "મૂલ્યો અને આત્મચિંતન",
        "transparent": "પારદર્શક પ્રોટોટાઇપ",
        "showcase": "પ્રોજેક્ટ શોકેસ",
        "roadmap": "રોડમેપ અને ટીમ",
        "judge": "જજ પ્રશ્નોત્તરી",
        "download": "PDF રિપોર્ટ ડાઉનલોડ કરો",
        "goal_options": [
            "મુશ્કેલ વિષયો સમજવા",
            "યાદશક્તિ સુધારવા",
            "પરીક્ષાનું પ્રદર્શન સુધારવા",
            "સંતુલિત દિનચર્યા બનાવવી"
        ],
        "energy_options": ["ઓછી", "ઠીક", "સારી", "ખૂબ સારી"]
    }
}
TEXT["हिन्दी"] = {
    "tagline":"स्मार्ट लर्निंग · स्वस्थ जीवन · उज्ज्वल भविष्य",
    "intro":"विद्यार्थियों के विकास और पढ़ाई में सहायता करने वाला प्लेटफ़ॉर्म।",
    "login":"लॉगिन", "register":"खाता बनाएँ", "username":"यूज़रनेम", "password":"पासवर्ड",
    "name":"विद्यार्थी / शिक्षक का नाम", "role":"खाते का प्रकार", "student":"विद्यार्थी",
    "teacher":"शिक्षक", "class":"कक्षा", "enter":"डैशबोर्ड खोलें", "cancel":"रद्द करें / साफ़ करें",
    "logout":"लॉग आउट", "overview":"डैशबोर्ड", "mind":"माइंड पावर", "learning":"लर्निंग डैशबोर्ड",
    "quiz":"AI क्विज़ जनरेटर", "coach":"एडवांस्ड AI कोच", "analytics":"प्रदर्शन विश्लेषण",
    "health":"हेल्थ पावर", "concept_mapper":"AI कॉन्सेप्ट मैपर", "school_marks":"स्कूल परीक्षा के अंक",
    "editor_dash":"एडिटर डैशबोर्ड", "teacher_dash":"शिक्षक डैशबोर्ड", "values":"मूल्य और आत्मचिंतन",
    "transparent":"पारदर्शी प्रोटोटाइप", "showcase":"प्रोजेक्ट शोकेस", "roadmap":"रोडमैप और टीम",
    "judge":"जज प्रश्नोत्तर", "download":"PDF रिपोर्ट डाउनलोड करें",
    "goal_options":["कठिन विषय समझना","याददाश्त और स्मरण शक्ति सुधारना","परीक्षा प्रदर्शन सुधारना","संतुलित दिनचर्या बनाना"],
    "energy_options":["कम","ठीक","अच्छी","बहुत अच्छी"]
}

# =====================================================
# DATABASE
# =====================================================

def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            grade TEXT,
            goal TEXT,
            energy TEXT,
            intention TEXT,
            created_at TEXT NOT NULL
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            topic TEXT NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS quiz_question_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            topic TEXT NOT NULL,
            question TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS reflections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            answer TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS health_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            log_date TEXT NOT NULL,
            sleep_hours REAL,
            water_glasses INTEGER,
            exercise_minutes INTEGER,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """)

def password_hash(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        180000
    ).hex()


def create_user(username, password, full_name, role, grade):
    salt = secrets.token_hex(16)
    hashed = password_hash(password, salt)

    with db() as conn:
        conn.execute("""
        INSERT INTO users
        (username,password_hash,salt,full_name,role,grade,goal,energy,intention,created_at)
        VALUES(?,?,?,?,?,?,?,?,?,?)
        """, (
            username.lower().strip(),
            hashed,
            salt,
            full_name.strip(),
            role,
            grade,
            "",
            "",
            "",
            datetime.now().isoformat(timespec="seconds")
        ))


def authenticate(username, password):
    with db() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE username=?",
            (username.lower().strip(),)
        ).fetchone()

    if not user:
        return None

    check = password_hash(password, user["salt"])

    return user if secrets.compare_digest(
        check, user["password_hash"]
    ) else None


def get_user_results(user_id=None):
    with db() as conn:
        if user_id is None:
            rows = conn.execute("""
            SELECT q.*,u.full_name,u.username,u.grade
            FROM quiz_results q
            JOIN users u ON q.user_id=u.id
            ORDER BY q.id DESC
            """).fetchall()
        else:
            rows = conn.execute("""
            SELECT * FROM quiz_results
            WHERE user_id=? ORDER BY id DESC
            """, (user_id,)).fetchall()

    return [dict(r) for r in rows]


def save_result(user_id, subject, topic, score, total):
    with db() as conn:
        conn.execute("""
        INSERT INTO quiz_results
        (user_id,subject,topic,score,total,created_at)
        VALUES(?,?,?,?,?,?)
        """, (
            user_id, subject, topic, score, total,
            datetime.now().isoformat(timespec="seconds")
        ))
        
def get_recent_quiz_questions(user_id, subject, limit=50):
    with db() as conn:
        rows = conn.execute(
            "SELECT question FROM quiz_question_history WHERE user_id=? AND subject=? ORDER BY id DESC LIMIT ?",
            (user_id, subject, limit)
        ).fetchall()
    return [row["question"] for row in rows]


def save_quiz_questions(user_id, subject, topic, questions):
    now = datetime.now().isoformat(timespec="seconds")
    with db() as conn:
        conn.executemany(
            "INSERT INTO quiz_question_history(user_id,subject,topic,question,created_at) VALUES(?,?,?,?,?)",
            [(user_id, subject, topic, q.get("question", ""), now)
             for q in questions if q.get("question")]
        )


def save_reflection(user_id, answer):
    with db() as conn:
        conn.execute("""
        INSERT INTO reflections(user_id,answer,created_at)
        VALUES(?,?,?)
        """, (
            user_id, answer,
            datetime.now().isoformat(timespec="seconds")
        ))


init_db()
init_db()


# =====================================================
# QUESTION BANK
# =====================================================

QUIZ_BANK = {
    "Physics": {
        "Motion": [
            ("Which quantity is a vector?",
             ["Speed", "Distance", "Displacement", "Time"],
             2, "Displacement has magnitude and direction."),
            ("SI unit of acceleration?",
             ["m/s", "m/s²", "km/h", "N"],
             1, "Acceleration is measured in m/s²."),
            ("Slope of velocity-time graph?",
             ["Distance", "Acceleration", "Speed", "Momentum"],
             1, "The slope represents acceleration.")
        ],
        "Force": [
            ("Newton's first law is the law of:",
             ["Acceleration", "Inertia", "Action", "Gravitation"],
             1, "It is also called the law of inertia."),
            ("SI unit of force?",
             ["Joule", "Watt", "Newton", "Pascal"],
             2, "Force is measured in Newtons."),
            ("If net force is zero, acceleration is:",
             ["Zero", "Maximum", "Negative", "Infinite"],
             0, "Zero net force means zero acceleration.")
        ]
    },
    "Chemistry": {
        "Chemical Bonding": [
            ("Which bond involves sharing electron pairs?",
             ["Ionic", "Covalent", "Metallic", "Hydrogen"],
             1, "Covalent bonds involve shared electron pairs."),
            ("Shape of methane?",
             ["Linear", "Bent", "Tetrahedral", "Trigonal planar"],
             2, "Methane has a tetrahedral shape."),
            ("Polar covalent bonds share electrons:",
             ["Equally", "Fully transferred", "Unequally", "Removed"],
             2, "Electronegativity differences cause unequal sharing.")
        ],
        "Periodic Trends": [
            ("Across a period atomic radius generally:",
             ["Increases", "Decreases", "Same", "Doubles"],
             1, "Atomic radius generally decreases across a period."),
            ("Energy to remove an electron:",
             ["Electron affinity", "Ionisation enthalpy", "Bond energy", "Lattice energy"],
             1, "This is called ionisation enthalpy."),
            ("Same group elements generally have similar:",
             ["Neutrons", "Shells", "Valence electrons", "Isotopes"],
             2, "Main-group elements have related valence electron counts.")
        ]
    },
    "Mathematics": {
        "Trigonometry": [
            ("What is sin 30°?", ["0", "1/2", "√3/2", "1"],
             1, "sin 30° = 1/2."),
            ("What is cos 60°?", ["0", "1/2", "√3/2", "1"],
             1, "cos 60° = 1/2."),
            ("What is tan 45°?", ["0", "1/√3", "1", "√3"],
             2, "tan 45° = 1.")
        ],
        "Algebra": [
            ("If x + 5 = 12, x equals:",
             ["5", "6", "7", "17"], 2, "Subtract 5 from both sides."),
            ("Factorisation of x² − 9:",
             ["(x−9)(x+1)", "(x−3)(x+3)", "(x−3)²", "(x+9)²"],
             1, "Use difference of two squares."),
            ("Coefficient of x in 4x + 7:",
             ["4", "7", "11", "x"], 0, "The coefficient is 4.")
        ]
    },
    "English": {
        "Vocabulary": [
            ("Closest meaning of 'brief':",
             ["Short", "Angry", "Distant", "Heavy"],
             0, "Brief means short."),
            ("Opposite of 'ancient':",
             ["Old", "Modern", "Historic", "Past"],
             1, "Modern is the opposite of ancient."),
            ("A person who writes poems:",
             ["Painter", "Poet", "Pilot", "Editor"],
             1, "A poet writes poems.")
        ]
    }
}

# =====================================================
# PDF REPORT
# =====================================================

def make_pdf(user, results):
    if not PDF_AVAILABLE:
        return None

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    pdf.setFillColorRGB(.08, .14, .30)
    pdf.rect(0, height-115, width, 115, fill=1, stroke=0)

    pdf.setFillColorRGB(.75, .83, 1)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(42, height-58, "AB SCHOOL LOOP AI")

    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(42, height-80, "Student Mind & Learning Report")

    y = height - 150
    pdf.setFillColorRGB(.08, .13, .25)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(42, y, "Student Details")
    y -= 24

    pdf.setFont("Helvetica", 10)
    for line in [
        f"Name: {user['full_name']}",
        f"Class: {user['grade'] or 'Not specified'}",
        f"Role: {user['role']}",
        f"Date: {date.today().strftime('%d %b %Y')}"
    ]:
        pdf.drawString(48, y, line)
        y -= 18

    if results:
        subject_summary = {}
        for result in results:
            subject_name = str(result.get("subject", "Other"))
            subject_summary.setdefault(subject_name, {"earned": 0, "total": 0, "attempts": 0})
            subject_summary[subject_name]["earned"] += int(result.get("score", 0))
            subject_summary[subject_name]["total"] += int(result.get("total", 0))
            subject_summary[subject_name]["attempts"] += 1
        y -= 10
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(42, y, "Subject-wise Performance")
        y -= 20
        pdf.setFont("Helvetica", 9)
        for subject_name, summary in sorted(subject_summary.items()):
            percent = round(summary["earned"] / max(summary["total"], 1) * 100, 1)
            line = f"{subject_name}: {percent}% average | {summary['attempts']} attempt(s) | {summary['earned']}/{summary['total']}"
            pdf.drawString(48, y, line[:100])
            y -= 15
            if y < 85:
                pdf.showPage()
                y = height - 55
                pdf.setFont("Helvetica", 9)

    y -= 10
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(42, y, "Quiz History")
    y -= 22

    pdf.setFont("Helvetica", 9)

    for item in results[:15]:
        percentage = round(
            item["score"] / max(item["total"], 1) * 100
        )
        line = (
            f"{item['subject']} / {item['topic']}: "
            f"{item['score']}/{item['total']} ({percentage}%)"
        )
        pdf.drawString(48, y, line[:100])
        y -= 16

        if y < 75:
            pdf.showPage()
            y = height - 55
            pdf.setFont("Helvetica", 9)

    pdf.setFont("Helvetica-Oblique", 8)
    pdf.drawString(
        42, 35,
        "Educational prototype report. Not a formal assessment."
    )

    pdf.save()
    buffer.seek(0)
    return buffer.getvalue()


# =====================================================
# LOGIN SESSION
# =====================================================

if "user" not in st.session_state:
    st.session_state.user = None

if "language" not in st.session_state:
    st.session_state.language = "English"


# =====================================================
# LOGIN / REGISTRATION
# =====================================================

head_left, head_right = st.columns([4, 1])

with head_right:
    st.session_state.language = st.selectbox(
        "Language / ભાષા",
        ["English", "ગુજરાતી", "हिन्दी"],
        index=["English", "ગુજરાતી", "हिन्दी"].index(
            st.session_state.language
        ),
        key="language_pick"
    )

T = TEXT[st.session_state.language]

if st.session_state.user is None:

    st.markdown("""
    <style>
    /* AB SCHOOL LOOP AI - PREMIUM HERO */
    .hero {
        background: linear-gradient(
            120deg,
            #101D36 0%,
            #142A4B 55%,
            #211D43 100%
        ) !important;
        border: 1px solid rgba(72, 210, 255, 0.55) !important;
        border-radius: 24px !important;
        padding: 35px !important;
        box-shadow: 0 12px 35px rgba(0, 0, 0, 0.30) !important;
    }

    .hero h1 {
        color: #FFFFFF !important;
        font-size: 2.5rem !important;
        font-weight: 800 !important;
        text-shadow: none !important;
    }

    .hero p {
        color: #EAF2FF !important;
        font-size: 1.05rem !important;
        line-height: 1.8 !important;
    }

    .hero .eyebrow {
        color: #55DFFF !important;
        font-weight: 700 !important;
        letter-spacing: 1.5px !important;
    }

    /* Auth forms: replace default white surfaces with theme-matched panels */
    [data-testid="stForm"],
    [data-testid="stForm"] > div,
    [data-testid="stTabs"] [data-testid="stVerticalBlock"] > div:has([data-testid="stForm"]),
    [data-testid="stTabContent"] {
        background: rgba(9, 24, 49, 0.92) !important;
        border: 1px solid rgba(72, 210, 255, 0.35) !important;
        border-radius: 16px !important;
    }
    [data-testid="stForm"] { padding: 18px !important; }
    [data-testid="stForm"] label, [data-testid="stForm"] p,
    [data-testid="stForm"] span, [data-testid="stForm"] [data-testid="stWidgetLabel"] {
        color: #EAF4FF !important;
    }
    [data-testid="stForm"] input, [data-testid="stForm"] textarea,
    [data-testid="stForm"] [data-baseweb="select"] > div {
        background: #102443 !important; color: #FFFFFF !important;
        border-color: #48A9FF !important;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow">STUDENT GROWTH · LEARNING SCIENCE</div>
            <h1>🎓 AB SCHOOL LOOP AI</h1>
            <p>
        """ + T["tagline"] + """<br>""" + T["intro"] + """
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### Welcome to your learning studio")

    login_tab, register_tab = st.tabs([
        "🔐 " + T["login"],
        "✨ " + T["register"]
    ])

    with login_tab:
        with st.form("login_form"):
            login_user = st.text_input(T["username"])

            login_pass = st.text_input(
                T["password"],
                type="password"
            )

            login_go = st.form_submit_button(
                T["login"],
                type="primary",
                use_container_width=True
            )

        if login_go:
            found = authenticate(login_user, login_pass)

            if found:
                st.session_state.user = dict(found)
                st.rerun()
            else:
                st.error("Incorrect username or password.")

    with register_tab:
        with st.form("register_form"):
            full_name = st.text_input(T["name"])
            username = st.text_input(T["username"])

            password = st.text_input(
                T["password"] + " (minimum 8 characters)",
                type="password"
            )

            role_label = st.selectbox(
                T["role"],
                [T["student"], T["teacher"], "Editor"]
            )
            editor_code = ""
            if role_label == "Editor":
                editor_code = st.text_input("Editor access code", type="password", help="Only authorized school editors can create this account.")

            grade = st.selectbox(
                T["class"],
                [f"Class {n}" for n in range(6, 13)] + ["Not applicable"]
            )

            register_go = st.form_submit_button(
                "✅ " + T["register"],
                type="primary",
                use_container_width=True
            )

        if register_go:
            if not all([
                full_name.strip(),
                username.strip(),
                password
            ]):
                st.error("Please complete all required fields.")

            elif len(password) < 8:
                st.error(
                    "Password must contain at least 8 characters."
                )

            else:
                try:
                    if role_label == "Editor":
                        try:
                            expected_editor_code = str(st.secrets.get("EDITOR_ACCESS_CODE", ""))
                        except Exception:
                            expected_editor_code = ""
                        if not expected_editor_code or not secrets.compare_digest(editor_code, expected_editor_code):
                            st.error("Editor access code invalid છે અથવા Streamlit Secrets માં configured નથી.")
                            st.stop()
                        role = "Editor"
                    else:
                        role = "Teacher" if role_label == T["teacher"] else "Student"

                    create_user(
                        username,
                        password,
                        full_name,
                        role,
                        grade
                    )

                    found = authenticate(username, password)
                    st.session_state.user = dict(found)

                    st.success("Account created successfully!")
                    st.rerun()

                except sqlite3.IntegrityError:
                    st.error("Username already exists.")

        st.markdown("""
        <div class="small-note">
        🔒 Local demo: account information and quiz results
        are stored in the local SQLite database.
        </div>
        """, unsafe_allow_html=True)

    st.stop()


# =====================================================
# AUTHENTICATED APP
# =====================================================

user = st.session_state.user
is_teacher = user["role"] == "Teacher"
is_editor = user["role"] == "Editor"
is_staff = is_teacher or is_editor

# =====================================================
# QUICK ACCESS NAVIGATION CALLBACK
# =====================================================
def navigate_to(target_page):
    """Switch the active page when a Quick Access button is clicked."""
    st.session_state["main_navigation"] = target_page


if "ab_theme_mode" not in st.session_state:
    st.session_state.ab_theme_mode = "Dark"
with st.sidebar:
    st.markdown("### Appearance")
    st.session_state.ab_theme_mode = st.segmented_control("Theme", ["Dark", "Light"], default=st.session_state.ab_theme_mode, key="ab_theme_toggle") or st.session_state.ab_theme_mode

if st.session_state.ab_theme_mode == "Light":
    st.markdown("""<style>
    :root{color-scheme:light}
    .stApp{background:radial-gradient(ellipse at 10% 0%,#d9fbf6 0%,transparent 38%),radial-gradient(ellipse at 90% 10%,#e4eaff 0%,transparent 35%),#f3f8ff!important;color:#10233B!important}
    [data-testid="stAppViewContainer"],[data-testid="stMain"],.main,.block-container{background:transparent!important}
    .stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp li,.stApp label,.stApp span,.stMarkdown{color:#10233B!important;text-shadow:none!important}
    [data-testid="stSidebar"]{background:linear-gradient(180deg,#ffffff,#eaf5ff)!important;border-right:1px solid #36D9C5!important;transition:transform .28s ease,width .28s ease,margin .28s ease!important}
    [data-testid="stSidebar"] *{color:#10233B!important}
    [data-testid="stVerticalBlockBorderWrapper"],div[data-testid="stMetric"]{background:rgba(255,255,255,.92)!important;border:1px solid #b8e9e5!important;box-shadow:0 8px 24px #193b5b12!important}
    [data-testid="stMetricLabel"],[data-testid="stMetricLabel"] p{color:#36516c!important}[data-testid="stMetricValue"],[data-testid="stMetricValue"] *{color:#10233B!important}
    .stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button{background:linear-gradient(100deg,#168DFF,#36D9C5)!important;color:#fff!important;border:0!important;border-radius:12px!important}
    .stTextInput input,.stTextArea textarea,[data-baseweb="select"]>div{background:#fff!important;color:#10233B!important;border:1px solid #9ccbd8!important}
    [data-testid="stAlert"]{background:#eaf5ff!important}[data-testid="stAlert"] *{color:#10233B!important}
    </style>""",unsafe_allow_html=True)
else:
    st.markdown("""<style>
    :root{color-scheme:dark}
    .stApp{background:radial-gradient(ellipse at 12% 0%,#123d4c 0%,transparent 34%),radial-gradient(ellipse at 90% 8%,#25214c 0%,transparent 32%),#080F20!important}
    [data-testid="stSidebar"]{background:linear-gradient(180deg,#080F20,#10233B 60%,#111b38)!important;border-right:1px solid #36D9C566!important;transition:transform .28s ease,width .28s ease,margin .28s ease!important}
    [data-testid="stSidebar"] button{transition:all .18s ease!important}
    [data-testid="stSidebar"] button:hover{border-color:#36D9C5!important;transform:translateX(2px)}
    [data-testid="stSidebar"] button{margin:3px 0;border-radius:12px!important}
    [data-testid="stVerticalBlockBorderWrapper"],div[data-testid="stMetric"]{background:rgba(16,35,59,.88)!important;border:1px solid #36D9C544!important;border-radius:16px!important;box-shadow:0 8px 24px #0004!important}
    </style>""",unsafe_allow_html=True)


# =====================================================
# CYBER AURORA DESIGN SYSTEM — ADAPTIVE LIGHT / DARK
# =====================================================
# The selected mode is applied globally so older modules also inherit
# readable text, controls, cards, tables and navigation styling.
if st.session_state.ab_theme_mode == "Light":
    st.markdown("""
    <style>
    :root {
      color-scheme: light;
      --ab-bg: #F3F7FC; --ab-surface: rgba(255,255,255,.94);
      --ab-surface-2: #EAF2FB; --ab-text: #142B45;
      --ab-muted: #536B84; --ab-border: #C9D9E8;
      --ab-accent: #147CE5; --ab-accent-2: #18B7A5;
      --ab-shadow: 0 12px 34px rgba(27,65,105,.09);
    }
    .stApp { background: radial-gradient(ellipse at 8% 0%,#D8F7F1 0%,transparent 34%), radial-gradient(ellipse at 94% 5%,#E2EAFF 0%,transparent 34%), linear-gradient(135deg,#F7FAFF,#EDF4FB 55%,#F7FBFF) !important; color:var(--ab-text)!important; }
    [data-testid="stAppViewContainer"],[data-testid="stMain"],.main,.block-container { background:transparent!important; }
    .block-container { max-width: 1440px; padding-top: 1.6rem; padding-bottom: 3rem; }
    .stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp li,.stApp label,.stApp span,.stMarkdown,.stCaption { color:var(--ab-text); text-shadow:none!important; }
    .stApp [data-testid="stCaptionContainer"],.stApp small { color:var(--ab-muted)!important; }
    [data-testid="stSidebar"] { background:linear-gradient(180deg,#FFFFFF 0%,#F1F7FD 56%,#E8F5F6 100%)!important; border-right:1px solid #BFD9E8!important; box-shadow:8px 0 30px rgba(26,65,100,.05); }
    [data-testid="stSidebar"] * { color:#18334F; }
    [data-testid="stVerticalBlockBorderWrapper"],div[data-testid="stMetric"],[data-testid="stExpander"] { background:var(--ab-surface)!important; border:1px solid var(--ab-border)!important; border-radius:17px!important; box-shadow:var(--ab-shadow)!important; }
    [data-testid="stMetricLabel"],[data-testid="stMetricLabel"] p { color:#58718A!important; }
    [data-testid="stMetricValue"],[data-testid="stMetricValue"] * { color:#102D4B!important; }
    .stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button { background:linear-gradient(105deg,#147CE5,#16B9A6)!important; color:white!important; border:0!important; border-radius:12px!important; font-weight:700!important; box-shadow:0 5px 15px rgba(20,124,229,.16); transition:transform .18s ease,box-shadow .18s ease; }
    .stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stFormSubmitButton"]>button:hover { transform:translateY(-1px); box-shadow:0 9px 20px rgba(20,124,229,.22); }
    .stTextInput input,.stTextArea textarea,.stNumberInput input,[data-baseweb="select"]>div,[data-baseweb="input"]>div { background:#FFFFFF!important; color:#142B45!important; border:1px solid #B8CCDE!important; border-radius:11px!important; }
    [data-testid="stDataFrame"],[data-testid="stTable"] { background:#FFFFFF!important; border:1px solid var(--ab-border); border-radius:14px; }
    [data-testid="stAlert"] { background:#EFF6FC!important; border:1px solid #C8DCEB!important; border-radius:13px!important; }
    [data-testid="stAlert"] * { color:#18334F!important; }
    [data-testid="stTabs"] button { color:#38536D!important; }
    [data-testid="stTabs"] button[aria-selected="true"] { color:#087B91!important; border-bottom-color:#18B7A5!important; }
    .ld-panel { background:linear-gradient(135deg,#E6F2FF,#E5F8F4)!important; border:1px solid #B9DCE6!important; color:#173653!important; box-shadow:0 10px 26px rgba(28,75,110,.08)!important; }
    .ld-panel h3,.ld-panel p { color:#173653!important; }
    </style>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <style>
    :root {
      color-scheme: dark;
      --ab-bg: #07111F; --ab-surface: rgba(15,31,53,.92);
      --ab-surface-2: #142A45; --ab-text: #EDF6FF;
      --ab-muted: #A9BED3; --ab-border: rgba(70,190,220,.25);
      --ab-accent: #36D9F5; --ab-accent-2: #6BE7C8;
      --ab-shadow: 0 14px 36px rgba(0,0,0,.22);
    }
    .stApp { background:radial-gradient(ellipse at 9% 0%,#123C4B 0%,transparent 34%),radial-gradient(ellipse at 92% 7%,#28224E 0%,transparent 32%),linear-gradient(135deg,#07111F,#0A172A 58%,#0C1830)!important; color:var(--ab-text)!important; }
    [data-testid="stAppViewContainer"],[data-testid="stMain"],.main,.block-container { background:transparent!important; }
    .block-container { max-width:1440px; padding-top:1.6rem; padding-bottom:3rem; }
    .stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp li,.stApp label,.stApp span,.stMarkdown { color:var(--ab-text); }
    .stApp [data-testid="stCaptionContainer"],.stApp small { color:var(--ab-muted)!important; }
    [data-testid="stSidebar"] { background:linear-gradient(180deg,#07111F 0%,#10243D 58%,#142344 100%)!important; border-right:1px solid rgba(54,217,245,.28)!important; box-shadow:8px 0 30px rgba(0,0,0,.12); }
    [data-testid="stSidebar"] * { color:#EAF6FF; }
    [data-testid="stVerticalBlockBorderWrapper"],div[data-testid="stMetric"],[data-testid="stExpander"] { background:var(--ab-surface)!important; border:1px solid var(--ab-border)!important; border-radius:17px!important; box-shadow:var(--ab-shadow)!important; }
    [data-testid="stMetricLabel"],[data-testid="stMetricLabel"] p { color:#A9C3D9!important; }
    [data-testid="stMetricValue"],[data-testid="stMetricValue"] * { color:#F3FAFF!important; }
    .stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button { background:linear-gradient(105deg,#1678D7,#16AFA5)!important; color:#FFFFFF!important; border:1px solid rgba(94,224,239,.28)!important; border-radius:12px!important; font-weight:700!important; transition:transform .18s ease,box-shadow .18s ease; }
    .stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stFormSubmitButton"]>button:hover { transform:translateY(-1px); box-shadow:0 8px 24px rgba(22,175,165,.2); }
    .stTextInput input,.stTextArea textarea,.stNumberInput input,[data-baseweb="select"]>div,[data-baseweb="input"]>div { background:#10243B!important; color:#F2F8FF!important; border:1px solid #31516E!important; border-radius:11px!important; }
    [data-testid="stDataFrame"],[data-testid="stTable"] { background:#0E2037!important; border:1px solid var(--ab-border); border-radius:14px; }
    [data-testid="stAlert"] { background:#132A43!important; border:1px solid #315777!important; border-radius:13px!important; }
    [data-testid="stAlert"] * { color:#EAF6FF!important; }
    [data-testid="stTabs"] button { color:#BBD0E3!important; }
    [data-testid="stTabs"] button[aria-selected="true"] { color:#65E7EE!important; border-bottom-color:#36D9F5!important; }
    .ld-hero { background:radial-gradient(circle at 85% 15%,rgba(34,211,238,.19),transparent 34%),linear-gradient(115deg,#10243E,#182C4B 55%,#123D50)!important; border:1px solid #2D7798!important; }
    .ld-hero h1,.ld-hero p { color:#F1F8FF!important; }
    .ld-panel { background:linear-gradient(135deg,#10233C,#172E4B 55%,#124052)!important; border:1px solid #2879A5!important; color:#EDF7FF!important; }
    .ld-panel h3 { color:#E8F7FF!important; }.ld-panel p { color:#B9D9EE!important; }
    </style>
    """, unsafe_allow_html=True)

with st.sidebar:

    st.markdown(f"""
    <div style="padding:8px 0 15px;">
        <img src="data:image/png;base64,{logo_base64}" style="width:58px;height:58px;border-radius:50%;object-fit:cover;border:2px solid #36D9C5;box-shadow:0 0 18px #168dff66;" />
        <div style="font-size:19px;font-weight:800;margin-top:8px;">
            AB SCHOOL<br>LOOP AI
        </div>
        <div style="font-size:12px;color:#a9c5ff;">
              · Learning Studio
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    st.markdown(
        f"### 👤 {user['full_name']}"
    )

    st.caption(
        f"{user['role']} · {user['grade'] or '—'}"
    )

    st.divider()

    # Only the active student-platform sections are shown in navigation.
    # The five presentation-only sections are intentionally hidden.
    nav_items = [
        (T["overview"], "⌂"), (T["learning"], "✧"),
        (T["concept_mapper"], "⌘"), (T["quiz"], "✓"),
        (T["mind"], "◈"), (T["coach"], "✦"),
        (T["analytics"], "▥"), (T["health"], "♡"),
        (T["school_marks"], "▤")
    ]
    if is_teacher:
        nav_items.insert(-1, (T["teacher_dash"], "♙"))
    if is_editor:
        nav_items.insert(-1, (T["editor_dash"], "⚙"))
    nav_labels = [x[0] for x in nav_items]
    if st.session_state.get("main_navigation") not in nav_labels:
        st.session_state["main_navigation"] = T["overview"]
    for nav_label, nav_icon in nav_items:
        is_active = st.session_state.get("main_navigation") == nav_label
        if st.button(f"{nav_icon}   {nav_label}", key="nav_"+nav_label, use_container_width=True, type="primary" if is_active else "secondary"):
            st.session_state["main_navigation"] = nav_label
            st.rerun()
    page = st.session_state["main_navigation"]

    # Track which learning sections each signed-in user opens.
    log_page_visit(user.get("id"), page, DB_PATH)

    st.divider()

    if st.button(
        "↩ " + T["logout"],
        use_container_width=True
    ):
        st.session_state.user = None
        st.rerun()

    st.caption("Prototype v2.0")


results = get_user_results(user["id"])

score_values = [
    round(r["score"] / max(r["total"], 1) * 100)
    for r in results
]

avg_score = (
    round(sum(score_values) / len(score_values), 1)
    if score_values else 0
)


# =====================================================
# REUSABLE PLOT STYLE
# =====================================================

def style_chart(fig):
    fig.update_layout(
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        font=dict(
            family="Inter",
            color="#24345f"
        ),
        title_font=dict(
            color="#101b42",
            size=17
        ),
        margin=dict(l=15, r=15, t=55, b=15),
        xaxis=dict(
            gridcolor="#e5eafa",
            zerolinecolor="#e5eafa"
        ),
        yaxis=dict(
            gridcolor="#e5eafa",
            zerolinecolor="#e5eafa"
        )
    )
    return fig
# =====================================================
# AI CONCEPT MAPPER
# =====================================================
if page == T["concept_mapper"]:
    def _concept_gemini_key():
        try:
            key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            key = ""
        return str(key or os.getenv("GEMINI_API_KEY", "")).strip()

    # These adapters match the signatures already used by the AI Quiz Generator.
    # The existing helpers expect the Gemini API key as a positional argument.
    def _concept_chapters(student_class, subject, edition="2025-26", board=None):
        api_key = _concept_gemini_key()
        if not api_key:
            raise ValueError("GEMINI_API_KEY Streamlit Secrets માં ઉમેરો.")
        return generate_ncert_chapters(student_class, subject, api_key, edition, board=board)

    def _concept_topics(student_class, subject, chapter, edition="2025-26", board=None):
        api_key = _concept_gemini_key()
        if not api_key:
            raise ValueError("GEMINI_API_KEY Streamlit Secrets માં ઉમેરો.")
        return generate_ncert_topics(student_class, subject, chapter, api_key, edition, board=board)

    def _concept_profile(student_id):
        with db() as conn:
            quizzes = conn.execute("SELECT subject,topic,score,total FROM quiz_results WHERE user_id=? ORDER BY created_at DESC LIMIT 30", (student_id,)).fetchall()
        profile = {"recent_quiz_results":[{"subject":r["subject"],"topic":r["topic"],"percent":round(100*r["score"]/max(1,r["total"]))} for r in quizzes]}
        # Mind Power scores are used only as practice-history signals, never as IQ or intelligence labels.
        try:
            with sqlite3.connect("mind_power.db") as mp:
                mp.row_factory = sqlite3.Row
                rows = mp.execute("SELECT game,accuracy,played_at FROM results WHERE username=? ORDER BY played_at DESC LIMIT 30", (str(user.get("username", "")).strip().lower(),)).fetchall()
            profile["mind_power_practice"] = [{"game":r["game"],"accuracy":r["accuracy"],"date":r["played_at"]} for r in rows]
        except Exception:
            profile["mind_power_practice"] = []
        return profile
    def _log_concept_activity(event_type, subject, chapter, detail):
        log_learning_event(user.get("id"), event_type, subject, chapter, detail, DB_PATH)
    render_concept_mapper(st, user, _concept_chapters, _concept_topics, _concept_profile, default_language=st.session_state.get("language", "English"), event_logger=_log_concept_activity)

# =====================================================
# SCHOOL EXAMINATION MARKS
# =====================================================
if page == T["school_marks"]:
    render_school_marks(st, user, DB_PATH)

# =====================================================
# EDITOR DASHBOARD
# =====================================================
if is_editor and page == T["editor_dash"]:
    st.markdown("## 🛡️ Editor Dashboard")
    st.caption("Authorized school data management")
    render_school_marks(st, user, DB_PATH)
    with db() as _editor_con:
        _editor_students = [dict(r) for r in _editor_con.execute("SELECT id,full_name,grade FROM users WHERE role='Student' ORDER BY full_name").fetchall()]
    render_health_teacher_report(st, _editor_students)
    render_learning_activity_report(st, DB_PATH, _editor_students)

# =====================================================
# HEALTH POWER AI
# =====================================================
if page == T["health"]:
    render_health_power(
        st,
        student_id=str(user["id"])
    )

 
# =====================================================
# MIND POWER DASHBOARD
# =====================================================
if page == T["mind"]:
    render_mind_power(user, get_supabase_client())


# =====================================================
# PREMIUM HOME DASHBOARD
# FUTURE LEARNING HUB
# =====================================================

if page == T["overview"]:

    st.markdown("""
    <style>
    .home-hero {
        background:
        radial-gradient(circle at 15% 50%, rgba(0,210,255,.24),transparent 34%),
        radial-gradient(circle at 85% 10%, rgba(63,105,255,.22),transparent 36%),
        linear-gradient(115deg,#06152f,#0b2348 58%,#101b3b) !important;
        border:1px solid #168dff !important;
        border-radius:22px;
        padding:28px;
        min-height:205px;
        box-shadow:0 10px 30px rgba(0,80,180,.25);
        position:relative;
        overflow:hidden;
    }


    .home-hero h1 {
        color:#F4F8FF !important;
        font-size:clamp(25px,3vw,38px);
        font-weight:850;
        margin:12px 0 5px;
        text-shadow:0 2px 12px rgba(0,190,255,.22);
    }

    .home-hero p {
        color:#C6DDF7 !important;
        font-size:16px;
        margin:5px 0;
    }

    .hero-label {
        display:inline-block;
        background:rgba(0,180,255,.15);
        color:#00d4ff;
        padding:7px 15px;
        border-radius:30px;
        font-weight:800;
        font-size:13px;
    }

    .hero-art {
        position:absolute;
        right:25px;
        top:25px;
        font-size:95px;
        filter:drop-shadow(0 8px 12px rgba(80,80,200,.2));
    }

    .home-section {
        color:#42D9FF !important;
        font-size:21px;
        font-weight:800;
        margin:8px 0 13px;
        text-shadow:0 0 10px rgba(0,190,255,.18);
    }
    .quick-card {
    background:rgba(5,20,55,.90)!important;

    border:1px solid #00BFFF!important;

    color:white!important;

    border-radius:18px;

    box-shadow:
    0 0 15px rgba(0,191,255,.25);
    }

    .quick-card:hover {
        transform:translateY(-3px);
        box-shadow:0 8px 20px rgba(90,100,180,.15);
    }

    .quick-icon {
        font-size:30px;
        margin-bottom:8px;
    }

    .quick-title {
        color:#B9EFFF !important;
        font-weight:800;
        font-size:15px;
    }


    .quick-sub {
        color:#B6CAE5 !important;
        font-size:12px;
    }


    .focus-item {
        background:linear-gradient(110deg,#081a37,#10284b) !important;
        border-radius:12px;
        padding:10px 13px;
        margin:8px 0;
        color:#EAF5FF !important;
        border:1px solid rgba(35,170,255,.55) !important;
    }

   .remember-card {
    background:
        linear-gradient(
        135deg,
        #071B3A,
        #101D4A
        ) !important;

    border:1px solid #00BFFF!important;
    }

    .remember-card h3 {
        color:#8DEBFF !important;
        font-size:18px;
    }

    .remember-card p {
        color:#E2F1FF !important;
        font-size:17px;
        font-weight:700;
    }
    /* OVERVIEW DASHBOARD: dark premium theme + readable text */
    .home-hero, .home-hero * { color-scheme: dark; }
    .home-hero .hero-label { color:#00D9FF !important; background:rgba(0,190,255,.13) !important; }
    .home-section { color:#42D9FF !important; }
    .home-section span, .home-section div { color:#42D9FF !important; }
    .focus-item, .focus-item * { color:#EAF5FF !important; }
    .quick-card, .quick-card * { color:#EAF5FF !important; }
    .quick-title { color:#B9EFFF !important; }
    .quick-sub { color:#B6CAE5 !important; }
    .remember-card, .remember-card * { color:#EAF5FF !important; }
    .remember-card h3 { color:#8DEBFF !important; }

    /* =====================================
   AB SCHOOL LOOP AI - TEXT VISIBILITY
   ===================================== */

/* HERO SECTION */
.hero, .mind-banner {
    background: rgba(3, 15, 48, 0.88) !important;
    border: 1px solid #168DFF !important;
    box-shadow: 0 0 22px rgba(0, 140, 255, 0.35) !important;
}

.hero h1, .mind-banner h1,
.hero p, .mind-banner p,
.hero span, .mind-banner span {
    color: #FFFFFF !important;
}

/* ALL MAIN TEXT */
[data-testid="stMain"] p,
[data-testid="stMain"] label,
[data-testid="stMain"] li,
[data-testid="stMain"] span {
    color: #EAF4FF;
}

/* SECTION HEADINGS */
.section-title,
.kicker,
.stMarkdown h1,
.stMarkdown h2,
.stMarkdown h3 {
    color: #FFFFFF !important;
    text-shadow: 0 0 10px rgba(0, 160, 255, 0.4);
}

/* METRIC CARDS */
[data-testid="stMetric"] {
    background: rgba(3, 18, 52, 0.92) !important;
    border: 1px solid #168DFF !important;
}

[data-testid="stMetricLabel"],
[data-testid="stMetricValue"],
[data-testid="stMetricDelta"] {
    color: #FFFFFF !important;
}

/* PROGRESS AND FOCUS CARDS */
.tip-card,
.activity-card,
.small-note {
    background: rgba(4, 20, 55, 0.92) !important;
    color: #FFFFFF !important;
    border: 1px solid #168DFF !important;
}

.tip-card *,
.activity-card *,
.small-note * {
    color: #FFFFFF !important;
}

/* CONTAINERS */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(3, 15, 45, 0.88) !important;
    border: 1px solid rgba(0, 170, 255, 0.7) !important;
}

/* INPUT TEXT */
.stTextInput input,
.stTextArea textarea {
    color: #FFFFFF !important;
}
    </style>
    """, unsafe_allow_html=True)

    # -------------------------------------------------
    # HERO BANNER
    # -------------------------------------------------
    st.markdown(f"""
    <div class="home-hero">
    <div class="hero-label">
        🎓 WELCOME BACK, {user['full_name'].upper()}!
    </div>
    <h1>AB SCHOOL LOOP AI</h1>
    <h2 style="
        color:#3978ee;
        font-size:25px;
        font-weight:850;
        margin:5px 0;">
        Learn &nbsp; • &nbsp;
        <span style="color:#08a9d9;">Grow</span>
        &nbsp; • &nbsp;
        <span style="color:#9250ed;">Thrive</span>
    </h2>
    <p>Your Smart Learning Partner for a Brighter Future ✨</p>
    <p style="font-size:13px;">
        STUDENT GROWTH · SMART LEARNING · MIND POWER
    </p>
    <div class="hero-art">
        <img src="data:image/png;base64,{logo_base64}" style="width:280px; height:auto; border-radius:155px;">
    </div>
</div>
""", unsafe_allow_html=True)

    # -------------------------------------------------
    # DASHBOARD METRICS
    # -------------------------------------------------

    total_attempts = len(results)

    total_correct = sum(
        r["score"] for r in results
    )

    total_questions = sum(
        r["total"] for r in results
    )

    learning_score = (
        round(total_correct / total_questions * 100)
        if total_questions else 0
    )

    brain_energy = user.get("energy") or "Ready"

    m1, m2, m3, m4 = st.columns(4)

    with m1:
        st.metric(
            "🎯 Learning Score",
            f"{learning_score}%" if results else "—"
        )

    with m2:
        st.metric(
            "⚡ Brain Energy",
            brain_energy
        )

    with m3:
        st.metric(
            "🏆 Quiz Attempts",
            total_attempts
        )

    with m4:
        st.metric(
            "⭐ Growth Points",
            total_attempts * 10
        )

    st.write("")

    # -------------------------------------------------
    # PROGRESS GRAPH
    # -------------------------------------------------

    left, right = st.columns([1.08, 1])

    with left:

        with st.container(border=True):

            st.markdown(
                '<div class="home-section">'
                '📊 Your Learning Progress'
                '</div>',
                unsafe_allow_html=True
            )

            if results:

                graph_data = list(reversed(results))

                graph_df = pd.DataFrame({
                    "Attempt": [
                        f"Test {i+1}"
                        for i in range(len(graph_data))
                    ],
                    "Score": [
                        round(
                            r["score"] /
                            max(r["total"], 1) * 100
                        )
                        for r in graph_data
                    ]
                })

                fig = px.area(
                    graph_df,
                    x="Attempt",
                    y="Score",
                    range_y=[0, 100],
                    markers=True
                )

                fig.update_traces(
                    line=dict(
                        color="#438cf7",
                        width=3
                    ),
                    fillcolor="rgba(67,140,247,.20)",
                    marker=dict(
                        color="#9250ed",
                        size=8
                    )
                )

                fig.update_layout(
                    height=280,
                    showlegend=False,
                    yaxis_title="Score (%)",
                    xaxis_title="",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=5,r=10,t=20,b=5),
                    font=dict(color="#24345f"),
                    yaxis=dict(
                        range=[0,100],
                        gridcolor="#e3eafa"
                    ),
                    xaxis=dict(
                        gridcolor="#e3eafa"
                    )
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            else:

                st.info(
                    "Complete your first quiz to see "
                    "your learning progress here."
                )

    # -------------------------------------------------
    # TODAY'S FOCUS
    # -------------------------------------------------

    with right:

        with st.container(border=True):

            st.markdown(
                '<div class="home-section">'
                '💡 Today’s Focus'
                '</div>',
                unsafe_allow_html=True
            )

            focus_tasks = [
                "Revise one difficult subject",
                "Attempt 10 practice questions",
                "Complete one Mind Power activity",
                "Stay positive and focused"
            ]

            for i, task in enumerate(focus_tasks):

                st.markdown(
                    '<div class="focus-item">'
                    '✨ &nbsp; ' + task +
                    '</div>',
                    unsafe_allow_html=True
                )

            st.caption(
                "Small steps every day create progress."
            )

    st.write("")

    # -------------------------------------------------
    # QUICK ACCESS
    # -------------------------------------------------

    st.markdown(
        '<div class="home-section">'
        '🚀 Quick Access'
        '</div>',
        unsafe_allow_html=True
    )

    q1, q2, q3, q4 = st.columns(4)
    quick_items = [
    (q1,"🧠","Mind Power","Brain Games & Focus",T["mind"],"#071B3A"),
    (q2,"🧩","AI Quiz","Practice & Test",T["quiz"],"#071B3A"),
    (q3,"😊","AI Coach","Get Guidance",T["coach"],"#071B3A"),
    (q4,"📊","Analytics","Track Progress",T["analytics"],"#071B3A"),
]

    for col, icon, title, subtitle, target_page, color in quick_items:
        with col:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="quick-card" style="background:{color};">
                        <div class="quick-icon">{icon}</div>
                        <div class="quick-title">{title}</div>
                        <div class="quick-sub">{subtitle}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                st.button(
                    f"Open {title} →",
                    key=f"quick_access_{title.lower().replace(' ', '_')}",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=(target_page,)
                )

    st.write("")

    # -------------------------------------------------
    # BOTTOM REMEMBER SECTION
    # -------------------------------------------------

    r1, r2 = st.columns([2.5, 1])

    with r1:

        with st.container(border=True):

            st.markdown(
                "### 🌟 Your Growth Journey"
            )

            st.write(
                "Learn something new. Practise consistently. "
                "Reflect on your progress. Keep improving."
            )

            st.progress(
                min(learning_score / 100, 1.0)
            )

            st.caption(
                f"Your current quiz accuracy: "
                f"{learning_score}%"
                if results else
                "Your progress will appear after your first quiz."
            )

    with r2:

        st.markdown("""
        <div class="remember-card">
            <h3>⭐ Remember</h3>
            <p>Dream Big.<br>Study Smart!</p>
            <div style="
                text-align:right;
                font-size:25px;
                color:#7654e8;">
                ♡
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div class="footer">
        AB SCHOOL LOOP AI <br>
        LEARN → GROW → THRIVE
    </div>
    """, unsafe_allow_html=True)

# =====================================================
# PREMIUM LEARNING DASHBOARD - AB SCHOOL LOOP AI
# School marks are read from the Editor-controlled school_exam_marks table.
# No student-entered marks or manual score sliders are used here.

if page == T["learning"]:
    st.markdown("""
    <style>
    .ld-hero{background:radial-gradient(circle at 85% 15%,rgba(34,211,238,.18),transparent 34%),linear-gradient(115deg,#e5f2ff,#e9e9ff 55%,#f1f8ff);border:1px solid #b8d9f5;border-radius:22px;padding:28px 30px;margin:4px 0 22px;box-shadow:0 10px 28px rgba(52,95,160,.12)}
    .ld-hero h1{color:#17345c!important;font-size:clamp(26px,3vw,38px);font-weight:850;margin:8px 0}.ld-hero p{color:#345779!important;margin:4px 0}
    .ld-panel{background:linear-gradient(135deg,#101e36,#172b49 55%,#123c55);border:1px solid #2879a5;border-radius:18px;padding:20px;margin:8px 0 16px;color:#edf7ff;box-shadow:0 8px 24px rgba(0,0,0,.18)}
    .ld-panel h3{color:#e8f7ff!important}.ld-panel p{color:#b9d9ee!important}
    </style>""", unsafe_allow_html=True)
    st.markdown("""
    <div class="ld-hero"><div style="color:#087eaa;font-size:11px;letter-spacing:2.5px;font-weight:800">02 / LEARNING INTELLIGENCE</div>
    <h1>🎓 Learning Dashboard</h1><p>Official school marks · Subject progress · Personalized next steps</p>
    <p><b>Your progress is based on marks entered by an authorized Editor.</b></p></div>
    """, unsafe_allow_html=True)

    if user.get("role") != "Student":
        st.info("Student Learning Dashboard displays each student's own school marks. Use Teacher Dashboard or Editor Dashboard for class-wide information.")
    else:
        student_class = user.get("grade") or "Not applicable"
        subject_map = {
            "Class 9":["Mathematics","Science","Social Science","English","Gujarati","Hindi"],
            "Class 10":["Mathematics","Science","Social Science","English","Gujarati","Hindi"],
            "Class 11":["Physics","Chemistry","Mathematics","Biology","English","Gujarati"],
            "Class 12":["Physics","Chemistry","Mathematics","Biology","English","Gujarati"],
        }
        summaries, raw_marks = summarize_student_marks(DB_PATH, user["id"])
        by_subject = {item["subject"]: item for item in summaries}
        if student_class in ("Class 11", "Class 12"):
            st.markdown("### 🚀 Science Stream View")
            stream_options = ["PCM", "PCB", "PCMB"]
            if "learning_stream" not in st.session_state:
                st.session_state.learning_stream = "PCM"
            stream = st.segmented_control("Select your stream", stream_options, key="learning_stream_select", default=st.session_state.learning_stream)
            if stream:
                st.session_state.learning_stream = stream
            stream_subjects = {
                "PCM":["Physics","Chemistry","Mathematics","English"],
                "PCB":["Physics","Chemistry","Biology","English"],
                "PCMB":["Physics","Chemistry","Mathematics","Biology","English"],
            }
            visible_subjects = stream_subjects.get(st.session_state.learning_stream, stream_subjects["PCM"])
        else:
            visible_subjects = subject_map.get(student_class, [])

        st.markdown(f"### 📚 {student_class} — Subject-wise School Performance")
        if not summaries:
            st.info("Your school marks will appear here after the Editor enters your test results. You cannot enter or change school marks from the Student account.")
        else:
            visible_summaries = [by_subject[x] for x in visible_subjects if x in by_subject]
            if not visible_summaries:
                visible_summaries = summaries
            total_earned = sum(x["marks"] for x in visible_summaries)
            total_possible = sum(x["total"] for x in visible_summaries)
            overall = round(100 * total_earned / total_possible, 1) if total_possible else 0
            strong = sum(1 for x in visible_summaries if x["percentage"] >= 75)
            support = sum(1 for x in visible_summaries if x["percentage"] < 50)
            m1,m2,m3,m4 = st.columns(4)
            m1.metric("School Marks Average", f"{overall}%")
            m2.metric("Subjects Recorded", len(visible_summaries))
            m3.metric("Strong Subjects", strong)
            m4.metric("Need More Practice", support)

            chart_df = pd.DataFrame([{"Subject":x["subject"],"Average (%)":x["percentage"],"Exams":x["exams"]} for x in visible_summaries])
            fig = px.bar(chart_df, x="Subject", y="Average (%)", range_y=[0,100], color="Average (%)", color_continuous_scale=["#F28AA7","#F3C66B","#31B98A"], title="Editor-entered School Exam Performance")
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color="#173b62",height=330,margin=dict(t=45,b=15,l=15,r=15))
            fig.update_yaxes(gridcolor="#d6e5f3")
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(chart_df, use_container_width=True, hide_index=True)

            weakest = min(visible_summaries, key=lambda x:x["percentage"])
            strongest = max(visible_summaries, key=lambda x:x["percentage"])
            st.markdown("### 🎯 Personalized Study Focus")
            st.markdown(f"<div class='ld-panel'><h3>Priority subject: {html.escape(weakest['subject'])}</h3><p>Recorded school average: {weakest['percentage']}% · Review the chapter concepts, solve practice questions, and discuss difficult mistakes with your teacher.</p><p>Current strength: {html.escape(strongest['subject'])} ({strongest['percentage']}%). Keep revising it regularly.</p></div>", unsafe_allow_html=True)
            plan_rows=[]
            for item in sorted(visible_summaries,key=lambda x:x["percentage"]):
                if item["percentage"] < 50: next_step="Rebuild foundations and practise a few basic questions each study session."
                elif item["percentage"] < 75: next_step="Revise key concepts and solve mixed application questions."
                else: next_step="Maintain spaced revision and attempt higher-level practice."
                plan_rows.append({"Subject":item["subject"],"School average":f"{item['percentage']}%","Recommended next step":next_step})
            st.dataframe(pd.DataFrame(plan_rows),use_container_width=True,hide_index=True)

            st.markdown("### 🧾 School Examination History")
            history_df = pd.DataFrame(raw_marks)
            if not history_df.empty:
                history_df = history_df.rename(columns={"exam_name":"Exam","subject":"Subject","marks":"Marks obtained","total_marks":"Total marks","updated_at":"Last updated"})
                show_cols=[c for c in ["Exam","Subject","Marks obtained","Total marks","Last updated"] if c in history_df.columns]
                st.dataframe(history_df[show_cols],use_container_width=True,hide_index=True)
                st.download_button("⬇️ Download School Marks Report",history_df[show_cols].to_csv(index=False).encode("utf-8-sig"),file_name="school_marks_report.csv",mime="text/csv",key=f"school_marks_report_{user['id']}")
            st.caption("These are school examination marks entered by an authorized Editor. AI Quiz scores remain in the separate Quiz and Analytics records.")

        st.markdown("### 🔐 Marks permissions")
        st.caption("Student accounts can view school marks only. Only an authorized Editor can add or update school examination marks. Quiz results are saved separately when a quiz is completed.")

# END LEARNING DASHBOARD
# =====================================================

# =====================================================
# AI QUIZ GENERATOR
# =====================================================

elif page == T["quiz"]:

    # Quiz-only visual system. Other pages and the global website theme stay unchanged.
    st.markdown("""
    <style>
    .quiz-hero {
        position: relative; overflow: hidden; padding: 30px 32px 27px;
        border: 1px solid rgba(72,229,255,.42); border-radius: 24px;
        background: radial-gradient(circle at 88% 12%, rgba(115,83,255,.35), transparent 32%),
                    radial-gradient(circle at 8% 100%, rgba(0,190,255,.20), transparent 35%),
                    linear-gradient(120deg, rgba(7,24,55,.98), rgba(15,25,62,.96));
        box-shadow: 0 18px 48px rgba(0,0,0,.28), inset 0 1px 0 rgba(255,255,255,.08);
        margin: 4px 0 22px;
    }
    .quiz-hero .eyebrow { color:#6CEBFF; letter-spacing:2.5px; font-size:11px; font-weight:800; }
    .quiz-hero h1 { color:#fff !important; font-size:clamp(28px,4vw,42px); margin:10px 0 7px; font-weight:850; }
    .quiz-hero p { color:#D6E9FF !important; font-size:15px; margin:0; max-width:760px; }
    .quiz-steps { display:flex; flex-wrap:wrap; gap:9px; margin-top:22px; }
    .quiz-step { padding:7px 12px; border:1px solid rgba(119,205,255,.30); border-radius:30px;
        background:rgba(7,18,43,.52); color:#E9F7FF; font-size:12px; font-weight:700; }
    .quiz-step b { color:#69E8FF; margin-right:5px; }
    .quiz-section-title { color:#EAF5FF; font-weight:800; font-size:19px; margin:6px 0 3px; }
    .quiz-section-sub { color:#B8D2EF; font-size:13px; margin-bottom:12px; }
    div[data-testid="stSelectbox"] [data-baseweb="select"] > div {
        min-height:48px; border-radius:13px !important; border:1px solid rgba(72,169,255,.65) !important;
        background:linear-gradient(135deg,#10294B,#122448) !important;
    }
    .quiz-note { padding:12px 15px; border-radius:13px; border:1px solid rgba(72,229,255,.25);
        background:rgba(13,42,73,.62); color:#D8ECFF; font-size:13px; }
    .quiz-mini { color:#80E9FF; font-size:11px; font-weight:800; letter-spacing:1.7px; }
    </style>
    <div class="quiz-hero">
      <div class="eyebrow">AB SCHOOL LOOP AI · SMART ASSESSMENT STUDIO</div>
      <h1>✦ AI Quiz Generator</h1>
      <p>Your class. Your NCERT chapter. Your next level. Choose a subject, chapter and topic — your personalised quiz is created automatically.</p>
      <div class="quiz-steps">
        <span class="quiz-step"><b>01</b> SUBJECT</span>
        <span class="quiz-step"><b>02</b> CHAPTER</span>
        <span class="quiz-step"><b>03</b> TOPIC</span>
        <span class="quiz-step"><b>04</b> YOUR QUIZ</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    student_class = str(user.get("grade") or "").strip()
    class_subjects = {
        "Class 9": ["Mathematics", "Science", "Social Science", "English", "Hindi"],
        "Class 10": ["Mathematics", "Science", "Social Science", "English", "Hindi"],
        "Class 11": ["Physics", "Chemistry", "Mathematics", "Biology", "Accountancy", "Business Studies", "Economics", "English", "Hindi"],
        "Class 12": ["Physics", "Chemistry", "Mathematics", "Biology", "Accountancy", "Business Studies", "Economics", "English", "Hindi"]
    }
    allowed_subjects = class_subjects.get(student_class, [])

    if user.get("role") != "Student":
        st.info("The personalised student quiz is available from a student account.")
    elif not allowed_subjects:
        st.warning("Your class is not set in your profile. Please ask your teacher to update your class.")
    else:
        try:
            try:
                quiz_api_key = st.secrets["GEMINI_API_KEY"]
            except Exception:
                quiz_api_key = os.getenv("GEMINI_API_KEY")
            if not quiz_api_key:
                raise ValueError("Quiz service is not configured. Add GEMINI_API_KEY to Streamlit Secrets.")

            st.markdown(f'<div class="quiz-mini">YOUR PERSONAL LEARNING PATH</div><div class="quiz-section-title">{student_class} · Select your syllabus</div><div class="quiz-section-sub">Your class is detected from your signed-in student profile.</div>', unsafe_allow_html=True)

            with st.container(border=True):
                col_a, col_b = st.columns([1, 1])
                with col_a:
                    st.caption("STEP 01 · SUBJECT")
                    subject = st.selectbox("Choose Subject", allowed_subjects, key=f"quiz_subject_{user['id']}_{student_class}")
                with col_b:
                    st.caption("STEP 02 · CHAPTERS")
                    chapters_key = f"ncert_chapters_{student_class}_{subject}"
                    if chapters_key not in st.session_state:
                        with st.spinner(f"Loading all {student_class} {subject} chapters..."):
                            st.session_state[chapters_key] = generate_ncert_chapters(student_class, subject, quiz_api_key, "2025-26")
                    chapters = st.session_state[chapters_key]
                    if not chapters:
                        st.warning("The NCERT chapter list could not be verified for this subject and edition. Please check the official NCERT textbook portal.")
                        selected_chapters = []
                    else:
                        selected_chapters = st.multiselect(
                            "Choose Chapters (you can select more than one)",
                            options=chapters,
                            default=[],
                            key=f"quiz_chapters_{user['id']}_{student_class}_{subject}"
                        )

                topic_options = []
                topic_to_chapter = {}
                if selected_chapters:
                    st.divider()
                    st.caption("STEP 03 · TOPICS")
                    with st.spinner("Loading all topics from every selected chapter..."):
                        for selected_chapter in selected_chapters:
                            topics_key = f"ncert_topics_{student_class}_{subject}_{selected_chapter}"
                            if topics_key not in st.session_state:
                                st.session_state[topics_key] = generate_ncert_topics(
                                    student_class, subject, selected_chapter, quiz_api_key, "2025-26"
                                )
                            for topic_name in st.session_state[topics_key]:
                                display_topic = f"{selected_chapter} — {topic_name}"
                                if display_topic not in topic_to_chapter:
                                    topic_options.append(display_topic)
                                    topic_to_chapter[display_topic] = (selected_chapter, topic_name)

                    if topic_options:
                        selected_topics = st.multiselect(
                            "Choose Topics (all topics are available; select the ones for your quiz)",
                            options=topic_options,
                            default=topic_options,
                            key=f"quiz_topics_{user['id']}_{student_class}_{subject}_{'|'.join(selected_chapters)}"
                        )
                    else:
                        selected_topics = []
                        st.warning("Topics could not be loaded for the selected chapters. Please try again.")
                else:
                    selected_topics = []

                st.markdown('<div class="quiz-note">✨ <b>Smart quiz mode:</b> No notes to paste. Questions, difficulty and question count are selected automatically from your selected NCERT chapters and topics.</div>', unsafe_allow_html=True)
                generate_clicked = st.button(
                    "⚡ Generate My Personalised Quiz",
                    type="primary",
                    use_container_width=True,
                    disabled=not bool(selected_chapters and selected_topics),
                    key=f"generate_ncert_quiz_{user['id']}"
                )

            if generate_clicked and selected_chapters and selected_topics:
                try:
                    history = get_recent_quiz_questions(user["id"], subject, 50)
                    own_results = get_user_results(user["id"])
                    subject_results = [r for r in own_results if r["subject"] == subject]
                    performance = {}
                    if subject_results:
                        recent = subject_results[:5]
                        performance = {
                            "recent_average_percent": round(sum((r["score"] / max(r["total"], 1)) * 100 for r in recent) / len(recent), 1),
                            "recent_attempts": len(recent),
                            "instruction": "Use more foundational questions below 50%; balanced practice from 50-79%; more reasoning and challenging questions at 80% or above."
                        }

                    selected_topic_context = []
                    for selected_topic in selected_topics:
                        selected_chapter, topic_name = topic_to_chapter[selected_topic]
                        selected_topic_context.append(f"Chapter: {selected_chapter}\nSelected topic: {topic_name}")

                    chapter_topic_text = "\n\n".join(selected_topic_context)
                    curriculum_context = (
                        f"NCERT academic session 2025-26. Class: {student_class}. Subject: {subject}.\n"
                        "Generate questions ONLY from the following selected chapter/topic combinations. "
                        "Cover every selected topic and do not skip any selected chapter.\n\n"
                        f"{chapter_topic_text}\n\n"
                        "Use standard NCERT textbook knowledge for the exact class, subject, chapters and topics. "
                        "No student notes were supplied. Do not ask the student to paste notes."
                    )
                    quiz_title = f"{len(selected_chapters)} chapters · {len(selected_topics)} topics"
                    with st.spinner("Building your fresh NCERT practice quiz..."):
                        generated = generate_ai_quiz(
                            quiz_api_key, student_class, subject,
                            quiz_title, curriculum_context,
                            history, performance
                        )
                    questions = generated["questions"]
                    save_quiz_questions(user["id"], subject, quiz_title, questions)
                    st.session_state.active_quiz = {
                        "owner_id": user["id"], "subject": subject,
                        "topic": quiz_title,
                        "language": generated.get("language", "Auto-detected"),
                        "questions": questions
                    }
                    st.session_state.pop("last_quiz_review", None)
                    st.session_state.pop("last_quiz_score", None)
                    st.rerun()
                except Exception as exc:
                    st.error(f"Quiz could not be generated: {exc}")
        except Exception as exc:
            st.error(f"The NCERT curriculum could not be loaded: {exc}")
            st.markdown("[Open the official NCERT textbook portal](https://ncert.nic.in/textbook.php)")

    quiz = st.session_state.get("active_quiz")
    if quiz and quiz.get("owner_id") == user["id"]:
        st.divider()
        st.markdown(f"### ✨ {quiz['subject']} · {quiz['topic']}")
        st.caption(f"{len(quiz['questions'])} questions · Language: {quiz.get('language', 'Automatically detected')} · Difficulty adapts automatically")
        with st.form("quiz_attempt_form"):
            answers = []
            for i, item in enumerate(quiz["questions"]):
                st.markdown(f"**Q{i+1}. {item['question']}**")
                st.caption(f"{item.get('difficulty', 'Medium')} · {item.get('concept', quiz['topic'])}")
                if item["type"] == "multiple_select":
                    selected = st.multiselect("Select all correct options", item["options"], key=f"quiz_{quiz['owner_id']}_{i}_{hash(quiz['topic'])}")
                    answers.append(selected)
                else:
                    answers.append(st.radio("Choose one answer", item["options"], key=f"quiz_{quiz['owner_id']}_{i}_{hash(quiz['topic'])}", index=None))
            submitted = st.form_submit_button("Submit Quiz", type="primary", use_container_width=True)

        if submitted:
            unanswered = [i + 1 for i, answer in enumerate(answers) if answer is None or answer == []]
            if unanswered:
                st.warning("Please answer every question before submitting. Missing: " + ", ".join(map(str, unanswered)))
            else:
                correct_count = 0
                review = []
                for answer, item in zip(answers, quiz["questions"]):
                    correct_options = [item["options"][idx] for idx in item["correct_answers"]]
                    if item["type"] == "multiple_select":
                        is_correct = set(answer) == set(correct_options)
                        your_answer = ", ".join(answer)
                    else:
                        your_answer = answer
                        is_correct = answer == correct_options[0]
                    correct_count += int(is_correct)
                    review.append({
                        "question": item["question"], "your_answer": your_answer,
                        "correct_answer": ", ".join(correct_options),
                        "explanation": item["explanation"], "is_correct": is_correct,
                        "difficulty": item.get("difficulty", "Medium"),
                        "concept": item.get("concept", quiz["topic"])
                    })
                save_result(user["id"], quiz["subject"], quiz["topic"], correct_count, len(answers))
                st.session_state.last_quiz_review = review
                st.session_state.last_quiz_score = {"score": correct_count, "total": len(answers), "subject": quiz["subject"], "topic": quiz["topic"]}
                st.session_state.pop("active_quiz", None)
                st.rerun()

    if st.session_state.get("last_quiz_review"):
        result = st.session_state.get("last_quiz_score", {})
        score = result.get("score", 0)
        total = result.get("total", len(st.session_state.last_quiz_review))
        st.divider()
        st.markdown("## 🏆 Your Quiz Performance")
        st.success(f"Score: {score}/{total} ({round(score / max(total, 1) * 100)}%)")
        st.progress(score / max(total, 1))
        for i, item in enumerate(st.session_state.last_quiz_review):
            with st.expander(f"Q{i+1}. {item['question']} — {'Correct' if item['is_correct'] else 'Review this answer'}", expanded=not item["is_correct"]):
                st.write(f"**Your answer:** {item['your_answer']}")
                st.write(f"**Correct answer:** {item['correct_answer']}")
                st.write(f"**Difficulty:** {item['difficulty']} · **Concept:** {item['concept']}")
                st.markdown("**Detailed solution**")
                st.write(item["explanation"])
        if score < total:
            st.info("Review the explanations above and practise the concepts where you lost marks.")
        else:
            st.success("Excellent work! You answered every question correctly.")


# =====================================================
# ADVANCED AI COACH - GOOGLE GEMINI AI
# =====================================================

elif page == T["coach"]:

    render_ai_advanced_coach(
        st,
        user,
        DB_PATH,
        get_supabase_client()
    )


# =====================================================
# PERFORMANCE ANALYTICS
# =====================================================
elif page == T["analytics"]:

    st.markdown(
        '<div class="kicker">05 / PERFORMANCE INTELLIGENCE</div>'
        '<div class="section-title">Performance Analytics</div>',
        unsafe_allow_html=True
    )

    if results:

        df = pd.DataFrame(results)

        df["Score (%)"] = (
            df["score"] / df["total"] * 100
        ).round(1)

        a, b, c = st.columns(3)

        a.metric("Attempts", len(df))
        b.metric(
            "Average",
            f"{df['Score (%)'].mean():.1f}%"
        )
        c.metric(
            "Best Score",
            f"{df['Score (%)'].max():.1f}%"
        )

        df["Attempt"] = range(1, len(df) + 1)

        fig = px.line(
            df.sort_values("id"),
            x="Attempt",
            y="Score (%)",
            markers=True,
            range_y=[0, 100],
            title="Quiz Score Trend"
        )

        fig.update_traces(
            line_color="#438cf7",
            marker_color="#9250ed"
        )

        style_chart(fig)
        st.plotly_chart(fig, use_container_width=True)

        by_subject = df.groupby(
            "subject", as_index=False
        )["Score (%)"].mean()

        fig2 = px.bar(
            by_subject,
            x="subject",
            y="Score (%)",
            title="Average by Subject",
            range_y=[0, 100]
        )

        fig2.update_traces(
            marker_color="#8c69e8"
        )

        style_chart(fig2)
        st.plotly_chart(fig2, use_container_width=True)

        st.dataframe(
            df[
                [
                    "subject", "topic",
                    "score", "total",
                    "Score (%)", "created_at"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "Complete your first quiz to unlock analytics."
        )


# =====================================================
# TEACHER DASHBOARD
# =====================================================

elif is_teacher and page == T["teacher_dash"]:

    st.markdown(
        '<div class="kicker">06 / TEACHER CONTROL ROOM</div>'
        '<div class="section-title">Teacher Dashboard</div>',
        unsafe_allow_html=True
    )

    with db() as conn:

        students = [
            dict(r) for r in conn.execute("""
            SELECT id,full_name,username,grade,goal,created_at
            FROM users
            WHERE role='Student'
            ORDER BY full_name
            """).fetchall()
        ]

    all_results = get_user_results()

    st.markdown("### 🏫 School Examination Marks · Read-only")
    render_school_marks(st, user, DB_PATH)
    render_health_teacher_report(st, students)
    render_learning_activity_report(st, DB_PATH, students)

    a, b, c = st.columns(3)

    a.metric("Registered Students", len(students))
    b.metric("Quiz Attempts", len(all_results))

    average = (
        sum(
            r["score"] / max(r["total"], 1) * 100
            for r in all_results
        ) / len(all_results)
        if all_results else 0
    )

    c.metric("Average Score", f"{average:.1f}%")

    st.markdown("### Student Directory")

    if students:

        st.dataframe(
            pd.DataFrame(students)[
                [
                    "full_name",
                    "username",
                    "grade",
                    "goal",
                    "created_at"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No student accounts yet.")

    st.markdown("### Recent Quiz Activity")

    if all_results:

        rdf = pd.DataFrame(all_results)

        rdf["Score (%)"] = (
            rdf["score"] / rdf["total"] * 100
        ).round(1)

        st.dataframe(
            rdf[
                [
                    "full_name",
                    "grade",
                    "subject",
                    "topic",
                    "Score (%)",
                    "created_at"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Class Activity CSV",
            rdf.to_csv(index=False).encode("utf-8-sig"),
            "teacher_activity.csv",
            "text/csv"
        )

    else:
        st.info("Quiz activity will appear here.")


# =====================================================
# VALUES & REFLECTION
# =====================================================

elif page == T["values"]:

    st.markdown(
        '<div class="kicker">07 / PERSONAL GROWTH</div>'
        '<div class="section-title">Values & Reflection</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "Reflect on learning, honesty, kindness and improvement."
    )

    prompts = [
        "What did I learn today?",
        "Where did I show patience or honesty?",
        "Who did I help or thank today?",
        "What is one small improvement for tomorrow?"
    ]

    with st.form("reflection_form"):

        answers = [
            st.text_area(
                prompt,
                max_chars=300,
                key=f"reflection_{i}"
            )
            for i, prompt in enumerate(prompts)
        ]

        submitted = st.form_submit_button(
            "Save Reflection",
            type="primary"
        )

    if submitted:

        combined = "\n".join(
            f"{p} {a.strip()}"
            for p, a in zip(prompts, answers)
            if a.strip()
        )

        if combined:
            save_reflection(user["id"], combined)
            st.success("Reflection saved successfully.")

        else:
            st.warning("Write at least one reflection.")


# =====================================================
# TRANSPARENT PROTOTYPE
# =====================================================

elif page == T["transparent"]:

    st.markdown(
        '<div class="kicker">08 / RESPONSIBLE DESIGN</div>'
        '<div class="section-title">Transparent Prototype</div>',
        unsafe_allow_html=True
    )

    st.warning(
        "This is a rule-based educational prototype, "
        "not a trained machine-learning model."
    )

    rules = pd.DataFrame([
        (
            "0–49%",
            "Needs support",
            "Core revision and guided practice"
        ),
        (
            "50–74%",
            "Growing",
            "Concept revision and mixed practice"
        ),
        (
            "75–100%",
            "Strong",
            "Spaced revision and challenge questions"
        )
    ], columns=[
        "Score Range",
        "Status",
        "Suggested Next Step"
    ])

    st.dataframe(
        rules,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("### What the Prototype Does")

    st.write("""
    - Stores local demo accounts in SQLite.
    - Uses a built-in question bank.
    - Checks quiz answers automatically.
    - Displays progress charts.
    - Provides rule-based coaching prompts.
    - Supports teacher and student views.
    - Does not diagnose health or measure intelligence.
    """)


# =====================================================
# PROJECT SHOWCASE
# =====================================================

elif page == T["showcase"]:

    st.markdown(
        '<div class="kicker">09 / PROJECT PRESENTATION</div>'
        '<div class="section-title">Project Showcase</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Problem Statement")

    st.write(
        "Students may find it difficult to decide what "
        "to practise next while balancing academic "
        "learning and everyday routines."
    )

    st.markdown("### Proposed Solution")

    st.write(
        "AB SCHOOL LOOP AI combines student learning, "
        "quiz generation, transparent coaching, reflection, "
        "teacher overview and performance analytics."
    )

    st.markdown("### System Architecture")

    st.code(
        "Student / Teacher → Login → Learning Inputs → "
        "Quiz / Rule Engine → Analytics → Reflection → "
        "Next Practice",
        language="text"
    )

    st.markdown("### Technology Stack")

    st.write(
        "Python · Streamlit · SQLite · Pandas · "
        "Plotly · ReportLab"
    )

    modules = st.columns(3)

    for col, icon, title, desc in zip(
        modules,
        ["🔐", "🧠", "📊"],
        ["Access", "Learning", "Insights"],
        [
            "Local login and role-based views.",
            "Question bank and coaching prompts.",
            "Progress charts and teacher activity."
        ]
    ):

        with col:
            with st.container(border=True):
                st.markdown(f"### {icon} {title}")
                st.write(desc)


# =====================================================
# ROADMAP & TEAM
# =====================================================

elif page == T["roadmap"]:

    st.markdown(
        '<div class="kicker">10 / EXECUTION PLAN</div>'
        '<div class="section-title">Roadmap & Team</div>',
        unsafe_allow_html=True
    )

    roadmap = pd.DataFrame([
        ("Week 1", 1, "Research and baseline assessment"),
        ("Week 2", 2, "UI and student registration"),
        ("Week 3", 3, "Quiz bank and coaching rules"),
        ("Week 4", 4, "Analytics and teacher dashboard"),
        ("Week 5", 5, "Testing and feedback"),
        ("Week 6", 6, "Final validation and presentation")
    ], columns=["Timeline", "Week", "Milestone"])

    st.dataframe(
        roadmap[["Timeline", "Milestone"]],
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        roadmap,
        x="Week",
        y="Timeline",
        orientation="h",
        color="Week",
        title="Six-Week Project Roadmap"
    )

    style_chart(fig)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Team Responsibilities")

    team = pd.DataFrame([
        ("Student 1", "Research and evaluation"),
        ("Student 2", "UI/UX and presentation"),
        ("Student 3", "Python and database"),
        ("Student 4", "Testing and documentation")
    ], columns=["Role", "Responsibility"])

    st.dataframe(
        team,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.markdown("### 📘 Marks-Based Study Assistant")

    subjects = [
        "Physics", "Chemistry",
        "Mathematics", "English"
    ]

    cols = st.columns(4)
    marks = {}

    for col, subject in zip(cols, subjects):

        with col:
            marks[subject] = st.number_input(
                subject,
                min_value=0,
                max_value=100,
                value=60,
                step=1,
                key=f"roadmap_{subject}"
            )

    if st.button(
        "Generate My Improvement Roadmap",
        type="primary",
        use_container_width=True
    ):

        weakest = min(marks, key=marks.get)
        average = sum(marks.values()) / len(marks)

        st.metric("Current Average", f"{average:.1f}%")

        st.success(
            f"Priority Subject: {weakest} "
            f"({marks[weakest]}%)"
        )

        advice = []

        for subject, mark in marks.items():

            if mark < 50:
                level = "Foundation Focus"
                next_step = (
                    "Revise definitions and worked examples; "
                    "solve 5 basic questions."
                )

            elif mark < 75:
                level = "Build Consistency"
                next_step = (
                    "Revise concepts and solve 8 mixed questions."
                )

            else:
                level = "Strengthen Mastery"
                next_step = (
                    "Use spaced revision and challenging questions."
                )

            advice.append(
                (subject, mark, level, next_step)
            )

        advice_df = pd.DataFrame(
            advice,
            columns=[
                "Subject",
                "Marks",
                "Level",
                "Recommended Next Steps"
            ]
        )

        st.dataframe(
            advice_df,
            use_container_width=True,
            hide_index=True
        )

        fig = px.bar(
            advice_df,
            x="Subject",
            y="Marks",
            color="Level",
            range_y=[0, 100],
            title="Subject-Wise Marks"
        )

        style_chart(fig)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Your Next 7-Day Action Plan")

        st.write(
            f"1. **Day 1–2:** Focus on {weakest}."
        )
        st.write(
            "2. **Day 3–4:** Practise all four subjects."
        )
        st.write(
            "3. **Day 5:** Review incorrect questions."
        )
        st.write(
            "4. **Day 6:** Take a short self-test."
        )
        st.write(
            "5. **Day 7:** Compare progress and set targets."
        )


# =====================================================
# JUDGE Q&A
# =====================================================

elif page == T["judge"]:

    st.markdown(
        '<div class="kicker">11 / PRESENTATION PREPARATION</div>'
        '<div class="section-title">Judge Questions & Answers</div>',
        unsafe_allow_html=True
    )

    qa = [
        (
            "What problem does your project solve?",
            "It helps students turn quiz results into "
            "clear next practice steps."
        ),
        (
            "Is this a real AI model?",
            "The current version is a transparent "
            "rule-based prototype, not a trained ML model."
        ),
        (
            "How does the quiz generator work?",
            "It selects questions from a reviewed "
            "subject and topic question bank."
        ),
        (
            "How is student progress shown?",
            "Quiz attempts are stored locally and "
            "displayed through score trends."
        ),
        (
            "How is student information handled?",
            "The demo stores information in a local "
            "SQLite database."
        ),
        (
            "What can be improved next?",
            "Curriculum-aligned question banks, "
            "stronger security and evaluated ML features."
        )
    ]

    for question, answer in qa:

        with st.expander(question):
            st.write(answer)


# =====================================================
# PROFILE + PDF REPORT
# =====================================================

st.divider()

with st.expander(
    "👤 Profile & PDF Report",
    expanded=False
):

    st.write(
        f"**Name:** {user['full_name']}  ·  "
        f"**Role:** {user['role']}  ·  "
        f"**Class:** {user['grade'] or '—'}"
    )

    if PDF_AVAILABLE:

        pdf_data = make_pdf(user, results)

        st.download_button(
            "📄 " + T["download"],
            pdf_data,
            "AB_SCHOOL_LOOP_AI_Report.pdf",
            "application/pdf",
            type="primary"
        )

    else:

        st.warning(
            "PDF library not installed. "
            "Run: pip install reportlab"
        )

    st.caption(
        "PDF report uses English text with ReportLab "
        "built-in fonts."
    )


# =====================================================
# FOOTER
# =====================================================
st.markdown("""
<div class="footer" style="text-align: center;">
    AB SCHOOL LOOP AI <br>
    Student Learning Support Prototype<br>
    Learn → Recall → Reflect → Improve
</div>
""", unsafe_allow_html=True)
# Botpress Chatbot
show_chatbot()
