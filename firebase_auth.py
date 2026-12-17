"""Google sign-in checks, signed games and result saving for the engine server.

* Players sign in on the page with Firebase Authentication (Google only). Every engine
  request carries the Firebase ID token; verify_token() checks it against Google's public
  keys, so the engine only plays for signed-in Google accounts.
* After each engine move the server signs (HMAC) the game so far. The next engine request
  must present that signature, so a game cannot be made up: every engine move in it really
  came from this server. Take-backs reuse an earlier signature, which is allowed.
* At the end, save_result() derives the result from the board (or a resignation) and writes
  one document per game to Firestore: {email, name, result} with result 1 = player won,
  0 = Sultan Khan won. Draws are not saved. The document id is fixed per game, and the write
  only succeeds if it doesn't exist yet, so each game counts once.

Environment:
  FIREBASE_PROJECT_ID       Firebase project id (default test-d3122)
  FIREBASE_CREDENTIALS      path to a service-account JSON key with Firestore write access
                            (default /etc/secrets/firebase-service-account.json, a Render secret file)
"""
import base64, hashlib, hmac, json, os, re, secrets, threading, time, urllib.error, urllib.parse, urllib.request

import jwt
from cryptography import x509

PROJECT_ID = os.environ.get("FIREBASE_PROJECT_ID", "test-d3122")
CREDENTIALS = os.environ.get("FIREBASE_CREDENTIALS", "/etc/secrets/firebase-service-account.json")
CERTS_URL = "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"
GID_RE = re.compile(r"^[A-Za-z0-9_-]{8,40}$")


class AuthError(Exception):
    pass


# ---------- service account (for Firestore) ----------
def _load_service_account():
    try:
        with open(CREDENTIALS, encoding="utf-8") as f:
            sa = json.load(f)
        return sa if sa.get("private_key") and sa.get("client_email") else None
    except (OSError, ValueError):
        return None


SERVICE_ACCOUNT = _load_service_account()
# Key for signing games: derived from the service-account key so it survives restarts and
# needs no extra secret; a random one (signatures reset on restart) when there is no key.
_GAME_KEY = (hashlib.sha256(b"sk-game-sig|" + SERVICE_ACCOUNT["private_key"].encode()).digest()
             if SERVICE_ACCOUNT else secrets.token_bytes(32))


def saving_enabled():
    return SERVICE_ACCOUNT is not None


# ---------- ID tokens ----------
_certs = {"keys": {}, "expires": 0.0}
_certs_lock = threading.Lock()


def _public_keys():
    with _certs_lock:
        if time.time() < _certs["expires"]:
            return _certs["keys"]
        with urllib.request.urlopen(CERTS_URL, timeout=10) as r:
            data = json.loads(r.read())
            m = re.search(r"max-age=(\d+)", r.headers.get("Cache-Control", ""))
        _certs["keys"] = {kid: x509.load_pem_x509_certificate(pem.encode()).public_key() for kid, pem in data.items()}
        _certs["expires"] = time.time() + (int(m.group(1)) if m else 3600)
        return _certs["keys"]


def verify_token(auth_header):
    """Return {'uid', 'email'} for a valid Firebase ID token from Google sign-in."""
    if not auth_header or not auth_header.startswith("Bearer "):
        raise AuthError("sign in with Google to play")
    token = auth_header[7:].strip()
    try:
        kid = jwt.get_unverified_header(token).get("kid")
        key = _public_keys().get(kid)
        if key is None:
            raise AuthError("unknown signing key")
        claims = jwt.decode(token, key, algorithms=["RS256"], audience=PROJECT_ID,
                            issuer=f"https://securetoken.google.com/{PROJECT_ID}", leeway=30,
                            options={"require": ["exp", "iat", "sub", "aud", "iss"]})
    except jwt.PyJWTError as e:
        raise AuthError(f"invalid sign-in: {e}")
    if claims.get("firebase", {}).get("sign_in_provider") != "google.com":
        raise AuthError("only Google sign-in is accepted")
    if not claims.get("sub") or not claims.get("email") or not claims.get("email_verified"):
        raise AuthError("Google account has no verified email")
    return {"uid": claims["sub"], "email": claims["email"], "name": str(claims.get("name") or "")[:100]}


# ---------- signed games ----------
def check_gid(gid):
    if not isinstance(gid, str) or not GID_RE.match(gid):
        raise ValueError("bad game id")
    return gid


def sign(uid, gid, human, moves):
    msg = f"{uid}|{gid}|{human}|{' '.join(moves)}".encode()
    return base64.urlsafe_b64encode(hmac.new(_GAME_KEY, msg, hashlib.sha256).digest()).decode().rstrip("=")


def verify_sig(uid, gid, human, moves, sig):
    """moves must end with an engine move (or be empty: the start of a game)."""
    if not moves:
        return True
    return isinstance(sig, str) and hmac.compare_digest(sign(uid, gid, human, moves), sig)


# ---------- Firestore ----------
_token = {"value": None, "expires": 0.0}
_token_lock = threading.Lock()


def _access_token():
    with _token_lock:
        if time.time() < _token["expires"] - 60:
            return _token["value"]
        now = int(time.time())
        assertion = jwt.encode({"iss": SERVICE_ACCOUNT["client_email"], "aud": SERVICE_ACCOUNT["token_uri"],
                                "scope": "https://www.googleapis.com/auth/datastore", "iat": now, "exp": now + 3600},
                               SERVICE_ACCOUNT["private_key"], algorithm="RS256")
        body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                       "assertion": assertion}).encode()
        with urllib.request.urlopen(urllib.request.Request(SERVICE_ACCOUNT["token_uri"], body), timeout=15) as r:
            data = json.loads(r.read())
        _token["value"], _token["expires"] = data["access_token"], time.time() + int(data.get("expires_in", 3600))
        return _token["value"]


def save_result(uid, email, name, gid, result):
    """Create results/{id} = {email, name, result}. Returns False if this game was already saved."""
    doc_id = hashlib.sha256(f"{uid}|{gid}".encode()).hexdigest()[:32]
    url = (f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}/databases/(default)/documents/results"
           f"?documentId={doc_id}")
    body = json.dumps({"fields": {"email": {"stringValue": email}, "name": {"stringValue": name},
                                  "result": {"integerValue": str(int(result))}}}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json",
                                             "Authorization": f"Bearer {_access_token()}"})
    try:
        with urllib.request.urlopen(req, timeout=15):
            return True
    except urllib.error.HTTPError as e:
        if e.code == 409:                     # ALREADY_EXISTS: this game already counted
            return False
        raise RuntimeError(f"Firestore error {e.code}: {e.read()[:300].decode(errors='replace')}")
