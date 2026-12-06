# FuzzyDesk
Human-Centred Fuzzy Decision Support for IT Incident Prioritization

## Final model
Extended V3 is the sole operational model. The baseline and Extended V1 are retained for comparative evaluation. V3 uses severity, service criticality and affected users to compute importance, then combines importance with urgency using the original priority subsystem. A blocked main service bypasses inference and receives score 10. V3 was selected for its more structured inputs, not improved exact-match rates. Intermediate iterations are not independently documented as V2.

## Run locally (Windows PowerShell)
Open the folder containing app.py in VS Code and run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If dependencies are already installed, simply restart Streamlit in the existing environment.

## Using the application
Sign in as a **Client** or a **Developer** (choice at the top of the sign-in page).

- **Client** lands on *New incident*, reports incidents and sees the recommended priority, and finds their own reports under *My incidents*.
- **Developer** lands on the *Incident board*: every reported incident ranked by fuzzy priority score (highest first), with priority, title, severity, affected users (%), urgency and service criticality as columns. Filter by priority or status, search, export to CSV, and select a row to open the incident, change its status (Open / In progress / Resolved) or delete it. Developers can also report incidents. *Samples* imports the 20 synthetic evaluation incidents.
- **New incident** (formerly *Incident assessment*): select a synthetic incident or New incident. Automatic suggestions use local keyword and percentage extraction; review and adjust all parameters before evaluating. Missing or conflicting evidence is flagged; displayed defaults are not extracted values. Manual mode is also available. After evaluating a new incident, *Submit incident* adds it to the board.
- **About** menu (top bar) and page footer:
  - How it works (formerly Overview): final model and inference workflow.
  - Fuzzy model: membership functions and rules of V3.
  - Model evaluation: compare the three models on either evaluation dataset and export results.
  - Model development: historical evolution and rationale for V3 selection.

The interface follows the system light/dark setting automatically.

## Accounts
Accounts are read from the Streamlit secrets: `.streamlit/secrets.toml` locally, or *App settings → Secrets* on Streamlit Community Cloud. See `.streamlit/secrets.toml.example`.

```toml
auth_secret = "a-long-random-string"   # python -c "import secrets; print(secrets.token_urlsafe(32))"

[users.alice]
name = "Alice Martin"
role = "developer"                      # or "client"
password_hash = "pbkdf2_sha256$..."     # generate with: python auth.py
```

### Creating accounts (sign-up)
The sign-in page has a **Create account** tab. Signed-up accounts are stored in the app database (the same one as incidents, see below), so on Streamlit Community Cloud you need a hosted database for them to survive restarts.

- **Demo mode** (no `[users]` in the secrets): anyone can sign up as a client or a developer.
- **With `[users]` configured**: anyone can sign up as a client. Developer sign-up needs a code you choose; without it, developer accounts can only be added in the secrets.

```toml
developer_signup_code = "pick-a-long-code"   # share it only with your developers
allow_signup = true                          # set to false to hide the sign-up form
```

Without a `[users]` section the app runs in **demo mode** with `client` / `client-demo` and `developer` / `developer-demo`, shown on the sign-in page. Configure real accounts before sharing the link publicly. Developer accounts can also sign in as a client; client accounts cannot open the developer workspace. Sign-in lasts 12 hours and survives page reloads (signed cookie).

## Incident storage
Reported incidents and signed-up accounts are stored in a local SQLite file (`data/fuzzydesk.db`, git-ignored). Locally this is all you need. On Streamlit Community Cloud this file is wiped whenever the app restarts, sleeps or is redeployed. To keep incidents and accounts permanently, create a free hosted Postgres database (e.g. Supabase or Neon; `psycopg2-binary` is already in `requirements.txt`) and add this to the secrets:

```toml
[database]
url = "postgresql+psycopg2://user:password@host:5432/dbname"
```

The tables are created automatically on first start.

## Deploy on Streamlit Community Cloud
1. Push this repository to GitHub.
2. On https://share.streamlit.io choose *Create app → Deploy a public app from GitHub*, pick the repository and branch, and set *Main file path* to `app.py`.
3. Under *Advanced settings*, choose Python 3.11 or newer and paste your accounts (and optionally `[database]`) into *Secrets*.
4. Deploy. `.streamlit/config.toml` (theme) and `requirements.txt` next to `app.py` are picked up automatically.

If the app is already deployed, pushing to the deployed branch redeploys it; you only need to add the secrets in the app settings.

## Files
- app.py: Streamlit entry point: sign-in gate, role-based navigation, layout.
- views.py: page contents (new incident, incident board, my incidents, about pages).
- core.py: rule-based text preprocessing and V3 assessment helper (logic unchanged, moved from app.py).
- auth.py: sign-in, sign-up, roles and password hashing (`python auth.py` prints a hash).
- storage.py: incident and account database (SQLite by default, any SQLAlchemy URL via secrets).
- ui.py: styles, header, footer, badges and theme-aware membership-function charts.
- .streamlit/config.toml: light and dark theme. static/: logo.
- model.py: existing notebook inference definitions; unchanged in this update.
- Original_Model.ipynb: original notebook.
- Model_Notebook.ipynb: notebook with corrected dataset filename.
- Evaluation_Dataset.xlsx: supplied 20 synthetic incidents.
- Evaluation_Report.pdf: original group evaluation report.
- requirements.txt: dependencies.

## Evaluation and limitations
The 21 development scenarios and 20 additional synthetic incidents yielded exact-match rates of 86% and 85% for both baseline and V3, respectively (report Table 1). These are agreements with provisional reference priorities, not validated real-world accuracy. Extended inputs were estimated, evaluation was not fully blind, sensitivity issues remain, and inter-technician consistency has not been measured. The rule-based text extraction is an unvalidated convenience layer, not fuzzy inference or a language model. No ServiceNow integration is included.

Validation: updated Python source syntax checked; full runtime regression testing remains necessary on the user's computer. The original evaluation report is retained unchanged.
