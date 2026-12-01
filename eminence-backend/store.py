"""Storage, encryption and routing for website submissions.

Everything a customer submits through the website (account applications, financing
applications and support requests) is stored here:

* SQLite database in DATA_DIR (keep DATA_DIR outside public_html).
* Form contents (which can include BVN, NIN and addresses) are encrypted with Fernet
  before they are written to the database.
* Uploaded documents are encrypted and written to DATA_DIR/documents. They are only
  decrypted when signed-in bank staff download them, and each download is logged.
"""
import hashlib
import json
import os
import secrets
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))


def data_dir() -> Path:
    return Path(os.getenv("DATA_DIR", str(Path(__file__).with_name("data")))).resolve()


def docs_dir() -> Path:
    return data_dir() / "documents"


# ---------------------------------------------------------------------------
# Business rules
# ---------------------------------------------------------------------------
DEPARTMENTS = {
    "account_opening": "Account Opening",
    "financing": "Financing",
    "customer_support": "Customer Support",
    "complaints": "Complaints",
    "cards": "Cards",
    "digital_banking": "Digital Banking",
}

KINDS = {
    "account_application": "Account application",
    "financing_application": "Financing application",
    "support_request": "Support request",
}

ACCOUNT_TYPES = {"individual": "Individual account", "business": "Business account"}

# Keep in step with the products on financing.html
FINANCING_PRODUCTS = {
    "murabaha": "Asset Financing: Murabaha (cost-plus sale)",
    "ijarah": "Asset Financing: Ijarah (lease)",
    "mudarabah": "Business Partnership: Mudarabah",
    "trade": "Trade Financing",
    "working_capital": "Working Capital Financing (under Shariah review)",
    "other": "Other / not sure",
}

# category -> (label, department)
SUPPORT_CATEGORIES = {
    "account_opening": ("Account opening help", "account_opening"),
    "financing": ("Financing enquiry", "financing"),
    "digital_banking": ("Internet / mobile banking support", "digital_banking"),
    "cards": ("Card services or lost / stolen card", "cards"),
    "complaint": ("Complaint", "complaints"),
    "account_service": ("Account service request (statement, update details, etc.)", "customer_support"),
    "general": ("General enquiry", "customer_support"),
}

STATUSES = {
    "received": "Received",
    "under_review": "Under review",
    "awaiting_customer": "Waiting for information from you",
    "visit_required": "In-person verification required",
    "approved": "Approved",
    "declined": "Declined",
    "resolved": "Resolved",
    "closed": "Closed",
}
# Only staff with the "approver" role may approve or decline an application:
# the Bank keeps final approval authority. Nothing on this server activates an account.
APPROVER_ONLY = {"approved", "declined"}
APPLICATION_KINDS = {"account_application", "financing_application"}

# ---------------------------------------------------------------------------
# Encryption
# ---------------------------------------------------------------------------
_fernet: Optional[Fernet] = None


def fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        key = os.getenv("ENCRYPTION_KEY", "").strip()
        if not key:
            raise RuntimeError("ENCRYPTION_KEY is not set. Run `python manage.py gen-keys` and put the values in .env.")
        _fernet = Fernet(key.encode())
    return _fernet


def encrypt_json(data: dict) -> bytes:
    return fernet().encrypt(json.dumps(data, ensure_ascii=False).encode("utf-8"))


def decrypt_json(blob: bytes) -> dict:
    try:
        return json.loads(fernet().decrypt(blob).decode("utf-8"))
    except InvalidToken:
        return {"_error": "Could not decrypt (wrong ENCRYPTION_KEY?)"}


def email_hash(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
_local = threading.local()

SCHEMA = """
CREATE TABLE IF NOT EXISTS submissions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ref TEXT UNIQUE NOT NULL,
  kind TEXT NOT NULL,
  subtype TEXT NOT NULL,
  department TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'received',
  display_name TEXT NOT NULL,
  email_hash TEXT NOT NULL,
  payload BLOB NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_sub_dept ON submissions(department, status);
CREATE TABLE IF NOT EXISTS documents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  submission_id INTEGER NOT NULL REFERENCES submissions(id),
  label TEXT NOT NULL,
  filename TEXT NOT NULL,
  mime TEXT NOT NULL,
  size INTEGER NOT NULL,
  sha256 TEXT NOT NULL,
  stored_name TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  submission_id INTEGER NOT NULL REFERENCES submissions(id),
  at TEXT NOT NULL,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  status TEXT,
  note TEXT,
  customer_message TEXT
);
CREATE TABLE IF NOT EXISTS admins (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT UNIQUE NOT NULL,
  pw_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'reviewer',
  departments TEXT NOT NULL DEFAULT '*',
  active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY,
  admin_id INTEGER NOT NULL REFERENCES admins(id),
  csrf TEXT NOT NULL,
  expires_at REAL NOT NULL
);
"""


def db() -> sqlite3.Connection:
    conn = getattr(_local, "conn", None)
    if conn is None:
        docs_dir().mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(data_dir() / "eminence.db"), timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(SCHEMA)
        _local.conn = conn
    return conn


def reset_connection() -> None:
    """Used by tests after DATA_DIR or ENCRYPTION_KEY change."""
    global _fernet
    conn = getattr(_local, "conn", None)
    if conn is not None:
        conn.close()
    _local.conn = None
    _fernet = None


def new_ref(kind: str, subtype: str) -> str:
    prefix = {"account_application": "ACC", "financing_application": "FIN", "support_request": "SUP"}[kind]
    if kind == "account_application":
        prefix += "-" + ("B" if subtype == "business" else "I")
    year = datetime.now(timezone.utc).strftime("%y")
    # 8 characters without look-alikes (0/O, 1/I)
    code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
    return f"EMF-{prefix}-{year}{code}"


def create_submission(kind: str, subtype: str, department: str, display_name: str, email: str,
                      payload: dict, documents: List[dict]) -> str:
    conn = db()
    ref = new_ref(kind, subtype)
    ts = now()
    written = []
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO submissions (ref, kind, subtype, department, status, display_name, email_hash, payload, created_at, updated_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (ref, kind, subtype, department, "received", display_name[:120], email_hash(email), encrypt_json(payload), ts, ts),
            )
            sid = cur.lastrowid
            for d in documents:
                stored = secrets.token_hex(16) + ".bin"
                path = docs_dir() / stored
                path.write_bytes(fernet().encrypt(d["content"]))
                written.append(path)
                conn.execute(
                    "INSERT INTO documents (submission_id, label, filename, mime, size, sha256, stored_name, created_at) VALUES (?,?,?,?,?,?,?,?)",
                    (sid, d["label"], d["filename"], d["mime"], len(d["content"]), hashlib.sha256(d["content"]).hexdigest(), stored, ts),
                )
            conn.execute(
                "INSERT INTO events (submission_id, at, actor, action, status, customer_message) VALUES (?,?,?,?,?,?)",
                (sid, ts, "website", "submitted", "received", "We have received your submission. Our team will review it and contact you."),
            )
    except Exception:
        for p in written:  # don't leave orphaned document files if the database write failed
            p.unlink(missing_ok=True)
        raise
    return ref


def get_submission(ref: str) -> Optional[sqlite3.Row]:
    return db().execute("SELECT * FROM submissions WHERE ref = ?", (ref,)).fetchone()


def list_submissions(departments: Optional[List[str]], kind: str = "", status: str = "", q: str = "", limit: int = 300) -> List[sqlite3.Row]:
    sql, args = "SELECT * FROM submissions WHERE 1=1", []
    if departments is not None:
        sql += " AND department IN (%s)" % ",".join("?" * len(departments))
        args += departments
    if kind:
        sql += " AND kind = ?"
        args.append(kind)
    if status:
        sql += " AND status = ?"
        args.append(status)
    if q:
        sql += " AND (ref LIKE ? OR display_name LIKE ?)"
        args += [f"%{q}%", f"%{q}%"]
    sql += " ORDER BY created_at DESC, id DESC LIMIT ?"
    args.append(limit)
    return db().execute(sql, args).fetchall()


def documents_for(sid: int) -> List[sqlite3.Row]:
    return db().execute("SELECT * FROM documents WHERE submission_id = ? ORDER BY id", (sid,)).fetchall()


def read_document(doc: sqlite3.Row) -> bytes:
    return fernet().decrypt((docs_dir() / doc["stored_name"]).read_bytes())


def events_for(sid: int) -> List[sqlite3.Row]:
    return db().execute("SELECT * FROM events WHERE submission_id = ? ORDER BY id", (sid,)).fetchall()


def add_event(sid: int, actor: str, action: str, status: Optional[str] = None, note: str = "", customer_message: str = "") -> None:
    conn = db()
    with conn:
        conn.execute(
            "INSERT INTO events (submission_id, at, actor, action, status, note, customer_message) VALUES (?,?,?,?,?,?,?)",
            (sid, now(), actor, action, status, note or None, customer_message or None),
        )
        if status:
            conn.execute("UPDATE submissions SET status = ?, updated_at = ? WHERE id = ?", (status, now(), sid))


def counts_by_status(departments: Optional[List[str]]) -> Dict[str, int]:
    sql, args = "SELECT status, COUNT(*) n FROM submissions", []
    if departments is not None:
        sql += " WHERE department IN (%s)" % ",".join("?" * len(departments))
        args = departments
    sql += " GROUP BY status"
    return {r["status"]: r["n"] for r in db().execute(sql, args).fetchall()}
