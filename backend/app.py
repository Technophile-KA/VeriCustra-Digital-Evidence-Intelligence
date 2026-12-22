import os, io, uuid
from flask import Flask, request, jsonify, session, send_from_directory, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from models import *
from security import sha256_file, sha256_bytes, hashes_match, login_required, audit

BASE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(BASE, 'storage'); os.makedirs(STORE, exist_ok=True)
app = Flask(__name__, static_folder=os.path.join(BASE, '..', 'frontend'), static_url_path='')
app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY', 'change-this-secret'),
                  SQLALCHEMY_DATABASE_URI='sqlite:///vericustra.db',  # -> backend/instance/
                  MAX_CONTENT_LENGTH=200 * 1024 * 1024,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')
db.init_app(app)
with app.app_context(): db.create_all()

@app.route('/')
def home(): return send_from_directory(app.static_folder, 'index.html')

# ---------- Auth ----------
@app.post('/api/auth/register')
def register():
    d = request.get_json(force=True)
    u, p = (d.get('username') or '').strip(), d.get('password') or ''
    if len(u) < 3 or len(p) < 8: return jsonify(error='Username ≥3 and password ≥8 characters'), 400
    if User.query.filter_by(username=u).first(): return jsonify(error='Username taken'), 409
    role = 'admin' if User.query.count() == 0 else 'investigator'  # first user = admin
    x = User(username=u, password_hash=generate_password_hash(p), role=role)
    db.session.add(x); db.session.commit(); audit('REGISTER', u, x.id)
    return jsonify(message='Registered', role=role), 201

@app.post('/api/auth/login')
def login():
    d = request.get_json(force=True)
    u = User.query.filter_by(username=(d.get('username') or '').strip()).first()
    if not u or not check_password_hash(u.password_hash, d.get('password') or ''):
        audit('LOGIN_FAILED', d.get('username', ''), 0); return jsonify(error='Invalid credentials'), 401
    session.update(uid=u.id, username=u.username, role=u.role); audit('LOGIN', u.username)
    return jsonify(username=u.username, role=u.role)

@app.post('/api/auth/logout')
def logout(): audit('LOGOUT') if 'uid' in session else None; session.clear(); return jsonify(ok=True)

@app.get('/api/auth/me')
def me():
    return jsonify(username=session['username'], role=session['role']) if 'uid' in session else (jsonify(error='no'), 401)

# ---------- Dashboard ----------
@app.get('/api/dashboard')
@login_required()
def dashboard():
    c = lambda s: Evidence.query.filter_by(status=s).count()
    recent = Audit.query.order_by(Audit.id.desc()).limit(8).all()
    return jsonify(evidence=Evidence.query.count(), cases=Case.query.count(), verified=c('Verified'),
                   tampered=c('Tampered'), missing=c('Missing'), custody=Custody.query.count(),
                   recent=[dict(action=a.action, detail=a.detail, created_at=iso(a.created_at)) for a in recent])

# ---------- Evidence ----------
@app.route('/api/evidence', methods=['GET', 'POST'])
@login_required()
def evidence():
    if request.method == 'GET':
        q = (request.args.get('q') or '').strip()
        qs = Evidence.query
        if q: qs = qs.filter(db.or_(Evidence.original_name.ilike(f'%{q}%'), Evidence.evidence_code.ilike(f'%{q}%'),
                                    Evidence.sha256.ilike(f'%{q}%'), Evidence.description.ilike(f'%{q}%')))
        return jsonify([e.to_dict() for e in qs.order_by(Evidence.id.desc())])
    f = request.files.get('file')
    if not f or not f.filename: return jsonify(error='No file supplied'), 400
    stored = uuid.uuid4().hex + '_' + secure_filename(f.filename)
    path = os.path.join(STORE, stored); f.save(path)
    e = Evidence(original_name=f.filename, stored_name=stored, size=os.path.getsize(path),
                 mime=f.mimetype, sha256=sha256_file(path), description=request.form.get('description', ''),
                 source=request.form.get('source', ''), collected_by=request.form.get('collected_by', session['username']),
                 uploaded_by=session['uid'])
    db.session.add(e); db.session.flush(); e.evidence_code = f'EV-{e.id:05d}'
    db.session.add(Custody(evidence_id=e.id, user_id=session['uid'], action='ACQUIRED',
                           to_person=e.collected_by, notes='Initial acquisition; SHA-256 recorded'))
    db.session.commit(); audit('EVIDENCE_UPLOAD', e.evidence_code)
    return jsonify(e.to_dict()), 201

@app.get('/api/evidence/<int:i>')
@login_required()
def evidence_one(i): return jsonify(db.get_or_404(Evidence, i).to_dict())

@app.get('/api/evidence/<int:i>/download')
@login_required()
def download(i):
    e = db.get_or_404(Evidence, i); audit('EVIDENCE_DOWNLOAD', e.evidence_code)
    return send_from_directory(STORE, e.stored_name, as_attachment=True, download_name=e.original_name)

@app.post('/api/evidence/<int:i>/verify')
@login_required()
def verify(i):
    e = db.get_or_404(Evidence, i); path = os.path.join(STORE, e.stored_name)
    if not os.path.exists(path): result, h = 'Missing', ''
    else:
        h = sha256_file(path); result = 'Verified' if hashes_match(h, e.sha256) else 'Tampered'
    e.status = result
    db.session.add(Verification(evidence_id=e.id, user_id=session['uid'], result=result, computed_hash=h))
    db.session.commit(); audit('VERIFY', f'{e.evidence_code}: {result}')
    return jsonify(result=result, original_hash=e.sha256, computed_hash=h)

@app.route('/api/evidence/<int:i>/custody', methods=['GET', 'POST'])
@login_required()
def custody(i):
    e = db.get_or_404(Evidence, i)
    if request.method == 'POST':
        d = request.get_json(force=True)
        if not d.get('action'): return jsonify(error='Action required'), 400
        db.session.add(Custody(evidence_id=e.id, user_id=session['uid'], action=d['action'],
                               from_person=d.get('from_person', ''), to_person=d.get('to_person', ''),
                               location=d.get('location', ''), notes=d.get('notes', '')))
        db.session.commit(); audit('CUSTODY', f"{e.evidence_code}: {d['action']}")
    rows = Custody.query.filter_by(evidence_id=e.id).order_by(Custody.id).all()
    return jsonify([r.to_dict() for r in rows])

# ---------- Hash lab ----------
@app.post('/api/hash/generate')
@login_required()
def hash_generate():
    if 'file' in request.files: h = sha256_bytes(request.files['file'].read())
    else: h = sha256_bytes((request.get_json(force=True).get('text') or '').encode())
    audit('HASH_GENERATE', h[:16]); return jsonify(sha256=h)

@app.post('/api/hash/compare')
@login_required()
def hash_compare():
    d = request.get_json(force=True)
    return jsonify(match=hashes_match(d.get('a', ''), d.get('b', '')) and bool(d.get('a')))

# ---------- Cases ----------
@app.route('/api/cases', methods=['GET', 'POST'])
@login_required()
def cases():
    if request.method == 'POST':
        d = request.get_json(force=True)
        if not d.get('title'): return jsonify(error='Title required'), 400
        c = Case(case_number='TMP', title=d['title'], description=d.get('description', ''), created_by=session['uid'])
        db.session.add(c); db.session.flush(); c.case_number = f'CASE-{c.id:04d}'
        db.session.commit(); audit('CASE_CREATE', c.case_number)
    return jsonify([c.to_dict() for c in Case.query.order_by(Case.id.desc())])

@app.post('/api/cases/<int:cid>/evidence')
@login_required()
def case_assign(cid):
    c = db.get_or_404(Case, cid); eid = request.get_json(force=True).get('evidence_id')
    e = db.session.get(Evidence, eid)
    if not e: return jsonify(error='Evidence not found'), 404
    if CaseEvidence.query.filter_by(case_id=cid, evidence_id=eid).first(): return jsonify(error='Already assigned'), 409
    db.session.add(CaseEvidence(case_id=cid, evidence_id=eid)); db.session.commit()
    audit('CASE_ASSIGN', f'{e.evidence_code} -> {c.case_number}'); return jsonify(ok=True)

# ---------- Audit ----------
@app.get('/api/audit-logs')
@login_required()
def audit_logs():
    users = {u.id: u.username for u in User.query}
    rows = Audit.query.order_by(Audit.id.desc()).limit(300).all()
    return jsonify([dict(user=users.get(a.user_id, '-'), action=a.action, detail=a.detail, ip=a.ip,
                         created_at=iso(a.created_at)) for a in rows])

# ---------- Reports (PDF) ----------
@app.get('/api/reports')
@login_required()
def report():
    eid = request.args.get('evidence_id', type=int)
    buf = io.BytesIO(); p = canvas.Canvas(buf, pagesize=A4); y = [800]
    def line(t, size=10, bold=False):
        if y[0] < 50: p.showPage(); y[0] = 800
        p.setFont('Helvetica-Bold' if bold else 'Helvetica', size); p.drawString(50, y[0], str(t)[:100]); y[0] -= size + 6
    line('VeriCustra - Digital Evidence Report', 16, True); line(f'Generated: {iso(now())} UTC by {session["username"]}'); y[0] -= 8
    items = [db.get_or_404(Evidence, eid)] if eid else Evidence.query.order_by(Evidence.id).all()
    for e in items:
        line(f'{e.evidence_code}  {e.original_name}', 12, True)
        for k, v in (('Size', f'{e.size} bytes'), ('Status', e.status), ('Source', e.source), ('Collected by', e.collected_by),
                     ('Acquired', iso(e.created_at)), ('SHA-256', e.sha256[:64])): line(f'  {k}: {v}')
        for r in Custody.query.filter_by(evidence_id=e.id).order_by(Custody.id):
            line(f'  [{iso(r.created_at)}] {r.action} {r.from_person}->{r.to_person} {r.location}', 9)
        y[0] -= 8
    p.save(); buf.seek(0); audit('REPORT', f'evidence={eid or "all"}')
    return send_file(buf, mimetype='application/pdf', as_attachment=True, download_name='vericustra-report.pdf')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
