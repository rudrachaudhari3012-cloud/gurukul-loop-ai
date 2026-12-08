# AB SCHOOL LOOP AI — FUTUREVERSE AI package

## Included files
- `app.py` — updated copy of the latest supplied app source, with FUTUREVERSE AI import, student-only sidebar entry, and route.
- `futureverse_ai.py` — personalized future pathway dashboard, evidence-based recommendations, roadmap, and pathway doubt solver using Groq + Supabase.
- `futureverse_supabase.sql` — additive migration; creates only the three FUTUREVERSE tables and indexes, enables RLS, and does not drop or alter existing tables.
- `requirements.txt` — original dependencies plus `groq>=0.11.0`.

## Before upload
1. Back up the GitHub repository or download its current ZIP.
2. Check that this `app.py` matches the latest version in your GitHub repository. The source used for this package was the Library file `app(20261208-141746).py` uploaded on 2026-12-08. If you made later changes after that upload, merge the FUTUREVERSE import, sidebar entry, and route into your newer app.py instead of overwriting those later changes.
3. In Supabase Dashboard → SQL Editor, run `futureverse_supabase.sql` once.
4. In Streamlit Cloud → Manage app → Settings → Secrets, add:

```toml
GROQ_API_KEY = "your_real_groq_key"
GROQ_MODEL = "openai/gpt-oss-120b"
```

Keep existing `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, and other secrets unchanged. Never put keys in GitHub or chat.

## GitHub upload
Upload/replace these files in the same folder as the current app entrypoint:
- Replace `app.py` with the package `app.py` only if it is still the latest source.
- Add `futureverse_ai.py`.
- Replace `requirements.txt`.
- Keep `futureverse_supabase.sql` in the repository as a migration reference (it is not executed automatically by Streamlit).

Commit the changes and let Streamlit Cloud redeploy.

## How it works
- The page appears only for logged-in Student accounts.
- The module reads the current student's quiz results, school marks, learning events, page-section activity, and their own FUTUREVERSE preferences from Supabase, filtered by their numeric `users.id`.
- Direct identity details (name/username) are not sent to Groq. Only learning evidence needed for suggestions is sent.
- Students can save their interests and goals. Recommendations offer several pathways, evidence notes, skills, subject links, projects, education routes, uncertainties, and a staged roadmap.
- New academic/learning evidence changes the fingerprint and shows an `Update recommendations using new activity` action. The student chooses when to call the model, helping avoid unnecessary API use and cost. This is not a background process.
- Previous generations are retained in `futureverse_pathways`; only the newest generation is active.
- Each selected pathway has a doubt solver and chat history stored in Supabase.

## Important limitations and safety
- Groq output is AI-generated exploration guidance, not a validated aptitude test, career prediction, or guarantee. Scores and page visits are weak signals and are not treated as proof of ability or passion.
- The module does not currently perform live web research. Admission rules, exam dates, fees, scholarships, job openings, and market data must be verified from official current sources. Do not present model-generated future-scope statements as live market statistics.
- For actual school deployment, obtain appropriate school/parental approval for processing student records, explain the data use to students, and review access controls. The current app uses a server-side Supabase service-role key and custom login; RLS is enabled but service-role access bypasses RLS. Never expose the service-role key to browsers or students.
- Existing activity logging in the current app may not persist every event to Supabase because its helper calls appear to pass a legacy SQLite filename. FUTUREVERSE reads only records actually present in the Supabase tables. Missing records are not invented.
- No live Groq or Supabase deployment test was possible in this environment. Python syntax compilation was run for the delivered Python files.
