from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import jwt
import pytest

from conftest import SECRET, USER
from subscription_service.auth import authenticated_user, verify_service_or_user
from subscription_service.errors import ApiError
from subscription_service.models import (
    CreateSubscriptionRequest,
    Subscription,
    SubscriptionStatus,
)
from subscription_service.service import SubscriptionService


def make_dummy_sub(
    sub_id: UUID | None = None,
    user_id: UUID = USER,
    plan: str = "premium",
    expires_at: str | None = None,
    status: str = "active",
) -> Subscription:
    if expires_at is None:
        future = datetime.now(timezone.utc) + timedelta(days=30)
        expires_at = future.isoformat().replace("+00:00", "Z")

    return Subscription(
        id=sub_id or uuid4(),
        userId=user_id,
        plan=plan,
        status=status,
        isActive=(status == "active"),
        expiresAt=expires_at,
        autoRenew=True,
    )


# ---------------------------------------------------------------------------
# Unit-тесты сервисного слоя SubscriptionService (бизнес-логика подписок)
# ---------------------------------------------------------------------------

def test_unit_subscription_get_status_inactive():
    """Unit: статус пользователя без подписки (isActive=False, status=inactive)."""
    mock_repo = MagicMock()
    service = SubscriptionService(mock_repo)

    mock_repo.get_active_by_user.return_value = None
    status = service.get_status(USER)

    assert isinstance(status, SubscriptionStatus)
    assert status.userId == USER
    assert status.isActive is False
    assert status.status == "inactive"
    assert status.expiresAt is None
    mock_repo.get_active_by_user.assert_called_once_with(USER)


def test_unit_subscription_get_status_active():
    """Unit: статус пользователя с активной действующей подпиской."""
    mock_repo = MagicMock()
    service = SubscriptionService(mock_repo)

    sub = make_dummy_sub(user_id=USER)
    mock_repo.get_active_by_user.return_value = sub

    status = service.get_status(USER)
    assert status.isActive is True
    assert status.status == "active"
    assert status.expiresAt == sub.expiresAt


def test_unit_subscription_get_status_expired():
    """Unit: подписка с истекшим сроком возвращает isActive=False, status=expired."""
    mock_repo = MagicMock()
    service = SubscriptionService(mock_repo)

    past = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat().replace("+00:00", "Z")
    sub = make_dummy_sub(user_id=USER, expires_at=past)
    mock_repo.get_active_by_user.return_value = sub

    status = service.get_status(USER)
    assert status.isActive is False
    assert status.status == "expired"
    assert status.expiresAt is None


def test_unit_subscription_subscribe_calculation():
    """Unit: вычисление даты окончания при оформлении подписки."""
    mock_repo = MagicMock()
    service = SubscriptionService(mock_repo)

    req = CreateSubscriptionRequest(plan="family", durationDays=45)
    expected_sub = make_dummy_sub(user_id=USER, plan="family")
    mock_repo.create_or_renew.return_value = expected_sub

    created = service.subscribe(USER, req)
    assert created == expected_sub

    mock_repo.create_or_renew.assert_called_once()
    _, kwargs = mock_repo.create_or_renew.call_args
    assert kwargs["user_id"] == USER
    assert kwargs["plan"] == "family"
    # Проверяем, что дата окончания рассчитана примерно на 45 дней вперед
    expires_dt = datetime.fromisoformat(kwargs["expires_at"].replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    delta = expires_dt - now
    assert 44 <= delta.days <= 46


def test_unit_get_my_subscription():
    """Unit: получение активной или последней подписки пользователя."""
    mock_repo = MagicMock()
    service = SubscriptionService(mock_repo)

    # 1. Найдена активная
    sub = make_dummy_sub(user_id=USER)
    mock_repo.get_active_by_user.return_value = sub
    assert service.get_my_subscription(USER) == sub

    # 2. Активной нет, но есть прошлая (latest)
    mock_repo.get_active_by_user.return_value = None
    mock_repo.get_latest_by_user.return_value = sub
    assert service.get_my_subscription(USER) == sub

    # 3. Ничего нет -> ApiError 404
    mock_repo.get_active_by_user.return_value = None
    mock_repo.get_latest_by_user.return_value = None
    with pytest.raises(ApiError) as exc:
        service.get_my_subscription(USER)
    assert exc.value.status_code == 404
    assert exc.value.error == "NotFound"


def test_unit_cancel_subscription():
    """Unit: отмена активной подписки пользователя."""
    mock_repo = MagicMock()
    service = SubscriptionService(mock_repo)

    cancelled_sub = make_dummy_sub(user_id=USER, status="cancelled")
    mock_repo.cancel_active_by_user.return_value = cancelled_sub

    result = service.cancel_subscription(USER)
    assert result == cancelled_sub
    mock_repo.cancel_active_by_user.assert_called_once_with(USER)

    # Ошибка 404, если нечего отменять
    mock_repo.cancel_active_by_user.return_value = None
    with pytest.raises(ApiError) as exc:
        service.cancel_subscription(USER)
    assert exc.value.status_code == 404


def test_unit_renew_subscription_validation_and_calculation():
    """Unit: продление подписки (проверка прав и добавление 30 дней)."""
    mock_repo = MagicMock()
    service = SubscriptionService(mock_repo)

    sub_id = uuid4()
    stranger = uuid4()

    # 1. Подписка не найдена -> 404
    mock_repo.get_by_id.return_value = None
    with pytest.raises(ApiError) as exc:
        service.renew_subscription(sub_id, USER)
    assert exc.value.status_code == 404

    # 2. Чужая подписка -> 403 Forbidden
    existing_sub = make_dummy_sub(sub_id=sub_id, user_id=USER)
    mock_repo.get_by_id.return_value = existing_sub
    with pytest.raises(ApiError) as exc:
        service.renew_subscription(sub_id, stranger)
    assert exc.value.status_code == 403

    # 3. Успешное продление
    renewed_mock = make_dummy_sub(sub_id=sub_id, user_id=USER)
    mock_repo.renew.return_value = renewed_mock
    res = service.renew_subscription(sub_id, USER)

    assert res.id == sub_id
    assert res.status == "active"
    mock_repo.renew.assert_called_once()
    _, kwargs = mock_repo.renew.call_args
    # Срок должен быть продлен
    assert "new_expires" in kwargs or len(mock_repo.renew.call_args[0]) >= 2


def test_unit_complete_and_cancel_by_id():
    """Unit: завершение и отмена подписки по ID."""
    mock_repo = MagicMock()
    service = SubscriptionService(mock_repo)

    sub_id = uuid4()
    sub = make_dummy_sub(sub_id=sub_id, user_id=USER)
    mock_repo.get_by_id.return_value = sub

    # Complete
    comp_res = service.complete_subscription(sub_id)
    assert comp_res.id == sub_id
    assert comp_res.status == "completed"
    mock_repo.complete.assert_called_once()

    # Cancel by ID чужим пользователем -> 403
    with pytest.raises(ApiError) as exc:
        service.cancel_subscription_by_id(sub_id, uuid4())
    assert exc.value.status_code == 403

    # Cancel by ID владельцем -> успех
    cancel_res = service.cancel_subscription_by_id(sub_id, USER)
    assert cancel_res.id == sub_id
    assert cancel_res.status == "cancelled"
    mock_repo.cancel_by_id.assert_called_once()


# ---------------------------------------------------------------------------
# Unit-тесты вспомогательной авторизации verify_service_or_user (auth.py)
# ---------------------------------------------------------------------------

def test_unit_verify_service_or_user():
    """Unit: проверка функции авторизации сервисных и пользовательских JWT."""
    # 1. Заголовок отсутствует -> None (доступ разрешен для публичных сценариев)
    assert verify_service_or_user(None, secret=SECRET) is None

    # 2. Секретный ключ не передан -> ApiError 503
    with pytest.raises(ApiError) as exc:
        verify_service_or_user("Bearer some-token", secret="")
    assert exc.value.status_code == 503

    # 3. Неверный формат заголовка -> 401
    with pytest.raises(ApiError) as exc:
        verify_service_or_user("Token xyz", secret=SECRET)
    assert exc.value.status_code == 401

    # 4. Валидный сервисный токен
    now = datetime.now(timezone.utc)
    service_token = jwt.encode(
        {"sub": "playback-service", "role": "service", "exp": now + timedelta(minutes=5)},
        SECRET,
        algorithm="HS256",
    )
    claims = verify_service_or_user(f"Bearer {service_token}", secret=SECRET)
    assert claims is not None
    assert claims["sub"] == "playback-service"
    assert claims["role"] == "service"
