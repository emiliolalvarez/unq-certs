from __future__ import annotations

import argparse
import getpass

from passlib.context import CryptContext

from .config import AuthSettings
from .db import get_conn, init_db
from .repository import UserRepository

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create initial admin user for unq-cert microsite auth")
    parser.add_argument("--username", required=True, help="Admin username")
    parser.add_argument("--password", help="Admin password (if omitted, prompted securely)")
    return parser.parse_args()


def _read_password(from_arg: str | None) -> str:
    if from_arg:
        return from_arg

    password = getpass.getpass("Admin password: ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        raise ValueError("Password confirmation does not match")
    return password


def main() -> int:
    args = _parse_args()

    username = args.username.strip()
    if not username:
        print("Error: username cannot be empty")
        return 1

    try:
        password = _read_password(args.password)
    except ValueError as exc:
        print(f"Error: {exc}")
        return 1

    if len(password) < 8:
        print("Error: password must be at least 8 characters")
        return 1

    settings = AuthSettings()
    init_db(
        host=settings.mysql_host,
        port=settings.mysql_port,
        db=settings.mysql_db,
        user=settings.mysql_user,
        password=settings.mysql_password,
    )

    repo = UserRepository(conn_factory=get_conn)
    existing = repo.find_by_username(username)
    if existing is not None:
        role = "admin" if existing.is_admin else "regular"
        print(f"User '{username}' already exists ({role}). No changes made.")
        return 0

    user = repo.create(username=username, password_hash=pwd_context.hash(password), is_admin=True)
    print(f"Created initial admin user '{user.username}' (id={user.id}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
