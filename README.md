# VeriCustra 2.0 — Digital Evidence Intelligence

**Preserve. Verify. Trace.**

VeriCustra is an educational digital-evidence management application built with Flask, SQLite, HTML, CSS and JavaScript.

## Modules
1. Dashboard
2. Evidence Vault
3. Acquisition Portal
4. Integrity Verification
5. Hash Laboratory
6. Chain of Custody
7. Case Management
8. Audit Center
9. Reports (PDF)

## Requirements
- Windows 10/11
- Python 3.10 or newer (Python 3.13 is suitable)
- VS Code (recommended)

## Run locally (PowerShell)
From the folder containing this README:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
$env:SECRET_KEY = "replace-this-with-a-long-random-secret"
python app.py
```

If PowerShell blocks activation, use Command Prompt:
```cmd
.venv\Scripts\activate.bat
```
Or run without activation:
```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000. Register the first account on a new database; the first registered account is assigned administrator role.

## Data locations
- SQLite database: `backend/instance/vericustra.db`
- Uploaded evidence: `backend/storage/`

Back up both locations together. Do not delete or replace either folder when upgrading.

## Important preservation warning
This project ZIP contains a clean VeriCustra implementation. It does **not** automatically migrate a ForensiGuard database or evidence files. Do not point this build at your original database until its schema and stored-file paths have been inspected and a tested migration has been prepared. The supplied ZIP did not contain a populated database or evidence storage.

## Security and forensic limitations
This is an educational MVP, not a certified forensic evidence platform. SHA-256 verification establishes whether the current file bytes match the recorded digest; it does not prove original source authenticity or acquisition provenance. SQLite audit records are not immutable or tamper-proof. Before deployment, add CSRF protection, stronger account controls, role-specific authorization for sensitive routes, secure secret management, HTTPS, backup/restore procedures, and independent security review. Do not expose the Flask development server to the public internet.

## Verification status
- Python source syntax: checked successfully.
- JavaScript source syntax: checked successfully.
- Full Flask runtime/API tests: not completed in the current environment because Flask and Flask-SQLAlchemy are not installed here. Install `requirements.txt` and follow the manual test checklist before relying on the application.
