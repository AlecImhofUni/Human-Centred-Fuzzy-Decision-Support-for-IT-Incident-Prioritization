"""Assessment logic shared by the pages (moved unchanged from the original app.py)."""
import re
from pathlib import Path

import pandas as pd
import streamlit as st

import model as m


@st.cache_data
def load_data():
    df = pd.read_excel(Path(__file__).parent/'Evaluation_Dataset.xlsx', sheet_name='20 Test Incidents')
    df = df.iloc[:, :7].copy()
    df.columns = ['ID','Title','Context','Description','Impact','Urgency','Reference']
    return df

def extract_parameters(text):
    """Conservative keyword suggestions; missing evidence remains unknown."""
    text = text.lower()
    values, evidence = {}, {}
    patterns = {
        'sev': [(2,r'minor inconvenience|cosmetic|workaround available'),(5,r'intermittent|degraded|slow|partially unavailable'),(9,r'completely unavailable|cannot work|unable to work|cannot perform|outage|total failure')],
        'crit': [(2,r'non[- ]critical|low criticality|nonessential'),(5,r'medium criticality|moderately important'),(9,r'business[- ]critical|mission[- ]critical|critical service|critical application|high criticality')],
        'urg': [(2,r'not urgent|can wait|next week|low urgency'),(5,r'within 24 hours|by tomorrow|medium urgency'),(9,r'immediate attention|immediate intervention|urgent|as soon as possible|high urgency|rapidly worsening')],
        'blocked': [(False,r'main (?:business )?service (?:is not blocked|remains operational|is operational|is unaffected)'),(True,r'main (?:business )?service (?:is blocked|is down|is unavailable|has stopped)')]
    }
    for key, rules in patterns.items():
        matches = [(value, match.group()) for value, pattern in rules if (match := re.search(pattern,text))]
        # Negated urgency contains the word urgent; prefer explicit negation.
        if key == 'urg' and re.search(r'not urgent',text):
            matches = [(v,e) for v,e in matches if e != 'urgent']
        if len({v for v,e in matches}) == 1:
            values[key], evidence[key] = matches[0]
    percentages = re.findall(r'(\d+(?:\.\d+)?)\s*%\s*(?:of\s+)?(?:the\s+)?(?:affected\s+)?(?:users|employees|staff|workforce)',text)
    if len(set(percentages)) == 1 and 0 <= float(percentages[0]) <= 100:
        values['users'] = float(percentages[0]); evidence['users'] = percentages[0]+'% of stated population'
    elif re.search(r'\b(?:all|every) (?:users|employees|staff)\b',text):
        values['users'] = 100.; evidence['users'] = 'all users/employees/staff'
    return values,evidence

def assess(blocked, sev, crit, users, urg):
    imp, score, sim = m.compute_priority_v3(blocked, sev, crit, users, urg)
    return imp, float(score), m.get_priority_label(score), sim
