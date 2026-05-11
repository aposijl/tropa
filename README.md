# Tropa

A computer system for personalized mountain hiking planning with safety factors.

## Tech Stack

- **Backend**: Python + FastAPI
- **Database**: PostgreSQL + PostGIS
- **Cache**: Redis
- **Frontend**: React + TypeScript
- **Infrastructure**: Docker Compose

## Getting Started

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running

### 1. Start the infrastructure (database + cache)

```bash
docker-compose up -d
```

### 2. Verify containers are running

```bash
docker-compose ps
```

You should see `tropa_db` and `tropa_redis` with status `running` (healthy).

### 3. Configure environment

Edit `backend/.env` and set your real values:

```
WEATHER_API_KEY=<your OpenWeatherMap or similar key>
SECRET_KEY=<a long random string for JWT signing>
```

### 4. Run the backend locally

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

The API will be available at http://localhost:8000  
Interactive docs: http://localhost:8000/docs

### 5. Test the health route

```bash
curl http://localhost:8000/
# {"status":"ok","app":"tropa"}
```

### Stopping everything

```bash
docker-compose down
```

To also remove stored data volumes:

```bash
docker-compose down -v
```

## Project Structure

```
tropa/
├── backend/
│   ├── api/          # Route handlers (routers)
│   ├── models/       # SQLAlchemy ORM models
│   ├── services/     # Business logic
│   ├── main.py       # FastAPI app entry point
│   └── requirements.txt
├── frontend/         # React + TypeScript app (to be scaffolded)
├── docker-compose.yml
└── README.md
```
