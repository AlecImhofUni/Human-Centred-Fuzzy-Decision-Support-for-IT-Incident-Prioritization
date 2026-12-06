"""Shared look and feel: global styles, page header, footer, badges and charts."""
import html
import io

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import streamlit as st

import auth

PRIORITY_COLORS = {'Critical': '#E11D48', 'High': '#EA580C', 'Medium': '#D97706', 'Low': '#059669'}
STATUS_COLORS = {'Open': '#2563EB', 'In progress': '#8B5CF6', 'Resolved': '#64748B'}

# Membership-function colours, ordered from the "low" end of a variable to the "high" end.
_TERM_SCALES = {
    2: ['#10B981', '#E11D48'],
    3: ['#10B981', '#F59E0B', '#E11D48'],
    4: ['#10B981', '#F59E0B', '#F97316', '#E11D48'],
}
_CHART_THEME = {
    'light': {'text': '#1F2430', 'muted': '#6B7280', 'grid': '#E6E8EC', 'marker': '#111827'},
    'dark': {'text': '#E7E9EE', 'muted': '#9AA1AE', 'grid': '#2A2F3A', 'marker': '#F9FAFB'},
}

CSS = """
<style>
/* ---- Chrome ------------------------------------------------------------ */
[data-testid="stToolbarActions"], [data-testid="stAppDeployButton"], .stAppDeployButton,
[data-testid="stDecoration"], [data-testid="stStatusWidget"], #MainMenu, [data-testid="stMainMenu"],
footer, .viewerBadge_container__r5tak { display: none !important; }

:root {
  --fd-grad: linear-gradient(135deg, #FB7185 0%, #E11D48 50%, #9F1239 100%);
  --fd-soft-border: rgba(128, 128, 140, .22);
  --fd-soft-bg: rgba(128, 128, 140, .06);
  --fd-muted: rgba(128, 128, 140, 1);
}
.block-container { padding-top: 4.6rem; padding-bottom: 2rem; max-width: 1240px; }
h1, h2, h3 { letter-spacing: -0.02em; }
h1 { font-weight: 700 !important; }
h2, h3 { font-weight: 650 !important; }

/* Thin red gradient line under the top navigation bar */
[data-testid="stHeader"] { box-shadow: 0 1px 0 var(--fd-soft-border); backdrop-filter: blur(10px); }
[data-testid="stHeader"]::after {
  content: ""; position: absolute; left: 0; right: 0; bottom: -1px; height: 2px;
  background: var(--fd-grad); opacity: .9;
}

/* ---- Buttons ----------------------------------------------------------- */
button[kind="primary"], button[kind="primaryFormSubmit"], [data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"] {
  background: var(--fd-grad) !important; border: 0 !important; color: #fff !important;
  box-shadow: 0 6px 18px -8px rgba(225, 29, 72, .65); transition: transform .12s ease, box-shadow .12s ease, filter .12s ease;
}
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover,
[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  filter: brightness(1.06); transform: translateY(-1px); box-shadow: 0 10px 24px -10px rgba(225, 29, 72, .8);
}
button[kind="primary"]:disabled, [data-testid="stBaseButton-primary"]:disabled,
[data-testid="stBaseButton-primaryFormSubmit"]:disabled { filter: grayscale(.6) opacity(.55); box-shadow: none; transform: none; }

/* ---- Cards & metrics --------------------------------------------------- */
[data-testid="stMetric"] {
  background: var(--fd-soft-bg); border: 1px solid var(--fd-soft-border); border-radius: .8rem; padding: .9rem 1.1rem;
  position: relative; overflow: hidden;
}
[data-testid="stMetric"]::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 3px; background: var(--fd-grad); }
[data-testid="stMetricValue"] { font-weight: 700; letter-spacing: -0.02em; }
[data-testid="stExpander"] details { border-radius: .8rem; }
[data-testid="stImage"] img { border-radius: .6rem; }

/* ---- Page header -------------------------------------------------------- */
.fd-eyebrow { display: inline-flex; align-items: center; gap: .45rem; font-size: .75rem; font-weight: 600;
  letter-spacing: .08em; text-transform: uppercase; color: #E11D48; margin-bottom: .15rem; }
.fd-eyebrow::before { content: ""; width: 18px; height: 3px; border-radius: 2px; background: var(--fd-grad); }
.fd-title { font-size: 2rem; font-weight: 700; letter-spacing: -0.03em; line-height: 1.15; margin: 0; }
.fd-subtitle { color: var(--fd-muted); margin: .35rem 0 0 0; font-size: .98rem; }

/* ---- Badges ------------------------------------------------------------- */
.fd-badge { display: inline-flex; align-items: center; gap: .4rem; padding: .18rem .62rem; border-radius: 999px;
  font-size: .78rem; font-weight: 600; line-height: 1.4; border: 1px solid; white-space: nowrap; }
.fd-badge::before { content: ""; width: .45rem; height: .45rem; border-radius: 50%; background: currentColor; }
.fd-badge.lg { font-size: .95rem; padding: .3rem .85rem; }

/* ---- Result hero -------------------------------------------------------- */
.fd-result { border-radius: 1rem; padding: 1.2rem 1.4rem; border: 1px solid var(--fd-soft-border);
  background: var(--fd-soft-bg); position: relative; overflow: hidden; margin: .4rem 0 1rem 0; }
.fd-result::before { content: ""; position: absolute; inset: 0 auto 0 0; width: 5px; background: var(--fd-accent, #E11D48); }
.fd-result .label { font-size: .78rem; text-transform: uppercase; letter-spacing: .08em; color: var(--fd-muted); font-weight: 600; }
.fd-result .value { font-size: 2.1rem; font-weight: 750; letter-spacing: -0.03em; color: var(--fd-accent, #E11D48); line-height: 1.2; }
.fd-result .grid { display: flex; flex-wrap: wrap; gap: 2.4rem; align-items: flex-end; }
.fd-scorebar { height: 8px; border-radius: 99px; background: var(--fd-soft-border); overflow: hidden; margin-top: .9rem; }
.fd-scorebar > span { display: block; height: 100%; border-radius: 99px;
  background: linear-gradient(90deg, #10B981, #F59E0B 45%, #F97316 65%, #E11D48); }

/* ---- Login -------------------------------------------------------------- */
.fd-hero { border-radius: 1.2rem; padding: 2.4rem 2.2rem; color: #fff; min-height: 100%;
  background: radial-gradient(120% 120% at 0% 0%, #FB7185 0%, #E11D48 45%, #881337 100%);
  box-shadow: 0 30px 60px -30px rgba(225, 29, 72, .6); }
.fd-hero h2 { color: #fff; font-size: 1.9rem; line-height: 1.2; margin: 1.2rem 0 .6rem 0; }
.fd-hero p { color: rgba(255,255,255,.88); margin: 0 0 1.2rem 0; }
.fd-hero ul { list-style: none; padding: 0; margin: 0; }
.fd-hero li { padding: .45rem 0; color: rgba(255,255,255,.95); display: flex; gap: .6rem; }
.fd-hero li::before { content: "✓"; font-weight: 700; }
.fd-hero .brand { display: flex; align-items: center; gap: .7rem; font-weight: 700; font-size: 1.2rem; }
.fd-hero .brand img { width: 40px; height: 40px; }

@media (max-width: 640px) {
  .fd-hero { padding: 1.4rem 1.3rem; }
  .fd-hero h2 { font-size: 1.35rem; margin-top: .8rem; }
  .fd-hero ul { display: none; }
  .fd-hero p { margin: 0; }
  .fd-title { font-size: 1.6rem; }
}

/* ---- Footer ------------------------------------------------------------- */
.fd-footer-note { color: var(--fd-muted); font-size: .8rem; }
hr { margin: 1.4rem 0 !important; }
</style>
"""


def apply_styles():
    st.markdown(CSS, unsafe_allow_html=True)


def theme_type():
    try:
        return st.context.theme.type or 'light'
    except Exception:
        return 'light'


def badge(text, color, large=False):
    """Pill-shaped coloured label (HTML)."""
    return (f'<span class="fd-badge{" lg" if large else ""}" style="color:{color};border-color:{color}55;'
            f'background:{color}18">{html.escape(str(text))}</span>')


def priority_badge(label, large=False):
    return badge(label, PRIORITY_COLORS.get(label, '#64748B'), large)


def status_badge(status):
    return badge(status, STATUS_COLORS.get(status, '#64748B'))


def page_header(title, subtitle=None, eyebrow=None):
    """Page title on the left, signed-in account menu on the right."""
    left, right = st.columns([5, 1.3], vertical_alignment='center')
    with left:
        parts = []
        if eyebrow:
            parts.append(f'<div class="fd-eyebrow">{html.escape(eyebrow)}</div>')
        parts.append(f'<h1 class="fd-title">{html.escape(title)}</h1>')
        if subtitle:
            parts.append(f'<p class="fd-subtitle">{html.escape(subtitle)}</p>')
        st.markdown(''.join(parts), unsafe_allow_html=True)
    with right:
        account_menu()


def account_menu():
    user = auth.current_user()
    if not user:
        return
    initials = ''.join(p[0] for p in user['name'].split()[:2]).upper() or '?'
    with st.popover(f'{initials} · {auth.ROLES[user["role"]]}', icon=':material/account_circle:', width='stretch'):
        st.markdown(f'**{user["name"]}**  \n`{user["username"]}`')
        st.caption(f'Signed in as {auth.ROLES[user["role"]].lower()}')
        if st.button('Sign out', icon=':material/logout:', width='stretch'):
            auth.sign_out()
            st.rerun()


def footer(about_pages):
    st.divider()
    with st.container(horizontal=True, vertical_alignment='center', gap='medium'):
        st.markdown('<span class="fd-footer-note">FuzzyDesk · Academic prototype • Extended V3</span>',
                    unsafe_allow_html=True, width='stretch')
        for page in about_pages:
            st.page_link(page)


def result_card(label, score, importance):
    color = PRIORITY_COLORS.get(label, '#E11D48')
    imp = 'Bypassed' if importance is None else f'{importance:.2f}<span style="font-size:1rem;opacity:.6">/10</span>'
    st.markdown(f"""
<div class="fd-result" style="--fd-accent:{color}">
  <div class="grid">
    <div><div class="label">Recommended priority</div><div class="value">{html.escape(label)}</div></div>
    <div><div class="label">Priority score</div><div class="value" style="color:inherit">{score:.2f}<span style="font-size:1rem;opacity:.6">/10</span></div></div>
    <div><div class="label">Importance</div><div class="value" style="color:inherit">{imp}</div></div>
  </div>
  <div class="fd-scorebar"><span style="width:{max(0.0, min(score, 10.0)) * 10:.1f}%"></span></div>
</div>""", unsafe_allow_html=True)


def membership_plot(var, value=None):
    """Membership functions of a fuzzy variable, rendered as a crisp vector image in the app theme."""
    theme = _CHART_THEME[theme_type()]
    terms = list(var.terms.items())
    colors = _TERM_SCALES.get(len(terms), plt.rcParams['axes.prop_cycle'].by_key()['color'])
    with plt.rc_context({'font.family': ['Inter', 'DejaVu Sans'], 'font.size': 9, 'svg.fonttype': 'path'}):
        fig, ax = plt.subplots(figsize=(5.6, 2.7))
        fig.patch.set_alpha(0)
        ax.set_facecolor('none')
        for (name, term), color in zip(terms, colors):
            ax.fill_between(var.universe, term.mf, color=color, alpha=.10, linewidth=0)
            ax.plot(var.universe, term.mf, color=color, linewidth=2, label=name, solid_capstyle='round')
        if value is not None:
            ax.axvline(value, color=theme['marker'], linestyle=(0, (4, 3)), linewidth=1.3, label='Input / output')
        ax.set(xlabel=var.label, ylabel='Membership', ylim=(-.03, 1.08))
        ax.set_xlim(var.universe.min(), var.universe.max())
        ax.grid(axis='y', color=theme['grid'], linewidth=.8)
        ax.set_axisbelow(True)
        for side in ('top', 'right', 'left'):
            ax.spines[side].set_visible(False)
        ax.spines['bottom'].set_color(theme['grid'])
        ax.tick_params(colors=theme['muted'], length=0, pad=6)
        ax.xaxis.label.set_color(theme['text'])
        ax.yaxis.label.set_color(theme['muted'])
        ax.xaxis.label.set_fontweight('semibold')
        legend = ax.legend(fontsize=8, frameon=False, loc='upper center', bbox_to_anchor=(.5, 1.2),
                           ncol=len(terms) + (value is not None), handlelength=1.6, columnspacing=1.2)
        for text in legend.get_texts():
            text.set_color(theme['text'])
        fig.tight_layout()
        buf = io.StringIO()
        fig.savefig(buf, format='svg', transparent=True, bbox_inches='tight')
        plt.close(fig)
    st.image(buf.getvalue(), width='stretch')
