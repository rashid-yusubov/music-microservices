from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import httpx
import jwt
import pytest

from conftest import SECRET, TRACK, USER
from playlists_service.auth import authenticated_user
from playlists_service.config import Settings
from playlists_service.errors import ApiError
from playlists_service.integrations import CatalogGateway
from playlists_service.models import (
    Playlist,
    PlaylistCreate,
    TrackInfo,
)
from playlists_service.service import PlaylistService


def make_dummy_playlist(
    playlist_id: UUID | None = None,
    owner_id: UUID = USER,
    track_ids: list[UUID] | None = None,
    is_pinned: bool = False,
) -> Playlist:
    return Playlist(
        id=playlist_id or uuid4(),
        name="Test Playlist",
        ownerId=owner_id,
        description="A unit test playlist",
        trackIds=track_ids or [TRACK],
        coverUrl="https://example.com/cover.jpg",
        isPinned=is_pinned,
        createdAt=datetime.now(timezone.utc).isoformat(),
    )


# ---------------------------------------------------------------------------
# Unit-тесты сервисного слоя PlaylistService (бизнес-логика в изоляции)
# ---------------------------------------------------------------------------

def test_unit_get_playlist_success():
    """Unit: успешное получение плейлиста из репозитория."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    expected = make_dummy_playlist()
    mock_repo.get_playlist.return_value = expected

    result = service.get_playlist(expected.id)
    assert result == expected
    mock_repo.get_playlist.assert_called_once_with(expected.id)


def test_unit_get_playlist_not_found():
    """Unit: исключение ApiError 404, если плейлист не найден."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    mock_repo.get_playlist.return_value = None
    target_id = uuid4()

    with pytest.raises(ApiError) as exc_info:
        service.get_playlist(target_id)
    assert exc_info.value.status_code == 404
    assert exc_info.value.error == "NotFound"


def test_unit_create_playlist():
    """Unit: создание плейлиста с генерацией ID и времени создания."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    req = PlaylistCreate(name="My Rock", description="Best rock tracks", coverUrl="http://img.jpg")
    created_mock = make_dummy_playlist(owner_id=USER)
    mock_repo.create_playlist.return_value = created_mock

    result = service.create_playlist(req, owner_id=USER)
    assert result == created_mock
    mock_repo.create_playlist.assert_called_once()
    _, kwargs = mock_repo.create_playlist.call_args
    assert kwargs["name"] == "My Rock"
    assert kwargs["owner_id"] == USER
    assert kwargs["description"] == "Best rock tracks"
    assert kwargs["cover_url"] == "http://img.jpg"
    assert "created_at" in kwargs


def test_unit_add_track_forbidden_if_not_owner():
    """Unit: запрет добавления трека в чужой плейлист (403 Forbidden)."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    stranger = uuid4()
    playlist = make_dummy_playlist(owner_id=USER)
    mock_repo.get_playlist.return_value = playlist

    with pytest.raises(ApiError) as exc_info:
        service.add_track(playlist.id, track_id=uuid4(), user_id=stranger)
    assert exc_info.value.status_code == 403
    assert exc_info.value.error == "Forbidden"
    mock_gateway.get_track.assert_not_called()
    mock_repo.add_track.assert_not_called()


def test_unit_add_track_success():
    """Unit: успешное добавление трека после валидации через CatalogGateway."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    playlist_initial = make_dummy_playlist(owner_id=USER, track_ids=[])
    playlist_updated = make_dummy_playlist(owner_id=USER, track_ids=[TRACK])
    mock_repo.get_playlist.side_effect = [playlist_initial, playlist_updated]

    result = service.add_track(playlist_initial.id, track_id=TRACK, user_id=USER)

    assert result == playlist_updated
    mock_gateway.get_track.assert_called_once_with(TRACK)
    mock_repo.add_track.assert_called_once_with(playlist_initial.id, TRACK)


def test_unit_remove_track_forbidden_if_not_owner():
    """Unit: запрет удаления трека из чужого плейлиста (403 Forbidden)."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    stranger = uuid4()
    playlist = make_dummy_playlist(owner_id=USER, track_ids=[TRACK])
    mock_repo.get_playlist.return_value = playlist

    with pytest.raises(ApiError) as exc_info:
        service.remove_track(playlist.id, track_id=TRACK, user_id=stranger)
    assert exc_info.value.status_code == 403
    mock_repo.remove_track.assert_not_called()


def test_unit_remove_track_not_in_playlist():
    """Unit: ошибка 404, если трек отсутствует в плейлисте."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    playlist = make_dummy_playlist(owner_id=USER, track_ids=[TRACK])
    mock_repo.get_playlist.return_value = playlist

    missing_track = uuid4()
    with pytest.raises(ApiError) as exc_info:
        service.remove_track(playlist.id, track_id=missing_track, user_id=USER)
    assert exc_info.value.status_code == 404
    assert exc_info.value.message == "Трек не найден в плейлисте"
    mock_repo.remove_track.assert_not_called()


def test_unit_remove_track_success():
    """Unit: успешное удаление трека владельцем."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    playlist = make_dummy_playlist(owner_id=USER, track_ids=[TRACK])
    mock_repo.get_playlist.return_value = playlist

    service.remove_track(playlist.id, track_id=TRACK, user_id=USER)
    mock_repo.remove_track.assert_called_once_with(playlist.id, TRACK)


def test_unit_reorder_tracks_validation_and_success():
    """Unit: проверка валидации переупорядочивания треков и успеха."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    t1, t2 = uuid4(), uuid4()
    playlist = make_dummy_playlist(owner_id=USER, track_ids=[t1, t2])
    mock_repo.get_playlist.return_value = playlist

    # 1. Попытка переупорядочить чужим пользователем (403)
    with pytest.raises(ApiError) as exc_info:
        service.reorder_tracks(playlist.id, [t2, t1], user_id=uuid4())
    assert exc_info.value.status_code == 403

    # 2. Несовпадающий состав треков (400)
    with pytest.raises(ApiError) as exc_info:
        service.reorder_tracks(playlist.id, [t1, uuid4()], user_id=USER)
    assert exc_info.value.status_code == 400

    # 3. Успешный reorder
    reordered = service.reorder_tracks(playlist.id, [t2, t1], user_id=USER)
    assert reordered.playlistId == playlist.id
    assert reordered.trackIds == [t2, t1]
    mock_repo.reorder_tracks.assert_called_once_with(playlist.id, [t2, t1])


def test_unit_playlist_metadata_updates():
    """Unit: обновление метаданных (имя, обложка, закрепление, удаление)."""
    mock_repo = MagicMock()
    mock_gateway = MagicMock()
    service = PlaylistService(repository=mock_repo, catalog_gateway=mock_gateway)

    playlist = make_dummy_playlist(owner_id=USER)
    mock_repo.get_playlist.return_value = playlist

    # Переименование
    renamed = service.rename_playlist(playlist.id, "New Title", user_id=USER)
    assert renamed.name == "New Title"
    mock_repo.rename_playlist.assert_called_once_with(playlist.id, "New Title")

    # Смена обложки
    cover = service.update_cover(playlist.id, "https://example.com/new.png", user_id=USER)
    assert cover.coverUrl == "https://example.com/new.png"
    mock_repo.update_cover.assert_called_once_with(playlist.id, "https://example.com/new.png")

    # Закрепление и открепление
    service.pin_playlist(playlist.id, user_id=USER)
    mock_repo.set_pinned.assert_called_with(playlist.id, True)

    service.unpin_playlist(playlist.id, user_id=USER)
    mock_repo.set_pinned.assert_called_with(playlist.id, False)

    # Удаление
    service.delete_playlist(playlist.id, user_id=USER)
    mock_repo.delete_playlist.assert_called_once_with(playlist.id)


# ---------------------------------------------------------------------------
# Unit-тесты изолированного шлюза CatalogGateway (обработка HTTP кодов и ошибок)
# ---------------------------------------------------------------------------

def test_unit_catalog_gateway_responses():
    """Unit: обработка различных сценариев ответов внешнего каталога."""
    settings = Settings(catalog_url="http://catalog:8003", http_timeout=1.0)
    mock_client = MagicMock()
    gateway = CatalogGateway(settings, client=mock_client)

    target_track = uuid4()

    # 1. Каталог вернул 200 OK с корректным контрактом
    valid_payload = {
        "id": str(target_track),
        "title": "Song",
        "artist": "Band",
        "status": "approved",
        "durationSeconds": 180,
    }
    mock_client.get.return_value = httpx.Response(200, json=valid_payload)
    info = gateway.get_track(target_track)
    assert isinstance(info, TrackInfo)
    assert info.id == target_track
    assert info.title == "Song"

    # 2. Каталог вернул 404 -> ApiError 404
    mock_client.get.return_value = httpx.Response(404, json={"detail": "Not found"})
    with pytest.raises(ApiError) as exc:
        gateway.get_track(target_track)
    assert exc.value.status_code == 404
    assert exc.value.error == "NotFound"

    # 3. Каталог вернул 500 -> ApiError 503 ServiceUnavailable
    mock_client.get.return_value = httpx.Response(500, text="Internal Error")
    with pytest.raises(ApiError) as exc:
        gateway.get_track(target_track)
    assert exc.value.status_code == 503

    # 4. Каталог вернул невалидный JSON -> ApiError 502 BadGateway
    mock_client.get.return_value = httpx.Response(200, text="not-a-json")
    with pytest.raises(ApiError) as exc:
        gateway.get_track(target_track)
    assert exc.value.status_code == 502

    # 5. Ошибка сети (RequestError) -> ApiError 503
    mock_client.get.side_effect = httpx.ConnectError("Connection refused")
    with pytest.raises(ApiError) as exc:
        gateway.get_track(target_track)
    assert exc.value.status_code == 503


# ---------------------------------------------------------------------------
# Unit-тесты парсера авторизации authenticated_user (auth.py)
# ---------------------------------------------------------------------------

def test_unit_auth_authenticated_user():
    """Unit: модульное тестирование валидации JWT токенов."""
    # 1. Отсутствие секретного ключа
    with pytest.raises(ApiError) as exc:
        authenticated_user("Bearer xxx", secret="")
    assert exc.value.status_code == 503

    # 2. Отсутствие заголовка или неверный префикс
    with pytest.raises(ApiError) as exc:
        authenticated_user(None, secret=SECRET)
    assert exc.value.status_code == 401

    with pytest.raises(ApiError) as exc:
        authenticated_user("Basic dXNlcjpwYXNz", secret=SECRET)
    assert exc.value.status_code == 401

    # 3. Истекший токен
    expired_token = jwt.encode(
        {"sub": str(USER), "exp": int(datetime.now(timezone.utc).timestamp()) - 100},
        SECRET,
        algorithm="HS256",
    )
    with pytest.raises(ApiError) as exc:
        authenticated_user(f"Bearer {expired_token}", secret=SECRET)
    assert exc.value.status_code == 401

    # 4. Успешный токен
    valid_token = jwt.encode(
        {"sub": str(USER), "exp": int(datetime.now(timezone.utc).timestamp()) + 1000},
        SECRET,
        algorithm="HS256",
    )
    parsed_user = authenticated_user(f"Bearer {valid_token}", secret=SECRET)
    assert parsed_user == USER
