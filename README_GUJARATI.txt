AB SCHOOL LOOP AI — MIND POWER 2.0
=================================

આ પેકેજમાં નીચેની ફાઇલો છે:
1. mind_power.py              નવી Mind Power module file
2. mind_power_schema.sql     Supabase database tables + automatic XP function
3. requirements-mind-power.txt  જરૂરી Python packages

મહત્વપૂર્ણ: હાલની app(1).py માં પહેલેથી જ આ import છે:
    from mind_power import render_mind_power
અને Mind Power page માં આ function call થવો જોઈએ:
    render_mind_power(user, SUPABASE)

એટલે app.py માં હાલની import અને function call બદલવાની જરૂર નથી. જૂની mind_power.py ને backup રાખીને આ નવી mind_power.py થી replace કરો.

SETUP — STEP BY STEP
--------------------
1. તમારા project folder માં હાલની mind_power.py ની copy બનાવી backup રાખો.
2. આ package માંથી નવી mind_power.py ને project ના root folder માં મૂકો (app.py ની બાજુમાં).
3. Supabase Dashboard ખોલો → SQL Editor → New query.
4. mind_power_schema.sql નો આખો code paste કરીને RUN કરો.
5. requirements.txt માં નીચેની packages ઉમેરો (અથવા requirements-mind-power.txt ની entries copy કરો):
       streamlit>=1.40.0
       supabase>=2.10.0
       groq>=0.11.0
   જો આ packages પહેલેથી requirements.txt માં હોય તો duplicate ન ઉમેરો.
6. Streamlit Cloud → App → Settings → Secrets માં હાલના secrets જાળવીને આ ઉમેરો:
       GROQ_API_KEY = "તમારી Groq API key"
   SUPABASE_URL અને SUPABASE_SERVICE_ROLE_KEY પહેલેથી configured હોવા જોઈએ.
7. App redeploy/restart કરો અને Student account થી Mind Power ખોલો.

GROQ AI
-------
Groq key માત્ર server-side Streamlit Secrets માં વાંચવામાં આવે છે. તેને Python code,
GitHub repository, screenshot અથવા browser-side HTML માં ક્યારેય લખશો નહીં.
Groq ઉપલબ્ધ ન હોય અથવા API call નિષ્ફળ જાય તો report fallback analysis બતાવશે.
AI report માત્ર gameplay accuracy, response time અને attempt history નું analysis છે;
તે IQ score, medical diagnosis અથવા સાબિત થયેલું brain development measurement નથી.

AUTOMATIC XP
------------
XP browser/widget માંથી આવતું નથી. Python server game answers મોકલે છે અને PostgreSQL
function XP ગણતરી કરે છે. દરેક completed game માટે 5 completion XP + accuracy આધારિત
0 થી 25 XP (કુલ મહત્તમ 30 XP) મળે છે. કુલ 100 XP થાય ત્યારે level આપમેળે વધે છે.
Student interface માં manual XP edit કરવાની સુવિધા નથી.

GAMES
-----
- Memory Flash: 5+ શબ્દો, 10 seconds observation, exact sequence recall.
- Color Confusion: Stroop-style ink-colour identification, 10 seconds per item.
- Maths Ninja: 10 timed Class 11-friendly maths/reasoning questions, 10 seconds each.
- Knowledge Storm: general knowledge, fresh randomized question order.
- Brain Builder: logic, patterns and reasoning challenges.
- Picture Detective: generated visual scene, 20 seconds observation, then 5 questions.

LANGUAGES
---------
Top-right selector: Gujarati, English, Hindi. Interface labels and Memory words are
localized; GK question stems include Gujarati/Hindi translations. Some maths, logic
and picture question banks remain English in this first release.

IMPORTANT INTEGRATION NOTES
---------------------------
- Existing app.py uses the Supabase service-role key server-side. Never expose it to
  the browser or commit it to GitHub.
- The custom-login app currently identifies users using its existing users table.
  Mind Power uses the logged-in user id/username supplied by app.py.
- Run the SQL migration before launching the new module. Without the SQL tables and
  RPC function, game completion will not award XP.
- Test using a non-production/student test account first.
