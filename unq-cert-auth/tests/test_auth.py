from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import status
from fastapi.testclient import TestClient

from .conftest import FakeCursor, set_logged_in_user, set_no_user, set_users

# ── JWT unit tests ─────────────────────────────────────────────────────────


class TestToken:
    def test_issue_and_decode_roundtrip(self, app):
        from unq_cert_auth.main import AuthUser, decode_token, issue_token

        user = AuthUser(id=1, username="admin", is_admin=True)
        token = issue_token("my-secret", user)
        decoded = decode_token("my-secret", token)

        assert decoded.id == 1
        assert decoded.username == "admin"
        assert decoded.is_admin is True

    def test_decode_invalid_token_raises(self, app):
        from unq_cert_auth.main import decode_token
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc:
            decode_token("my-secret", "garbage-token")
        assert exc.value.status_code == 401

    def test_decode_expired_token_raises(self, app):
        from unq_cert_auth.main import decode_token
        from fastapi import HTTPException

        payload = {
            "sub": "1",
            "username": "admin",
            "is_admin": True,
            "iat": int((datetime.now(UTC) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, "my-secret", algorithm="HS256")

        with pytest.raises(HTTPException) as exc:
            decode_token("my-secret", token)
        assert exc.value.status_code == 401

    def test_decode_missing_fields_raises(self, app):
        from unq_cert_auth.main import decode_token
        from fastapi import HTTPException

        payload = {"sub": "1"}  # missing username
        token = jwt.encode(payload, "my-secret", algorithm="HS256")

        with pytest.raises(HTTPException) as exc:
            decode_token("my-secret", token)
        assert exc.value.status_code == 401


# ── Auth guard unit tests ───────────────────────────────────────────────────


class TestAuthGuards:
    def test_require_auth_no_cookie_raises(self, app):
        from unittest.mock import MagicMock
        from unq_cert_auth.main import require_auth
        from fastapi import HTTPException

        req = MagicMock()
        with pytest.raises(HTTPException) as exc:
            require_auth(req, None)
        assert exc.value.status_code == 401

    def test_require_admin_nonadmin_raises(self, app):
        from unittest.mock import MagicMock
        from unq_cert_auth.main import require_admin, AuthUser
        from fastapi import HTTPException

        req = MagicMock()
        req.app.state.settings.auth_secret = "test-secret"
        token = _make_token("test-secret", is_admin=False)

        with pytest.raises(HTTPException) as exc:
            require_admin(req, token)
        assert exc.value.status_code == 403

    def test_require_admin_admin_ok(self, app):
        from unittest.mock import MagicMock
        from unq_cert_auth.main import require_admin, AuthUser

        req = MagicMock()
        req.app.state.settings.auth_secret = "test-secret"
        token = _make_token("test-secret", is_admin=True)

        user = require_admin(req, token)
        assert user.is_admin is True


def _make_token(secret: str, is_admin: bool = True, user_id: int = 1) -> str:
    from unq_cert_auth.main import AuthUser, issue_token

    username = {1: "admin", 2: "alice"}.get(user_id, f"user{user_id}")
    return issue_token(secret, AuthUser(id=user_id, username=username, is_admin=is_admin))


# ── API endpoint tests ──────────────────────────────────────────────────────


class TestHealth:
    def test_health(self, client: TestClient) -> None:
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


class TestLogin:
    def test_login_success(self, client: TestClient) -> None:
        set_logged_in_user(username="admin", password="secret", is_admin=True)
        resp = client.post("/v1/auth/login", json={"username": "admin", "password": "secret"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["ok"] is True
        assert data["user"]["username"] == "admin"
        assert data["user"]["is_admin"] is True
        assert "unq_session" in resp.cookies

    def test_login_wrong_password(self, client: TestClient) -> None:
        set_logged_in_user(username="admin", password="secret", is_admin=True)
        resp = client.post("/v1/auth/login", json={"username": "admin", "password": "wrong"})
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client: TestClient) -> None:
        set_no_user()
        resp = client.post("/v1/auth/login", json={"username": "ghost", "password": "secret"})
        assert resp.status_code == 401

    def test_login_empty_username(self, client: TestClient) -> None:
        resp = client.post("/v1/auth/login", json={"username": "", "password": "secret"})
        assert resp.status_code == 422


class TestLogout:
    def test_logout_clears_cookie(self, client: TestClient) -> None:
        resp = client.post("/v1/auth/logout")
        assert resp.status_code == 200
        # Cookie should be set with max_age=0 or empty value
        set_cookie = resp.headers.get("set-cookie", "")
        assert "unq_session=" in set_cookie
        # Quick sanity: logout does not crash
        assert resp.json() == {"ok": True}


class TestMe:
    def test_me_authenticated(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        token = _make_token("test-secret")
        resp = client.get("/v1/auth/me", cookies={"unq_session": token})
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == "admin"
        assert data["is_admin"] is True
        assert data["id"] == 1

    def test_me_unauthenticated(self, client: TestClient) -> None:
        resp = client.get("/v1/auth/me")
        assert resp.status_code == 401

    def test_me_user_not_found(self, client: TestClient) -> None:
        """Token valid but user row gone from DB."""
        set_no_user()
        token = _make_token("test-secret")
        resp = client.get("/v1/auth/me", cookies={"unq_session": token})
        assert resp.status_code == 401


class TestListUsers:
    def test_list_users_as_admin(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        set_users([
            {"id": 1, "username": "admin", "password_hash": "x", "is_admin": True, "created_at": "2026-01-01 12:00:00"},
            {"id": 2, "username": "alice", "password_hash": "x", "is_admin": False, "created_at": "2026-01-02 12:00:00"},
        ])
        token = _make_token("test-secret")
        resp = client.get("/v1/auth/users", cookies={"unq_session": token})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        assert data[0]["username"] == "admin"
        assert data[1]["username"] == "alice"

    def test_list_users_as_nonadmin(self, client: TestClient) -> None:
        set_logged_in_user(id=2, username="alice", is_admin=False)
        token = _make_token("test-secret", is_admin=False)
        resp = client.get("/v1/auth/users", cookies={"unq_session": token})
        assert resp.status_code == 403


class TestCreateUser:
    def test_create_first_user_is_admin_without_auth(self, client: TestClient) -> None:
        set_no_user()
        FakeCursor.lastrowid_value = 1
        # Queue: find_by_username → None (no duplicate), find_by_id → row (post-INSERT)
        from .conftest import make_user_row
        FakeCursor.fetchone_results = [
            None,
            make_user_row(id=1, username="first", password="secret123", is_admin=True),
        ]
        resp = client.post("/v1/auth/users", json={"username": "first", "password": "secret123"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "first"
        assert data["is_admin"] is True  # first user is always admin

    def test_create_second_user_requires_admin(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        set_users([{"id": 1, "username": "admin", "password_hash": "x", "is_admin": True, "created_at": "2026-01-01 12:00:00"}])
        # No cookie → should fail because users exist
        resp = client.post("/v1/auth/users", json={"username": "bob", "password": "secret123"})
        assert resp.status_code == 401

    def test_create_user_as_admin(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        set_users([
            {"id": 1, "username": "admin", "password_hash": "x", "is_admin": True, "created_at": "2026-01-01 12:00:00"},
            # create will see existing users, then try find_by_username → None
        ])
        # Queue: find_by_username → None (no duplicate), find_by_id → row (post-INSERT)
        from .conftest import make_user_row
        FakeCursor.fetchone_results = [
            None,
            make_user_row(id=2, username="bob", password="secret123", is_admin=False),
        ]
        FakeCursor.lastrowid_value = 2

        token = _make_token("test-secret")
        resp = client.post(
            "/v1/auth/users",
            json={"username": "bob", "password": "secret123", "is_admin": False},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "bob"

    def test_create_user_duplicate_username(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        set_users([
            {"id": 1, "username": "admin", "password_hash": "x", "is_admin": True, "created_at": "2026-01-01 12:00:00"},
            # find_by_username will find existing user → duplicate
            {"id": 1, "username": "admin", "password_hash": "x", "is_admin": True, "created_at": "2026-01-01 12:00:00"},
        ])

        token = _make_token("test-secret")
        resp = client.post(
            "/v1/auth/users",
            json={"username": "admin", "password": "secret123"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 409
        assert "already exists" in resp.json()["detail"]

    def test_create_user_short_password(self, client: TestClient) -> None:
        set_no_user()
        resp = client.post("/v1/auth/users", json={"username": "test", "password": "short"})
        assert resp.status_code == 422


class TestDeleteUser:
    def test_delete_user_as_admin(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        set_users([{"id": 1, "username": "admin", "password_hash": "x", "is_admin": True, "created_at": "2026-01-01 12:00:00"}])
        FakeCursor.fetchone_result = None  # after delete, find_by_id returns nothing
        FakeCursor.rows_affected = 1  # delete succeeds

        token = _make_token("test-secret")
        resp = client.delete("/v1/auth/users/2", cookies={"unq_session": token})
        assert resp.status_code == 204

    def test_delete_self_returns_400(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        token = _make_token("test-secret")
        resp = client.delete("/v1/auth/users/1", cookies={"unq_session": token})
        assert resp.status_code == 400
        assert "Cannot delete current user" in resp.json()["detail"]

    def test_delete_nonexistent_user(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        set_users([{"id": 1, "username": "admin", "password_hash": "x", "is_admin": True, "created_at": "2026-01-01 12:00:00"}])
        FakeCursor.rows_affected = 0  # delete affects 0 rows

        token = _make_token("test-secret")
        resp = client.delete("/v1/auth/users/999", cookies={"unq_session": token})
        assert resp.status_code == 404


class TestUpdatePassword:
    def test_update_own_password(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        FakeCursor.rows_affected = 1

        token = _make_token("test-secret")
        resp = client.patch(
            "/v1/auth/users/1/password",
            json={"password": "new-secret-123"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 204

    def test_update_own_password_same_value(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", password="secret1234", is_admin=True)

        token = _make_token("test-secret")
        resp = client.patch(
            "/v1/auth/users/1/password",
            json={"password": "secret1234"},  # same as current (8+ chars for pydantic)
            cookies={"unq_session": token},
        )
        assert resp.status_code == 400
        assert "different" in resp.json()["detail"].lower()

    def test_admin_updates_other_password(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        # find_by_id for target user (id=2)
        from .conftest import make_user_row
        FakeCursor.fetchone_result = make_user_row(id=2, username="alice", password="alice-pw", is_admin=False)
        FakeCursor.rows_affected = 1

        token = _make_token("test-secret")
        resp = client.patch(
            "/v1/auth/users/2/password",
            json={"password": "new-pw-123"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 204

    def test_nonadmin_updates_other_password(self, client: TestClient) -> None:
        set_logged_in_user(id=2, username="alice", is_admin=False)
        token = _make_token("test-secret", is_admin=False, user_id=2)
        resp = client.patch(
            "/v1/auth/users/1/password",
            json={"password": "new-pw-123"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 403

    def test_update_password_user_not_found(self, client: TestClient) -> None:
        set_logged_in_user(id=1, username="admin", is_admin=True)
        set_no_user()  # find_by_id returns None

        token = _make_token("test-secret")
        resp = client.patch(
            "/v1/auth/users/999/password",
            json={"password": "new-pw-123"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 404


class TestEmailSettings:
    def test_get_requires_auth(self, client: TestClient) -> None:
        resp = client.get("/v1/auth/settings/email")
        assert resp.status_code == 401

    def test_get_requires_admin(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=False, user_id=2)
        resp = client.get("/v1/auth/settings/email", cookies={"unq_session": token})
        assert resp.status_code == 403

    def test_get_no_row_returns_defaults(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.get("/v1/auth/settings/email", cookies={"unq_session": token})
        assert resp.status_code == 200
        assert resp.json() == {"smtp_user": None, "smtp_password_set": False}

    def test_get_existing_row(self, client: TestClient) -> None:
        FakeCursor.fetchone_result = {
            "smtp_user": "matias.tixeira@unq.edu.ar",
            "smtp_password_encrypted": "encrypted-token",
        }
        token = _make_token("test-secret", is_admin=True)
        resp = client.get("/v1/auth/settings/email", cookies={"unq_session": token})
        assert resp.status_code == 200
        assert resp.json() == {"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password_set": True}

    def test_put_requires_admin(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=False, user_id=2)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password": "secret-pw"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 403

    def test_put_first_save_with_password_succeeds(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password": "secret-pw"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 200
        assert resp.json() == {"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password_set": True}

    def test_put_first_save_without_password_returns_422(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password": ""},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 422

    def test_put_invalid_email_returns_422(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "not-an-email", "smtp_password": "secret-pw"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 422

    def test_put_empty_password_keeps_existing_encrypted_password(self, client: TestClient) -> None:
        FakeCursor.fetchone_result = {
            "smtp_user": "old-user@unq.edu.ar",
            "smtp_password_encrypted": "existing-token",
        }
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "new-user@unq.edu.ar", "smtp_password": ""},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 200
        assert resp.json() == {"smtp_user": "new-user@unq.edu.ar", "smtp_password_set": True}
