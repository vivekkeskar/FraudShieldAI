import re
from getpass import getpass

from backend.database.user_repository import (
    create_user,
    get_user_by_email
)

from backend.services.auth_service import hash_password


def main():
    print("FraudShield - Administrator Setup\n")

    name = input("Full name: ").strip()
    email = input("Email address: ").strip().lower()

    if not name or len(name) > 100:
        raise SystemExit("Invalid full name.")

    if len(email) > 255 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        raise SystemExit("Invalid email address.")

    if get_user_by_email(email):
        raise SystemExit("Email already registered.")

    password = getpass("Password (minimum 12 characters): ")
    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    user_id = create_user(
        full_name=name,
        email=email,
        password_hash=hash_password(password),
        role="Admin"
    )

    print("\nAdministrator account created successfully.")
    print("User ID:", user_id)
    print("Email:", email)
    print("Role: Admin")


if __name__ == "__main__":
    main()
