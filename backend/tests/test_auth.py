from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuthSession, User
from app.security import verify_password


def register(client, email="first@example.com", password="Password123"):
    response = client.post("/api/auth/register", json={"name": "Михаил", "email": email, "password": password})
    assert response.status_code == 201, response.text
    return response.json()


def headers(data):
    return {"Authorization": "Bearer " + data["access_token"]}


def car_data(user_id):
    return {"user_id": user_id, "brand": "Toyota", "model": "Camry", "year": 2018, "body": "Седан"}


def test_registration_login_hash_and_me(client, database):
    data = register(client, " First@Example.com ", "  Password123  ")
    assert data["user"]["email"] == "first@example.com"
    assert "password" not in str(data)
    cookie = client.cookies.get("car_damage_refresh")
    with Session(database) as db:
        user = db.scalar(select(User))
        assert user.password_hash.startswith("$argon2id$")
        assert verify_password("  Password123  ", user.password_hash)
        session = db.scalar(select(AuthSession))
        assert session.token_hash != cookie
    assert client.get("/api/auth/me", headers=headers(data)).json()["id"] == data["user"]["id"]
    assert client.post("/api/auth/login", json={"email": "FIRST@example.com", "password": "  Password123  "}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "first@example.com", "password": "Password123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "missing@example.com", "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/register", json={"name": "Другой", "email": "first@example.com", "password": "Password123"}).status_code == 409


@pytest.mark.parametrize("change", [{"password": "short"}, {"password": "x" * 129}, {"name": "   "}, {"email": "invalid"}, {"role": "admin"}])
def test_invalid_registration(client, change):
    data = {"name": "Тест", "email": "test@example.com", "password": "Password123", **change}
    assert client.post("/api/auth/register", json=data).status_code == 422


@pytest.mark.parametrize("path", ["/api/auth/me", "/api/users", "/api/users/1", "/api/cars", "/api/cars/1", "/api/inspections", "/api/inspections/1"])
def test_private_routes_require_token(client, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_access_expiry_and_refresh(client):
    data = register(client)
    claims = jwt.decode(data["access_token"], settings.jwt_secret.get_secret_value(), algorithms=["HS256"])
    claims["exp"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    expired = jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + expired}).status_code == 401
    refreshed = client.post("/api/auth/refresh")
    assert refreshed.status_code == 200
    assert client.get("/api/auth/me", headers=headers(refreshed.json())).status_code == 200
    claims["exp"] = datetime.now(timezone.utc) + timedelta(minutes=5)
    claims["type"] = "refresh"
    wrong_type = jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + wrong_type}).status_code == 401
    forged = jwt.encode(claims, "another-secret-with-more-than-32-characters", algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + forged}).status_code == 401


def test_missing_invalid_expired_refresh(client, database):
    assert client.post("/api/auth/refresh").status_code == 401
    client.cookies.set("car_damage_refresh", "invalid", path="/api/auth")
    assert client.post("/api/auth/refresh").status_code == 401
    client.cookies.clear()
    register(client)
    with Session(database) as db:
        session = db.scalar(select(AuthSession))
        session.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
        db.commit()
    assert client.post("/api/auth/refresh").status_code == 401


def test_logout_revokes_only_current_session(client):
    first = register(client)
    first_cookie = client.cookies.get("car_damage_refresh")
    second = client.post("/api/auth/login", json={"email": "first@example.com", "password": "Password123"}).json()
    second_cookie = client.cookies.get("car_damage_refresh")
    assert client.post("/api/auth/logout").status_code == 204
    assert client.cookies.get("car_damage_refresh") is None
    assert client.get("/api/auth/me", headers=headers(second)).status_code == 401
    assert client.get("/api/auth/me", headers=headers(first)).status_code == 200
    client.cookies.set("car_damage_refresh", second_cookie, path="/api/auth")
    assert client.post("/api/auth/refresh").status_code == 401
    client.cookies.clear()
    client.cookies.set("car_damage_refresh", first_cookie, path="/api/auth")
    assert client.post("/api/auth/refresh").status_code == 200


def test_ownership_and_crud(client):
    first = register(client)
    first_headers = headers(first)
    car = client.post("/api/cars", json=car_data(first["user"]["id"]), headers=first_headers)
    assert car.status_code == 201
    car_id = car.json()["id"]
    payload = {"car_id": car_id, "photo_name": "car.jpg", "notes": "Осмотр"}
    inspection = client.post("/api/inspections", json=payload, headers=first_headers)
    assert inspection.status_code == 201
    inspection_id = inspection.json()["id"]
    second = register(client, "second@example.com")
    second_headers = headers(second)
    assert client.get("/api/cars", headers=second_headers).json() == []
    assert client.get("/api/inspections", headers=second_headers).json() == []
    assert len(client.get("/api/users", headers=second_headers).json()) == 1
    paths = [f"/api/cars/{car_id}", f"/api/inspections/{inspection_id}", f"/api/users/{first['user']['id']}"]
    bodies = [car_data(second["user"]["id"]), payload, {"name": "Чужой", "email": "other@example.com"}]
    for path, body in zip(paths, bodies):
        assert client.get(path, headers=second_headers).status_code == 403
        assert client.put(path, json=body, headers=second_headers).status_code == 403
        assert client.delete(path, headers=second_headers).status_code == 403
    assert client.post("/api/cars", json=car_data(first["user"]["id"]), headers=second_headers).status_code == 403
    assert client.post("/api/inspections", json=payload, headers=second_headers).status_code == 403
    assert client.put(f"/api/cars/{car_id}", json=car_data(second["user"]["id"]), headers=first_headers).status_code == 403
    other_car = client.post("/api/cars", json=car_data(second["user"]["id"]), headers=second_headers).json()
    assert client.put(f"/api/inspections/{inspection_id}", json={**payload, "car_id": other_car["id"]}, headers=first_headers).status_code == 403
    assert client.get(f"/api/cars?user_id={first['user']['id']}", headers=second_headers).status_code == 403
    assert client.get(f"/api/inspections?car_id={car_id}", headers=second_headers).status_code == 403
    assert client.put(f"/api/inspections/{inspection_id}", json={**payload, "notes": "Обновлено"}, headers=first_headers).json()["notes"] == "Обновлено"
    assert client.delete(f"/api/cars/{car_id}", headers=first_headers).status_code == 204
    assert client.get(f"/api/inspections/{inspection_id}", headers=first_headers).status_code == 404
    assert client.delete(f"/api/users/{first['user']['id']}", headers=first_headers).status_code == 204
    assert client.get("/api/auth/me", headers=first_headers).status_code == 401


def test_cookie_settings_and_public_docs(client):
    response = client.post("/api/auth/register", json={"name": "Тест", "email": "test@example.com", "password": "Password123"})
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie and "Path=/api/auth" in cookie
    assert "Max-Age=" in cookie
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/docs").status_code == 200
