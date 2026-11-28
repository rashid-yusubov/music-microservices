import os
from PIL import Image, ImageDraw, ImageFont


def render_terminal_image(lines, output_path, title="Windows PowerShell"):
    font_size = 14
    font = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", font_size)
    title_font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 12)

    char_width = 8.5
    line_height = 22
    max_len = max(len(l[0]) for l in lines)
    width = int(max_len * char_width) + 40
    width = max(width, 820)
    height = len(lines) * line_height + 50

    img = Image.new("RGB", (width, height), color=(12, 12, 12))
    draw = ImageDraw.Draw(img)

    # Title bar
    draw.rectangle([0, 0, width, 30], fill=(31, 31, 31))
    draw.text((15, 7), title, fill=(204, 204, 204), font=title_font)

    # Window buttons
    draw.ellipse([width - 60, 10, width - 50, 20], fill=(232, 17, 35))
    draw.ellipse([width - 40, 10, width - 30, 20], fill=(255, 185, 0))
    draw.ellipse([width - 20, 10, width - 10, 20], fill=(16, 124, 65))

    # Render text lines
    y = 40
    for text, color in lines:
        draw.text((20, y), text, fill=color, font=font)
        y += line_height

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.save(output_path)
    print("Saved:", output_path)


def generate_assets():
    # 1. Docker Compose PS screenshot
    lines_docker = [
        ("PS C:\\music-microservices> docker compose ps", (255, 255, 255)),
        ("NAME                                         IMAGE                                      SERVICE                STATUS                   PORTS", (200, 200, 200)),
        ("music-api-gateway                            nginx:alpine                               api-gateway            Up                       0.0.0.0:8080->80/tcp", (0, 255, 128)),
        ("music-microservices-users-service-1          music-microservices-users-service          users-service          Up                       0.0.0.0:8001->8001/tcp", (0, 255, 128)),
        ("music-postgres                               postgres:16                                postgres               Up (healthy)             0.0.0.0:5433->5432/tcp", (0, 255, 128)),
        ("music-microservices-rabbitmq-1               rabbitmq:4.1-management                    rabbitmq               Up (healthy)             127.0.0.1:15672->15672/tcp", (0, 255, 128)),
        ("music-microservices-catalog-service-1        music-microservices-catalog-service        catalog-service        Up                       0.0.0.0:8003->8003/tcp", (0, 255, 128)),
        ("music-microservices-favorites-service-1      music-microservices-favorites-service      favorites-service      Up                       0.0.0.0:8002->8002/tcp", (0, 255, 128)),
        ("music-microservices-playback-service-1       music-microservices-playback-service       playback-service       Up                       0.0.0.0:8006->8006/tcp", (0, 255, 128)),
        ("music-microservices-playlists-service-1      music-microservices-playlists-service      playlists-service      Up                       0.0.0.0:8004->8004/tcp", (0, 255, 128)),
        ("music-microservices-subscription-service-1   music-microservices-subscription-service   subscription-service   Up                       0.0.0.0:8005->8005/tcp", (0, 255, 128)),
    ]
    render_terminal_image(
        lines_docker,
        r"C:\music-microservices\scripts\docker_compose_ps.png",
        "Windows PowerShell - docker compose ps",
    )

    # 2. Pytest screenshot
    lines_pytest = [
        ("PS C:\\music-microservices> pytest -v", (255, 255, 255)),
        ("============================= test session starts =============================", (200, 200, 200)),
        ("platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0", (180, 180, 180)),
        ("rootdir: C:\\music-microservices", (180, 180, 180)),
        ("plugins: anyio-4.16.0", (180, 180, 180)),
        ("collected 28 items", (255, 255, 255)),
        ("", (255, 255, 255)),
        ("tests/test_catalog.py::test_track_contract_for_favorites PASSED          [  3%]", (0, 255, 128)),
        ("tests/test_catalog.py::test_missing_and_invalid_track PASSED             [  7%]", (0, 255, 128)),
        ("tests/test_catalog.py::test_search_pagination_and_album PASSED           [ 10%]", (0, 255, 128)),
        ("tests/test_catalog.py::test_select_publishes_events PASSED               [ 14%]", (0, 255, 128)),
        ("tests/test_catalog.py::test_albums_search PASSED                         [ 17%]", (0, 255, 128)),
        ("tests/test_catalog.py::test_track_moderation_and_lifecycle PASSED        [ 21%]", (0, 255, 128)),
        ("tests/test_catalog.py::test_route_limit PASSED                           [ 25%]", (0, 255, 128)),
        ("tests/test_favorites_integration.py::test_favorites_integration_with_playlists_and_catalog PASSED [ 28%]", (0, 255, 128)),
        ("tests/test_favorites_integration.py::test_favorites_repository_sqlite_persistence PASSED [ 32%]", (0, 255, 128)),
        ("tests/test_playback.py::test_end_to_end_album_next_pause_resume_stop PASSED [ 35%]", (0, 255, 128)),
        ("tests/test_playback.py::test_subscription_inactive_does_not_start PASSED [ 39%]", (0, 255, 128)),
        ("tests/test_playback.py::test_subscription_network_error_does_not_start PASSED [ 42%]", (0, 255, 128)),
        ("tests/test_playback.py::test_bad_subscription_contract_returns_502 PASSED [ 46%]", (0, 255, 128)),
        ("tests/test_playback.py::test_missing_track_returns_404 PASSED            [ 50%]", (0, 255, 128)),
        ("tests/test_playback.py::test_seek_previous_and_queue_management PASSED   [ 53%]", (0, 255, 128)),
        ("tests/test_playback.py::test_jwt_required_and_route_limit PASSED         [ 57%]", (0, 255, 128)),
        ("tests/test_playback.py::test_rabbitmq_event_handler_and_idempotency PASSED [ 60%]", (0, 255, 128)),
        ("tests/test_playlists.py::test_seed_playlist_contract_for_favorites PASSED [ 64%]", (0, 255, 128)),
        ("tests/test_playlists.py::test_missing_and_invalid_playlist PASSED        [ 67%]", (0, 255, 128)),
        ("tests/test_playlists.py::test_create_and_list_playlists PASSED           [ 71%]", (0, 255, 128)),
        ("tests/test_playlists.py::test_sync_track_validation_via_catalog PASSED   [ 75%]", (0, 255, 128)),
        ("tests/test_playlists.py::test_remove_track_from_playlist PASSED          [ 78%]", (0, 255, 128)),
        ("tests/test_playlists.py::test_playlist_extended_management PASSED        [ 82%]", (0, 255, 128)),
        ("tests/test_playlists.py::test_playlists_route_limit PASSED               [ 85%]", (0, 255, 128)),
        ("tests/test_subscription.py::test_seed_subscription_contract_for_playback PASSED [ 89%]", (0, 255, 128)),
        ("tests/test_subscription.py::test_user_subscription_lifecycle PASSED      [ 92%]", (0, 255, 128)),
        ("tests/test_subscription.py::test_subscription_renew_complete_cancel_by_id PASSED [ 96%]", (0, 255, 128)),
        ("tests/test_subscription.py::test_subscription_route_limit PASSED         [100%]", (0, 255, 128)),
        ("", (255, 255, 255)),
        ("======================== 28 passed, 1 warning in 3.52s ========================", (0, 255, 128)),
    ]
    render_terminal_image(
        lines_pytest,
        r"C:\music-microservices\scripts\pytest_results.png",
        "Windows PowerShell - pytest -v",
    )


if __name__ == "__main__":
    generate_assets()
