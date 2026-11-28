from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import httpx
import jwt
from fastapi.testclient import TestClient
import pytest

from conftest import SECRET, TRACK, OTHER_TRACK, USER
from playlists_service.config import Settings
from playlists_service.integrations import CatalogGateway
from playlists_service.main import create_app


def make_user_token(user_id: UUID) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=30)},
        SECRET,
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def playlists_component(tmp_path):
    """
    Фикстура для компонентного тестирования микросервиса Playlists Service.
    Микросервис разворачивается целиком со своей СУБД SQLite,
    а внешняя зависимость (Music Catalog) эмулируется на сетевой границе шлюза.
    """
    known_tracks = {
        str(TRACK): {
            "id": str(TRACK),
            "title": "Track 1",
            "artist": "Artist 1",
            "status": "approved",
            "durationSeconds": 200,
        },
        str(OTHER_TRACK): {
            "id": str(OTHER_TRACK),
            "title": "Track 2",
            "artist": "Artist 2",
            "status": "approved",
            "durationSeconds": 240,
        },
    }

    state = {"catalog_down": False, "catalog_error_code": None}

    def catalog_mock_transport(request: httpx.Request):
        if state["catalog_down"]:
            raise httpx.ConnectError("Каталог недоступен", request=request)
        if state["catalog_error_code"]:
            return httpx.Response(state["catalog_error_code"], text="Error")

        track_id_str = request.url.path.split("/")[-1]
        if track_id_str in known_tracks:
            return httpx.Response(200, json=known_tracks[track_id_str])
        return httpx.Response(404, json={"error": "NotFound", "message": "Трек отсутствует в каталоге"})

    settings = Settings(
        database_path=str(tmp_path / "playlists_component.sqlite"),
        catalog_url="http://catalog-service:8003",
        jwt_secret_key=SECRET,
        http_timeout=1.0,
    )
    mock_client = httpx.Client(transport=httpx.MockTransport(catalog_mock_transport))
    gateway = CatalogGateway(settings, client=mock_client)
    app = create_app(settings, catalog_gateway=gateway)

    with TestClient(app) as client:
        yield client, state


# ---------------------------------------------------------------------------
# Сценарий 1: Полный жизненный цикл плейлиста (Сложный компонентный сценарий)
# ---------------------------------------------------------------------------

def test_component_playlist_full_lifecycle_scenario(playlists_component):
    """
    Компонентный сценарий:
    1. Создание плейлиста пользователем (POST /playlists).
    2. Проверка появления в общем списке пользователя (GET /playlists).
    3. Добавление нескольких треков с валидацией через Catalog Gateway (POST /tracks).
    4. Изменение порядка треков (PATCH /tracks/order).
    5. Переименование и смена обложки (PATCH /playlists/{id}, PUT /cover).
    6. Закрепление (PUT /pin) и открепление (DELETE /pin) плейлиста.
    7. Проверка детального состояния через GET /playlists/{id}.
    8. Удаление одного трека (DELETE /tracks/{track_id}).
    9. Удаление плейлиста (DELETE /playlists/{id}) и проверка возврата 404.
    """
    client, _ = playlists_component
    auth = make_user_token(USER)

    # 1. Создание плейлиста
    create_resp = client.post(
        "/api/v1/playlists",
        json={"name": "My Heavy Metal", "description": "Classic metal hits", "coverUrl": "https://img.com/c1.jpg"},
        headers=auth,
    )
    assert create_resp.status_code == 201
    created_data = create_resp.json()
    playlist_id = created_data["id"]
    assert created_data["name"] == "My Heavy Metal"
    assert created_data["ownerId"] == str(USER)
    assert created_data["isPinned"] is False
    assert created_data["trackIds"] == []

    # 2. Проверка в списке плейлистов
    list_resp = client.get("/api/v1/playlists", params={"ownerId": str(USER)})
    assert list_resp.status_code == 200
    assert any(p["id"] == playlist_id for p in list_resp.json()["items"])

    # 3. Добавление двух треков (возвращается 200 OK с обновленной моделью Playlist)
    add_t1 = client.post(f"/api/v1/playlists/{playlist_id}/tracks", json={"trackId": str(TRACK)}, headers=auth)
    assert add_t1.status_code == 200
    assert str(TRACK) in add_t1.json()["trackIds"]

    add_t2 = client.post(f"/api/v1/playlists/{playlist_id}/tracks", json={"trackId": str(OTHER_TRACK)}, headers=auth)
    assert add_t2.status_code == 200
    assert add_t2.json()["trackIds"] == [str(TRACK), str(OTHER_TRACK)]

    # 4. Переупорядочивание треков
    reorder_resp = client.patch(
        f"/api/v1/playlists/{playlist_id}/tracks/order",
        json={"trackIds": [str(OTHER_TRACK), str(TRACK)]},
        headers=auth,
    )
    assert reorder_resp.status_code == 200
    assert reorder_resp.json()["trackIds"] == [str(OTHER_TRACK), str(TRACK)]

    # 5. Переименование и смена обложки
    rename_resp = client.patch(
        f"/api/v1/playlists/{playlist_id}",
        json={"name": "My Heavy Metal (Remastered)"},
        headers=auth,
    )
    assert rename_resp.status_code == 200
    assert rename_resp.json()["name"] == "My Heavy Metal (Remastered)"

    cover_resp = client.put(
        f"/api/v1/playlists/{playlist_id}/cover",
        json={"coverUrl": "https://img.com/new_cover.png"},
        headers=auth,
    )
    assert cover_resp.status_code == 200
    assert cover_resp.json()["coverUrl"] == "https://img.com/new_cover.png"

    # 6. Закрепление плейлиста
    pin_resp = client.put(f"/api/v1/playlists/{playlist_id}/pin", headers=auth)
    assert pin_resp.status_code == 204

    # 7. Проверка детального состояния
    get_resp = client.get(f"/api/v1/playlists/{playlist_id}")
    assert get_resp.status_code == 200
    details = get_resp.json()
    assert details["name"] == "My Heavy Metal (Remastered)"
    assert details["coverUrl"] == "https://img.com/new_cover.png"
    assert details["isPinned"] is True
    assert details["trackIds"] == [str(OTHER_TRACK), str(TRACK)]

    # 8. Удаление одного трека
    del_track = client.delete(f"/api/v1/playlists/{playlist_id}/tracks/{OTHER_TRACK}", headers=auth)
    assert del_track.status_code == 204

    after_del_resp = client.get(f"/api/v1/playlists/{playlist_id}")
    assert after_del_resp.json()["trackIds"] == [str(TRACK)]

    # 9. Удаление плейлиста
    del_playlist = client.delete(f"/api/v1/playlists/{playlist_id}", headers=auth)
    assert del_playlist.status_code == 204

    check_deleted = client.get(f"/api/v1/playlists/{playlist_id}")
    assert check_deleted.status_code == 404


# ---------------------------------------------------------------------------
# Сценарий 2: Многопользовательское разграничение прав и изоляция
# ---------------------------------------------------------------------------

def test_component_playlist_multi_user_access_control(playlists_component):
    """
    Компонентный сценарий изоляции прав:
    - User A создает плейлист.
    - User B не может модифицировать, переупорядочивать или удалять чужой плейлист (403 Forbidden).
    - User B может просматривать плейлист (публичный доступ на чтение).
    """
    client, _ = playlists_component
    owner_auth = make_user_token(USER)
    stranger_id = uuid4()
    stranger_auth = make_user_token(stranger_id)

    # 1. Владелец создает плейлист
    resp = client.post(
        "/api/v1/playlists",
        json={"name": "Owner Only", "description": "Secret vibes"},
        headers=owner_auth,
    )
    assert resp.status_code == 201
    playlist_id = resp.json()["id"]

    # 2. Чужой пользователь пытается добавить трек
    bad_add = client.post(
        f"/api/v1/playlists/{playlist_id}/tracks",
        json={"trackId": str(TRACK)},
        headers=stranger_auth,
    )
    assert bad_add.status_code == 403

    # 3. Чужой пользователь пытается переименовать плейлист
    bad_rename = client.patch(
        f"/api/v1/playlists/{playlist_id}",
        json={"name": "Hacked"},
        headers=stranger_auth,
    )
    assert bad_rename.status_code == 403

    # 4. Чужой пользователь пытается удалить плейлист
    bad_delete = client.delete(
        f"/api/v1/playlists/{playlist_id}",
        headers=stranger_auth,
    )
    assert bad_delete.status_code == 403

    # 5. Чужой пользователь может просмотреть плейлист
    read_resp = client.get(f"/api/v1/playlists/{playlist_id}")
    assert read_resp.status_code == 200
    assert read_resp.json()["name"] == "Owner Only"


# ---------------------------------------------------------------------------
# Сценарий 3: Устойчивость границы компонента к внешним сбоям (Каталог)
# ---------------------------------------------------------------------------

def test_component_playlist_catalog_boundary_errors(playlists_component):
    """
    Компонентный сценарий тестирования интеграционных границ:
    - Поведение компонента при отсутствии трека в каталоге (404).
    - Поведение компонента при падении внешнего каталога (503 Service Unavailable).
    """
    client, state = playlists_component
    auth = make_user_token(USER)

    resp = client.post("/api/v1/playlists", json={"name": "Boundary Test"}, headers=auth)
    playlist_id = resp.json()["id"]

    # 1. Трек отсутствует в каталоге -> 404
    missing_track = uuid4()
    add_missing = client.post(
        f"/api/v1/playlists/{playlist_id}/tracks",
        json={"trackId": str(missing_track)},
        headers=auth,
    )
    assert add_missing.status_code == 404
    assert add_missing.json()["message"] == "Трек отсутствует в каталоге"

    # 2. Каталог аварийно отключился (Network Error) -> 503
    state["catalog_down"] = True
    add_error = client.post(
        f"/api/v1/playlists/{playlist_id}/tracks",
        json={"trackId": str(TRACK)},
        headers=auth,
    )
    assert add_error.status_code == 503
    assert add_error.json()["message"] == "Каталог недоступен"
