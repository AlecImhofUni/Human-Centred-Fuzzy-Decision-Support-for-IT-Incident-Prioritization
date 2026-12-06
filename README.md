# FuzzyDesk

**Human-Centred Fuzzy Decision Support for IT Incident Prioritization**

[**Open the live application**](https://human-centred-fuzzy-decision-support-for-it-incident.streamlit.app/)

## About the project

FuzzyDesk was developed as part of the Fuzzy Sets and Systems course at the University of Fribourg (Autumn 2026). The project explores how fuzzy logic can support IT personnel in prioritizing incidents when their urgency and impact are not always clear-cut.

The application provides a structured way to assess incidents and recommends one of four priority levels: **Low, Medium, High or Critical**. It is intended to support human decision-making rather than replace it.

## Using the application

### Accounts and access

The application has two workspaces, **Client** and **Developer**. Select the appropriate role on the sign-in page. When no users are configured in Streamlit Secrets, the following built-in demo accounts are available:

| Role | Username | Password |
| --- | --- | --- |
| Client | `client` | `client-demo` |
| Developer | `developer` | `developer-demo` |

You can also use the **Create account** tab to register your own account. In demo mode, either role can be selected. If custom accounts are configured, client registration remains available by default, while developer registration requires an administrator-provided code or a preconfigured developer account.

### Client workspace: report an incident

1. Open **New incident** and select *New incident* in the incident queue. Enter a title and description.
2. Choose *Automatic suggestions* and click **Extract parameters**, or use *Manual assessment* to enter the values yourself. The automatic suggestions use predefined keywords and percentage extraction, not a language model.
3. Review the severity, service criticality, affected users, urgency and main-service-blocked flag. Adjust any incorrect or missing values; displayed defaults are not extracted information.
4. Confirm that you have reviewed the parameters and click **Evaluate incident**. The application displays the recommended priority, numerical score, computed importance (where applicable) and membership-function visualizations.
5. Click **Submit incident** to add the incident to the shared board. Submitted incidents can be followed under **My incidents**.

The incident queue also includes 20 predefined synthetic incidents that can be assessed without writing a new report.

### Developer workspace: manage incidents

Developers land on the **Incident board**, which ranks reported incidents by fuzzy priority score (highest first). They can report incidents themselves, search and filter the board, inspect individual incidents, change their status (Open, In progress or Resolved), delete incidents and export data to CSV.

If the board is empty, use **Samples → Import sample incidents** to populate it with the 20 synthetic evaluation incidents. Resolved incidents may be hidden by the default status filter; adjust the filter to display them.

### Explore the fuzzy system

The **About** menu provides four pages:

- **How it works:** Input parameters and inference workflow.
- **Fuzzy model:** Membership functions and fuzzy rules of V3.
- **Model evaluation:** Compare all three models on either evaluation dataset and export results.
- **Model development:** Evolution of the model and rationale for selecting V3.

### Prototype storage and limitations

FuzzyDesk is an academic prototype, not a production incident-management platform. The current deployment does not use a dedicated hosted database. Instead, submitted incidents and newly registered accounts are stored in a temporary server-side SQLite database. They may be lost when the cloud application restarts, sleeps or is redeployed. If this happens, use the demo accounts again and re-import the sample incidents if needed.

Demo accounts and the incident board are shared between visitors. Please use fictional incidents and do not enter confidential or personal information. For a more realistic demonstration, you can create separate client accounts, submit incidents and then sign in as a developer to manage them.

## Fuzzy model and evaluation

The final application uses **Extended V3**, a two-stage Mamdani fuzzy inference model implemented with `scikit-fuzzy` and centroid defuzzification:

1. Severity, service criticality and the percentage of affected users are combined into an importance score.
2. Importance and urgency are combined to produce a priority score between 0 and 10, which is mapped to a priority level.

If the main business service is blocked, a crisp rule assigns the maximum priority score directly.

The baseline and Extended V1 models are retained for comparison. The baseline and V3 both achieved 86% exact agreement with reference priorities on 21 development scenarios and 85% on 20 additional synthetic incidents. V3 was selected for its more structured inputs, not for superior classification accuracy.

These results are preliminary: the datasets are synthetic, some inputs were estimated, the evaluation was not fully blind, and inter-technician consistency and automatic text extraction have not been formally evaluated.

The previous [evaluation report](evaluation/Evaluation_Report.pdf) and [evaluation notebook](evaluation/IT_Incident_Prioritization_Group_improved.ipynb) document the model development and comparison.

## Run locally

Use Python 3.11 or newer. From the repository root, run the following commands in Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL displayed in the terminal.

### Optional account and storage configuration

For local use, the default SQLite database (`data/fuzzydesk.db`, ignored by Git) is sufficient. No external database needs to be installed.

To configure your own accounts, copy [`.streamlit/secrets.toml.example`](.streamlit/secrets.toml.example) to `.streamlit/secrets.toml` locally, or enter the corresponding settings under *App settings → Secrets* on Streamlit Community Cloud. The example documents password hashing (`python auth.py`), the session-signing secret, optional developer registration codes and sign-up settings. Never commit actual secrets.

Persistent cloud storage can optionally be enabled through a hosted PostgreSQL database:

```toml
[database]
url = "postgresql+psycopg2://user:password@host:5432/dbname"
```

Database tables are created automatically. This configuration is optional and is not needed to test the prototype.

To deploy another instance on [Streamlit Community Cloud](https://share.streamlit.io/), select this repository, set the main file to `app.py`, choose Python 3.11 or newer and provide any optional secrets. Dependencies are installed from `requirements.txt`.

## Repository structure

```text
app.py                   Application entry point
views.py                 Application pages
model.py                 Fuzzy models and inference rules
core.py                  Incident assessment and text extraction
ui.py                    Interface components and visualizations
auth.py                  Authentication and user accounts
storage.py               Database management
Evaluation_Dataset.xlsx  Dataset used by the application
requirements.txt         Python dependencies
.streamlit/              Streamlit configuration and secrets example
static/                  Visual assets
evaluation/              Previous evaluation deliverable
  archive/               Historical notebooks and Dockerfile
```

## Authors

Alec Imhof, Elise Hoimyr, Sara Faggella and Sampson Twene.
