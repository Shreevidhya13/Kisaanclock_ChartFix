"""Tiny dependency-free web core: router, auth tokens, JSON helpers, SQLite."""
import base64, hashlib, hmac, json, os, re, secrets, sqlite3, time
from urllib.parse import urlparse, parse_qs

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "kisaanclock.db")
SECRET_FILE = os.path.join(DATA_DIR, ".secret")
os.makedirs(DATA_DIR, exist_ok=True)


def _load_secret():
    env = os.environ.get("KISAAN_SECRET")
    if env:
        return env.encode()
    if not os.path.exists(SECRET_FILE):
        with open(SECRET_FILE, "w") as f:
            f.write(secrets.token_hex(32))
    with open(SECRET_FILE) as f:
        return f.read().strip().encode()


SECRET = _load_secret()


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def rows(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args).fetchall()]


# ---------- passwords & tokens ----------
def hash_password(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 120_000).hex()
    return f"{salt}${h}"


def check_password(pw, stored):
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(pw, salt), stored)


def make_token(uid, role, ttl=60 * 60 * 12):
    payload = base64.urlsafe_b64encode(json.dumps({"uid": uid, "role": role, "exp": int(time.time()) + ttl}).encode()).decode()
    sig = hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def read_token(token):
    try:
        payload, sig = token.split(".", 1)
        good = hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, good):
            return None
        data = json.loads(base64.urlsafe_b64decode(payload.encode()))
        return data if data["exp"] > time.time() else None
    except Exception:
        return None


# ---------- router ----------
ROUTES = []


class ApiError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


class Request:
    def __init__(self, method, path, query, body, user, params):
        self.method, self.path, self.query, self.json, self.user, self.params = method, path, query, body, user, params

    def q(self, key, default=None):
        v = self.query.get(key)
        return v[0] if v else default


def route(method, path, role=None):
    """role: None = public, 'user' or 'admin' = token with that exact role required."""
    pattern = re.compile("^" + re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", path) + "$")

    def deco(fn):
        ROUTES.append((method, pattern, role, fn))
        return fn
    return deco


def dispatch(method, raw_path, headers, body_bytes):
    u = urlparse(raw_path)
    query = parse_qs(u.query)
    body = {}
    if body_bytes:
        try:
            body = json.loads(body_bytes)
        except Exception:
            return 400, {"error": "Invalid JSON"}
    for m, pattern, role, fn in ROUTES:
        if m != method:
            continue
        match = pattern.match(u.path)
        if not match:
            continue
        user = None
        if role:
            auth = headers.get("Authorization", "")
            data = read_token(auth[7:]) if auth.startswith("Bearer ") else None
            if not data or data["role"] != role:
                return 401, {"error": "Please log in again"}
            con = db()
            row = con.execute("SELECT * FROM users WHERE id=? AND role=?", (data["uid"], role)).fetchone()
            con.close()
            if not row:
                return 401, {"error": "Account not found"}
            user = dict(row)
        try:
            result = fn(Request(method, u.path, query, body, user, match.groupdict()))
            return 200, result
        except ApiError as e:
            return e.status, {"error": e.message}
        except Exception as e:  # pragma: no cover
            import traceback; traceback.print_exc()
            return 500, {"error": "Server error: " + str(e)}
    return 404, {"error": "Not found"}


def need(body, *fields):
    for f in fields:
        if body.get(f) in (None, ""):
            raise ApiError(400, f"'{f}' is required")
