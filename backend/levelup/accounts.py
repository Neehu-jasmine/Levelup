"""Signing in. Everyone starts as a guest; a login name and password let them play elsewhere too."""

import hashlib
import hmac
import secrets
from uuid import UUID

from psycopg import Connection, errors
from pydantic import BaseModel, ConfigDict, Field, field_validator

FAILURES_ALLOWED = 8
FAILURE_MINUTES = 15
SCRYPT = {"n": 2**14, "r": 8, "p": 1}


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def simple_name(cls, name: str) -> str:
        name = name.strip().lower()
        if not all(c.isascii() and (c.isalnum() or c in "._-") for c in name):
            raise ValueError("Use English letters, numbers, dots, dashes or underscores.")
        return name


class TooManyTries(Exception):
    pass


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def open_session(connection: Connection, player_id: UUID) -> str:
    token = secrets.token_urlsafe(32)
    connection.execute(
        "insert into sessions (token_hash, player_id) values (%s, %s)",
        [hash_token(token), player_id],
    )
    return token


def close_session(connection: Connection, token: str) -> None:
    connection.execute("delete from sessions where token_hash = %s", [hash_token(token)])


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    return f"{salt.hex()}:{hashlib.scrypt(password.encode(), salt=salt, **SCRYPT).hex()}"


NOBODY = hash_password(secrets.token_urlsafe())


def login_name(connection: Connection, player_id: UUID) -> str | None:
    row = connection.execute("select name from logins where player_id = %s", [player_id]).fetchone()
    return row and row["name"]


def save_login(connection: Connection, player_id: UUID, login: Login) -> bool:
    """False if somebody else has the name."""
    try:
        with connection.transaction():
            connection.execute(
                "insert into logins values (%s, %s, %s) on conflict (player_id) "
                "do update set name = excluded.name, password_hash = excluded.password_hash",
                [player_id, login.name, hash_password(login.password)],
            )
    except errors.UniqueViolation:
        return False
    return True


def sign_in(connection: Connection, login: Login) -> str | None:
    """A new session token, or None. Always does the slow check, so names cannot be guessed."""
    failures = connection.execute(
        "select count(*) as n from login_failures "
        "where name = %s and at > now() - make_interval(mins => %s)",
        [login.name, FAILURE_MINUTES],
    ).fetchone()["n"]
    if failures >= FAILURES_ALLOWED:
        raise TooManyTries
    row = connection.execute("select * from logins where name = %s", [login.name]).fetchone()
    kept = row["password_hash"] if row else NOBODY
    given = hash_password(login.password, bytes.fromhex(kept.split(":")[0]))
    if row is None or not hmac.compare_digest(kept, given):
        connection.execute("insert into login_failures (name) values (%s)", [login.name])
        return None
    connection.execute("delete from login_failures where name = %s", [login.name])
    return open_session(connection, row["player_id"])
