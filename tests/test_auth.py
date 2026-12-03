import pytest
from app.core.exceptions import BizException
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.services.auth_service import AuthService
from app.services.session_service import SessionService


def test_password_hash_roundtrip():
    hashed = hash_password("secret123")

    assert verify_password("secret123", hashed)
    assert not verify_password("wrong", hashed)


def test_token_roundtrip():
    token = create_access_token(7, "alice")
    payload = decode_access_token(token)

    assert payload is not None
    assert payload["sub"] == "7"
    assert payload["username"] == "alice"


def test_invalid_token_returns_none():
    assert decode_access_token("not-a-valid-token") is None


async def test_register_and_login(db_session):
    service = AuthService(db_session)

    registered = await service.register("alice", "secret123")
    assert registered.user.username == "alice"
    assert registered.access_token

    with pytest.raises(BizException) as exc_info:
        await service.register("alice", "another123")
    assert exc_info.value.code == "USERNAME_TAKEN"

    logged_in = await service.login("alice", "secret123")
    assert logged_in.user.id == registered.user.id

    with pytest.raises(BizException) as exc_info:
        await service.login("alice", "wrong-password")
    assert exc_info.value.status_code == 401


async def test_sessions_isolated_by_user(db_session):
    auth = AuthService(db_session)
    alice = await auth.register("alice", "secret123")
    bob = await auth.register("bob", "secret123")

    sessions = SessionService(db_session)
    created = await sessions.create_session(alice.user.id, "alice 的会话")

    assert [item.id for item in await sessions.list_sessions(alice.user.id)] == [created.id]
    assert await sessions.list_sessions(bob.user.id) == []

    with pytest.raises(BizException):
        await sessions.list_messages(created.id, bob.user.id)
