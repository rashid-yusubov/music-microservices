from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt
from fastapi.testclient import TestClient
import pytest

from conftest import SECRET
from subscription_service.config import Settings
from subscription_service.main import create_app


def make_user_token(user_id: UUID) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=30)},
        SECRET,
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}


def make_service_token(service_name: str = "playback-service") -> dict[str, str]:
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": service_name, "role": "service", "iat": now, "exp": now + timedelta(minutes=10)},
        SECRET,
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def subscription_component(tmp_path):
    """
    Фикстура для компонентного тестирования микросервиса Subscription Service.
    Поднимает изолированный экземпляр компонента с независимой БД SQLite.
    """
    settings = Settings(
        database_path=str(tmp_path / "subscription_component.sqlite"),
        jwt_secret_key=SECRET,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        yield client


# ---------------------------------------------------------------------------
# Сценарий 1: Сквозной жизненный цикл подписки и контракт со сторонним сервисом
# ---------------------------------------------------------------------------

def test_component_subscription_full_lifecycle_and_playback_contract(subscription_component):
    """
    Компонентный сценарий:
    1. Исходная проверка статуса нового пользователя без подписки (isActive = False).
    2. Оформление пользователем подписки через API (POST /subscriptions).
    3. Проверка профиля текущей подписки (GET /subscriptions/my).
    4. Запрос сервиса плеера со служебным токеном (/status) -> isActive = True.
    5. Продление подписки пользователем (POST /subscriptions/{id}/renew).
    6. Отмена подписки пользователем (POST /subscriptions/cancel).
    7. Контрольная проверка статуса плеером -> isActive = False.
    """
    client = subscription_component
    test_user = uuid4()
    user_auth = make_user_token(test_user)
    service_auth = make_service_token("playback-service")

    # 1. Запрос статуса плеером до оформления (пользователь без подписки)
    init_status = client.get(
        "/api/v1/subscriptions/status",
        params={"userId": str(test_user)},
        headers=service_auth,
    )
    assert init_status.status_code == 200
    assert init_status.json()["isActive"] is False
    assert init_status.json()["status"] == "inactive"
    assert init_status.json()["expiresAt"] is None

    # 2. Оформление подписки Premium на 30 дней
    create_sub = client.post(
        "/api/v1/subscriptions",
        json={"plan": "premium", "durationDays": 30},
        headers=user_auth,
    )
    assert create_sub.status_code == 201
    sub_data = create_sub.json()
    sub_id = sub_data["id"]
    assert sub_data["userId"] == str(test_user)
    assert sub_data["plan"] == "premium"
    assert sub_data["isActive"] is True

    # 3. Проверка текущей подписки через /my
    my_resp = client.get("/api/v1/subscriptions/my", headers=user_auth)
    assert my_resp.status_code == 200
    assert my_resp.json()["id"] == sub_id
    assert my_resp.json()["status"] == "active"

    # 4. Проверка статуса со стороны сервиса Playback со служебным токеном
    active_status = client.get(
        "/api/v1/subscriptions/status",
        params={"userId": str(test_user)},
        headers=service_auth,
    )
    assert active_status.status_code == 200
    assert active_status.json()["isActive"] is True
    assert active_status.json()["status"] == "active"
    assert active_status.json()["expiresAt"] is not None

    # 5. Продление подписки пользователем (renew)
    renew_resp = client.post(f"/api/v1/subscriptions/{sub_id}/renew", headers=user_auth)
    assert renew_resp.status_code == 200
    assert renew_resp.json()["status"] == "active"

    # 6. Отмена подписки пользователем
    cancel_resp = client.post("/api/v1/subscriptions/cancel", headers=user_auth)
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    # 7. Контрольная проверка статуса плеером (после отмены)
    final_status = client.get(
        "/api/v1/subscriptions/status",
        params={"userId": str(test_user)},
        headers=service_auth,
    )
    assert final_status.status_code == 200
    assert final_status.json()["isActive"] is False


# ---------------------------------------------------------------------------
# Сценарий 2: Многопользовательское разграничение прав на управление подписками
# ---------------------------------------------------------------------------

def test_component_subscription_multi_user_access_control(subscription_component):
    """
    Компонентный сценарий изоляции прав:
    - User A создает подписку.
    - User B пытается продлить чужую подписку по ее ID -> 403 Forbidden.
    - User B пытается отменить чужую подписку по ее ID -> 403 Forbidden.
    - User A успешно выполняет продление и завершение.
    """
    client = subscription_component
    user_a = uuid4()
    user_b = uuid4()
    auth_a = make_user_token(user_a)
    auth_b = make_user_token(user_b)

    # 1. Владелец создает подписку
    sub_resp = client.post(
        "/api/v1/subscriptions",
        json={"plan": "premium", "durationDays": 30},
        headers=auth_a,
    )
    assert sub_resp.status_code == 201
    sub_id = sub_resp.json()["id"]

    # 2. Чужой пользователь пытается продлить
    renew_stranger = client.post(
        f"/api/v1/subscriptions/{sub_id}/renew",
        headers=auth_b,
    )
    assert renew_stranger.status_code == 403

    # 3. Чужой пользователь пытается отменить
    cancel_stranger = client.post(
        f"/api/v1/subscriptions/{sub_id}/cancel",
        headers=auth_b,
    )
    assert cancel_stranger.status_code == 403

    # 4. Владелец успешно продлевает свою подписку
    renew_owner = client.post(
        f"/api/v1/subscriptions/{sub_id}/renew",
        headers=auth_a,
    )
    assert renew_owner.status_code == 200
    assert renew_owner.json()["status"] == "active"


# ---------------------------------------------------------------------------
# Сценарий 3: Валидация входных данных, авторизация и сценарии ошибок
# ---------------------------------------------------------------------------

def test_component_subscription_validation_and_errors(subscription_component):
    """
    Компонентный сценарий проверки валидации и HTTP кодов ошибок:
    - Невалидный UUID в query-параметрах -> 400 Bad Request.
    - Доступ к защищенным методам без Bearer JWT -> 401 Unauthorized.
    - Отмена несуществующей/уже отмененной подписки -> 404 Not Found.
    """
    client = subscription_component
    fresh_user = uuid4()
    auth = make_user_token(fresh_user)

    # 1. Невалидный UUID пользователя в /status
    bad_uuid_resp = client.get("/api/v1/subscriptions/status?userId=not-a-valid-uuid")
    assert bad_uuid_resp.status_code == 400

    # 2. Неавторизованный запрос к /my и /cancel
    unauth_my = client.get("/api/v1/subscriptions/my")
    assert unauth_my.status_code == 401

    unauth_cancel = client.post("/api/v1/subscriptions/cancel")
    assert unauth_cancel.status_code == 401

    # 3. Попытка отмены, когда активной подписки нет
    not_found_cancel = client.post("/api/v1/subscriptions/cancel", headers=auth)
    assert not_found_cancel.status_code == 404
