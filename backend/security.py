import hashlib, hmac
from functools import wraps
from flask import session, jsonify, request
from models import db, Audit

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

def sha256_bytes(b): return hashlib.sha256(b).hexdigest()
def hashes_match(a, b): return hmac.compare_digest(a.strip().lower(), b.strip().lower())

def login_required(role=None):
    def deco(fn):
        @wraps(fn)
        def wrap(*a, **k):
            if 'uid' not in session: return jsonify(error='Authentication required'), 401
            if role and session.get('role') != role: return jsonify(error='Admin only'), 403
            return fn(*a, **k)
        return wrap
    return deco

def audit(action, detail='', uid=None):
    db.session.add(Audit(user_id=uid or session.get('uid'), action=action, detail=detail,
                         ip=request.remote_addr))
    db.session.commit()
