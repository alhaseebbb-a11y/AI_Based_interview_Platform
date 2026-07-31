import pytest
from ai_interview_platform.infrastructure.security.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hashing_and_verification() -> None:
    password = "SuperSecretPassword123!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_token_creation_and_decoding() -> None:
    user_id = "11111111-1111-4111-8111-111111111111"
    email = "recruiter@example.com"
    role = "RECRUITER"
    name = "Test Recruiter"

    token = create_access_token(user_id, email, role, name)
    assert token is not None
    assert isinstance(token, str)

    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == user_id
    assert decoded["email"] == email
    assert decoded["role"] == role
    assert decoded["name"] == name


def test_invalid_jwt_token_decoding() -> None:
    invalid_token = "invalid.jwt.token"
    assert decode_access_token(invalid_token) is None
