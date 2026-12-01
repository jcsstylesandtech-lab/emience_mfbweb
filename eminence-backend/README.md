# Eminence Microfinance Bank: Website Backend

Receives what customers submit on the website, stores it securely, sends it to the right team, and gives staff a dashboard to review it and record decisions.

| Submitted on the website | Goes to | Reference |
|---|---|---|
| Individual account application (`open-account.html`) | Account Opening | `EMF-ACC-I-…` |
| Business account application (`open-account.html`) | Account Opening | `EMF-ACC-B-…` |
| Financing application, with the chosen product (`financing.html`) | Financing | `EMF-FIN-…` |
| Support request (`contact.html`) | The team for its category: Account Opening, Financing, Digital Banking, Cards, Complaints or Customer Support | `EMF-SUP-…` |

Customers track any reference at `contact.html#track` using the reference plus their email address.

## Security

- **Encryption at rest:** form contents (BVN, NIN, addresses) and every uploaded document are encrypted with `ENCRYPTION_KEY`. Documents are only decrypted when signed-in staff download them, and every download is recorded in the submission's history.
- **Staff access:** sign-in uses scrypt-hashed passwords. Sessions are 8-hour, HTTP-only, SameSite=Strict, HTTPS-only cookies. Every form is CSRF-protected. Sign-in attempts are rate-limited.
- **Department scoping:** each staff login only sees its own department(s).
- **The Bank keeps final approval.** Only staff with the `approver` role can mark an application *Approved* or *Declined*. Approving records the Bank's decision; it does **not** open an account. Staff create and activate the account in the core banking system after verification.
- **Upload checks:** only real PDF, JPG and PNG files (checked by file content, not name), up to 5 MB each.
- **Abuse protection:** submissions are rate-limited per IP address, a hidden honeypot field stops bots, and CORS only allows the website's own address.
- No API documentation pages are exposed.

## Deploy on cPanel (same setup as the chatbot)

1. Create a subdomain, e.g. `api.eminencemfb.com`, with SSL enabled.
2. Upload this folder (without `.venv`, `data` or `.env`) to e.g. `/home/USER/eminence-backend`. **Not** inside `public_html`.
3. In **Setup Python App**, create an app: Python 3.9+, application root `eminence-backend`, URL `api.eminencemfb.com`, startup file `passenger_wsgi.py`, entry point `application`.
4. In the app's terminal: `pip install -r requirements.txt`
5. `cp .env.example .env`, then fill it in:
   - `python manage.py gen-keys` → paste the `ENCRYPTION_KEY` into `.env`. **Keep an offline copy:** if this key is lost, stored applications cannot be read.
   - Set `DATA_DIR` to a folder outside `public_html`, `ALLOWED_ORIGINS` to the website address, and the `SMTP_*` / `DEPT_EMAIL_*` values for email alerts.
6. Create staff logins:
   ```
   python manage.py create-staff head_of_ops --role approver --departments "*"
   python manage.py create-staff ao_officer1 --role reviewer --departments account_opening
   python manage.py create-staff fin_officer1 --role reviewer --departments financing
   python manage.py create-staff support1 --role reviewer --departments customer_support,complaints,cards,digital_banking
   ```
7. Restart the app, then open `https://api.eminencemfb.com/api/health` (should show `{"ok":true}`).
8. On the website, set `apiBase: "https://api.eminencemfb.com"` in `assets/js/main.js`.
9. Back up `DATA_DIR` daily (database and `documents/`), and keep `.env` backed up separately.

Staff dashboard: `https://api.eminencemfb.com/admin`

## Statuses

Received → Under review → Waiting for information from you / In-person verification required → Approved / Declined (applications, approvers only) or Resolved (support) → Closed. A *message to the customer* is shown when they track their reference, and is emailed to them if SMTP is set up.

## Tests

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt httpx pytest
.venv/bin/python -m pytest -q
```

## Run locally

```
.venv/bin/uvicorn server:app --port 8001
```
Set `ADMIN_COOKIE_SECURE=false` in `.env` when testing over plain http.
