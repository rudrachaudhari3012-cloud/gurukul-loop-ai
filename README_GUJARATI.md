# AB SCHOOL LOOP AI — Final Supabase Edition

આ project માં website ના account અને learning records Supabase Cloud માં save થાય છે. Local SQLite fallback હટાવવામાં આવ્યો છે.

## 1) Supabase માં database બનાવો

1. Supabase project ખોલો.
2. **SQL Editor → New query** ખોલો.
3. `supabase_setup.sql` ની સંપૂર્ણ contents paste કરો.
4. **Run** દબાવો અને બધા tables સફળતાથી create થયા છે તેની ખાતરી કરો.

આ SQL નીચેના records માટે tables બનાવે છે: users, quiz results, quiz question history, reflections, Mind Power games, Health Power logs, School Marks, AI Coach activity/conversations/reports, Concept Maps અને generated notebooks.

## 2) Streamlit Secrets સેટ કરો

Streamlit Cloud → App → **Settings → Secrets** માં આ બે values મૂકો:

```toml
SUPABASE_URL = "YOUR_SUPABASE_PROJECT_URL"
SUPABASE_SERVICE_ROLE_KEY = "YOUR_SUPABASE_SERVICE_ROLE_KEY"
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
```

જો Botpress widget વાપરવો હોય તો તેની settings `botpress_chat.py` માં છે. Service-role key ક્યારેય GitHub code, browser code કે public message માં ન મૂકશો. તે ફક્ત Streamlit Secrets માં જ રાખવી.

## 3) GitHub માં files મૂકો

આ folder ની બધી files GitHub repository ના root માં upload કરો. `.streamlit/config.toml` ને `.streamlit` folderની અંદર જ રાખો.

## 4) Streamlit Cloud

1. Streamlit Cloud માં એ જ repository પસંદ કરો.
2. Main file path `app.py` રાખો.
3. Deploy / Reboot કરો.

## 5) કઈ માહિતી Supabase માં save થાય છે?

- Login accounts અને profile fields (password PBKDF2 hash સ્વરૂપે)
- Quiz results અને generated question history
- Reflections
- Mind Power game results અને report history
- Health Power activity, sleep, food, BMI calculation, music અને Mind Skills records
- School examination marks અને audit history
- AI Coach page visits, Q&A conversations અને generated progress reports
- AI Concept Maps અને generated study notebooks

## મહત્વપૂર્ણ નોંધ — જૂના records

મને મળેલી uploads માં Python source files અને SQL files હતાં; જૂની `ab_school_loop_ai.db`, `health_power_ai.db` અથવા `mind_power.db` backup files નહોતી. તેથી જૂના SQLite accounts/records આ package માં આપમેળે migrate થયેલા નથી. નવી deployment પછી નવા records Supabase માં save થશે. જૂના records રાખવા હોય તો પહેલાં જૂની `.db` files નો backup મેળવીને migration કરાવવો જરૂરી છે. જૂની deployment/ફાઇલો delete ન કરશો જ્યાં સુધી backup ન મળે.

## ચકાસણીની મર્યાદા

બધી Python files નું syntax compilation check કરવામાં આવ્યું છે. આ environment માં Streamlit અને Supabase packages તથા તારા actual Supabase credentials ઉપલબ્ધ નહોતાં; તેથી live cloud connection, SQL execution અને deployed app end-to-end test થયાનું હું દાવો કરતો નથી. SQL એકવાર Supabase માં run કર્યા પછી deploy કરજો.
