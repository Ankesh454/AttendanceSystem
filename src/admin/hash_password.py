"""Print a bcrypt hash for ADMIN_PASSWORD_HASH without storing a plaintext password."""
import getpass
import sys

from src.admin.service import _hash_password


def main():
    password = getpass.getpass("Admin password (12–72 UTF-8 bytes): ")
    confirmation = getpass.getpass("Confirm admin password: ")
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        return 2
    try:
        print(_hash_password(password))
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
