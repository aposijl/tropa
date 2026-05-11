from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.auth import router as auth_router
from api.comments import router as comments_router
from api.plans import router as plans_router
from api.routes import router as routes_router
from api.users import router as users_router
from api.weather import router as weather_router

app = FastAPI(title="Tropa API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/auth",   tags=["auth"])
app.include_router(users_router, prefix="/api/users",  tags=["users"])
app.include_router(routes_router, prefix="/api/routes", tags=["routes"])
app.include_router(plans_router,   prefix="/api/plans",   tags=["plans"])
app.include_router(weather_router, prefix="/api/weather", tags=["weather"])
app.include_router(comments_router, prefix="/api/comments", tags=["comments"])


@app.get("/")
def root():
    return {"status": "ok", "app": "tropa"}
