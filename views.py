"""Page functions. Assessment, evaluation and model content is unchanged from the original app."""
import html

import numpy as np
import pandas as pd
import streamlit as st

import auth
import model as m
import storage
import ui
from core import assess, extract_parameters, load_data

# Page objects registered by app.py, used for in-page links.
PAGES = {}


# ---------------------------------------------------------------------------
# Sign-in
# ---------------------------------------------------------------------------
def login_page():
    st.markdown('<div style="height:1.5rem"></div>', unsafe_allow_html=True)
    left, gap, right = st.columns([1.1, .12, 1], vertical_alignment='center')
    with left:
        st.markdown("""
<div class="fd-hero">
  <div class="brand"><svg width="40" height="40" viewBox="0 0 64 64"><rect x="2" y="2" width="60" height="60" rx="16" fill="rgba(255,255,255,.16)"/>
    <rect x="15" y="36" width="8" height="14" rx="3" fill="#fff" fill-opacity=".55"/><rect x="28" y="26" width="8" height="24" rx="3" fill="#fff" fill-opacity=".78"/>
    <rect x="41" y="14" width="8" height="36" rx="3" fill="#fff"/></svg>FuzzyDesk</div>
  <h2>Prioritise IT incidents with explainable fuzzy logic.</h2>
  <p>Human-Centred Fuzzy Decision Support for IT Incident Prioritization</p>
  <ul>
    <li>Report an incident and get a recommended priority in seconds</li>
    <li>Transparent reasoning: see every membership function behind a score</li>
    <li>Developers triage a single board, ranked by priority</li>
  </ul>
</div>""", unsafe_allow_html=True)
    with right:
        st.markdown('<div class="fd-eyebrow">Welcome</div><h1 class="fd-title">FuzzyDesk workspace</h1>'
                    '<p class="fd-subtitle">Sign in, or create an account to get started.</p>', unsafe_allow_html=True)
        if auth.signup_enabled():
            sign_in_tab, sign_up_tab = st.tabs([':material/login: Sign in', ':material/person_add: Create account'])
        else:
            sign_in_tab, sign_up_tab = st.container(), None
        with sign_in_tab:
            _sign_in_form()
        if sign_up_tab is not None:
            with sign_up_tab:
                _sign_up_form()
        if auth.demo_mode():
            with st.container(border=True):
                st.markdown(':material/info: **Demo mode** — no accounts are configured in the secrets.')
                st.caption(f'Client: `client` / `{auth.DEMO_USERS["client"]["password"]}`  ·  '
                           f'Developer: `developer` / `{auth.DEMO_USERS["developer"]["password"]}`  ·  '
                           'or create your own account.')


def _role_picker(label, key):
    return st.segmented_control(
        label, list(auth.ROLES), default='client', required=True, width='stretch', key=key,
        format_func=lambda r: {'client': ':material/person: Client', 'developer': ':material/code: Developer'}[r])


def _sign_in_form():
    role = _role_picker('Sign in as', 'signin_role')
    st.caption('Clients report incidents and see their priority. Developers also triage the incident board.'
               if role == 'client' else
               'Developers triage the incident board ranked by priority, and can report incidents too.')
    with st.form('login', border=False):
        username = st.text_input('Username', autocomplete='username')
        password = st.text_input('Password', type='password', autocomplete='current-password')
        submitted = st.form_submit_button(f'Sign in as {auth.ROLES[role].lower()}', type='primary', width='stretch')
    if submitted:
        error = auth.sign_in(username, password, role)
        if error:
            st.error(error, icon=':material/error:')
        else:
            st.rerun()


def _sign_up_form():
    dev_mode = auth.developer_signup_mode()
    role = _role_picker('Account type', 'signup_role')
    if role == 'developer' and dev_mode == 'closed':
        st.info('Developer accounts are created by an administrator. You can sign up as a client.',
                icon=':material/lock:')
        return
    st.caption('A client account can report incidents and follow their priority.' if role == 'client' else
               'A developer account can triage the incident board.' +
               (' You need the developer sign-up code from your administrator.' if dev_mode == 'code' else ''))
    with st.form('signup', border=False):
        name = st.text_input('Full name', autocomplete='name')
        username = st.text_input('Username', autocomplete='username', help='3–32 characters: letters, digits, . - _')
        password = st.text_input('Password', type='password', autocomplete='new-password', help='At least 8 characters')
        confirm = st.text_input('Repeat password', type='password', autocomplete='new-password')
        code = st.text_input('Developer sign-up code', type='password') if role == 'developer' and dev_mode == 'code' else ''
        submitted = st.form_submit_button('Create account', type='primary', width='stretch')
    if submitted:
        error = auth.sign_up(username, name, password, confirm, role, code)
        if error:
            st.error(error, icon=':material/error:')
        else:
            st.rerun()


# ---------------------------------------------------------------------------
# New incident (formerly "Incident assessment")
# ---------------------------------------------------------------------------
def _reset_new_incident():
    for key in list(st.session_state.keys()):
        if key in ('manual_title', 'manual_desc', 'extraction', 'assessment') or key.startswith(('auto_', 'manual_')):
            del st.session_state[key]


def _submit_incident(result, title, description):
    user = auth.current_user()
    new_id = storage.add_incident(
        title=title, description=description, blocked=result['inputs'][0], severity=result['inputs'][1],
        criticality=result['inputs'][2], affected_users=result['inputs'][3], urgency=result['inputs'][4],
        importance=result['imp'], score=result['score'], priority=result['label'],
        reporter=user['username'], reporter_name=user['name'])
    result['logged_id'] = new_id


def new_incident_page():
    df = load_data()
    ui.page_header('Intelligent incident assessment',
                   'Operational model: Extended V3. Review all inputs before evaluation.', eyebrow='New incident')
    st.write('')
    choice = st.selectbox('Incident queue', ['New incident'] + list(df.ID + ' — ' + df.Title))
    with st.container(border=True):
        if choice == 'New incident':
            st.text_input('Incident title', key='manual_title')
            desc = st.text_area('Incident description', key='manual_desc')
            mode = st.radio('Assessment mode', ['Automatic suggestions', 'Manual assessment'], horizontal=True)
            defaults = {'sev': 5., 'crit': 5., 'users': 20., 'urg': 5., 'blocked': False}
            names = {'sev': 'Severity', 'crit': 'Service criticality', 'users': 'Affected users (%)', 'urg': 'Urgency', 'blocked': 'Main service blocked'}
            if mode == 'Automatic suggestions':
                if st.button('Extract parameters', disabled=not desc.strip(), icon=':material/auto_awesome:'):
                    suggestions, evidence = extract_parameters(desc)
                    st.session_state['extraction'] = (desc, suggestions, evidence)
                    for k, v in defaults.items(): st.session_state['auto_' + k] = suggestions.get(k, v)
                    st.session_state['auto_confirm'] = False
                extracted = st.session_state.get('extraction')
                if not extracted or extracted[0] != desc:
                    st.info('Describe the incident and extract parameters, or switch to manual assessment.')
                    return
                _, suggestions, evidence = extracted
                st.write('Review the suggested parameters. If you disagree, adjust any value manually before evaluation.')
                for k in names:
                    if k in evidence: st.caption(f'{names[k]}: suggested {suggestions[k]} — detected: {evidence[k]}')
                    else: st.warning(f'{names[k]}: insufficient or conflicting evidence. Set this value manually; the displayed default is not an extracted value.')
                if st.button('Reset to suggested values'):
                    for k, v in defaults.items(): st.session_state['auto_' + k] = suggestions.get(k, v)
                    st.session_state['auto_confirm'] = False
                prefix = 'auto_'
            else:
                prefix = 'manual_'
            a, b = st.columns(2, gap='large')
            with a:
                blocked = st.checkbox('Main service blocked', value=False, key=prefix + 'blocked')
                sev = st.slider('Severity', 0., 10., 5., .1, key=prefix + 'sev')
                crit = st.slider('Service criticality', 0., 10., 5., .1, key=prefix + 'crit')
            with b:
                users = st.slider('Affected users (%)', 0., 100., 20., .1, key=prefix + 'users')
                urg = st.slider('Urgency', 0., 10., 5., .1, key=prefix + 'urg')
            confirmed = st.checkbox('I have reviewed all parameters, including missing information.', key=prefix + 'confirm')
            submitted = st.button('Evaluate incident', type='primary', disabled=not confirmed, icon=':material/bolt:')
        else:
            row = df.loc[df.ID == choice.split(' — ')[0]].iloc[0]
            st.write(row.Description); st.caption(str(row.Context))
            blocked, sev, crit, users, why = m.dataset_extended_inputs[row.ID]; urg = row.Urgency
            st.caption('Group-assigned extended inputs: ' + why)
            with st.form('assessment_' + choice, border=False):
                a, b = st.columns(2, gap='large')
                with a:
                    blocked = st.checkbox('Main service blocked', value=bool(blocked)); sev = st.slider('Severity', 0., 10., float(sev), .1); crit = st.slider('Service criticality', 0., 10., float(crit), .1)
                with b:
                    users = st.slider('Affected users (%)', 0., 100., float(users), .1); urg = st.slider('Urgency', 0., 10., float(urg), .1)
                submitted = st.form_submit_button('Evaluate incident', type='primary', icon=':material/bolt:')

    # Keep the latest result on screen until the inputs change, so it can be submitted.
    inputs = (bool(blocked), float(sev), float(crit), float(users), float(urg))
    signature = (choice, inputs)
    if submitted:
        try:
            imp, score, label, sim = assess(blocked, sev, crit, users, urg)
            st.session_state['assessment'] = {'sig': signature, 'inputs': inputs, 'imp': imp, 'score': score, 'label': label}
        except Exception as e:
            st.session_state.pop('assessment', None)
            st.error(f'Model could not evaluate these inputs: {e}')
    result = st.session_state.get('assessment')
    if not result or result['sig'] != signature:
        return
    imp, score, label = result['imp'], result['score'], result['label']

    st.subheader('Assessment result')
    ui.result_card(label, score, imp)

    if choice == 'New incident':
        title = st.session_state.get('manual_title', '').strip()
        with st.container(border=True):
            if result.get('logged_id'):
                c1, c2 = st.columns([3, 1.2], vertical_alignment='center')
                c1.success(f'Incident **{storage.incident_key(result["logged_id"])}** was submitted with priority **{label}**.',
                           icon=':material/check_circle:')
                c2.button('Report another incident', icon=':material/add:', on_click=_reset_new_incident, width='stretch')
            else:
                c1, c2 = st.columns([3, 1.2], vertical_alignment='center')
                c1.markdown('**Submit this incident** so it appears on the incident board with its priority.'
                            + ('' if title else '  \n:orange[Add an incident title above to submit it.]'))
                c2.button('Submit incident', type='primary', icon=':material/send:', disabled=not title, width='stretch',
                          on_click=_submit_incident, args=(result, title, st.session_state.get('manual_desc', '')))

    if blocked: st.warning('Crisp rule activated: main service blocked. Fuzzy inference bypassed.')
    else:
        st.subheader('Fuzzy explanation'); st.write(f'The importance subsystem produced {imp:.2f}. This value and urgency {urg:.1f} entered the V3 priority subsystem (reused from the baseline).')
        cols = st.columns(2)
        for i, (var, val) in enumerate([(m.severity, sev), (m.criticality, crit), (m.affected_users_pct, users), (m.urgency, urg), (m.impact, imp), (m.priority, score)]):
            with cols[i % 2]: ui.membership_plot(var, val)
        st.caption('The impact membership functions are reused for computed importance in V3. The output line marks the crisp score, not the aggregated output shape.')


# ---------------------------------------------------------------------------
# Incident board (developers) and My incidents (clients)
# ---------------------------------------------------------------------------
def _import_samples():
    df = load_data()
    for r in df.itertuples():
        blocked, sev, crit, users, why = m.dataset_extended_inputs[r.ID]
        imp, score, label, _ = assess(blocked, sev, crit, users, r.Urgency)
        storage.add_incident(title=f'{r.ID} — {r.Title}', description=str(r.Description), blocked=blocked, severity=sev,
                             criticality=crit, affected_users=users, urgency=r.Urgency, importance=imp, score=score,
                             priority=label, reporter='sample', reporter_name='Sample dataset', source='sample')
    st.toast('Imported the 20 synthetic evaluation incidents.', icon=':material/check:')


def _remove_samples():
    for incident_id in storage.list_incidents(reporter='sample').id:
        storage.delete_incident(incident_id)
    st.toast('Removed the sample incidents.', icon=':material/delete:')


def _table(df):
    return pd.DataFrame({
        'Priority': [[p] for p in df.priority],
        'Score': df.score.round(2),
        'Incident': df.title,
        'Severity': df.severity,
        'Affected users (%)': df.affected_users,
        'Urgency': df.urgency,
        'Service criticality': df.criticality,
        'Main service blocked': df.blocked,
        'Status': [[s] for s in df.status],
        'ID': df.id.map(storage.incident_key),
        'Reported by': df.reporter_name,
        'Created': df.created_at.dt.tz_convert(None),
    })


_COLUMN_CONFIG = {
    'Priority': st.column_config.MultiselectColumn('Priority', options=storage.PRIORITIES, width='small',
                                                   color=[ui.PRIORITY_COLORS[p] for p in storage.PRIORITIES]),
    'Score': st.column_config.ProgressColumn('Score', min_value=0, max_value=10, format='%.2f', width='small',
                                             help='Fuzzy priority score (0–10)'),
    'Incident': st.column_config.TextColumn('Incident', width='medium'),
    'Severity': st.column_config.NumberColumn('Severity', format='%.1f', width='small', help='0 = minimal disruption, 10 = complete failure'),
    'Affected users (%)': st.column_config.NumberColumn('Affected users', format='%.1f%%', width=115, help='0–100 % of the relevant user population'),
    'Urgency': st.column_config.NumberColumn('Urgency', format='%.1f', width='small', help='0 = can wait, 10 = immediate intervention required'),
    'Service criticality': st.column_config.NumberColumn('Criticality', format='%.1f', width='small', help='0 = non-essential, 10 = business-critical'),
    'Main service blocked': st.column_config.CheckboxColumn('Blocked', width='small', help='Main service blocked (crisp rule → Critical)'),
    'Status': st.column_config.MultiselectColumn('Status', options=storage.STATUSES, width='small',
                                                 color=[ui.STATUS_COLORS[s] for s in storage.STATUSES]),
    'ID': st.column_config.TextColumn('ID', width='small'),
    'Reported by': st.column_config.TextColumn('Reported by'),
    'Created': st.column_config.DatetimeColumn('Created (UTC)', format='YYYY-MM-DD HH:mm'),
}


def _incident_details(row, developer):
    with st.container(border=True):
        head, badges = st.columns([3, 1.4], vertical_alignment='center')
        head.markdown(f'<div class="fd-eyebrow">{storage.incident_key(row.id)}</div>'
                      f'<h3 style="margin:0">{html.escape(row.title)}</h3>', unsafe_allow_html=True)
        badges.markdown(f'<div style="text-align:right">{ui.priority_badge(row.priority, large=True)} '
                        f'{ui.status_badge(row.status)}</div>', unsafe_allow_html=True)
        st.caption(f'Reported by {row.reporter_name} · {row.created_at:%Y-%m-%d %H:%M} UTC')
        if row.description:
            st.write(row.description)
        c = st.columns(6)
        c[0].metric('Score', f'{row.score:.2f}')
        if pd.isna(row.importance):
            c[1].metric('Importance', '—', help='Bypassed: the main service is blocked, so the crisp rule assigned Critical.')
        else:
            c[1].metric('Importance', f'{row.importance:.2f}')
        c[2].metric('Severity', f'{row.severity:.1f}')
        c[3].metric('Affected users', f'{row.affected_users:.1f}%')
        c[4].metric('Urgency', f'{row.urgency:.1f}')
        c[5].metric('Criticality', f'{row.criticality:.1f}')
        if row.blocked:
            st.warning('Main service blocked — crisp rule assigned Critical.', icon=':material/block:')
        if developer:
            s, d = st.columns([3, 1], vertical_alignment='bottom')
            with s:
                status = st.segmented_control('Status', storage.STATUSES, default=row.status, required=True,
                                              key=f'status_{row.id}')
                if status != row.status:
                    storage.update_status(row.id, status)
                    st.toast(f'{storage.incident_key(row.id)} moved to {status}.', icon=':material/check:')
                    st.rerun()
            with d:
                with st.popover('Delete', icon=':material/delete:', width='stretch'):
                    st.write(f'Delete **{storage.incident_key(row.id)}** permanently?')
                    if st.button('Delete incident', type='primary', key=f'delete_{row.id}', width='stretch'):
                        storage.delete_incident(row.id)
                        st.toast(f'{storage.incident_key(row.id)} deleted.', icon=':material/delete:')
                        st.rerun()


def _incident_list(df, developer):
    open_df = df[df.status != 'Resolved']
    k = st.columns(4)
    k[0].metric('Open incidents', len(open_df))
    k[1].metric('Critical', int((open_df.priority == 'Critical').sum()))
    k[2].metric('High', int((open_df.priority == 'High').sum()))
    k[3].metric('Resolved', int((df.status == 'Resolved').sum()))

    st.write('')
    f1, f2, f3, f4 = st.columns([2.2, 2.4, 2.2, 1.1], vertical_alignment='bottom')
    query = f1.text_input('Search', placeholder='Search incidents…', label_visibility='collapsed', icon=':material/search:')
    priorities = f2.pills('Priority', storage.PRIORITIES, selection_mode='multi', label_visibility='collapsed',
                          key='filter_priority')
    statuses = f3.pills('Status', storage.STATUSES, selection_mode='multi', default=['Open', 'In progress'],
                        label_visibility='collapsed', key='filter_status')
    with f4:
        st.download_button('Export', _table(df).assign(Priority=df.priority, Status=df.status).to_csv(index=False),
                           'incidents.csv', 'text/csv', icon=':material/download:', width='stretch')

    view = df
    if query:
        view = view[view.title.str.contains(query, case=False, regex=False)
                    | view.description.str.contains(query, case=False, regex=False)]
    if priorities:
        view = view[view.priority.isin(priorities)]
    if statuses:
        view = view[view.status.isin(statuses)]
    view = view.reset_index(drop=True)

    if view.empty:
        st.info('No incidents match the current filters.', icon=':material/filter_alt_off:')
        return
    st.write('')
    table_key = 'table_' + str(abs(hash((query, tuple(priorities or ()), tuple(statuses or ()), len(df)))))
    event = st.dataframe(_table(view), column_config=_COLUMN_CONFIG, hide_index=True, on_select='rerun',
                         selection_mode='single-row', key=table_key, height=min(38 + 35 * len(view), 560), row_height=35)
    st.caption(f'{len(view)} of {len(df)} incidents · ranked by priority score · select a row to open it')
    rows = event.selection.rows
    if rows and rows[0] < len(view):
        _incident_details(view.iloc[rows[0]], developer)


def board_page():
    ui.page_header('Incident board', 'Every reported incident, ranked by its fuzzy priority score — highest first.',
                   eyebrow='Developer workspace')
    st.write('')
    df = storage.list_incidents()
    top = st.columns([4, 1.6, 1.1], vertical_alignment='center')
    if 'new' in PAGES:
        with top[1]:
            st.page_link(PAGES['new'], label='Report new incident', icon=':material/add_circle:')
    with top[2]:
        with st.popover('Samples', icon=':material/dataset:', help='Sample data', width='stretch'):
            if storage.has_samples():
                st.button('Remove sample incidents', icon=':material/delete_sweep:', on_click=_remove_samples)
            else:
                st.button('Import sample incidents', icon=':material/dataset:', on_click=_import_samples)
            st.caption('The 20 synthetic incidents from Evaluation_Dataset.xlsx.')
    if not storage.is_persistent():
        top[0].caption(':material/info: Incidents are stored locally on the app server and reset when it restarts.')

    if df.empty:
        with st.container(border=True):
            st.markdown('#### No incidents yet')
            st.write('Incidents reported by clients and developers appear here, ranked by priority. '
                     'You can also load the 20 synthetic evaluation incidents to explore the board.')
            st.button('Import sample incidents', type='primary', icon=':material/dataset:', on_click=_import_samples)
        return
    _incident_list(df, developer=True)


def my_incidents_page():
    user = auth.current_user()
    ui.page_header('My incidents', 'Incidents you reported and the priority they received.', eyebrow='Client workspace')
    st.write('')
    df = storage.list_incidents(reporter=user['username'])
    if df.empty:
        with st.container(border=True):
            st.markdown('#### You have not reported any incidents yet')
            st.write('Report an incident to get a recommended priority from the fuzzy model.')
            if 'new' in PAGES:
                st.page_link(PAGES['new'], label='Report an incident', icon=':material/add_circle:')
        return
    _incident_list(df, developer=False)


# ---------------------------------------------------------------------------
# About pages (content unchanged)
# ---------------------------------------------------------------------------
def overview_page():
    ui.page_header('Decision support for IT incidents', eyebrow='How it works')
    st.write('Assess incidents using severity, service criticality, affected users and urgency. The model recommends a priority; the technician remains responsible for the final decision.')
    a, b, c = st.columns(3); a.metric('Final fuzzy model', 'V3'); b.metric('Evaluation incidents', 41); c.metric('Priority categories', 4)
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


def evaluation_page():
    df = load_data()
    ui.page_header('Comparative model evaluation', eyebrow='Model evaluation')
    st.info('Extended V3 is the final model. Baseline and Extended V1 are historical comparison models. Results measure agreement with provisional reference labels, not real-world accuracy.')
    source = st.radio('Dataset', ['20 synthetic incidents', '21 group scenarios'], horizontal=True)
    if source.startswith('20'):
        cases = [(r.ID + ' — ' + r.Title, r.Impact, *m.dataset_extended_inputs[r.ID][:4], r.Urgency, r.Reference) for r in df.itertuples()]
    else: cases = m.eval_cases
    if st.button('Run evaluation', type='primary', icon=':material/play_arrow:'):
        rows = []
        for name, impact, blocked, sev, crit, users, urg, ref in cases:
            row = {'Incident': name, 'Reference': ref}
            for title, fn in [('Baseline', lambda: m.compute_priority_baseline(impact, urg)), ('Extended V1', lambda: m.compute_priority_extended(blocked, sev, crit, users, urg)[1]), ('Extended V3', lambda: m.compute_priority_v3(blocked, sev, crit, users, urg)[1])]:
                try:
                    score = float(fn()); row[title] = m.get_priority_label(score); row[title + ' score'] = score
                except Exception: row[title] = 'Error'; row[title + ' score'] = np.nan
            rows.append(row)
        results = pd.DataFrame(rows); levels = {'Low': 0, 'Medium': 1, 'High': 2, 'Critical': 3}; metrics = []
        for title in ['Baseline', 'Extended V1', 'Extended V3']:
            errors = (results[title].map(levels) - results.Reference.map(levels)).abs(); valid = errors.notna()
            metrics.append({'Model': title, 'Exact match (%)': 100 * (errors == 0).mean(), 'Within one (%)': 100 * (errors <= 1).mean(), 'MAE (valid only)': errors.mean(), 'Errors': int((~valid).sum()), 'Spearman (valid only)': results[title + ' score'].rank().corr(results.Reference.map(levels).where(valid).rank())})
        summary = pd.DataFrame(metrics).set_index('Model'); st.dataframe(summary.round(2)); st.bar_chart(summary[['Exact match (%)', 'Within one (%)']], stack=False); st.dataframe(results, width='stretch'); st.download_button('Download results CSV', results.to_csv(index=False), 'evaluation.csv', 'text/csv', icon=':material/download:')
        st.caption('Reference labels are provisional judgments. Failed evaluations count as nonmatches; MAE and correlation exclude failures.')


def fuzzy_model_page():
    ui.page_header('Final fuzzy model — Extended V3', eyebrow='Fuzzy model')
    st.write('Extended V3 uses four importance rules, nine priority rules and centroid defuzzification. The crisp gate is checked first.')
    cols = st.columns(2)
    for i, var in enumerate([m.severity, m.criticality, m.affected_users_pct, m.importance_out, m.urgency, m.priority]):
        with cols[i % 2]: ui.membership_plot(var)
    st.subheader('Importance rules'); st.code('\n\n'.join(str(r) for r in m.importance_ctrl_v3.rules), language='text')
    st.subheader('Priority rules'); st.code('\n\n'.join(str(r) for r in m.incident_ctrl.rules), language='text')


def development_page():
    ui.page_header('Model development and selection', eyebrow='Model development')
    st.subheader('1. Baseline — initial prototype')
    st.write('Impact and urgency feed nine fuzzy priority rules.')
    st.subheader('2. Extended V1 — initial extension')
    st.write('Severity, service criticality and affected users feed an importance subsystem. A crisp main-service blockage rule assigns maximum priority.')
    st.subheader('3. Intermediate refinement')
    st.write('The importance rules and priority subsystem were revised over several design iterations. No separate V2 evaluation is documented in the supplied report.')
    st.subheader('4. Extended V3 — final operational model')
    st.write('Four importance rules, the original nine-rule priority subsystem and the crisp blockage rule. V3 is selected for its more structured inputs, not superior measured agreement.')
    st.table(pd.DataFrame({'Model': ['Baseline', 'Extended V1', 'Extended V3 (final)'], '21 group scenarios (%)': [86, 62, 86], '20 synthetic incidents (%)': [85, 70, 85]}))
    st.caption('Reported exact-match rates: Evaluation_Report.pdf, Table 1, page 5.')
    st.warning('Limitations: synthetic cases, provisional labels, non-blind evaluation, estimated extended inputs and sensitivity issues. Consistency between technicians has not been measured.')
