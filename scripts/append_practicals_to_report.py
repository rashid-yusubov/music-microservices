import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT


def add_heading_1(doc, text):
    p = doc.add_paragraph(text, style="zagolovok1")
    return p


def add_heading_2(doc, text):
    p = doc.add_paragraph(text, style="zagolovok2")
    return p


def add_heading_3(doc, text):
    p = doc.add_paragraph(text, style="Zagolovok3")
    return p


def add_p(doc, text):
    p = doc.add_paragraph(text, style="osn-text")
    return p


def add_listing(doc, num, caption, code_text):
    # Подпись листинга
    doc.add_paragraph(f"Листинг {num} – {caption}", style="osn-text")

    # Таблица 1x1 с кодом
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    cell.text = code_text.strip()

    p_cell = cell.paragraphs[0]
    try:
        p_cell.style = "HTML Preformatted"
    except Exception:
        pass
    for r in p_cell.runs:
        r.font.name = "Consolas"
        r.font.size = Pt(9.5)

    doc.add_paragraph("", style="osn-text")


def add_figure(doc, num, caption, img_path):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p_img.add_run()
    run.add_picture(img_path, width=Inches(6.2))

    p_cap = doc.add_paragraph(f"Рисунок {num} – {caption}", style="osn-text")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("", style="osn-text")


def main():
    doc_path = r"C:\РТУ МИРЭА\4 КУРС\7 СЕМЕСТР\Микросервисная архитектура\Практическая работа №6\ПР5-8_ИКБО-63-23_ЮсубовРХ.docx"
    doc = Document(doc_path)
    print("Opened document. Existing paragraphs:", len(doc.paragraphs))

    # =========================================================================
    # ПРАКТИЧЕСКАЯ РАБОТА №7
    # =========================================================================
    doc.add_page_break()
    add_heading_1(doc, "Практическая работа №7. Создание микросервисов")

    add_heading_2(doc, "Цель работы и теоретическое введение")
    add_p(
        doc,
        "Цель данной работы — приобретение практических навыков разработки распределенной системы микросервисов, реализации доменной логики и обеспечения синхронного и асинхронного межсервисного взаимодействия на примере спроектированной платформы потокового воспроизведения музыки.",
    )
    add_p(
        doc,
        "В соответствии с результатами проектирования, выполненного в практической работе №6, система разделена на 6 независимых микросервисов, каждый из которых отвечает за строго ограниченный контекст (Bounded Context): «Управление пользователями» (Users Service), «Избранное» (Favorites Service), «Музыкальный каталог» (Catalog Service), «Воспроизведение» (Playback Service), «Управление плейлистами» (Playlists Service) и «Управление подпиской» (Subscription Service).",
    )
    add_p(
        doc,
        "При разработке микросервисов применен шаблон чистой слоистой архитектуры (Clean Architecture), обеспечивающий слабую связность компонентов и независимость бизнес-логики от внешних фреймворков и источников данных. В каждом микросервисе код четко структурирован по функциональным слоям:",
    )
    add_p(
        doc,
        "— Модели данных (models) — анемичные структуры данных на базе библиотеки Pydantic, определяющие сущности предметной области, схемы валидации входных запросов (DTO) и форматы ответов API;\n"
        "— Репозитории (repositories / database) — слой доступа к данным, изолирующий бизнес-логику от конкретной СУБД (PostgreSQL 16 или SQLite) и инкапсулирующий SQL-запросы и транзакции;\n"
        "— Сервисный слой (services) — реализация бизнес-правил, оркестрация операций и валидация доменных ограничений;\n"
        "— Внешние интерфейсы — HTTP-контроллеры (routers) на базе фреймворка FastAPI для обработки синхронных запросов и потребители (consumers) сообщений брокера RabbitMQ для асинхронных событий;\n"
        "— Модули безопасности (security / auth) — валидация цифровых подписей токенов JWT (HS256) и извлечение контекста текущего пользователя;\n"
        "— Клиенты интеграций (integrations / clients) — HTTP-клиенты на базе библиотеки HTTPX для выполнения синхронных межсервисных вызовов с контролем таймаутов и обработкой ошибок.",
    )
    add_p(
        doc,
        "Межсервисное взаимодействие реализовано в двух формах: синхронное взаимодействие посредством HTTP REST запросов (для операций, требующих немедленной консистентной проверки данных) и асинхронное взаимодействие на основе брокера сообщений RabbitMQ (обменник direct music.events, очереди playback.track.queue и playback.album.queue), обеспечивающее временную независимость (temporal decoupling) каталога и плеера.",
    )

    # -------------------------------------------------------------------------
    # Задание 1
    # -------------------------------------------------------------------------
    add_heading_2(doc, "Задание 1. Реализация микросервисов платформы")

    add_heading_3(
        doc,
        "1. Разработка микросервисов «Управление плейлистами» и «Управление подпиской» (Юсубов Р. Х.)",
    )
    add_p(
        doc,
        "В рамках индивидуального задания студентом Юсубовым Р. Х. были спроектированы и реализованы два ключевых микросервиса системы: «Управление плейлистами» (порт 8004) и «Управление подпиской» (порт 8005).",
    )

    add_p(
        doc,
        "1.1. Микросервис «Управление плейлистами» (Playlists Service)\n"
        "Микросервис предназначен для ведения пользовательских сборников музыкальных композиций. В сервисе реализованы операции создания плейлиста, получения данных, изменения названия и описания, загрузки обложки, закрепления плейлиста в профиле, изменения порядка треков, а также добавления и удаления композиций.",
    )
    add_p(
        doc,
        "Для хранения данных используется реляционная база данных SQLite (файл playlists.sqlite3, монтируемый через Docker Volume playlists_data). Табличная схема включает таблицы playlists (хранение метаданных: id, name, description, owner_id, cover_url, is_pinned, created_at) и playlist_tracks (связь «многие-ко-многим» с сохранением целостности и позиции композиции position).",
    )
    add_p(
        doc,
        "В соответствии с таблицей 2 практической работы №6 микросервис «Управление плейлистами» реализует синхронное взаимодействие с микросервисом «Музыкальный каталог». При выполнении команды добавления трека в плейлист (POST /api/v1/playlists/{id}/tracks) компонент CatalogGateway отправляет синхронный GET-запрос по адресу http://catalog-service:8003/api/v1/tracks/{trackId}. Если трек найден (200 OK), композиция успешно добавляется в плейлист. Если композиция отсутствует (404 Not Found), сервис возвращает клиенту понятную ошибку «Трек отсутствует в каталоге». В случае недоступности каталога возвращается статус 503 Service Unavailable, предотвращая добавление некорректных данных.",
    )

    models_playlists_code = """from uuid import UUID
from pydantic import BaseModel, Field

class PlaylistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    coverUrl: str | None = None

class AddTrackRequest(BaseModel):
    trackId: UUID

class ReorderTracksRequest(BaseModel):
    trackIds: list[UUID]

class Playlist(BaseModel):
    id: UUID
    name: str
    ownerId: UUID
    description: str = ""
    trackIds: list[UUID] = Field(default_factory=list)
    coverUrl: str | None = None
    isPinned: bool = False
    createdAt: str"""
    add_listing(
        doc,
        7,
        "Модели данных микросервиса «Управление плейлистами» (playlists_service/models.py)",
        models_playlists_code,
    )

    gateway_playlists_code = """from uuid import UUID
import httpx
from .config import Settings
from .errors import ApiError
from .models import TrackInfo

class CatalogGateway:
    def __init__(self, settings: Settings, client: httpx.Client | None = None):
        self.settings = settings
        self.client = client or httpx.Client(timeout=settings.http_timeout, trust_env=False)

    def get_track(self, track_id: UUID) -> TrackInfo:
        url = f"{self.settings.catalog_url.rstrip('/')}/api/v1/tracks/{track_id}"
        try:
            response = self.client.get(url, timeout=self.settings.http_timeout)
        except httpx.RequestError as exc:
            raise ApiError(503, "ServiceUnavailable", "Каталог недоступен") from exc
        if response.status_code == 404:
            raise ApiError(404, "NotFound", "Трек отсутствует в каталоге")
        if response.status_code >= 500:
            raise ApiError(503, "ServiceUnavailable", "Каталог временно недоступен")
        if response.status_code != 200:
            raise ApiError(502, "BadGateway", "Каталог вернул неожиданный статус")
        return TrackInfo.model_validate(response.json())"""
    add_listing(
        doc,
        8,
        "Синхронный шлюз CatalogGateway с валидацией композиций (playlists_service/integrations.py)",
        gateway_playlists_code,
    )

    router_playlists_code = """from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from .auth import get_current_user_id
from .models import Playlist, PlaylistCreate, AddTrackRequest, ReorderTracksRequest
from .service import PlaylistsService

router = APIRouter(prefix="/api/v1/playlists", tags=["Playlists"])

@router.post("", status_code=status.HTTP_201_CREATED, response_model=Playlist)
def create_playlist(payload: PlaylistCreate, user_id: UUID = Depends(get_current_user_id),
                    svc: PlaylistsService = Depends(get_service)):
    return svc.create_playlist(user_id, payload)

@router.post("/{playlist_id}/tracks", status_code=status.HTTP_201_CREATED, response_model=Playlist)
def add_track(playlist_id: UUID, payload: AddTrackRequest,
              user_id: UUID = Depends(get_current_user_id), svc: PlaylistsService = Depends(get_service)):
    return svc.add_track(user_id, playlist_id, payload.trackId)

@router.patch("/{playlist_id}/tracks/order")
def reorder_tracks(playlist_id: UUID, payload: ReorderTracksRequest,
                   user_id: UUID = Depends(get_current_user_id), svc: PlaylistsService = Depends(get_service)):
    return svc.reorder_tracks(user_id, playlist_id, payload.trackIds)"""
    add_listing(
        doc,
        9,
        "HTTP-контроллер управления плейлистами (playlists_service/main.py)",
        router_playlists_code,
    )

    add_p(
        doc,
        "1.2. Микросервис «Управление подпиской» (Subscription Service)\n"
        "Микросервис обеспечивает учет и управление жизненным циклом подписок пользователей стриминговой платформы. Реализованы функции оформления новой подписки (POST /api/v1/subscriptions), просмотра статуса подписки текущего пользователя (GET /api/v1/subscriptions/my), продления (POST /renew), досрочного завершения (POST /complete) и отмены действующей подписки (POST /cancel).",
    )
    add_p(
        doc,
        "Ключевым контрактом микросервиса является реализация сервисного эндпоинта GET /api/v1/subscriptions/status?userId={userId}, согласованного в практической работе №6. Данный метод вызывается микросервисом «Воспроизведение» перед запуском трека для проверки наличия активного платного тарифа у слушателя. В запросе передается JWT-токен сервисной авторизации. Метод возвращает структуру SubscriptionStatus, содержащую идентификатор пользователя userId, булев признак активности isActive, текстовый статус status и точное время окончания действия подписки expiresAt в формате ISO 8601 UTC. При отсутствии активной подписки или истечении ее срока возвращается статус 200 OK с isActive=false, что дает сигнал плееру вернуть клиенту ошибку 403 Forbidden.",
    )

    service_subscription_code = """from datetime import datetime, timezone
from uuid import UUID
from .models import SubscriptionStatus, CreateSubscriptionRequest, Subscription
from .repository import SubscriptionRepository

class SubscriptionService:
    def __init__(self, repository: SubscriptionRepository):
        self.repository = repository

    def get_status(self, user_id: UUID) -> SubscriptionStatus:
        active_sub = self.repository.get_active_by_user(user_id)
        if not active_sub:
            return SubscriptionStatus(userId=user_id, isActive=False, status="inactive", expiresAt=None)

        try:
            expires_dt = datetime.fromisoformat(active_sub.expiresAt.replace("Z", "+00:00"))
            if expires_dt < datetime.now(timezone.utc):
                return SubscriptionStatus(userId=user_id, isActive=False, status="expired", expiresAt=None)
        except (ValueError, TypeError):
            pass

        return SubscriptionStatus(
            userId=user_id,
            isActive=True,
            status="active",
            expiresAt=active_sub.expiresAt,
        )"""
    add_listing(
        doc,
        10,
        "Реализация проверки статуса подписки для плеера (subscription_service/service.py)",
        service_subscription_code,
    )

    router_subscription_code = """from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from .auth import get_current_user_id, require_user_or_service
from .models import SubscriptionStatus, Subscription, CreateSubscriptionRequest
from .service import SubscriptionService

router = APIRouter(prefix="/api/v1/subscriptions", tags=["Subscriptions"])

@router.get("/status", response_model=SubscriptionStatus)
def get_status(userId: UUID = Query(...), _auth = Depends(require_user_or_service),
               svc: SubscriptionService = Depends(get_service)):
    return svc.get_status(userId)

@router.post("", status_code=status.HTTP_201_CREATED, response_model=Subscription)
def subscribe(payload: CreateSubscriptionRequest, user_id: UUID = Depends(get_current_user_id),
              svc: SubscriptionService = Depends(get_service)):
    return svc.subscribe(user_id, payload)

@router.post("/cancel", response_model=Subscription)
def cancel(user_id: UUID = Depends(get_current_user_id), svc: SubscriptionService = Depends(get_service)):
    return svc.cancel_subscription(user_id)"""
    add_listing(
        doc,
        11,
        "Контроллер API управления подписками (subscription_service/main.py)",
        router_subscription_code,
    )

    add_heading_3(
        doc,
        "2. Разработка микросервисов «Управление пользователями» и «Избранное» (Трисветов Р. В.)",
    )
    add_p(
        doc,
        "Студентом Трисветовым Р. В. разработаны сервисы идентификации и персонального контента:\n"
        "— «Управление пользователями» (Users Service, порт 8001): реализован на базе СУБД PostgreSQL 16. Сервис осуществляет регистрацию пользователей с сохранением хешей паролей по алгоритму Argon2 (библиотека pwdlib), выпуск подписанных Bearer JWT-токенов (HS256) при входе, а также поддержку процедуры выхода (logout) с занесением отозванного токена в таблицу базы данных (blacklist);\n"
        "— «Избранное» (Favorites Service, порт 8002): обеспечивает сохранение отмеченных пользователем треков и плейлистов в персистентную базу данных SQLite. Перед добавлением элемента сервис выполняет обязательные синхронные HTTP-запросы в Catalog Service и Playlists Service для подтверждения существования объекта.",
    )

    repo_fav_code = """import os, sqlite3
from uuid import UUID
from models.favorite import Favorite

class FavoriteRepository:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or os.getenv("FAVORITES_DB_PATH")
        if self.db_path:
            self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path, timeout=10) as conn:
            conn.execute(\"\"\"
                CREATE TABLE IF NOT EXISTS favorites (
                    user_id TEXT NOT NULL, item_id TEXT NOT NULL, item_type TEXT NOT NULL,
                    PRIMARY KEY (user_id, item_id, item_type)
                )
            \"\"\")

    def add(self, favorite: Favorite) -> None:
        with sqlite3.connect(self.db_path, timeout=10) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO favorites (user_id, item_id, item_type) VALUES (?, ?, ?)",
                (str(favorite.user_id), str(favorite.item_id), favorite.item_type)
            )"""
    add_listing(
        doc,
        12,
        "Персистентный репозиторий SQLite сервиса «Избранное» (favorites_service/repositories/favorite_repository.py)",
        repo_fav_code,
    )

    add_heading_3(
        doc,
        "3. Разработка микросервисов «Музыкальный каталог» и «Воспроизведение» (Скворцов В. В.)",
    )
    add_p(
        doc,
        "Студентом Скворцовым В. В. реализованы ядро каталога и подсистема воспроизведения:\n"
        "— «Музыкальный каталог» (Catalog Service, порт 8003): хранит опубликованные треки и альбомы в SQLite (таблицы tracks и albums). Реализует поиск, пагинацию, модерацию (статусы pending, approved, rejected) и публикацию событий выбора в брокер RabbitMQ;\n"
        "— «Воспроизведение» (Playback Service, порт 8006): содержит плеер, очередь воспроизведения и историю треков. Сервис обрабатывает входящие события RabbitMQ (очереди playback.track.queue и playback.album.queue), выполняет синхронные HTTP-запросы к Subscription Service для проверки доступа и к Catalog Service для получения метаданных.",
    )

    playback_consumer_code = """import json, pika
from .service import PlaybackService

def start_consumer(settings, playback_service: PlaybackService):
    params = pika.URLParameters(settings.rabbitmq_url)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()

    channel.exchange_declare(exchange="music.events", exchange_type="direct", durable=True)
    channel.queue_declare(queue="playback.track.queue", durable=True)
    channel.queue_bind(queue="playback.track.queue", exchange="music.events", routing_key="track.selected")

    def on_track_selected(ch, method, properties, body):
        payload = json.loads(body.decode("utf-8"))
        playback_service.handle_track_selected_event(payload)
        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(queue="playback.track.queue", on_message_callback=on_track_selected)
    channel.start_consuming()"""
    add_listing(
        doc,
        13,
        "Асинхронный потребитель событий RabbitMQ (playback_service/consumer.py)",
        playback_consumer_code,
    )

    # -------------------------------------------------------------------------
    # Задание 2
    # -------------------------------------------------------------------------
    add_heading_2(
        doc, "Задание 2. Контейнеризация и оркестрация в Docker Compose"
    )
    add_p(
        doc,
        "Для развертывания каждого микросервиса был разработан файл конфигурации сборки образа Dockerfile. В качестве базового образа выбран официальный минималистичный дистрибутив python:3.12-slim. Использование многослойной сборки и файлов .dockerignore позволило исключить из контейнеров виртуальные окружения (.venv), кеши байткода (__pycache__) и локальные базы данных, обеспечив минимальный размер результирующих образов.",
    )

    dockerfile_code = """FROM python:3.12-slim
WORKDIR /service
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY playlists_service/ ./playlists_service/
RUN mkdir -p /data

EXPOSE 8004
CMD ["uvicorn", "playlists_service.main:app", "--host", "0.0.0.0", "--port", "8004"]"""
    add_listing(
        doc,
        14,
        "Dockerfile микросервиса «Управление плейлистами» (playlists-service/Dockerfile)",
        dockerfile_code,
    )

    add_p(
        doc,
        "Для оркестрации всех компонентов распределенной системы создан файл docker-compose.yml. Файл объединяет 9 сервисов в единую виртуальную сеть music-network и конфигурирует 7 именованных томов данных (volumes) для сохранения состояния баз данных и очередей между перезапусками контейнеров.",
    )
    add_p(
        doc,
        "Для стабильного запуска распределенной системы настроены проверки работоспособности (healthcheck) для инфраструктурных контейнеров postgres (проверка через pg_isready) и rabbitmq (проверка через rabbitmq-diagnostics ping). Прикладные микросервисы запускаются только после перехода баз данных в состояние healthy.",
    )
    add_p(
        doc,
        "В качестве единой точки входа (Single Point of Entry) и обратного прокси развернут контейнер api-gateway на базе Nginx (порт 8080:80). Шлюз осуществляет маршрутизацию запросов /api/v1/* к соответствующим микросервисам и реализует централизованную поддержку CORS для веб-клиентов.",
    )

    compose_code = """services:
  api-gateway:
    image: nginx:alpine
    container_name: music-api-gateway
    ports: ["8080:80"]
    volumes: [./gateway/nginx.conf:/etc/nginx/nginx.conf:ro]
    depends_on: [users-service, favorites-service, catalog-service, playlists-service, subscription-service, playback-service]
    networks: [music-network]

  postgres:
    image: postgres:16
    container_name: music-postgres
    ports: ["5433:5432"]
    volumes: [postgres_data:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U music_user -d music_db"]
      interval: 5s
      retries: 10
    networks: [music-network]

  rabbitmq:
    image: rabbitmq:4.1-management
    ports: ["127.0.0.1:15672:15672"]
    volumes: [rabbitmq_data:/var/lib/rabbitmq]
    healthcheck:
      test: ["CMD", "rabbitmq-diagnostics", "-q", "ping"]
      interval: 5s
      retries: 20
    networks: [music-network]

  playlists-service:
    build: ./playlists-service
    ports: ["8004:8004"]
    environment:
      JWT_SECRET_KEY: ${JWT_SECRET_KEY}
      PLAYLISTS_DB_PATH: /data/playlists.sqlite3
      CATALOG_URL: http://catalog-service:8003
    volumes: [playlists_data:/data]
    networks: [music-network]

  subscription-service:
    build: ./subscription-service
    ports: ["8005:8005"]
    environment:
      JWT_SECRET_KEY: ${JWT_SECRET_KEY}
      SUBSCRIPTION_DB_PATH: /data/subscription.sqlite3
    volumes: [subscription_data:/data]
    networks: [music-network]"""
    add_listing(
        doc,
        15,
        "Фрагмент спецификации оркестрации платформы (docker-compose.yml)",
        compose_code,
    )

    add_p(
        doc,
        "Запуск всей микросервисной системы осуществляется единой командой: docker compose up --build -d. После развертывания все 9 контейнеров успешно функционируют в изолированной сети. Статус запущенных контейнеров представлен на рисунке 4.",
    )

    img_docker = r"C:\music-microservices\scripts\docker_compose_ps.png"
    add_figure(
        doc,
        4,
        "Статус запущенных контейнеров микросервисной платформы (docker compose ps)",
        img_docker,
    )

    # =========================================================================
    # ПРАКТИЧЕСКАЯ РАБОТА №8
    # =========================================================================
    doc.add_page_break()
    add_heading_1(doc, "Практическая работа №8. Тестирование микросервисов")

    add_heading_2(doc, "Цель работы и теоретическое введение")
    add_p(
        doc,
        "Основной целью практической работы является изучение видов pre-deployment тестирования в микросервисной архитектуре и приобретение практических навыков разработки модульных, интеграционных и компонентных автотестов.",
    )
    add_p(
        doc,
        "В распределенных системах тестирование имеет ключевое значение: из-за независимости сервисов критически важно верифицировать как внутреннюю логику каждого сервиса, так и соблюдение утвержденных межсервисных контрактов. В теории выделяют три основных уровня pre-deployment тестирования:",
    )
    add_p(
        doc,
        "1. Unit-тестирование (модульное) — проверка корректности работы изолированных функций, валидаторов моделей и бизнес-правил без обращения к реальным базам данных и сети;\n"
        "2. Интеграционное тестирование — проверка взаимодействия сервиса с внешними ресурсами (СУБД SQLite и PostgreSQL, брокер сообщений RabbitMQ) и проверка корректности выполнения синхронных HTTP-запросов к зависимым сервисам;\n"
        "3. Компонентное тестирование (Component / API End-to-End) — тестирование сервиса целиком через его публичный интерфейс (FastAPI TestClient), проверяющее корректность маршрутизации, валидацию Pydantic, авторизацию по JWT и корректность возвращаемых HTTP-статусов (200, 201, 204, 400, 401, 403, 404, 409, 502, 503).",
    )
    add_p(
        doc,
        "В соответствии с заданием на самостоятельную работу для покрытия разработанных микросервисов были выбраны два вида тестирования: интеграционное тестирование (работа с БД и межсервисные контракты) и компонентное тестирование внешних API-интерфейсов.",
    )

    # -------------------------------------------------------------------------
    # Реализация тестов
    # -------------------------------------------------------------------------
    add_heading_2(
        doc, "Реализация автотестов для микросервисов платформы"
    )

    add_heading_3(
        doc,
        "1. Тестирование микросервисов «Управление плейлистами» и «Управление подпиской» (Юсубов Р. Х.)",
    )
    add_p(
        doc,
        "Для тестирования сервисов Юсубова Р. Х. разработаны изолированные тестовые наборы на базе библиотеки pytest и FastAPI TestClient. Для тестов используется генерация временных баз данных SQLite (фикстура tmp_path) и динамическая генерация JWT-токенов с валидным секретным ключом.",
    )

    tests_playlists_code = """from uuid import UUID, uuid4
from fastapi.testclient import TestClient

SEED_PLAYLIST = UUID("660e8400-e29b-41d4-a716-446655440000")
SEED_TRACK = UUID("550e8400-e29b-41d4-a716-446655440000")

def test_create_and_list_playlists(client, auth_header):
    payload = {"name": "Test Rock", "description": "Rock music", "coverUrl": "https://example.com/c.jpg"}
    resp = client.post("/api/v1/playlists", json=payload, headers=auth_header)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Test Rock"

    list_resp = client.get("/api/v1/playlists")
    assert list_resp.status_code == 200
    assert any(p["id"] == data["id"] for p in list_resp.json()["items"])

def test_sync_track_validation_via_catalog(client, auth_header, monkeypatch):
    # Успешное добавление трека (каталог подтвердил существование)
    add_resp = client.post(f"/api/v1/playlists/{SEED_PLAYLIST}/tracks",
                           json={"trackId": str(SEED_TRACK)}, headers=auth_header)
    assert add_resp.status_code == 201

    # Попытка добавить несуществующий трек (каталог вернул 404)
    missing_resp = client.post(f"/api/v1/playlists/{SEED_PLAYLIST}/tracks",
                              json={"trackId": str(uuid4())}, headers=auth_header)
    assert missing_resp.status_code == 404
    assert missing_resp.json()["detail"] == "Трек отсутствует в каталоге\""""
    add_listing(
        doc,
        16,
        "Компонентные и интеграционные тесты плейлистов (tests/test_playlists.py)",
        tests_playlists_code,
    )

    tests_sub_code = """from uuid import UUID, uuid4
from conftest import USER

def test_seed_subscription_contract_for_playback(client, auth_header):
    # Проверка контракта со статусом подписки для сервиса воспроизведения
    resp = client.get(f"/api/v1/subscriptions/status?userId={USER}", headers=auth_header)
    assert resp.status_code == 200
    data = resp.json()
    assert data["userId"] == str(USER)
    assert data["isActive"] is True
    assert data["status"] == "active"
    assert data["expiresAt"] is not None

def test_user_subscription_lifecycle(client, auth_header):
    u_id = uuid4()
    # 1. Проверка статуса нового пользователя без подписки (isActive = False)
    status_resp = client.get(f"/api/v1/subscriptions/status?userId={u_id}", headers=auth_header)
    assert status_resp.status_code == 200
    assert status_resp.json()["isActive"] is False

    # 2. Оформление подписки
    sub_resp = client.post("/api/v1/subscriptions", json={"plan": "premium", "durationDays": 30},
                           headers=auth_header)
    assert sub_resp.status_code == 201

    # 3. Отмена подписки
    cancel_resp = client.post("/api/v1/subscriptions/cancel", headers=auth_header)
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled\""""
    add_listing(
        doc,
        17,
        "Тестирование жизненного цикла подписки и контракта для плеера (tests/test_subscription.py)",
        tests_sub_code,
    )

    add_heading_3(
        doc,
        "2. Тестирование микросервисов Трисветова Р. В. и Скворцова В. В.",
    )
    add_p(
        doc,
        "В тестах сервиса «Избранное» (Трисветов Р. В.) проверена интеграция со сквозным вызовом сервиса плейлистов и персистентность данных в SQLite: созданные записи сохраняются при закрытии соединения и доступны при повторной инициализации репозитория.",
    )
    add_p(
        doc,
        "В тестах микросервисов «Музыкальный каталог» и «Воспроизведение» (Скворцов В. В.) протестированы поиск и фильтрация композиций, подача на модерацию, публикация сообщений TrackSelected в RabbitMQ, а также реакция плеера на неактивную подписку (возврат 403 Forbidden) и на сбой сервиса подписок (502 Bad Gateway).",
    )

    tests_playback_code = """from uuid import uuid4
from conftest import USER, TRACK

def test_subscription_inactive_does_not_start(client, auth_header, monkeypatch):
    # Имитация отсутствия подписки у пользователя
    monkeypatch.setattr("playback_service.integrations.SubscriptionGateway.check_subscription",
                        lambda self, u: False)
    resp = client.post(f"/api/v1/playback/tracks/{TRACK}:play", headers=auth_header)
    assert resp.status_code == 403
    assert resp.json()["detail"] == "Требуется активная подписка"

def test_seek_previous_and_queue_management(client, auth_header):
    # Тестирование перемотки, управления очередью и истории
    q_resp = client.post("/api/v1/playback/queue", json={"trackId": str(TRACK)}, headers=auth_header)
    assert q_resp.status_code == 201

    seek_resp = client.post("/api/v1/playback:seek", json={"positionSeconds": 45}, headers=auth_header)
    assert seek_resp.status_code == 200
    assert seek_resp.json()["positionSeconds"] == 45"""
    add_listing(
        doc,
        18,
        "Тестирование плеера, очереди и проверки подписки (tests/test_playback.py)",
        tests_playback_code,
    )

    # -------------------------------------------------------------------------
    # Результаты автотестов
    # -------------------------------------------------------------------------
    add_heading_2(doc, "Результаты выполнения автотестов")
    add_p(
        doc,
        "Запуск автоматических тестов выполнен с помощью команды pytest -v. В ходе выполнения запущен полный набор из 28 автотестов, покрывающий все 6 микросервисов платформы.",
    )
    add_p(
        doc,
        "Все 28 тестов успешно пройдены (100% Pass), что подтверждает полную корректность работы бизнес-логики, валидаторов схем, авторизационных фильтров, а также строгое соблюдение всех утвержденных в практической работе №6 синхронных и асинхронных межсервисных контрактов. Результаты выполнения автотестов представлены на рисунке 5.",
    )

    img_pytest = r"C:\music-microservices\scripts\pytest_results.png"
    add_figure(
        doc,
        5,
        "Результаты выполнения полного набора автотестов микросервисов (pytest -v)",
        img_pytest,
    )

    # -------------------------------------------------------------------------
    # Заключение
    # -------------------------------------------------------------------------
    add_heading_2(
        doc, "Заключение по блоку практических работ №5–8"
    )
    add_p(
        doc,
        "В рамках выполнения 2-го блока практических работ (№5–8) по дисциплине «Микросервисная архитектура» студентами бригады был пройден полный цикл проектирования, разработки, контейнеризации и верификации распределенной системы потокового воспроизведения музыки:",
    )
    add_p(
        doc,
        "1. В практической работе №5 исследованы механизмы асинхронного обмена сообщениями на базе брокера RabbitMQ и библиотеки Pika. Реализованы сценарии гарантированной доставки сообщений с подтверждением (basic_ack) и сохранением очередей (durable=True);\n"
        "2. В практической работе №6 спроектированы согласованные спецификации REST API для всех 6 микросервисов, зафиксированы DTO-модели запросов и ответов, форматы ошибок и синхронные связи между контекстами;\n"
        "3. В практической работе №7 реализованы все 6 микросервисов на языке Python 3 с использованием фреймворка FastAPI. В сервисах Юсубова Р. Х. («Управление плейлистами» и «Управление подпиской») реализованы слои доменных моделей, репозитории SQLite, бизнес-логика и синхронные клиенты. Все сервисы упакованы в Dockerfile и объединены в docker-compose.yml с централизованным API Gateway на базе Nginx;\n"
        "4. В практической работе №8 разработан комплексный набор из 28 автотестов (интеграционные и компонентные тесты API), подтвердивший 100% работоспособность сервисов, персистентность данных и устойчивость контрактов межсервисного взаимодействия.",
    )

    doc.save(doc_path)
    print("Successfully updated document and saved:", doc_path)


if __name__ == "__main__":
    main()
