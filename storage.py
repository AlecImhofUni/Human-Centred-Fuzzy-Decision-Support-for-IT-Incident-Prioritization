"""Incident and account storage.

By default incidents are kept in a local SQLite file (``data/fuzzydesk.db``).
To keep incidents across Streamlit Cloud restarts, point the app at a hosted
database by adding this to the app secrets:

    [database]
    url = "postgresql+psycopg2://user:password@host:5432/dbname"

Any SQLAlchemy URL works; the matching driver must be in requirements.txt.
Accounts created with the sign-up form are stored in the same database.
"""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import sqlalchemy as sa
import streamlit as st

STATUSES = ['Open', 'In progress', 'Resolved']
PRIORITIES = ['Critical', 'High', 'Medium', 'Low']

_meta = sa.MetaData()
incidents = sa.Table(
    'incidents', _meta,
    sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
    sa.Column('title', sa.String(200), nullable=False),
    sa.Column('description', sa.Text, nullable=False, default=''),
    sa.Column('blocked', sa.Boolean, nullable=False, default=False),
    sa.Column('severity', sa.Float, nullable=False),
    sa.Column('criticality', sa.Float, nullable=False),
    sa.Column('affected_users', sa.Float, nullable=False),
    sa.Column('urgency', sa.Float, nullable=False),
    sa.Column('importance', sa.Float, nullable=True),
    sa.Column('score', sa.Float, nullable=False),
    sa.Column('priority', sa.String(20), nullable=False),
    sa.Column('status', sa.String(20), nullable=False, default='Open'),
    sa.Column('reporter', sa.String(100), nullable=False),
    sa.Column('reporter_name', sa.String(200), nullable=False, default=''),
    sa.Column('source', sa.String(20), nullable=False, default='user'),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
)

users = sa.Table(
    'users', _meta,
    sa.Column('username', sa.String(64), primary_key=True),
    sa.Column('name', sa.String(200), nullable=False, default=''),
    sa.Column('role', sa.String(20), nullable=False, default='client'),
    sa.Column('password_hash', sa.String(255), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
)


def _database_url():
    try:
        url = st.secrets.get('database', {}).get('url')
    except Exception:  # no secrets file at all
        url = None
    if url:
        return url
    path = Path(__file__).parent / 'data' / 'fuzzydesk.db'
    path.parent.mkdir(exist_ok=True)
    return f'sqlite:///{path}'


@st.cache_resource
def engine():
    url = _database_url()
    kwargs = {'pool_pre_ping': True}
    if url.startswith('sqlite'):
        kwargs['connect_args'] = {'check_same_thread': False}
    eng = sa.create_engine(url, **kwargs)
    _meta.create_all(eng)
    return eng


def is_persistent():
    """True when a hosted database is configured in the secrets."""
    return not _database_url().startswith('sqlite')


def incident_key(incident_id):
    return f'FD-{int(incident_id):04d}'


def add_incident(*, title, description, blocked, severity, criticality, affected_users, urgency,
                 importance, score, priority, reporter, reporter_name, source='user'):
    now = datetime.now(timezone.utc)
    with engine().begin() as conn:
        result = conn.execute(incidents.insert().values(
            title=title.strip(), description=description.strip(), blocked=bool(blocked),
            severity=float(severity), criticality=float(criticality), affected_users=float(affected_users),
            urgency=float(urgency), importance=None if importance is None else float(importance),
            score=float(score), priority=priority, status='Open', reporter=reporter,
            reporter_name=reporter_name, source=source, created_at=now, updated_at=now))
        return result.inserted_primary_key[0]


def list_incidents(reporter=None):
    query = sa.select(incidents)
    if reporter is not None:
        query = query.where(incidents.c.reporter == reporter)
    with engine().connect() as conn:
        df = pd.read_sql(query, conn)
    if not df.empty:
        df['blocked'] = df['blocked'].astype(bool)
        # SQLite returns naive timestamps; they are stored in UTC.
        df['created_at'] = pd.to_datetime(df['created_at'], utc=True)
        df['updated_at'] = pd.to_datetime(df['updated_at'], utc=True)
        # Highest priority first; ties broken by most recent.
        df = df.sort_values(['score', 'created_at'], ascending=[False, False]).reset_index(drop=True)
    return df


def update_status(incident_id, status):
    with engine().begin() as conn:
        conn.execute(incidents.update().where(incidents.c.id == int(incident_id))
                     .values(status=status, updated_at=datetime.now(timezone.utc)))


def delete_incident(incident_id):
    with engine().begin() as conn:
        conn.execute(incidents.delete().where(incidents.c.id == int(incident_id)))


def has_samples():
    with engine().connect() as conn:
        return conn.execute(sa.select(sa.func.count()).select_from(incidents)
                            .where(incidents.c.source == 'sample')).scalar() > 0


def get_user(username):
    """A signed-up account as a dict, or None. Usernames are stored lower-case."""
    with engine().connect() as conn:
        row = conn.execute(sa.select(users).where(users.c.username == username.lower())).mappings().first()
    return dict(row) if row else None


def add_user(*, username, name, role, password_hash):
    """Create an account. Returns False if the username is already taken."""
    try:
        with engine().begin() as conn:
            conn.execute(users.insert().values(username=username.lower(), name=name.strip(), role=role,
                                               password_hash=password_hash,
                                               created_at=datetime.now(timezone.utc)))
    except sa.exc.IntegrityError:
        return False
    return True
