"""Provision an administrator from a trusted shell, never through the web UI.

Run with: python -m src.admin.provision
"""
import getpass
import sys

from src.admin.service import provision_admin
from src.database.config import get_secret


def main():
    if not get_secret("ADMIN_SETUP_TOKEN"):
        print("ADMIN_SETUP_TOKEN is not configured in the server environment or .env.", file=sys.stderr)
        return 2

    token = getpass.getpass("Admin provisioning token: ")
    name = input("Admin name: ").strip()
    username = input("Admin username: ").strip()
    password = getpass.getpass("Admin password (12–72 UTF-8 bytes): ")
    confirmation = getpass.getpass("Confirm admin password: ")
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        return 2

    try:
        profile = provision_admin(token, name, username, password)
    except (ValueError, PermissionError) as error:
        print(str(error), file=sys.stderr)
        return 2
    except Exception as error:
        print(f"Admin provisioning failed ({type(error).__name__}). Check database access and migrations.", file=sys.stderr)
        return 1

    print(f"Provisioned admin account for {profile['username']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
