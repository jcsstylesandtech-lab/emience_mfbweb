"""Email notifications (optional). Set SMTP_* in .env to turn them on.

* New submission -> the department's inbox (DEPT_EMAIL_<DEPARTMENT>, or NOTIFY_EMAIL_DEFAULT).
  The email contains only the reference and type, never BVN, NIN or documents:
  staff open the dashboard to see the details.
* Staff message to a customer -> the customer's email address.
Emails are sent in a background thread so a slow mail server never delays the website.
"""
import logging
import os
import smtplib
import ssl
import threading
from email.message import EmailMessage

import store

logger = logging.getLogger("eminence.notify")


def enabled() -> bool:
    return bool(os.getenv("SMTP_HOST"))


def _send(to: str, subject: str, body: str) -> None:
    host, port = os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT", "465"))
    msg = EmailMessage()
    msg["From"] = os.getenv("SMTP_FROM") or os.getenv("SMTP_USER", "")
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=20) as s:
                s.login(os.getenv("SMTP_USER", ""), os.getenv("SMTP_PASSWORD", ""))
                s.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=20) as s:
                s.starttls(context=ssl.create_default_context())
                s.login(os.getenv("SMTP_USER", ""), os.getenv("SMTP_PASSWORD", ""))
                s.send_message(msg)
    except Exception:  # never break a submission because email failed; the dashboard still has it
        logger.exception("Could not send email to %s", to)


def _later(to: str, subject: str, body: str) -> None:
    if enabled() and to:
        threading.Thread(target=_send, args=(to, subject, body), daemon=True).start()


def new_submission(ref: str, kind: str, subtype: str, department: str, customer_email: str) -> None:
    inbox = os.getenv("DEPT_EMAIL_" + department.upper()) or os.getenv("NOTIFY_EMAIL_DEFAULT", "")
    base = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    _later(inbox, f"New {store.KINDS[kind].lower()}: {ref}",
           f"A new {store.KINDS[kind].lower()} ({subtype}) was submitted on the website.\n\n"
           f"Reference: {ref}\nDepartment: {store.DEPARTMENTS[department]}\n\n"
           f"Review it in the staff dashboard: {base}/admin/s/{ref}\n")
    if os.getenv("CUSTOMER_EMAILS", "true").lower() == "true":
        _later(customer_email, f"We've received your request ({ref})",
               f"Thank you for contacting Eminence Microfinance Bank.\n\nYour reference is {ref}. "
               "Keep it safe: you can use it with your email address to check progress on our website "
               "(Contact Us > Track a request).\n\nWe will never ask for your PIN, password or OTP.\n\n"
               "Eminence Microfinance Bank — Secure Banking. Smart Solutions. Sustainable Growth.")


def customer_update(customer_email: str, ref: str, status_label: str, message: str) -> None:
    _later(customer_email or "", f"Update on your request {ref}: {status_label}",
           f"{message}\n\nReference: {ref}\nStatus: {status_label}\n\n"
           "We will never ask for your PIN, password or OTP.\nEminence Microfinance Bank")
