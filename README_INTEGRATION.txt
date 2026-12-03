AB SCHOOL LOOP AI - AI ADVANCED COACH INTEGRATION

FILES TO UPLOAD
1. Replace the repository's app.py with the included app.py.
2. Add ai_advanced_coach.py to the same folder as app.py.
3. Keep ai_coach.py, health_power.py, mind_power.py, logo.png, background.png and all other existing files unchanged.

HOW IT OPENS
- The existing sidebar item "Advanced AI Coach" now opens the new AI Advanced Coach module.
- Student login: the module filters records by the logged-in student's database ID / username.
- Teacher login: the same page shows class overview, student activity and individual student details.

WHAT IT READS
- Quiz results from ab_school_loop_ai.db
- Page visits recorded by the new module in ab_school_loop_ai.db
- Health Power records from health_power_ai.db
- Mind Power records from mind_power.db or Supabase mind_power_results when configured

AI CONFIGURATION
- Uses the existing GEMINI_API_KEY Streamlit Secret / environment variable.
- If the key or AI service is unavailable, the report still provides rule-based suggestions.
- Do not paste API keys into source code or public GitHub files.

IMPORTANT DATA NOTES
- Page visits mean a page was opened; they do not mean the student completed an activity.
- Quiz, Mind Power and Health Power details appear only when those modules have saved records.
- SQLite data on Streamlit Cloud may be temporary across restarts/redeployments. For durable cross-device records, the app's data tables need cloud database persistence. Mind Power can use the configured Supabase table.
- The included files passed Python syntax compilation and helper-level database checks in this environment. A live Streamlit Cloud deployment test was not possible here.
