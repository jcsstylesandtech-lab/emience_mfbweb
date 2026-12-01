"""Command-line tasks for the Eminence backend.

    python manage.py gen-keys
        Print new ENCRYPTION_KEY and SECRET values for .env (do this once; keep a safe offline copy).
    python manage.py create-staff USERNAME --role approver|reviewer --departments "*"
        Create a staff login. Departments: * (all) or a comma list of:
        account_opening, financing, customer_support, complaints, cards, digital_banking
    python manage.py set-password USERNAME
    python manage.py deactivate USERNAME
    python manage.py list-staff
"""
import argparse
import getpass
import sys

from cryptography.fernet import Fernet

import store
from server import hash_password


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("gen-keys")
    c = sub.add_parser("create-staff")
    c.add_argument("username")
    c.add_argument("--role", choices=["approver", "reviewer"], default="reviewer")
    c.add_argument("--departments", default="*")
    c.add_argument("--password", help="for scripted setup only; omit to be prompted")
    for name in ("set-password", "deactivate"):
        sub.add_parser(name).add_argument("username")
    sub.add_parser("list-staff")
    a = ap.parse_args(argv)

    if a.cmd == "gen-keys":
        print("ENCRYPTION_KEY=" + Fernet.generate_key().decode())
        return 0
    conn = store.db()
    if a.cmd == "create-staff":
        deps = a.departments.strip()
        if deps != "*":
            bad = [d for d in deps.split(",") if d.strip() not in store.DEPARTMENTS]
            if bad:
                sys.exit("Unknown department(s): " + ", ".join(bad))
        pw = a.password or getpass.getpass("Password (min 12 characters): ")
        if len(pw) < 12:
            sys.exit("Password must be at least 12 characters.")
        with conn:
            conn.execute("INSERT INTO admins (username, pw_hash, role, departments, created_at) VALUES (?,?,?,?,?)",
                         (a.username, hash_password(pw), a.role, deps, store.now()))
        print(f"Created {a.role} '{a.username}' for departments: {deps}")
    elif a.cmd == "set-password":
        pw = getpass.getpass("New password (min 12 characters): ")
        if len(pw) < 12:
            sys.exit("Password must be at least 12 characters.")
        with conn:
            n = conn.execute("UPDATE admins SET pw_hash = ? WHERE username = ?", (hash_password(pw), a.username)).rowcount
            conn.execute("DELETE FROM sessions WHERE admin_id IN (SELECT id FROM admins WHERE username = ?)", (a.username,))
        print("Updated." if n else "No such user.")
    elif a.cmd == "deactivate":
        with conn:
            n = conn.execute("UPDATE admins SET active = 0 WHERE username = ?", (a.username,)).rowcount
        print("Deactivated." if n else "No such user.")
    elif a.cmd == "list-staff":
        for r in conn.execute("SELECT username, role, departments, active FROM admins ORDER BY username"):
            print(f"{r['username']:20} {r['role']:9} {r['departments']:40} {'active' if r['active'] else 'inactive'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
