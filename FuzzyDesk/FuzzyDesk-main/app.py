import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import model as m
import re

st.set_page_config(page_title='FuzzyDesk', page_icon='🛠️', layout='wide')

st.markdown("""
<style>
    [data-testid="stToolbar"] {
        display: none !important;
    }

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    [data-testid="stDecoration"] {
        display: none !important;
    }

    [data-testid="stStatusWidget"] {
        display: none !important;
    }

    .viewerBadge_container__r5tak {
        display: none !important;
    }

    .stAppDeployButton {
        display: none !important;
    }
</style>
""", unsafe_allow_html=True)

st.title('FuzzyDesk')
st.caption('Human-Centred Fuzzy Decision Support for IT Incident Prioritization')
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

def membership_plot(var, value=None):
    fig, ax = plt.subplots(figsize=(5,2.5))
    for name, term in var.terms.items(): ax.plot(var.universe, term.mf, label=name)
    if value is not None: ax.axvline(value, color='black', linestyle='--', label='Input / output')
    ax.set(xlabel=var.label, ylabel='Membership', ylim=(-.03,1.05)); ax.legend(fontsize=8); fig.tight_layout()
    st.pyplot(fig); plt.close(fig)

df=load_data()
page=st.sidebar.radio('Navigation',['Overview','Incident assessment','Fuzzy model','Model evaluation','Model development'])
st.sidebar.caption('Academic prototype • Extended V3')
if page=='Overview':
    st.header('Decision support for IT incidents')
    st.write('Assess incidents using severity, service criticality, affected users and urgency. The model recommends a priority; the technician remains responsible for the final decision.')
    a,b,c=st.columns(3); a.metric('Final fuzzy model','V3'); b.metric('Evaluation incidents',41); c.metric('Priority categories',4)
    st.success('Extended V3 is the final operational model. Baseline and Extended V1 are retained only for comparative evaluation.')
    st.subheader('Understanding the input parameters')
    st.write('The following parameters are used to assess an IT incident. Review their meanings before assigning values.')

    st.markdown('''
    | Parameter | Description | Scale |
    |---|---|---|
    | **Severity** | The extent of technical disruption caused by the incident. | 0 = Minimal disruption; 10 = Complete failure |
    | **Service criticality** | The importance of the affected service to the organisation's operations, regardless of the incident. | 0 = Non-essential; 10 = Business-critical |
    | **Affected users** | The percentage of users affected by the incident within the relevant user population. | 0–100% |
    | **Urgency** | How quickly the incident needs to be resolved to avoid further negative consequences. | 0 = Can wait; 10 = Immediate intervention required |
    | **Main service blocked** | Whether the organisation's main business service is unavailable due to the incident. | Yes / No |
    ''')

    with st.expander('Understanding the difference between severity, criticality and urgency'):
        st.write('For example, a complete failure of an internal meeting room booking system may have high severity but low service criticality and low urgency if alternative arrangements are available.')
        st.write('Severity describes the disruption, criticality describes the importance of the service, and urgency describes how quickly action is required.')

    st.subheader('Inference workflow')
    st.markdown('**Severity + Criticality + Affected users → Importance → Importance + Urgency → Priority**')
    st.info('If the main service is blocked, the crisp rule assigns 10 (Critical) directly.')
    st.write('The evaluation uses synthetic scenarios and provisional human reference labels, not historical production incidents.')
elif page=='Incident assessment':
    st.header('Intelligent incident assessment')
    st.caption('Operational model: Extended V3. Review all inputs before evaluation.')
    choice=st.selectbox('Incident queue',['New incident']+list(df.ID+' — '+df.Title))
    if choice=='New incident':
        st.text_input('Incident title',key='manual_title')
        desc=st.text_area('Incident description',key='manual_desc')
        mode=st.radio('Assessment mode',['Automatic suggestions','Manual assessment'],horizontal=True)
        defaults={'sev':5.,'crit':5.,'users':20.,'urg':5.,'blocked':False}
        names={'sev':'Severity','crit':'Service criticality','users':'Affected users (%)','urg':'Urgency','blocked':'Main service blocked'}
        if mode=='Automatic suggestions':
            if st.button('Extract parameters',disabled=not desc.strip()):
                suggestions,evidence=extract_parameters(desc)
                st.session_state['extraction']=(desc,suggestions,evidence)
                for k,v in defaults.items(): st.session_state['auto_'+k]=suggestions.get(k,v)
                st.session_state['auto_confirm']=False
            extracted=st.session_state.get('extraction')
            if not extracted or extracted[0]!=desc:
                st.info('Describe the incident and extract parameters, or switch to manual assessment.')
                st.stop()
            _,suggestions,evidence=extracted
            st.write('Review the suggested parameters. If you disagree, adjust any value manually before evaluation.')
            for k in names:
                if k in evidence: st.caption(f'{names[k]}: suggested {suggestions[k]} — detected: {evidence[k]}')
                else: st.warning(f'{names[k]}: insufficient or conflicting evidence. Set this value manually; the displayed default is not an extracted value.')
            if st.button('Reset to suggested values'):
                for k,v in defaults.items(): st.session_state['auto_'+k]=suggestions.get(k,v)
                st.session_state['auto_confirm']=False
            prefix='auto_'
        else:
            prefix='manual_'
        a,b=st.columns(2)
        with a:
            blocked=st.checkbox('Main service blocked',value=False,key=prefix+'blocked')
            sev=st.slider('Severity',0.,10.,5.,.1,key=prefix+'sev')
            crit=st.slider('Service criticality',0.,10.,5.,.1,key=prefix+'crit')
        with b:
            users=st.slider('Affected users (%)',0.,100.,20.,.1,key=prefix+'users')
            urg=st.slider('Urgency',0.,10.,5.,.1,key=prefix+'urg')
        confirmed=st.checkbox('I have reviewed all parameters, including missing information.',key=prefix+'confirm')
        submitted=st.button('Evaluate incident',type='primary',disabled=not confirmed)
    else:
        row=df.loc[df.ID==choice.split(' — ')[0]].iloc[0]
        st.write(row.Description); st.caption(str(row.Context))
        blocked,sev,crit,users,why=m.dataset_extended_inputs[row.ID]; urg=row.Urgency
        st.caption('Group-assigned extended inputs: '+why)
        with st.form('assessment_'+choice):
            a,b=st.columns(2)
            with a:
                blocked=st.checkbox('Main service blocked',value=bool(blocked)); sev=st.slider('Severity',0.,10.,float(sev),.1); crit=st.slider('Service criticality',0.,10.,float(crit),.1)
            with b:
                users=st.slider('Affected users (%)',0.,100.,float(users),.1); urg=st.slider('Urgency',0.,10.,float(urg),.1)
            submitted=st.form_submit_button('Evaluate incident',type='primary')
    if submitted:
        try:
            imp,score,label,sim=assess(blocked,sev,crit,users,urg)
            a,b,c=st.columns(3); a.metric('Recommended priority',label); b.metric('Priority score',f'{score:.2f}/10'); c.metric('Importance','Bypassed' if imp is None else f'{imp:.2f}/10')
            if blocked: st.warning('Crisp rule activated: main service blocked. Fuzzy inference bypassed.')
            else:
                st.subheader('Fuzzy explanation'); st.write(f'The importance subsystem produced {imp:.2f}. This value and urgency {urg:.1f} entered the V3 priority subsystem (reused from the baseline).')
                cols=st.columns(2)
                for i,(var,val) in enumerate([(m.severity,sev),(m.criticality,crit),(m.affected_users_pct,users),(m.urgency,urg),(m.impact,imp),(m.priority,score)]):
                    with cols[i%2]: membership_plot(var,val)
                st.caption('The impact membership functions are reused for computed importance in V3. The output line marks the crisp score, not the aggregated output shape.')
        except Exception as e: st.error(f'Model could not evaluate these inputs: {e}')
elif page=='Model evaluation':
    st.header('Comparative model evaluation')
    st.info('Extended V3 is the final model. Baseline and Extended V1 are historical comparison models. Results measure agreement with provisional reference labels, not real-world accuracy.')
    source=st.radio('Dataset',['20 synthetic incidents','21 group scenarios'],horizontal=True)
    if source.startswith('20'):
        cases=[(r.ID+' — '+r.Title,r.Impact,*m.dataset_extended_inputs[r.ID][:4],r.Urgency,r.Reference) for r in df.itertuples()]
    else: cases=m.eval_cases
    if st.button('Run evaluation',type='primary'):
        rows=[]
        for name,impact,blocked,sev,crit,users,urg,ref in cases:
            row={'Incident':name,'Reference':ref}
            for title,fn in [('Baseline',lambda: m.compute_priority_baseline(impact,urg)),('Extended V1',lambda: m.compute_priority_extended(blocked,sev,crit,users,urg)[1]),('Extended V3',lambda: m.compute_priority_v3(blocked,sev,crit,users,urg)[1])]:
                try:
                    score=float(fn()); row[title]=m.get_priority_label(score); row[title+' score']=score
                except Exception: row[title]='Error'; row[title+' score']=np.nan
            rows.append(row)
        results=pd.DataFrame(rows); levels={'Low':0,'Medium':1,'High':2,'Critical':3}; metrics=[]
        for title in ['Baseline','Extended V1','Extended V3']:
            errors=(results[title].map(levels)-results.Reference.map(levels)).abs(); valid=errors.notna()
            metrics.append({'Model':title,'Exact match (%)':100*(errors==0).mean(),'Within one (%)':100*(errors<=1).mean(),'MAE (valid only)':errors.mean(),'Errors':int((~valid).sum()),'Spearman (valid only)':results[title+' score'].rank().corr(results.Reference.map(levels).where(valid).rank())})
        summary=pd.DataFrame(metrics).set_index('Model'); st.dataframe(summary.round(2)); st.bar_chart(summary[['Exact match (%)','Within one (%)']]); st.dataframe(results,use_container_width=True); st.download_button('Download results CSV',results.to_csv(index=False),'evaluation.csv','text/csv')
        st.caption('Reference labels are provisional judgments. Failed evaluations count as nonmatches; MAE and correlation exclude failures.')
elif page=='Fuzzy model':
    st.header('Final fuzzy model — Extended V3'); st.write('Extended V3 uses four importance rules, nine priority rules and centroid defuzzification. The crisp gate is checked first.')
    for var in [m.severity,m.criticality,m.affected_users_pct,m.importance_out,m.urgency,m.priority]: membership_plot(var)
    st.subheader('Importance rules'); st.code('\n\n'.join(str(r) for r in m.importance_ctrl_v3.rules),language='text')
    st.subheader('Priority rules'); st.code('\n\n'.join(str(r) for r in m.incident_ctrl.rules),language='text')

else:
    st.header('Model development and selection')
    st.subheader('1. Baseline — initial prototype')
    st.write('Impact and urgency feed nine fuzzy priority rules.')
    st.subheader('2. Extended V1 — initial extension')
    st.write('Severity, service criticality and affected users feed an importance subsystem. A crisp main-service blockage rule assigns maximum priority.')
    st.subheader('3. Intermediate refinement')
    st.write('The importance rules and priority subsystem were revised over several design iterations. No separate V2 evaluation is documented in the supplied report.')
    st.subheader('4. Extended V3 — final operational model')
    st.write('Four importance rules, the original nine-rule priority subsystem and the crisp blockage rule. V3 is selected for its more structured inputs, not superior measured agreement.')
    st.table(pd.DataFrame({'Model':['Baseline','Extended V1','Extended V3 (final)'],'21 group scenarios (%)':[86,62,86],'20 synthetic incidents (%)':[85,70,85]}))
    st.caption('Reported exact-match rates: Evaluation_Report.pdf, Table 1, page 5.')
    st.warning('Limitations: synthetic cases, provisional labels, non-blind evaluation, estimated extended inputs and sensitivity issues. Consistency between technicians has not been measured.')
