"""Username/password sign-in with two roles: client and developer.

Accounts are read from the Streamlit secrets (``.streamlit/secrets.toml`` locally,
or the *Secrets* box of the app settings on Streamlit Community Cloud):

    [users.alice]
    name = "Alice Martin"
    role = "developer"            # "developer" or "client"
    password_hash = "pbkdf2_sha256$600000$...$..."

Generate a hash with:  python auth.py
If no [users] section exists, the app runs in demo mode with two built-in accounts.

People can also create their own account on the sign-in page ("Create account" tab).
Those accounts are stored in the app database (see storage.py). Settings in the secrets:

    allow_signup = true                  # false hides the sign-up form
    developer_signup_code = "..."        # required to sign up as a developer

In demo mode anyone may sign up with either role. Outside demo mode, client sign-up is
open and developer sign-up needs ``developer_signup_code`` (disabled if it is not set).

Sign-in survives page reloads through a signed cookie (12 h). Set ``auth_secret`` in the
secrets to keep sessions valid across server restarts; otherwise a random key is used.
"""
import base64
import hashlib
import hmac
import json
import re
import secrets
import time

import streamlit as st

import storage

ROLES = {'client': 'Client', 'developer': 'Developer'}
_ITERATIONS = 600_000
_MAX_ATTEMPTS = 5
_LOCKOUT_SECONDS = 60
_MIN_PASSWORD = 8
_USERNAME_RE = re.compile(r'^[A-Za-z0-9_.-]{3,32}$')
COOKIE_NAME = 'fuzzydesk_session'
SESSION_SECONDS = 12 * 3600

DEMO_USERS = {
    'client': {'name': 'Demo Client', 'role': 'client', 'password': 'client-demo'},
    'developer': {'name': 'Demo Developer', 'role': 'developer', 'password': 'developer-demo'},
}


def hash_password(password, *, iterations=_ITERATIONS):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, iterations)
    return 'pbkdf2_sha256${}${}${}'.format(iterations, base64.b64encode(salt).decode(), base64.b64encode(digest).decode())


def verify_password(password, encoded):
    try:
        algorithm, iterations, salt, digest = encoded.split('$')
        if algorithm != 'pbkdf2_sha256':
            return False
        expected = base64.b64decode(digest)
        actual = hashlib.pbkdf2_hmac('sha256', password.encode(), base64.b64decode(salt), int(iterations))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def configured_users():
    """Accounts from the secrets, or None when no accounts are configured (demo mode)."""
    try:
        users = st.secrets.get('users')
    except Exception:  # no secrets file at all
        return None
    return {name: dict(data) for name, data in users.items()} if users else None


def demo_mode():
    return configured_users() is None


def _setting(key, default=None):
    try:
        return st.secrets.get(key, default)
    except Exception:  # no secrets file at all
        return default


def _builtin_users():
    """Accounts that are not stored in the database: the secrets accounts, or the demo accounts."""
    users = configured_users()
    return DEMO_USERS if users is None else users


def find_account(username):
    """Account dict for a username: secrets/demo accounts first, then signed-up accounts."""
    account = _builtin_users().get(username)
    if account is None:
        account = storage.get_user(username)
    return account


def _check(username, password):
    account = find_account(username)
    if account is None:
        return None
    if 'password' in account:  # demo account (plain-text demo password)
        ok = hmac.compare_digest(password.encode(), account['password'].encode())
    else:
        ok = verify_password(password, account.get('password_hash', ''))
    return account if ok else None


def _locked():
    locked_until = st.session_state.get('_auth_locked_until', 0)
    if time.time() < locked_until:
        return f'Too many failed attempts. Try again in {int(locked_until - time.time()) + 1} s.'
    return None


def _record_failure():
    state = st.session_state
    state['_auth_failures'] = state.get('_auth_failures', 0) + 1
    if state['_auth_failures'] >= _MAX_ATTEMPTS:
        state['_auth_failures'] = 0
        state['_auth_locked_until'] = time.time() + _LOCKOUT_SECONDS


def _start_session(username, account, role):
    state = st.session_state
    state['_auth_failures'] = 0
    state['user'] = {'username': username, 'name': account.get('name') or username, 'role': role}
    state['_signed_out'] = False
    state['_cookie_action'] = 'set'


def signup_enabled():
    return bool(_setting('allow_signup', True))


def developer_signup_mode():
    """'open' (demo mode), 'code' (needs the developer sign-up code) or 'closed'."""
    if demo_mode():
        return 'open'
    return 'code' if _setting('developer_signup_code') else 'closed'


def sign_up(username, name, password, confirm, role, code=''):
    """Create an account and sign it in. Return an error message, or None on success."""
    if not signup_enabled():
        return 'Sign-up is disabled on this workspace.'
    if (error := _locked()):
        return error
    username = username.strip()
    if not _USERNAME_RE.match(username):
        return 'Username must be 3–32 characters: letters, digits, dot, dash or underscore.'
    if len(password) < _MIN_PASSWORD:
        return f'Password must be at least {_MIN_PASSWORD} characters.'
    if password != confirm:
        return 'Passwords do not match.'
    if role not in ROLES:
        return 'Choose a role.'
    if role == 'developer':
        mode = developer_signup_mode()
        if mode == 'closed':
            return 'Developer sign-up is not enabled. Ask an administrator for a developer account.'
        if mode == 'code' and not hmac.compare_digest(code.strip().encode(),
                                                      str(_setting('developer_signup_code')).encode()):
            _record_failure()
            return 'Incorrect developer sign-up code.'
    taken = {u.lower() for u in _builtin_users()}
    if username.lower() in taken:
        return 'This username is already taken.'
    if not storage.add_user(username=username, name=name.strip() or username, role=role,
                            password_hash=hash_password(password)):
        return 'This username is already taken.'
    _start_session(username.lower(), {'name': name.strip()}, role)
    return None


def sign_in(username, password, role):
    """Return an error message, or None on success."""
    if (error := _locked()):
        return error
    username = username.strip()
    if username not in _builtin_users():
        username = username.lower()  # signed-up usernames are stored lower-case
    account = _check(username, password)
    if account is None:
        _record_failure()
        return 'Incorrect username or password.'
    account_role = account.get('role', 'client')
    # Developers may also use the client workspace; clients cannot open the developer workspace.
    if role == 'developer' and account_role != 'developer':
        return 'This account does not have developer access. Sign in as a client instead.'
    _start_session(username, account, role)
    return None


@st.cache_resource
def _random_secret():
    return secrets.token_bytes(32)


def _secret():
    try:
        configured = st.secrets.get('auth_secret')
    except Exception:
        configured = None
    return configured.encode() if configured else _random_secret()


def _b64(data):
    return base64.urlsafe_b64encode(data).decode().rstrip('=')


def _unb64(text):
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


def _make_token(user):
    payload = _b64(json.dumps({**user, 'exp': int(time.time()) + SESSION_SECONDS}).encode())
    return payload + '.' + _b64(hmac.new(_secret(), payload.encode(), hashlib.sha256).digest())


def _read_token(token):
    try:
        payload, signature = token.split('.')
        expected = _b64(hmac.new(_secret(), payload.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            return None
        data = json.loads(_unb64(payload))
    except (ValueError, TypeError):
        return None
    if data.get('exp', 0) < time.time():
        return None
    account = find_account(data.get('username', ''))
    if account is None or (data.get('role') == 'developer' and account.get('role') != 'developer'):
        return None
    return {'username': data['username'], 'name': account.get('name') or data['username'], 'role': data['role']}


def current_user():
    state = st.session_state
    if 'user' not in state and not state.get('_signed_out'):
        try:
            token = st.context.cookies.get(COOKIE_NAME)
        except Exception:
            token = None
        user = _read_token(token) if token else None
        if user:
            state['user'] = user
    return state.get('user')


def sign_out():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    # The browser still sends the old cookie for this connection; ignore it and clear it.
    st.session_state['_signed_out'] = True
    st.session_state['_cookie_action'] = 'clear'


def sync_cookie():
    """Write or clear the session cookie in the browser after sign-in / sign-out."""
    action = st.session_state.pop('_cookie_action', None)
    if action is None:
        return
    if action == 'clear':
        value, max_age = '', 0
    else:
        value, max_age = _make_token(st.session_state['user']), SESSION_SECONDS
    st.html(f"""<script>
document.cookie = "{COOKIE_NAME}={value}; Max-Age={max_age}; Path=/; SameSite=Lax" +
  (location.protocol === "https:" ? "; Secure" : "");
</script>""", unsafe_allow_javascript=True, width=1)


if __name__ == '__main__':
    import getpass
    pw = getpass.getpass('Password to hash: ')
    if pw != getpass.getpass('Repeat password: '):
        raise SystemExit('Passwords do not match.')
    print(hash_password(pw))
