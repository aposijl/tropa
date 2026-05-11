# Tropa — Архітектура та реалізація

Застосунок для планування пішохідних маршрутів Карпатами. Підбирає маршрути на основі фізичної підготовки, спорядження та погоди.

---

## Стек

| Шар | Технологія |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn |
| ORM | SQLAlchemy 2.0 (mapped_column, Mapped) |
| База даних | PostgreSQL 15 + PostGIS 3.3 |
| Геометрія | GeoAlchemy2 + Shapely 2.x |
| Кеш погоди | Redis 7 (опціонально, без нього fallback) |
| Auth | JWT (python-jose), bcrypt |
| Frontend | React 18 + TypeScript (Create React App) |
| Роутинг | react-router-dom v6 |
| HTTP-клієнт | axios |
| Карта | react-leaflet v5 + leaflet |
| Стилі | Inline styles (без CSS-фреймворку), CSS-змінні в index.css |

**Порти:** backend — `http://localhost:8001`, frontend — `http://localhost:3000`

---

## Структура проєкту

```
tropa/
├── backend/
│   ├── main.py                  # FastAPI app, CORS, підключення роутерів
│   ├── schemas.py               # Всі Pydantic v2 моделі
│   ├── seed_data.py             # Початкове заповнення БД
│   ├── create_tables.py         # Створення таблиць через SQLAlchemy
│   ├── models/
│   │   ├── base.py              # Base, engine, SessionLocal, get_db
│   │   ├── user.py              # User, UserProfile
│   │   ├── route.py             # Region, Route (+ property coordinates)
│   │   └── plan.py              # HikingPlan
│   ├── api/
│   │   ├── deps.py              # get_current_user (JWT decode)
│   │   ├── auth.py              # POST /register, POST /login
│   │   ├── users.py             # GET/PUT /profile
│   │   ├── routes.py            # GET /routes, POST /recommend
│   │   └── plans.py             # GET/POST/DELETE /plans, PATCH /plans/{id}/status
│   └── services/
│       ├── naismith.py          # Формула Наймілла (час маршруту)
│       ├── scoring.py           # Оцінка сумісності маршруту з профілем
│       ├── safety.py            # Індекс безпеки (погода + фітнес + спорядження)
│       └── weather.py           # OpenWeatherMap API + Redis кеш
└── frontend/
    └── src/
        ├── api/client.ts        # axios + всі API-функції + TypeScript типи
        ├── App.tsx              # Auth стан, Navbar, роути
        ├── index.css            # CSS-змінні (--primary, --bg, --safe, тощо)
        ├── pages/
        │   ├── LoginPage.tsx    # Логін/реєстрація
        │   ├── HomePage.tsx     # Статистика + рекомендації (з localStorage)
        │   ├── RoutesPage.tsx   # Фільтри + Leaflet карта + картки маршрутів
        │   ├── PlansPage.tsx    # Планування + оцінка ризиків + список походів
        │   └── ProfilePage.tsx  # Слайдери фітнесу + чекбокси спорядження
        └── components/
            └── RouteCard.tsx    # Картка маршруту (сумісність, ризики, кнопка плану)
```

---

## База даних

### Таблиці

**users**
- `id` UUID PK
- `email` VARCHAR unique
- `password_hash` VARCHAR (bcrypt)
- `created_at` TIMESTAMPTZ

**user_profiles** (1:1 з users, CASCADE delete)
- `fitness_level` INT 1–5
- `experience_hikes` INT
- `max_distance_km` INT
- `max_elevation_gain` INT
- `age` INT nullable
- `equipment` VARCHAR[] — список спорядження користувача

**regions**
- `id` UUID PK
- `name` VARCHAR (Chornohora, Svydovets)
- `country` VARCHAR

**routes**
- `id` UUID PK
- `name`, `distance_km`, `elevation_gain`, `max_elevation`, `difficulty` (1–5), `duration_days`
- `required_equipment` VARCHAR[] — базове обов'язкове спорядження (весь рік)
- `winter_equipment` VARCHAR[] — додаткове спорядження лише взимку (грудень–березень)
- `path_geom` GEOMETRY(LINESTRING, SRID=4326) — PostGIS лінія маршруту
- `elevation_profile` JSONB — `[{km, elevation}, ...]`
- `region_id` UUID FK → regions

**hiking_plans**
- `id` UUID PK
- `user_id` UUID FK → users CASCADE
- `route_id` UUID FK → routes CASCADE
- `planned_date` DATE
- `status` VARCHAR: `planned` | `completed` | `cancelled`
- `safety_report` JSONB — `{level, score, risks[], weather{}}`
- `notes` TEXT nullable

### Маршрути в БД (5 шт.)

| Маршрут | Дист. | Набір | Склад. | Дні |
|---|---|---|---|---|
| Hoverla from Zaroslyak | 10 км | 600 м | 3 | 1 |
| Petros from Lazeshchyna | 14 км | 850 м | 3 | 1 |
| Pip Ivan via Dzembronya | 16 км | 1150 м | 4 | 2 |
| Chornohora Ridge Traverse | 32 км | 2100 м | 5 | 3 |
| Blyznytsia from Dragobrat | 9 км | 530 м | 2 | 1 |

---

## API ендпоінти

### Auth — `/api/auth`
| Метод | Шлях | Опис |
|---|---|---|
| POST | `/register` | Реєстрація, повертає `{message, user_id}` |
| POST | `/login` | Логін, повертає `{access_token, token_type}` |

JWT зберігається у `localStorage` під ключем `token`. Термін дії — 7 днів.

### Users — `/api/users`
| Метод | Шлях | Опис |
|---|---|---|
| GET | `/profile` | Повертає профіль (або defaults якщо не заповнений) |
| PUT | `/profile` | Створює або оновлює профіль (upsert) |

### Routes — `/api/routes`
| Метод | Шлях | Опис |
|---|---|---|
| GET | `/` | Всі маршрути з координатами |
| GET | `/{id}` | Один маршрут |
| POST | `/recommend` | Рекомендації з урахуванням дати (`{planned_date}`) |

**Важливо:** `GET /` і `GET /{id}` явно викликають `RouteResponse.model_validate(route)` — інакше `@property coordinates` не спрацьовує при FastAPI-серіалізації.

### Plans — `/api/plans`
| Метод | Шлях | Опис |
|---|---|---|
| GET | `/` | Плани поточного юзера (sorted by date) |
| POST | `/` | Створити план (обраховується safety_report) |
| DELETE | `/{id}` | Видалити план (204) |
| PATCH | `/{id}/status` | Оновити статус `{status: "completed"}` |

---

## Сервіси

### `services/naismith.py`
Формула Наймілла:
```
T (години) = distance_km / 5 + elevation_gain / 600
```

### `services/scoring.py` — оцінка сумісності
Повертає `float 0.0–1.0`:
```python
score = 0.25 * s_dist + 0.30 * s_elev + 0.30 * s_diff + 0.15 * s_equip
```
- `s_dist` = min(1, user_max_dist / route_dist)
- `s_elev` = min(1, user_max_elev / route_elev)
- `s_diff` = max(0, 1 − |route_difficulty − fitness_level| / 4)
- `s_equip` = частка необхідного спорядження яке є у юзера

Приймає `hike_date` — взимку (грудень–березень) `winter_equipment` додається до required.

### `services/safety.py` — індекс безпеки
Повертає `{level, score 0–100, risks[]}`:

**Погода:**
- вітер > 60 км/г → +40 (НЕБЕЗПЕЧНО)
- вітер > 40 → +20
- опади > 20 мм → +20; > 5 мм → +10
- температура < −10°C → +30; < 0°C → +15

**Фітнес:**
- час маршруту > t_max × 1.5 → +25
- час маршруту > t_max × 1.2 → +15
- складність > fitness_level + 1 → +25

`t_max` по рівням: `{1:4, 2:6, 3:8, 4:10, 5:99}` годин

**Спорядження:**
- за кожен відсутній обов'язковий предмет → +20
- немає жодного спорядження в профілі → +15

**Рівні:** score < 20 → SAFE, < 50 → CAUTION, ≥ 50 → DANGEROUS

**Нормалізація спорядження:**
```python
_aliases = {"map": "navigation"}
def _norm(s): return _aliases.get(s.lower().replace(" ", "_"), s...)
```
Пробіли → підкреслення, "map" → "navigation".

Приймає `hike_date` — взимку `winter_equipment` включається у `required`.

### `services/weather.py`
1. Перевіряє Redis-кеш (TTL 3 год)
2. Запит до OpenWeatherMap API (`/data/2.5/weather`)
3. При помилці Redis або API → fallback `{temp: 10, wind_speed: 0, precipitation: 0}`
4. Вітер конвертується м/с → км/г (× 3.6)

---

## Геометрія маршрутів

Координати зберігаються як `LINESTRING` у PostGIS (SRID 4326). WKT формат: `(longitude latitude)`.

**Конвертація для Leaflet (потрібен `[lat, lon]`):**
```python
# models/route.py
from geoalchemy2.shape import to_shape  # вимагає shapely

@property
def coordinates(self) -> list[list[float]] | None:
    if self.path_geom is None:
        return None
    shape = to_shape(self.path_geom)
    return [[lat, lon] for lon, lat in shape.coords]  # swap!
```

Shapely встановлено вручну: `pip install shapely`.

---

## Алгоритм рекомендацій

```python
# POST /api/routes/recommend  {planned_date}
final_score = route_score * 0.6 + (1 − safety_score / 100) * 0.4
```

Сортування: SAFE → CAUTION → DANGEROUS (всередині кожного рівня — за final_score desc). Повертає топ-5. DANGEROUS маршрути **не фільтруються** — показуються з червоним badge і списком ризиків.

---

## Frontend

### Кольорова схема (CSS змінні)
```css
--primary: #00897B   /* teal */
--bg: #F5F5F5
--safe: #4CAF50
--caution: #FF9800
--danger: #F44336
```

### Auth flow
- Токен зберігається в `localStorage['token']`
- Email зберігається в `localStorage['email']`
- `App.tsx` перевіряє токен при монтуванні, захищає роути

### Збереження стану між сесіями
- `localStorage['tropa_recommendations']` — `{date, recs[]}` — рекомендації HomePage
- `localStorage['tropa_fav_regions']` — улюблені регіони з ProfilePage

### Сторінки

**LoginPage** — форма входу/реєстрації, teal градієнт

**HomePage**
- Статистика: заплановані / рекомендації / завершені
- Date picker + кнопка "Отримати рекомендації"
- Результати зберігаються в localStorage, відновлюються при поверненні

**RoutesPage**
- Фільтри: регіон, складність min/max, макс. дистанція
- Leaflet карта (центр Карпат 48.15, 24.50, zoom 9)
- Клік на картку → `fitBounds` до маршруту, виділяється teal (інші залишаються синіми)
- Polyline для кожного маршруту з Tooltip (назва при наведенні)

**ProfilePage**
- Слайдери: рівень фітнесу (1–5), досвід, макс. дистанція, макс. набір висоти
- Чекбокси спорядження (12 позицій):
  `hiking_boots, trekking_poles, rain_jacket, warm_layer, navigation, first_aid_kit, flashlight, sleeping_bag, tent, water, crampons, water_filter`
- Улюблені регіони (pills, localStorage)

**PlansPage**
- Ліва колонка: форма нового походу (маршрут + дата + нотатки)
- Права колонка: оцінка ризиків для обраного маршруту/дати (live)
- Список планів: статус badge + ризики + кнопки "Відмітити як пройдений" / "Видалити"

### RouteCard
- Показує: назва, дистанція, набір висоти, складність, тривалість
- Якщо `RouteRecommendation`: safety badge (Безпечно/Обережно/Небезпечно), прогрес-бар сумісності (`score * 100`%), ризики як chips
- Кнопка "Зберегти план" (якщо передано `savedDate`)

---

## Запуск

```bash
# Backend
cd backend
uvicorn main:app --reload --port 8001

# Frontend
cd frontend
npm start
```

**.env** (backend):
```
DATABASE_URL=postgresql://tropa:tropa_pass@localhost:5432/tropa_db
SECRET_KEY=<jwt-secret>
WEATHER_API_KEY=<openweathermap-key>
REDIS_URL=redis://localhost:6379/0
```

---

## Відомі нюанси

1. **`model_validate` обов'язковий** у `list_routes` і `get_route` — FastAPI не викликає `@property` автоматично при серіалізації ORM-об'єктів (тільки `from_attributes=True` + явний виклик)
2. **Shapely** треба встановити окремо: `pip install shapely` (не входить у базовий geoalchemy2)
3. **"map" → "navigation"** — маршрути в БД мають `"map"`, ProfilePage зберігає `"navigation"`; аліас в `_norm()` в обох сервісах
4. **WKT координати** — порядок (lon, lat), Leaflet очікує [lat, lon] — swap у `coordinates` property
5. **Зимовий сезон** — місяці 12, 1, 2, 3; `winter_equipment` додається до required лише тоді
6. **Redis не обов'язковий** — при недоступності weather повертає fallback без помилки
