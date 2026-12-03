AB SCHOOL LOOP AI — COMPLETE CODE PACKAGE

PACKAGE CONTENTS
- app.py — main Streamlit app, role-aware navigation, theme switch, dashboards and app routing.
- ai_coach.py — Gemini-backed AI chat, quiz and curriculum helper functions.
- ai_advanced_coach.py — learning activity logging and student/teacher summaries.
- ai_concept_mapper.py — concept map and original chapter notebook workflow.
- school_marks.py — Editor-managed school examination marks and read-only student/teacher views.
- health_power.py — Health Power module and staff activity report.
- mind_power.py — Word Memory, Colour Strategy, Brain Rotator, Detective Mind, Math Ninja and reports.
- requirements.txt — Python dependencies.
- .streamlit/config.toml — Streamlit default theme baseline; in-app switch controls the final look.

INSTALL USING GITHUB WEBSITE (NO VS CODE REQUIRED)
1. Download and extract this ZIP on your computer.
2. Open your GitHub repository and first download/keep a backup of the current repository.
3. Replace the listed Python files and requirements.txt with the files from this ZIP.
4. Create a folder named .streamlit in the repository if it does not exist, then upload config.toml into it.
5. Keep any existing logo.png and background.png files in the repository root. They are optional assets; the app has fallbacks if they are absent.
6. Do not upload .db files, API keys, passwords, or service-role keys.
7. Commit the changes. Open Streamlit Cloud → your app → Manage app / Reboot if it does not restart automatically.

STREAMLIT CLOUD SECRETS
Add or retain these in App settings → Secrets (TOML format). Replace placeholders with your real values; do not send them in chat or commit them to GitHub.

GEMINI_API_KEY = "YOUR_REAL_GEMINI_KEY"
EDITOR_ACCESS_CODE = "ABSCHOOLAI"
SUPABASE_URL = "YOUR_EXISTING_SUPABASE_URL"
SUPABASE_SERVICE_ROLE_KEY = "YOUR_EXISTING_SERVICE_ROLE_KEY"

THEME
The app includes a Dark / Light selector in the sidebar. Dark uses a deep navy, cyan and mint Cyber Aurora palette. Light uses a clean frost-white, blue and mint palette. Cards, controls, sidebar, alerts and data tables have matching contrast rules. Some custom illustrations/hero panels intentionally retain their own branded gradient.

FEATURES INCLUDED / UPDATED
- Student, Teacher and Editor role views. Editor account creation is protected by EDITOR_ACCESS_CODE.
- Learning Dashboard shows Editor-entered School Marks; student manual marks sliders/inputs are not used there. Quiz results remain separate from school exam marks.
- Student sees their own school marks read-only; Editor manages marks; Teacher has read-only access.
- Class 6–12 support in the registration and Concept Mapper flows.
- Concept Mapper offers GSEB/GCERT and NCERT/CBSE selectors, AI-generated topic maps and original study notes. Use the current official school textbook to verify generated chapter/topic lists.
- Mind Power includes Word Memory with a 10-second display phase, Colour Strategy with 10 questions and a live 20-second countdown, and the other included games. Game results save to local SQLite and attempt Supabase table mind_power_results when Supabase is configured.
- Health Power and activity reports are included. Listening-session duration is based on Start / Finish clicks; browser audio playback completion cannot be verified.
- Advanced AI Coach includes quiz, Mind Power and available Health Power / page-visit activity signals.

SUPABASE — MIND POWER TABLE
The app currently attempts to write Mind Power game results to a Supabase table named mind_power_results. If the table does not exist, create it in Supabase SQL Editor using SUPABASE_SETUP.sql (included separately if supplied). Keep the service-role key only in Streamlit Secrets; never expose it in frontend code.

IMPORTANT DATA LIMITATIONS
- This package does NOT yet migrate all app accounts, school marks, Health Power logs, quizzes and activity tables from SQLite into Supabase. The main account/marks/Health Power paths still use local SQLite. Streamlit Cloud local files may not be durable across restarts/redeployments. Do not use this as a production student-record system until a complete Supabase migration and row-level security review is done.
- Supabase service-role access bypasses RLS. It must remain server-side in Streamlit Secrets only. For a production multi-school deployment, use user-scoped authentication and database policies rather than trusting only UI role checks.
- AI-generated curriculum lists and explanations are study aids, not verified official textbook catalogues. Verify the board, class, edition, chapter and topic with the actual current textbook.
- Health and Mind Power features are educational/self-reported practice tools, not medical diagnosis or standardized IQ testing.
- Python syntax checks passed for included modules. A live Streamlit Cloud, browser, Gemini API and Supabase end-to-end deployment test has not been performed in this environment.

OFFICIAL CURRICULUM REFERENCES
NCERT: https://ncert.nic.in/textbook.php
Gujarat State School Textbook Board: https://gsbstb.online/

ROLLBACK
If deployment fails, use GitHub → file → History to restore the previous version, or upload the backup files. Do not delete existing database tables or backups while troubleshooting.
