"""Google sign-in check for the engine server.

Players sign in on the page with Firebase Authentication (Google only). Every engine
request carries the Firebase ID token; verify_token() checks it against Google's public
keys, so the engine only plays for signed-in Google accounts.

Results are not handled here: the page writes {email, name, result} to Firestore itself,
limited by the Firestore security rules (firestore.rules).

Environment:
  FIREBASE_PROJECT_ID       Firebase project id (default test-d3122)
"""
import json, os, re, threading, time, urllib.request

import jwt
from cryptography import x509

PROJECT_ID = os.environ.get("FIREBASE_PROJECT_ID", "test-d3122")
CERTS_URL = "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"


class AuthError(Exception):
    pass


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
    return {"uid": claims["sub"], "email": claims["email"]}
