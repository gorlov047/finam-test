# Course Recommender Assistant (MVP)

Прототип диалогового ассистента для персональных рекомендаций курсов по weekly-пулу пользователя.

## Что делает проект
- принимает `user_id`;
- открывает чат-сессию;
- обрабатывает запросы пользователя (`курс по акциям`, `подешевле`, `со скидкой`), включая базовую логику для учета темы курса (BM-25);
- ищет релевантные курсы в weekly-рекомендациях пользователя;
- ранжирует курсы детерминированной формулой;
- генерирует ответ (шаблонно или через LLM только для verbalization);
- хранит историю и state диалога в SQLite.

## Архитектура
### Компоненты
- `FastAPI` backend (`app/main.py`, `app/api/chat.py`)
- `Streamlit` frontend (`frontend/streamlit_app.py`)
- `RecommendationRepository` (чтение и нормализация `df.csv`)
- `ChatRepository` (SQLite: `chat_sessions`, `chat_messages`, `dialog_state`)
- `IntentParser` (rules-first)
- `BM25SearchService` (in-memory индекс на weekly-пуле пользователя)
- `Ranker` (детерминированный scoring)
- `ResponseGenerator` + `LLMClient` (опционально)

### Пайплайн обработки сообщения
1. Проверка сессии
2. Загрузка истории и state
3. Загрузка weekly-рекомендаций пользователя
4. Парсинг интента
5. BM25-поиск (если есть тема)
6. Ранжирование
7. Выбор top-3
8. Генерация ответа
9. Сохранение сообщений
10. Обновление state

## Почему BM25 вместо embeddings в MVP
- Локальный и детерминированный поиск без внешних API и без дополнительных расходов.
- Быстрый cold-start: спарс индекс строится лениво по конкретному `user_id`.
- Просто интерпретировать.
- Для MVP это проще в эксплуатации, чем embeddings-пайплайн (нужна модель, где-то крутить или вызвать по API, векторная БД).

## Зачем нужна лемматизация русского
Русские запросы сильно зависят от форм слова: `акции`, `акций`, `акциям`.
Без лемматизации спарс поиск работать не будет. `pymorphy3` приводит слова к лемме.

## Почему LLM почти не используется
Для MVP/POC нужно сделать самое простое решение в условиях, что у нас нет какого-то AS-IS. Rule-based даёт возможность построить простейшую логику реранжирования и избежать проблем, связанных с галлюцинациями и другими проблемами LLM. Ну и это очень дешево. В дальнейшем можно добавить LLM чуть-чуть воли и дать возможность ей вытягивать из пользователя необходимую для уточнения рекомендаций информацию (новичок ли он, какие темы интересуют и т.п.). При этом эту инфу можно использовать все так же для реранжирования real-time с помощью рексистемы и новых данных и уже эти рекомендации возвращать в чат.

## Запуск через Docker Compose
### 1) Подготовка (в .env можно прописать свои секреты для LLM)
```bash
cp .env.example .env
```

### 2) Запуск
```bash
docker compose up --build
```

### 3) Доступ
- Backend docs: `http://localhost:8000/docs`
- Frontend (Streamlit): `http://localhost:8501`

## Docker-структура
- `Dockerfile` — backend
- `frontend/Dockerfile` — frontend
- `docker-compose.yml` — оркестрация двух сервисов

## Volumes и порты
В `docker-compose.yml` проброшены:
- backend port: `${APP_PORT:-8000}:8000`
- frontend port: `${STREAMLIT_PORT:-8501}:8501`
- CSV volume: `./df.csv:/app/data/df.csv:ro`
- SQLite volume: `sqlite_data:/app/data`

## ENV-переменные
### Обязательные для базового запуска
- `APP_HOST` (default `0.0.0.0`)
- `APP_PORT` (default `8000`)
- `STREAMLIT_PORT` (default `8501`)
- `DATA_PATH` (default `/app/data/df.csv`)
- `SQLITE_PATH` (default `/app/data/app.db`)
- `BACKEND_URL` (default `http://backend:8000`)

### Опциональные для LLM verbalization
- `LLM_PROVIDER` (`none` | `mock` | `openai_compatible`)
- `LLM_API_KEY`
- `OPENAI_COMPATIBLE_BASE_URL`
- `OPENAI_COMPATIBLE_MODEL`

Важно: даже при включенном LLM список курсов и порядок берутся только из ranker.

## Тесты
```bash
pytest -q
```

Покрыто:
- intent parser
- BM25
- ranker profiles
- API flow (`/chat/start`, `/chat/message`, `/chat/history/{user_id}`)

## Ограничения MVP
- Rules-based intent парсер не покрывает все формулировки пользователя.
- Нет авторизации.
- Нет сложной бизнес-валидации цен/продуктовых ограничений.
- История хранится в SQLite.
- Объяснения рекомендаций базовые (rule-based).
- LLM используется только для текста ответа, не для выбора курсов.
