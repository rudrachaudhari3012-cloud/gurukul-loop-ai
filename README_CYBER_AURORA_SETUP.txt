AB SCHOOL LOOP AI — CYBER AURORA / CONCEPT MAPPER / SCHOOL MARKS

INCLUDED
- app.py: latest app.py with Cyber Aurora Dark/Light switch, icon sidebar navigation, Concept Mapper route, School Marks route, Editor registration code check, and staff Health Power summary.
- ai_concept_mapper.py: AI-generated visual concept graph and chapter notebook using the existing Gemini key and existing NCERT helper functions.
- school_marks.py: Student read-only school marks; Editor can add/update marks and edit student name/class; changes are audit-logged.
- health_power.py: current Health Power with segmented selectors and a read-only staff report function. Existing student records are kept in health_power_ai.db.
- ai_coach.py, ai_advanced_coach.py, mind_power.py and supporting modules: latest copies from the supplied Library.
- logo.png and background.png: uploaded artwork with filenames expected by app.py.

GITHUB INSTALL
1. Back up the current GitHub repository before replacing files.
2. Extract this ZIP.
3. Replace app.py, health_power.py, ai_coach.py, ai_advanced_coach.py, mind_power.py, smart_learning.py, progress_analytics.py, learning_dashbord.py and requirements.txt with the matching package files.
4. Add ai_concept_mapper.py and school_marks.py as new files.
5. Replace logo.png and background.png with the supplied assets.
6. Do not upload any .db files, API keys, or Streamlit secrets.
7. Commit and wait for Streamlit Cloud to restart.

STREAMLIT SECRETS
Add/keep the following in Streamlit Cloud → App settings → Secrets:
EDITOR_ACCESS_CODE = "ABSCHOOLAI"
GEMINI_API_KEY = "YOUR_REAL_KEY"
SUPABASE_URL = "YOUR_EXISTING_URL"
SUPABASE_SERVICE_ROLE_KEY = "YOUR_EXISTING_SERVICE_ROLE_KEY"

Keep the real existing values. Never commit secrets to GitHub or paste them into chat.

IMPORTANT SCOPE / HONEST LIMITATIONS
- Python syntax compilation passed for all included Python modules. This is not a live Streamlit Cloud, browser, Gemini, or Supabase integration test.
- The theme and navigation are implemented in Streamlit. The sidebar itself opens/closes using Streamlit's native sidebar control; custom CSS cannot safely replace the host's native toggle with a guaranteed animated drawer.
- Health Power selectors are segmented controls, not fully custom card widgets in every section. The module also exposes a staff read-only summary for saved activity records.
- Streamlit's built-in st.audio player does not expose a dependable playback-ended callback. Music sessions are recorded only when the student explicitly saves them; a saved session is not proof that the full audio was played. Do not represent this as automatic completed-playback tracking.
- Health Power records are currently in a separate local SQLite file (health_power_ai.db). Local Streamlit Cloud files may not be durable across rebuilds. For production, migrate these tables and the school marks/audit tables to Supabase with row-level security policies.
- Editor access code is checked at account creation using Streamlit Secrets. Since it is a shared code, only share it with authorized staff; a production school system should use administrator-created Editor accounts or individual invitations.
- School marks are role-gated in the app. This is a prototype and not a substitute for database-level authorization/RLS. Do not enter confidential real student data until cloud persistence and access policies have been independently reviewed.
- AI Concept Mapper uses the configured Gemini API and the existing NCERT chapter/topic helpers. AI-generated curriculum lists and notes are not guaranteed to be a complete verified catalogue of every current GSEB/NCERT textbook. Confirm edition, class, subject, and chapter list against official current textbooks before presenting it as official.
- Some older legacy page text may remain English; the three language choices are not yet a complete translation of every legacy page.
- Music player, activity, food, sleep, BMI calculation, and mind practice remain educational/self-reported features; they are not medical diagnosis or standardized IQ testing.

ROLLBACK
If deployment fails, restore the backed-up app.py and module files from GitHub history. Do not delete existing Supabase tables or database backups.
