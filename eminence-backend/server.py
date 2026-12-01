"""Eminence Microfinance Bank: website submissions API and staff dashboard.

Public API (called by the website, CORS-restricted to ALLOWED_ORIGINS):
    POST /api/applications/account     Individual or business account application (multipart)
    POST /api/applications/financing   Financing application for a selected product (multipart)
    POST /api/support                  Online support request / enquiry / complaint (multipart)
    GET  /api/track?ref=..&email=..    Status of a submission, for the customer
    GET  /api/health

Staff dashboard (same server):
    /admin  sign in, review submissions, download documents, update statuses.

Run locally:
    .venv/bin/uvicorn server:app --port 8001
"""
import hashlib
import hmac
import html
import logging
import os
import re
import secrets
import time
from collections import defaultdict, deque
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote, urlencode

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

import notify
import store

logger = logging.getLogger("eminence")

ALLOWED_ORIGINS = [o.strip().rstrip("/") for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:8080").split(",") if o.strip()]
MAX_FILE_MB = float(os.getenv("MAX_FILE_MB", "5"))
MAX_FILES = 8
MAX_BODY_MB = MAX_FILE_MB * MAX_FILES + 2
SUBMISSIONS_PER_10_MIN = int(os.getenv("SUBMISSIONS_PER_10_MIN", "8"))
COOKIE_SECURE = os.getenv("ADMIN_COOKIE_SECURE", "true").lower() != "false"
SESSION_HOURS = 8
TRUST_PROXY = os.getenv("TRUST_PROXY", "false").lower() == "true"

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    cl = request.headers.get("content-length")
    if cl and cl.isdigit() and int(cl) > MAX_BODY_MB * 1024 * 1024:
        return JSONResponse({"ok": False, "error": f"The upload is too large. Each file must be under {MAX_FILE_MB:g} MB."}, status_code=413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    if request.url.path.startswith("/admin"):
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'"
    return response


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
_hits: Dict[Tuple[str, str], deque] = defaultdict(deque)


def client_ip(request: Request) -> str:
    if TRUST_PROXY and request.headers.get("x-forwarded-for"):
        return request.headers["x-forwarded-for"].split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limited(request: Request, bucket: str, limit: int, window: int) -> bool:
    key = (bucket, client_ip(request))
    q, t = _hits[key], time.time()
    while q and q[0] < t - window:
        q.popleft()
    if len(q) >= limit:
        return True
    q.append(t)
    return False


class Invalid(Exception):
    def __init__(self, errors: Dict[str, str]):
        self.errors = errors


EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
PHONE_RE = re.compile(r"^\+?[\d\s()-]{7,20}$")
ELEVEN_DIGITS = re.compile(r"^\d{11}$")


def text(form, name: str, label: str, errors: Dict[str, str], required: bool = True, max_len: int = 300,
         pattern: Optional[re.Pattern] = None, pattern_msg: str = "") -> str:
    v = form.get(name)
    v = v.strip() if isinstance(v, str) else ""
    if not v:
        if required:
            errors[name] = f"{label} is required."
        return ""
    if len(v) > max_len:
        errors[name] = f"{label} is too long (max {max_len} characters)."
    elif pattern and not pattern.match(v):
        errors[name] = pattern_msg or f"Please enter a valid {label.lower()}."
    return v


def choice(form, name: str, options: dict, label: str, errors: Dict[str, str]) -> str:
    v = form.get(name)
    v = v.strip() if isinstance(v, str) else ""
    if v not in options:
        errors[name] = f"Please choose a valid {label.lower()}."
    return v


def sniff(content: bytes) -> Optional[str]:
    if content.startswith(b"%PDF-"):
        return "application/pdf"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


async def collect_files(form, spec: List[Tuple[str, str, bool]], errors: Dict[str, str], extra_field: str = "",
                        extra_label: str = "Supporting document", extra_max: int = 0) -> List[dict]:
    """spec: (field name, label, required). extra_field: a multi-file field for optional extra documents."""
    docs: List[dict] = []
    limit = int(MAX_FILE_MB * 1024 * 1024)

    async def take(upload, name: str, label: str):
        filename = (getattr(upload, "filename", "") or "").strip()
        if not filename:
            return False
        content = await upload.read(limit + 1)
        if len(content) > limit:
            errors[name] = f"{label}: each file must be under {MAX_FILE_MB:g} MB."
            return True
        mime = sniff(content)
        if not mime:
            errors[name] = f"{label}: please upload a PDF, JPG or PNG file."
            return True
        safe = re.sub(r"[^A-Za-z0-9._ -]", "_", filename)[-120:]
        docs.append({"label": label, "filename": safe, "mime": mime, "content": content})
        return True

    for name, label, required in spec:
        upload = form.get(name)
        got = upload is not None and not isinstance(upload, str) and await take(upload, name, label)
        if required and not got and name not in errors:
            errors[name] = f"{label} is required."
    if extra_field:
        extras = [u for u in form.getlist(extra_field) if not isinstance(u, str)]
        if len(extras) > extra_max:
            errors[extra_field] = f"Please attach no more than {extra_max} supporting documents."
        else:
            for u in extras:
                await take(u, extra_field, extra_label)
    if len(docs) > MAX_FILES:
        errors["files"] = f"Please attach no more than {MAX_FILES} files in total."
    return docs


async def read_form(request: Request):
    return await request.form(max_files=MAX_FILES + 2, max_fields=80)


def consent_and_honeypot(form, errors: Dict[str, str]) -> bool:
    if form.get("consent") not in ("on", "true", "yes", "1"):
        errors["consent"] = "Please confirm you have read the privacy notice."
    return bool((form.get("website") or "").strip())  # bots fill the hidden "website" field


def created(ref: str, message: str) -> JSONResponse:
    return JSONResponse({"ok": True, "reference": ref, "message": message}, status_code=201)


def bad(errors: Dict[str, str]) -> JSONResponse:
    return JSONResponse({"ok": False, "error": "Please correct the highlighted fields.", "fields": errors}, status_code=422)


def too_many() -> JSONResponse:
    return JSONResponse({"ok": False, "error": "Too many submissions from your connection. Please wait a few minutes and try again."}, status_code=429)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
INDIVIDUAL_PRODUCTS = {
    "qard_savings": "Savings Account (Qard)",
    "mudarabah_savings": "Savings Account (Mudarabah)",
    "qard_current": "Current Account (Qard)",
}
BUSINESS_PRODUCTS = {
    "business_current": "Business Current Account",
    "business_savings": "Business Savings Account",
}
BUSINESS_TYPES = {"business_name": "Business name (sole proprietor / partnership)", "limited_company": "Limited liability company", "other": "Other registered entity"}


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/applications/account")
async def account_application(request: Request):
    if rate_limited(request, "submit", SUBMISSIONS_PER_10_MIN, 600):
        return too_many()
    form = await read_form(request)
    errors: Dict[str, str] = {}
    is_bot = consent_and_honeypot(form, errors)
    applicant = choice(form, "applicant_type", store.ACCOUNT_TYPES, "Account type", errors)
    email = text(form, "email", "Email address", errors, pattern=EMAIL_RE)
    phone = text(form, "phone", "Phone number", errors, pattern=PHONE_RE)
    p = {"email": email, "phone": phone}

    if applicant == "business":
        p["account_product"] = choice(form, "account_product", BUSINESS_PRODUCTS, "Account", errors)
        p["business_name"] = text(form, "business_name", "Registered business name", errors, max_len=160)
        p["business_type"] = choice(form, "business_type", BUSINESS_TYPES, "Business type", errors)
        p["rc_number"] = text(form, "rc_number", "CAC registration number (RC/BN)", errors, max_len=20,
                              pattern=re.compile(r"^(RC|BN|IT|LP|LLP)?\s?-?\d{3,9}$", re.I), pattern_msg="Enter the CAC number, e.g. RC 1234567 or BN 2345678.")
        p["date_of_registration"] = text(form, "date_of_registration", "Date of registration", errors, required=False, max_len=10)
        p["tin"] = text(form, "tin", "Tax Identification Number (TIN)", errors, max_len=20, pattern=re.compile(r"^[\d-]{8,15}$"))
        p["nature_of_business"] = text(form, "nature_of_business", "Nature of business", errors, max_len=200)
        p["business_address"] = text(form, "business_address", "Business address", errors, max_len=300)
        p["signatory_name"] = text(form, "signatory_name", "Signatory's full name", errors, max_len=120)
        p["signatory_role"] = text(form, "signatory_role", "Signatory's role", errors, max_len=80)
        p["signatory_bvn"] = text(form, "signatory_bvn", "Signatory's BVN", errors, pattern=ELEVEN_DIGITS, pattern_msg="BVN must be 11 digits.")
        p["signatory_nin"] = text(form, "signatory_nin", "Signatory's NIN", errors, pattern=ELEVEN_DIGITS, pattern_msg="NIN must be 11 digits.")
        docs = await collect_files(form, [
            ("cac_certificate", "CAC certificate of registration", True),
            ("cac_status_report", "CAC status report / particulars of directors or proprietors", True),
            ("signatory_id", "Signatory's valid ID", True),
            ("signatory_photo", "Signatory's passport photograph", True),
            ("proof_of_address", "Proof of business address (utility bill)", True),
            ("board_resolution", "Board resolution to open the account", False),
            ("tin_certificate", "TIN certificate", False),
        ], errors)
        display = p["business_name"] or "Business applicant"
    else:
        p["account_product"] = choice(form, "account_product", INDIVIDUAL_PRODUCTS, "Account", errors)
        p["full_name"] = text(form, "full_name", "Full name (as on your ID)", errors, max_len=120)
        p["date_of_birth"] = text(form, "date_of_birth", "Date of birth", errors, max_len=10, pattern=re.compile(r"^\d{4}-\d{2}-\d{2}$"))
        p["residential_address"] = text(form, "residential_address", "Residential address", errors, max_len=300)
        p["state_of_residence"] = text(form, "state_of_residence", "State of residence", errors, max_len=40)
        p["occupation"] = text(form, "occupation", "Occupation", errors, max_len=80)
        p["bvn"] = text(form, "bvn", "BVN", errors, pattern=ELEVEN_DIGITS, pattern_msg="BVN must be 11 digits.")
        p["nin"] = text(form, "nin", "NIN", errors, pattern=ELEVEN_DIGITS, pattern_msg="NIN must be 11 digits.")
        docs = await collect_files(form, [
            ("id_document", "Valid government-issued ID", True),
            ("passport_photo", "Passport photograph", True),
            ("proof_of_address", "Proof of address (utility bill)", False),
        ], errors)
        display = p["full_name"] or "Individual applicant"

    if errors:
        return bad(errors)
    if is_bot:
        return created(store.new_ref("account_application", applicant), "Received.")
    p["channel"] = "website"
    ref = store.create_submission("account_application", applicant, "account_opening", display, email, p, docs)
    notify.new_submission(ref, "account_application", applicant, "account_opening", email)
    return created(ref, "Your application has been received. Our Account Opening team will verify your details and documents. "
                        "Your account is only activated after the Bank approves it.")


@app.post("/api/applications/financing")
async def financing_application(request: Request):
    if rate_limited(request, "submit", SUBMISSIONS_PER_10_MIN, 600):
        return too_many()
    form = await read_form(request)
    errors: Dict[str, str] = {}
    is_bot = consent_and_honeypot(form, errors)
    product = choice(form, "product", store.FINANCING_PRODUCTS, "Financing product", errors)
    applicant = choice(form, "applicant_type", store.ACCOUNT_TYPES, "Applicant type", errors)
    p = {
        "product": product,
        "applicant_type": applicant,
        "full_name": text(form, "full_name", "Full name", errors, max_len=120),
        "email": text(form, "email", "Email address", errors, pattern=EMAIL_RE),
        "phone": text(form, "phone", "Phone number", errors, pattern=PHONE_RE),
        "business_name": text(form, "business_name", "Business name", errors, required=applicant == "business", max_len=160),
        "rc_number": text(form, "rc_number", "CAC number", errors, required=False, max_len=20),
        "eminence_account": text(form, "eminence_account", "Eminence account number", errors, required=False, max_len=10,
                                 pattern=re.compile(r"^\d{10}$"), pattern_msg="Account numbers are 10 digits."),
        "amount": text(form, "amount", "Amount needed", errors, required=False, max_len=20,
                       pattern=re.compile(r"^[\d,]+(\.\d{1,2})?$"), pattern_msg="Enter the amount in naira, numbers only."),
        "tenor_months": text(form, "tenor_months", "Preferred tenor", errors, required=False, max_len=3, pattern=re.compile(r"^\d{1,3}$")),
        "purpose": text(form, "purpose", "Purpose of the financing", errors, max_len=2000),
        "asset_or_trade_details": text(form, "asset_or_trade_details", "Asset, supplier or trade details", errors, required=False, max_len=2000),
        "years_in_business": text(form, "years_in_business", "Years in business", errors, required=False, max_len=3),
    }
    docs = await collect_files(form, [], errors, extra_field="documents", extra_max=5)
    if errors:
        return bad(errors)
    if is_bot:
        return created(store.new_ref("financing_application", product), "Received.")
    p["channel"] = "website"
    display = p["business_name"] or p["full_name"]
    ref = store.create_submission("financing_application", product, "financing", display, p["email"], p, docs)
    notify.new_submission(ref, "financing_application", product, "financing", p["email"])
    return created(ref, "Your financing application has been received. Our Financing team will review it, explain the contract "
                        "structure and total cost, and contact you. Nothing is approved until the Bank confirms it in writing.")


@app.post("/api/support")
async def support_request(request: Request):
    if rate_limited(request, "submit", SUBMISSIONS_PER_10_MIN, 600):
        return too_many()
    form = await read_form(request)
    errors: Dict[str, str] = {}
    is_bot = consent_and_honeypot(form, errors)
    category = choice(form, "category", store.SUPPORT_CATEGORIES, "Request type", errors)
    p = {
        "category": category,
        "name": text(form, "name", "Full name", errors, max_len=120),
        "email": text(form, "email", "Email address", errors, pattern=EMAIL_RE),
        "phone": text(form, "phone", "Phone number", errors, required=False, pattern=PHONE_RE),
        "account_number": text(form, "account_number", "Account number", errors, required=False, max_len=10,
                               pattern=re.compile(r"^\d{10}$"), pattern_msg="Account numbers are 10 digits."),
        "reference": text(form, "reference", "Existing reference", errors, required=False, max_len=30),
        "preferred_channel": text(form, "preferred_channel", "Preferred contact", errors, required=False, max_len=20),
        "subject": text(form, "subject", "Subject", errors, required=False, max_len=160),
        "message": text(form, "message", "Message", errors, max_len=4000),
    }
    if p["message"] and len(p["message"]) < 10 and "message" not in errors:
        errors["message"] = "Please enter a message of at least 10 characters."
    docs = await collect_files(form, [], errors, extra_field="documents", extra_max=3)
    if errors:
        return bad(errors)
    if is_bot:
        return created(store.new_ref("support_request", category), "Received.")
    p["channel"] = "website"
    department = store.SUPPORT_CATEGORIES[category][1]
    ref = store.create_submission("support_request", category, department, p["name"], p["email"], p, docs)
    notify.new_submission(ref, "support_request", category, department, p["email"])
    return created(ref, "Thank you. Your request has been sent to our " + store.DEPARTMENTS[department] + " team.")


@app.get("/api/track")
def track(request: Request, ref: str = "", email: str = ""):
    if rate_limited(request, "track", 30, 600):
        return too_many()
    row = store.get_submission(ref.strip().upper()) if ref else None
    # Same answer whether the reference or the email is wrong, so references can't be probed
    if not row or not email or not hmac.compare_digest(row["email_hash"], store.email_hash(email)):
        return JSONResponse({"ok": False, "error": "We couldn't find a submission with that reference and email address."}, status_code=404)
    messages = [{"at": e["at"], "message": e["customer_message"]} for e in store.events_for(row["id"]) if e["customer_message"]]
    return {
        "ok": True,
        "reference": row["ref"],
        "type": store.KINDS[row["kind"]],
        "status": row["status"],
        "status_label": store.STATUSES.get(row["status"], row["status"]),
        "submitted_at": row["created_at"],
        "updated_at": row["updated_at"],
        "messages": messages,
    }


# ---------------------------------------------------------------------------
# Staff authentication
# ---------------------------------------------------------------------------
def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return "scrypt$" + salt.hex() + "$" + h.hex()


def check_password(pw: str, stored: str) -> bool:
    try:
        _, salt, h = stored.split("$")
        test = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1, dklen=32)
        return hmac.compare_digest(test.hex(), h)
    except ValueError:
        return False


COOKIE = "emfb_staff"


def current_admin(request: Request):
    token = request.cookies.get(COOKIE)
    if not token:
        return None, None
    th = hashlib.sha256(token.encode()).hexdigest()
    row = store.db().execute(
        "SELECT a.*, s.csrf, s.expires_at FROM sessions s JOIN admins a ON a.id = s.admin_id WHERE s.token_hash = ?", (th,)
    ).fetchone()
    if not row or row["expires_at"] < time.time() or not row["active"]:
        return None, None
    return row, row["csrf"]


def admin_departments(admin) -> Optional[List[str]]:
    return None if admin["departments"].strip() == "*" else [d.strip() for d in admin["departments"].split(",") if d.strip()]


def can_see(admin, row) -> bool:
    deps = admin_departments(admin)
    return deps is None or row["department"] in deps


# ---------------------------------------------------------------------------
# Staff dashboard (server-rendered)
# ---------------------------------------------------------------------------
e = html.escape

CSS = """
:root{--navy:#0b4875;--navy9:#022244;--teal:#0092b3;--line:#e2e8ef;--soft:#f3f7fb;--ink:#12263f;--muted:#6b7a8f;--danger:#c63b3b;--gold:#e9b42f}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;color:var(--ink);background:var(--soft)}
a{color:var(--teal)}header{background:var(--navy9);color:#fff;padding:14px 24px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
header b{font-size:17px}header form{margin:0}header button{background:none;border:1px solid #fff6;color:#fff;border-radius:6px;padding:6px 12px;cursor:pointer}
main{max-width:1200px;margin:0 auto;padding:24px 16px}h1{font-size:22px;margin:0 0 16px}h2{font-size:17px;margin:24px 0 10px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px;margin-bottom:16px}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}tr:hover td{background:#fafcfe}
.pill{display:inline-block;padding:2px 10px;border-radius:20px;font-size:12px;font-weight:600;background:#e6f5f9;color:var(--navy)}
.pill.approved,.pill.resolved{background:#e2f6ee;color:#0c6b4c}.pill.declined{background:#fbe9e9;color:var(--danger)}.pill.awaiting_customer,.pill.visit_required{background:#fdf6e3;color:#8a6400}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}select,input,textarea{font:inherit;padding:8px 10px;border:1px solid #ccd6e0;border-radius:8px;background:#fff}
textarea{width:100%;min-height:80px}button.primary{background:var(--teal);color:#fff;border:0;border-radius:8px;padding:9px 18px;font-weight:600;cursor:pointer}
dl{display:grid;grid-template-columns:240px 1fr;gap:6px 16px;margin:0}dt{color:var(--muted);font-size:13.5px}dd{margin:0;word-break:break-word}
.stats{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:16px}.stats a{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 14px;text-decoration:none;color:var(--ink)}
.stats b{display:block;font-size:20px}.note{background:#fdf6e3;border:1px solid #f1dda0;color:#6b5210;padding:10px 14px;border-radius:8px;font-size:13.5px}
.err{color:var(--danger)}.login{max-width:380px;margin:10vh auto}.login input{width:100%;margin-bottom:12px}label{display:block;font-size:13px;font-weight:600;margin:10px 0 4px}
@media(max-width:700px){dl{grid-template-columns:1fr}td:nth-child(4),th:nth-child(4){display:none}}
"""


def page(title: str, body: str, admin=None, csrf: str = "") -> HTMLResponse:
    top = ""
    if admin:
        top = (f'<header><b>Eminence MFB · Staff dashboard</b><span>{e(admin["username"])} ({e(admin["role"])})'
               f'<form method="post" action="/admin/logout" style="display:inline;margin-left:12px">'
               f'<input type="hidden" name="csrf" value="{e(csrf)}"><button>Sign out</button></form></span></header>')
    return HTMLResponse(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                        f'<meta name="robots" content="noindex,nofollow"><title>{e(title)} · Eminence staff</title><style>{CSS}</style></head>'
                        f'<body>{top}<main>{body}</main></body></html>')


def label_for(row) -> str:
    if row["kind"] == "account_application":
        return store.ACCOUNT_TYPES.get(row["subtype"], row["subtype"])
    if row["kind"] == "financing_application":
        return store.FINANCING_PRODUCTS.get(row["subtype"], row["subtype"])
    return store.SUPPORT_CATEGORIES.get(row["subtype"], (row["subtype"],))[0]


@app.get("/admin/login", response_class=HTMLResponse)
def login_form(error: str = ""):
    msg = f'<p class="err">{e(error)}</p>' if error else ""
    return page("Sign in", f'<div class="card login"><h1>Staff sign in</h1>{msg}<form method="post" action="/admin/login">'
                           '<label for="u">Username</label><input id="u" name="username" autocomplete="username" required>'
                           '<label for="p">Password</label><input id="p" name="password" type="password" autocomplete="current-password" required>'
                           '<button class="primary">Sign in</button></form></div>')


@app.post("/admin/login")
async def login(request: Request):
    if rate_limited(request, "login", 8, 900):
        return RedirectResponse("/admin/login?" + urlencode({"error": "Too many attempts. Try again in 15 minutes."}), status_code=303)
    form = await request.form()
    row = store.db().execute("SELECT * FROM admins WHERE username = ? AND active = 1", ((form.get("username") or "").strip(),)).fetchone()
    if not row or not check_password(form.get("password") or "", row["pw_hash"]):
        return RedirectResponse("/admin/login?" + urlencode({"error": "Incorrect username or password."}), status_code=303)
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
    conn = store.db()
    with conn:
        conn.execute("DELETE FROM sessions WHERE expires_at < ?", (time.time(),))
        conn.execute("INSERT INTO sessions (token_hash, admin_id, csrf, expires_at) VALUES (?,?,?,?)",
                     (hashlib.sha256(token.encode()).hexdigest(), row["id"], csrf, time.time() + SESSION_HOURS * 3600))
    resp = RedirectResponse("/admin", status_code=303)
    resp.set_cookie(COOKIE, token, max_age=SESSION_HOURS * 3600, httponly=True, secure=COOKIE_SECURE, samesite="strict", path="/admin")
    return resp


@app.post("/admin/logout")
async def logout(request: Request):
    token = request.cookies.get(COOKIE)
    form = await request.form()
    admin, csrf = current_admin(request)
    if token and admin and hmac.compare_digest(form.get("csrf") or "", csrf):
        conn = store.db()
        with conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (hashlib.sha256(token.encode()).hexdigest(),))
    resp = RedirectResponse("/admin/login", status_code=303)
    resp.delete_cookie(COOKIE, path="/admin")
    return resp


@app.get("/admin", response_class=HTMLResponse)
def dashboard(request: Request, kind: str = "", status: str = "", q: str = ""):
    admin, csrf = current_admin(request)
    if not admin:
        return RedirectResponse("/admin/login", status_code=303)
    deps = admin_departments(admin)
    rows = store.list_submissions(deps, kind if kind in store.KINDS else "", status if status in store.STATUSES else "", q.strip()[:60])
    counts = store.counts_by_status(deps)
    stats = "".join(f'<a href="/admin?status={k}"><b>{counts.get(k, 0)}</b>{e(v)}</a>' for k, v in store.STATUSES.items() if counts.get(k))
    opt = lambda d, cur: "".join(f'<option value="{k}"{" selected" if k == cur else ""}>{e(v)}</option>' for k, v in d.items())
    trs = "".join(
        f'<tr><td><a href="/admin/s/{e(r["ref"])}">{e(r["ref"])}</a></td><td>{e(store.KINDS[r["kind"]])}<br><small>{e(label_for(r))}</small></td>'
        f'<td>{e(r["display_name"])}</td><td>{e(store.DEPARTMENTS.get(r["department"], r["department"]))}</td>'
        f'<td><span class="pill {e(r["status"])}">{e(store.STATUSES.get(r["status"], r["status"]))}</span></td><td>{e(r["created_at"][:16].replace("T", " "))}</td></tr>'
        for r in rows) or '<tr><td colspan="6">No submissions match.</td></tr>'
    scope = "all departments" if deps is None else ", ".join(store.DEPARTMENTS.get(d, d) for d in deps)
    body = (f'<h1>Submissions</h1><p style="color:var(--muted);margin-top:-8px">Showing {e(scope)}.</p><div class="stats">{stats}</div>'
            f'<form class="filters card" method="get"><select name="kind"><option value="">All types</option>{opt(store.KINDS, kind)}</select>'
            f'<select name="status"><option value="">All statuses</option>{opt(store.STATUSES, status)}</select>'
            f'<input name="q" value="{e(q)}" placeholder="Reference or name"><button class="primary">Filter</button></form>'
            f'<div class="card" style="overflow-x:auto"><table><thead><tr><th>Reference</th><th>Type</th><th>Name</th><th>Department</th><th>Status</th><th>Received (UTC)</th></tr></thead><tbody>{trs}</tbody></table></div>')
    return page("Submissions", body, admin, csrf)


FIELD_LABELS = {
    "account_product": "Account", "full_name": "Full name", "date_of_birth": "Date of birth", "residential_address": "Residential address",
    "state_of_residence": "State", "occupation": "Occupation", "bvn": "BVN", "nin": "NIN", "email": "Email", "phone": "Phone",
    "business_name": "Business name", "business_type": "Business type", "rc_number": "CAC number", "date_of_registration": "Date of registration",
    "tin": "TIN", "nature_of_business": "Nature of business", "business_address": "Business address", "signatory_name": "Signatory",
    "signatory_role": "Signatory role", "signatory_bvn": "Signatory BVN", "signatory_nin": "Signatory NIN", "product": "Product",
    "applicant_type": "Applicant type", "eminence_account": "Eminence account", "amount": "Amount (₦)", "tenor_months": "Tenor (months)",
    "purpose": "Purpose", "asset_or_trade_details": "Asset / trade details", "years_in_business": "Years in business", "category": "Category",
    "name": "Name", "account_number": "Account number", "reference": "Related reference", "preferred_channel": "Preferred contact",
    "subject": "Subject", "message": "Message", "channel": "Channel",
}


@app.get("/admin/s/{ref}", response_class=HTMLResponse)
def detail(request: Request, ref: str, saved: str = "", error: str = ""):
    admin, csrf = current_admin(request)
    if not admin:
        return RedirectResponse("/admin/login", status_code=303)
    row = store.get_submission(ref)
    if not row or not can_see(admin, row):
        return page("Not found", '<p>Submission not found, or it belongs to another department.</p><p><a href="/admin">Back</a></p>', admin, csrf)
    data = store.decrypt_json(row["payload"])
    fields = "".join(f"<dt>{e(FIELD_LABELS.get(k, k))}</dt><dd>{e(str(v))}</dd>" for k, v in data.items() if v not in ("", None))
    docs = store.documents_for(row["id"])
    doc_rows = "".join(f'<li><a href="/admin/s/{e(ref)}/doc/{d["id"]}">{e(d["label"])}</a> <small>({e(d["filename"])}, {d["size"] // 1024} KB)</small></li>' for d in docs) or "<li>No documents.</li>"
    evs = "".join(
        f'<tr><td>{e(v["at"][:16].replace("T", " "))}</td><td>{e(v["actor"])}</td><td>{e(v["action"])}{(" → " + e(store.STATUSES.get(v["status"], v["status"]))) if v["status"] else ""}</td>'
        f'<td>{e(v["note"] or "")}{("<br><small>To customer: " + e(v["customer_message"]) + "</small>") if v["customer_message"] else ""}</td></tr>'
        for v in store.events_for(row["id"]))
    is_app = row["kind"] in store.APPLICATION_KINDS
    allowed = [k for k in store.STATUSES if not (k in store.APPROVER_ONLY and (not is_app or admin["role"] != "approver"))]
    if is_app:
        allowed = [k for k in allowed if k != "resolved"]
    opts = "".join(f'<option value="{k}"{" selected" if k == row["status"] else ""}>{e(store.STATUSES[k])}</option>' for k in allowed)
    warn = ""
    if row["kind"] == "account_application":
        warn = ('<p class="note">Approving here records the Bank\'s decision only. It does <b>not</b> open or activate an account: '
                'create and activate the account in the core banking system after verification. Only staff with the approver role can approve or decline.</p>')
    elif row["kind"] == "financing_application":
        warn = ('<p class="note">Check the product is approved by the Advisory Committee of Experts (Shariah) before making an offer. '
                'Approval here records the Bank\'s decision only; the signed contract is the binding document.</p>')
    flash = '<p style="color:#0c6b4c">Saved.</p>' if saved else (f'<p class="err">{e(error)}</p>' if error else "")
    body = (f'<p><a href="/admin">← All submissions</a></p><h1>{e(ref)}</h1>{flash}'
            f'<div class="card"><dl><dt>Type</dt><dd>{e(store.KINDS[row["kind"]])}: {e(label_for(row))}</dd>'
            f'<dt>Department</dt><dd>{e(store.DEPARTMENTS.get(row["department"], ""))}</dd>'
            f'<dt>Status</dt><dd><span class="pill {e(row["status"])}">{e(store.STATUSES.get(row["status"], row["status"]))}</span></dd>'
            f'<dt>Received</dt><dd>{e(row["created_at"])}</dd>{fields}</dl></div>'
            f'<div class="card"><h2 style="margin-top:0">Documents</h2><ul>{doc_rows}</ul><small>Downloads are logged.</small></div>'
            f'<div class="card"><h2 style="margin-top:0">Update status</h2>{warn}<form method="post" action="/admin/s/{e(ref)}/status">'
            f'<input type="hidden" name="csrf" value="{e(csrf)}"><label for="st">Status</label><select id="st" name="status">{opts}</select>'
            f'<label for="nt">Internal note (staff only)</label><textarea id="nt" name="note"></textarea>'
            f'<label for="cm">Message to the customer (shown when they track their reference{", and emailed if email is set up" if notify.enabled() else ""})</label>'
            f'<textarea id="cm" name="customer_message"></textarea><p><button class="primary">Save</button></p></form></div>'
            f'<div class="card" style="overflow-x:auto"><h2 style="margin-top:0">History</h2><table><thead><tr><th>When (UTC)</th><th>By</th><th>Action</th><th>Notes</th></tr></thead><tbody>{evs}</tbody></table></div>')
    return page(ref, body, admin, csrf)


@app.post("/admin/s/{ref}/status")
async def update_status(request: Request, ref: str):
    admin, csrf = current_admin(request)
    if not admin:
        return RedirectResponse("/admin/login", status_code=303)
    form = await request.form()
    if not hmac.compare_digest(form.get("csrf") or "", csrf):
        return Response("Invalid form token. Reload the page and try again.", status_code=403)
    row = store.get_submission(ref)
    if not row or not can_see(admin, row):
        return Response("Not found", status_code=404)
    status = form.get("status") or ""
    note = (form.get("note") or "").strip()[:2000]
    msg = (form.get("customer_message") or "").strip()[:2000]
    back = f"/admin/s/{quote(ref)}"
    if status not in store.STATUSES:
        return RedirectResponse(back + "?" + urlencode({"error": "Unknown status."}), status_code=303)
    if status in store.APPROVER_ONLY and (row["kind"] not in store.APPLICATION_KINDS or admin["role"] != "approver"):
        return RedirectResponse(back + "?" + urlencode({"error": "Only staff with the approver role can approve or decline applications."}), status_code=303)
    store.add_event(row["id"], admin["username"], "status change" if status != row["status"] else "note",
                    status if status != row["status"] else None, note, msg)
    if msg:
        email = store.decrypt_json(row["payload"]).get("email")
        notify.customer_update(email, ref, store.STATUSES[status], msg)
    return RedirectResponse(back + "?saved=1", status_code=303)


@app.get("/admin/s/{ref}/doc/{doc_id}")
def download(request: Request, ref: str, doc_id: int):
    admin, _ = current_admin(request)
    if not admin:
        return RedirectResponse("/admin/login", status_code=303)
    row = store.get_submission(ref)
    if not row or not can_see(admin, row):
        return Response("Not found", status_code=404)
    doc = next((d for d in store.documents_for(row["id"]) if d["id"] == doc_id), None)
    if not doc:
        return Response("Not found", status_code=404)
    store.add_event(row["id"], admin["username"], f"downloaded: {doc['label']}")
    return Response(store.read_document(doc), media_type=doc["mime"],
                    headers={"Content-Disposition": f'attachment; filename="{quote(doc["filename"])}"'})
