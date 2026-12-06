"""FuzzyDesk — Streamlit entry point: sign-in, role-based navigation and shared layout."""
from pathlib import Path

import streamlit as st

import auth
import ui
import views

STATIC = Path(__file__).parent / 'static'

st.set_page_config(page_title='FuzzyDesk', page_icon=str(STATIC / 'logo-mark.svg'), layout='wide')
ui.apply_styles()
st.logo(str(STATIC / 'logo.svg'), size='large')

user = auth.current_user()
auth.sync_cookie()

if user is None:
    page = st.navigation([st.Page(views.login_page, title='Sign in', icon=':material/login:', url_path='login')],
                         position='hidden')
    page.run()
    st.stop()

new_incident = st.Page(views.new_incident_page, title='New incident', icon=':material/add_circle:',
                       url_path='new-incident', default=user['role'] == 'client')
if user['role'] == 'developer':
    main_pages = [st.Page(views.board_page, title='Incident board', icon=':material/view_list:',
                          url_path='board', default=True), new_incident]
else:
    main_pages = [new_incident, st.Page(views.my_incidents_page, title='My incidents', icon=':material/inbox:',
                                        url_path='my-incidents')]
about_pages = [
    st.Page(views.overview_page, title='How it works', icon=':material/info:', url_path='how-it-works'),
    st.Page(views.fuzzy_model_page, title='Fuzzy model', icon=':material/blur_on:', url_path='fuzzy-model'),
    st.Page(views.evaluation_page, title='Model evaluation', icon=':material/analytics:', url_path='model-evaluation'),
    st.Page(views.development_page, title='Model development', icon=':material/history_edu:', url_path='model-development'),
]
views.PAGES['new'] = new_incident

# Main pages are shown as top-level tabs; the about pages are grouped in a dropdown.
page = st.navigation({'': main_pages, 'About': about_pages}, position='top')
page.run()
ui.footer(about_pages)
