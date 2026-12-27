# AI Interviewer

A Python and Streamlit app for practising résumé-based interviews. Groq analyses a text-based PDF résumé, creates a role-specific question plan, and evaluates submitted answer transcripts using a shared scoring rubric.

## Features

- Premium landing page with section navigation and direct access to the existing interview dashboard.
- Static interview and scorecard previews on the landing page are illustrative only, not generated user results.
- Supabase email/password account creation and sign-in, with a live no-account demo and a separate sample report walkthrough.
- Candidate name and target-role validation.
- PDF validation, configurable size limit, and text extraction with `pypdf`.
- Structured résumé analysis, interview planning, one-at-a-time questions, and optional follow-ups through Groq.
- Shared interview session and evaluation flow for typed answers and Beyond Presence transcripts.
- Evidence-based category scores with Python-side weighted scoring and weight normalisation when evidence is insufficient.
- Temporary Streamlit session state for app-side interview data; Beyond Presence stores its own call and transcript according to account retention settings.
- A documented Beyond Presence Managed Agent integration that opens the live avatar interview in a new tab and imports its completed transcript.

## Requirements

- Python 3.11 or newer.
- A Groq API key and a model currently enabled for your account.

The app does not assume a model name or current free-tier quota. Check your Groq console before setting `GROQ_MODEL`.

## Setup

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set `GROQ_API_KEY` and `GROQ_MODEL` in the local `.env` file. If it is missing, create it from `.env.example`. Optional configuration:

| Variable | Default | Purpose |
| --- | --- | --- |
| `MAX_UPLOAD_MB` | `5` | Maximum résumé upload size |
| `MAIN_QUESTION_COUNT` | `5` | Number of main questions |
| `MAX_FOLLOW_UPS` | `2` | Total follow-up question limit |
| `APP_ENV` | `development` | Environment label |
| `BEYOND_PRESENCE_API_KEY` | — | Server-side API key from Beyond Presence Studio |
| `BEYOND_PRESENCE_AVATAR_ID` | — | Avatar ID copied from the Beyond Presence Studio |
| `SUPABASE_URL` | — | Supabase project URL for account authentication |
| `SUPABASE_ANON_KEY` | — | Supabase publishable/anon key; never use a service-role key here |

Start the app:

```powershell
streamlit run app.py
```

Run tests:

```powershell
pytest
```

The landing page opens by default. **Log in** and **Create account** connect to Supabase Auth and gate the account dashboard. The dashboard's **Home** button returns to the landing page without clearing the current session.

### Authentication setup

Create a Supabase project, enable email/password authentication, and configure the project URL plus its publishable (or legacy anon) key. Do not use the Supabase service-role key in this app.

For local development, add these to `.env`:

```text
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your-supabase-publishable-or-anon-key
```

For Streamlit Community Cloud, put them in **App settings → Secrets**:

```toml
[supabase]
url = "https://your-project-ref.supabase.co"
anon_key = "your-supabase-publishable-or-anon-key"
```

Set Supabase's **Site URL** and allowed redirect URL to the deployed app URL. Keep email confirmation enabled for hosted deployments and configure Supabase email delivery; users will confirm their address before logging in. Supabase's default email service only sends to addresses on your Supabase organization team and is rate-limited; configure custom SMTP in Supabase Auth settings to support sign-ups from other email addresses. Passwords are sent to Supabase Auth for verification and are not stored by this app. The app keeps only the Supabase access/refresh tokens in the server-side Streamlit session and validates the user session with Supabase before rendering the account dashboard. Account interview data is not persisted to a user database.

**Try Demo** skips login and opens the existing live interview workflow. It uses the same configured Groq and, for video mode, Beyond Presence services and may consume their usage. **View sample walkthrough** opens illustrative results without external API calls or candidate data. Demo sessions are temporary and are not associated with an account.

## Beyond Presence video interviews

The app uses Beyond Presence's Managed Agent API to create a role-specific agent from the same generated question plan. **Before video interviews can start**, set both `BEYOND_PRESENCE_API_KEY` and `BEYOND_PRESENCE_AVATAR_ID` in your local `.env` file:

1. Create an API key in [Beyond Presence Studio](https://bey.studio/).
2. Choose an avatar in the Studio's **Avatars** page and copy its ID.
3. Add both values to `.env`. Never paste the API key into chat or browser code.

When the candidate starts video mode, the Python backend creates a Managed Agent and opens its official `bey.chat` interview link. The candidate completes the call in that tab, returns to the app, and selects **Import completed transcript and view feedback**. The app retrieves the transcript through Beyond Presence's documented conversation APIs and passes it to the same Groq evaluation service used by text mode. Each created agent stays in the Beyond Presence account until deleted; deleting an agent does not delete its existing call history.

Video mode requires account access, an available avatar, provider usage quota, and conversation transcript access. It requests camera/microphone permissions on the Beyond Presence site. The app asks for consent before creating the provider agent. Beyond Presence may retain call audio and transcripts according to account settings; accounts with Zero Data Retention may not provide transcripts for import. Clearing the local app session does not delete provider-side data. Review [Beyond Presence privacy and retention information](https://docs.bey.dev/production/privacy) before use.

## Privacy and safety

- Résumé text is sent to Groq for analysis. The video mode sends the target role and generated questions to Beyond Presence and later sends the returned answer transcript to Groq for evaluation. Do not upload confidential information without consent.
- Candidate content is treated as untrusted prompt data and is not used as model instructions.
- App-side résumé text, transcripts, and scores are held in Streamlit session state and cleared when the candidate selects **Clear current session** or the session ends.
- The app does not log candidate content or API keys, write them to a database, or store raw media locally. Beyond Presence handles audio and transcript retention under its own account settings.
- The displayed score is for practice only and is not a hiring prediction.
- Add HTTPS, managed secrets, and a retention policy before deployment.
