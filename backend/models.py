from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
db = SQLAlchemy()
now = datetime.utcnow
iso = lambda d: d.strftime('%Y-%m-%d %H:%M:%S') if d else None

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='investigator')
    created_at = db.Column(db.DateTime, default=now)

class Case(db.Model):
    __tablename__ = 'cases'
    id = db.Column(db.Integer, primary_key=True)
    case_number = db.Column(db.String(40), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    status = db.Column(db.String(20), default='Open')
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=now)
    def to_dict(self):
        n = CaseEvidence.query.filter_by(case_id=self.id).count()
        return dict(id=self.id, case_number=self.case_number, title=self.title,
                    description=self.description, status=self.status, evidence_count=n,
                    created_at=iso(self.created_at))

class Evidence(db.Model):
    __tablename__ = 'evidence'
    id = db.Column(db.Integer, primary_key=True)
    evidence_code = db.Column(db.String(30), unique=True)
    original_name = db.Column(db.String(255))
    stored_name = db.Column(db.String(255))
    size = db.Column(db.Integer)
    mime = db.Column(db.String(100))
    sha256 = db.Column(db.String(64))
    description = db.Column(db.Text, default='')
    source = db.Column(db.String(200), default='')
    collected_by = db.Column(db.String(120), default='')
    status = db.Column(db.String(20), default='Verified')  # Verified / Tampered / Missing
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=now)
    def to_dict(self):
        return dict(id=self.id, evidence_code=self.evidence_code, name=self.original_name,
                    size=self.size, mime=self.mime, sha256=self.sha256, description=self.description,
                    source=self.source, collected_by=self.collected_by, status=self.status,
                    created_at=iso(self.created_at))

class Verification(db.Model):
    __tablename__ = 'verification_history'
    id = db.Column(db.Integer, primary_key=True)
    evidence_id = db.Column(db.Integer, db.ForeignKey('evidence.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    result = db.Column(db.String(20))
    computed_hash = db.Column(db.String(64))
    created_at = db.Column(db.DateTime, default=now)

class Custody(db.Model):
    __tablename__ = 'custody_records'
    id = db.Column(db.Integer, primary_key=True)
    evidence_id = db.Column(db.Integer, db.ForeignKey('evidence.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(60))
    from_person = db.Column(db.String(120), default='')
    to_person = db.Column(db.String(120), default='')
    location = db.Column(db.String(200), default='')
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=now)
    def to_dict(self):
        return dict(id=self.id, action=self.action, from_person=self.from_person,
                    to_person=self.to_person, location=self.location, notes=self.notes,
                    created_at=iso(self.created_at))

class CaseEvidence(db.Model):
    __tablename__ = 'case_evidence'
    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey('cases.id'))
    evidence_id = db.Column(db.Integer, db.ForeignKey('evidence.id'))
    __table_args__ = (db.UniqueConstraint('case_id', 'evidence_id'),)

class Audit(db.Model):
    __tablename__ = 'audit_logs'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    action = db.Column(db.String(60))
    detail = db.Column(db.Text, default='')
    ip = db.Column(db.String(60))
    created_at = db.Column(db.DateTime, default=now)
