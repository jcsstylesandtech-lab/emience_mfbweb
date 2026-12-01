"""End-to-end tests for the submissions API and staff dashboard.

Run: .venv/bin/python -m pytest -q
"""
import os
import re
import sys
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PDF = b"%PDF-1.4\n% test document\n"
JPG = b"\xff\xd8\xff\xe0" + b"0" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("ADMIN_COOKIE_SECURE", "false")
    monkeypatch.delenv("SMTP_HOST", raising=False)
    import store
    store.reset_connection()
    import server
    server.COOKIE_SECURE = False
    server._hits.clear()
    from fastapi.testclient import TestClient
    import manage
    manage.main(["create-staff", "approver1", "--role", "approver", "--departments", "*", "--password", "correct-horse-battery"])
    manage.main(["create-staff", "reviewer1", "--role", "reviewer", "--departments", "account_opening", "--password", "correct-horse-battery"])
    manage.main(["create-staff", "support1", "--role", "reviewer", "--departments", "customer_support", "--password", "correct-horse-battery"])
    yield TestClient(server.app)
    store.reset_connection()


def individual_form(**over):
    data = {"applicant_type": "individual", "account_product": "mudarabah_savings", "full_name": "Amina Yusuf",
            "date_of_birth": "1994-03-02", "residential_address": "12 Example Close, Kubwa", "state_of_residence": "FCT",
            "occupation": "Trader", "bvn": "22123456789", "nin": "12345678901", "email": "amina@example.com",
            "phone": "+234 800 000 0000", "consent": "on"}
    data.update(over)
    return data


def login(client, user="approver1"):
    r = client.post("/admin/login", data={"username": user, "password": "correct-horse-battery"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/admin"
    page = client.get("/admin").text
    return re.search(r'name="csrf" value="([^"]+)"', page).group(1)


def test_individual_application_stored_encrypted_and_trackable(client):
    files = {"id_document": ("id.pdf", PDF, "application/pdf"), "passport_photo": ("me.jpg", JPG, "image/jpeg")}
    r = client.post("/api/applications/account", data=individual_form(), files=files)
    assert r.status_code == 201, r.text
    ref = r.json()["reference"]
    assert ref.startswith("EMF-ACC-I-")

    import store
    row = store.get_submission(ref)
    assert row["department"] == "account_opening" and row["status"] == "received"
    assert b"22123456789" not in row["payload"]  # BVN encrypted at rest
    for f in (Path(os.environ["DATA_DIR"]) / "documents").iterdir():
        assert not f.read_bytes().startswith(b"%PDF")  # documents encrypted at rest

    t = client.get("/api/track", params={"ref": ref, "email": "AMINA@example.com"})
    assert t.status_code == 200 and t.json()["status"] == "received"
    assert client.get("/api/track", params={"ref": ref, "email": "other@example.com"}).status_code == 404


def test_business_application_requires_cac_documents(client):
    data = {"applicant_type": "business", "account_product": "business_current", "business_name": "Halal Foods Ltd",
            "business_type": "limited_company", "rc_number": "RC 1234567", "tin": "12345678-0001",
            "nature_of_business": "Food distribution", "business_address": "Plot 4, Kubwa", "signatory_name": "Aisha Bello",
            "signatory_role": "Director", "signatory_bvn": "22123456780", "signatory_nin": "12345678902",
            "email": "accounts@halalfoods.example", "phone": "08000000000", "consent": "on"}
    r = client.post("/api/applications/account", data=data, files={"signatory_id": ("id.png", PNG, "image/png")})
    assert r.status_code == 422
    assert {"cac_certificate", "cac_status_report", "signatory_photo", "proof_of_address"} <= set(r.json()["fields"])

    files = {k: (k + ".pdf", PDF, "application/pdf") for k in ("cac_certificate", "cac_status_report", "signatory_id", "proof_of_address")}
    files["signatory_photo"] = ("p.jpg", JPG, "image/jpeg")
    r = client.post("/api/applications/account", data=data, files=files)
    assert r.status_code == 201, r.text
    assert r.json()["reference"].startswith("EMF-ACC-B-")


def test_validation_and_file_type_checks(client):
    r = client.post("/api/applications/account", data=individual_form(bvn="123", consent=""),
                    files={"id_document": ("x.pdf", b"MZ not a pdf", "application/pdf")})
    f = r.json()["fields"]
    assert r.status_code == 422 and "bvn" in f and "consent" in f and "id_document" in f and "passport_photo" in f


def test_financing_application_records_product(client):
    data = {"product": "murabaha", "applicant_type": "business", "full_name": "Musa Ibrahim", "business_name": "Ibrahim Motors",
            "email": "musa@example.com", "phone": "08011112222", "amount": "2,500,000", "purpose": "Buy a delivery van",
            "asset_or_trade_details": "Toyota Hiace from an approved dealer", "consent": "on"}
    r = client.post("/api/applications/financing", data=data, files=[("documents", ("quote.pdf", PDF, "application/pdf"))])
    assert r.status_code == 201, r.text
    import store
    row = store.get_submission(r.json()["reference"])
    assert row["kind"] == "financing_application" and row["subtype"] == "murabaha" and row["department"] == "financing"
    bad = client.post("/api/applications/financing", data={**data, "product": "conventional_loan"})
    assert bad.status_code == 422 and "product" in bad.json()["fields"]


def test_support_requests_route_to_departments(client):
    import store
    expected = {"complaint": "complaints", "cards": "cards", "digital_banking": "digital_banking", "general": "customer_support"}
    for cat, dept in expected.items():
        r = client.post("/api/support", data={"category": cat, "name": "Zainab", "email": "z@example.com",
                                              "message": "Please help me with this request.", "consent": "on"})
        assert r.status_code == 201, r.text
        assert store.get_submission(r.json()["reference"])["department"] == dept


def test_honeypot_is_not_stored(client):
    import store
    r = client.post("/api/support", data={"category": "general", "name": "Bot", "email": "b@example.com",
                                          "message": "spam spam spam spam", "consent": "on", "website": "http://spam"})
    assert r.status_code == 201
    assert store.get_submission(r.json()["reference"]) is None


def test_dashboard_requires_login_and_scopes_departments(client):
    assert client.get("/admin", follow_redirects=False).status_code == 303
    r = client.post("/api/support", data={"category": "general", "name": "Zainab", "email": "z@example.com",
                                          "message": "Statement request please.", "consent": "on"})
    ref = r.json()["reference"]
    login(client, "reviewer1")  # account_opening only
    assert ref not in client.get("/admin").text
    assert "belongs to another department" in client.get(f"/admin/s/{ref}").text


def test_only_approvers_can_approve_account_applications(client):
    files = {"id_document": ("id.pdf", PDF, "application/pdf"), "passport_photo": ("me.jpg", JPG, "image/jpeg")}
    ref = client.post("/api/applications/account", data=individual_form(), files=files).json()["reference"]
    import store

    csrf = login(client, "reviewer1")
    r = client.post(f"/admin/s/{ref}/status", data={"csrf": csrf, "status": "approved"}, follow_redirects=False)
    assert "approver" in r.headers["location"]
    assert store.get_submission(ref)["status"] == "received"
    client.post(f"/admin/s/{ref}/status", data={"csrf": csrf, "status": "under_review", "note": "BVN checked"})
    assert store.get_submission(ref)["status"] == "under_review"
    # bad CSRF token is refused
    assert client.post(f"/admin/s/{ref}/status", data={"csrf": "nope", "status": "closed"}).status_code == 403

    client.cookies.clear()
    csrf = login(client, "approver1")
    client.post(f"/admin/s/{ref}/status", data={"csrf": csrf, "status": "approved",
                                                "customer_message": "Approved. Your account number will be sent by SMS."})
    assert store.get_submission(ref)["status"] == "approved"
    t = client.get("/api/track", params={"ref": ref, "email": "amina@example.com"}).json()
    assert t["status_label"] == "Approved" and "account number" in t["messages"][-1]["message"]

    # staff can download the decrypted document, and the download is logged
    page = client.get(f"/admin/s/{ref}").text
    doc_url = re.search(r'href="(/admin/s/[^"]+/doc/\d+)"', page).group(1)
    d = client.get(doc_url)
    assert d.status_code == 200 and d.content == PDF
    assert "downloaded" in client.get(f"/admin/s/{ref}").text


def test_cors_allows_only_configured_site(client):
    r = client.options("/api/support", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") != "https://evil.example"
