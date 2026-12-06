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
- Overview: final model and inference workflow.
- Incident assessment: select a synthetic incident or New incident. Automatic suggestions use local keyword and percentage extraction; review and adjust all parameters before evaluating. Missing or conflicting evidence is flagged; displayed defaults are not extracted values. Manual mode is also available.
- Fuzzy model: membership functions and rules of V3.
- Model evaluation: compare the three models on either evaluation dataset and export results.
- Model development: historical evolution and rationale for V3 selection.

## Files
- app.py: Streamlit interface and rule-based text preprocessing.
- model.py: existing notebook inference definitions; unchanged in this update.
- Original_Model.ipynb: original notebook.
- Model_Notebook.ipynb: notebook with corrected dataset filename.
- Evaluation_Dataset.xlsx: supplied 20 synthetic incidents.
- Evaluation_Report.pdf: original group evaluation report.
- requirements.txt: dependencies.

## Evaluation and limitations
The 21 development scenarios and 20 additional synthetic incidents yielded exact-match rates of 86% and 85% for both baseline and V3, respectively (report Table 1). These are agreements with provisional reference priorities, not validated real-world accuracy. Extended inputs were estimated, evaluation was not fully blind, sensitivity issues remain, and inter-technician consistency has not been measured. The rule-based text extraction is an unvalidated convenience layer, not fuzzy inference or a language model. No ServiceNow integration is included.

Validation: updated Python source syntax checked; full runtime regression testing remains necessary on the user's computer. The original evaluation report is retained unchanged.
