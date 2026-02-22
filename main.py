from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

load_dotenv()

from api.routes.upload import router as upload_router
from api.routes.astrometry import router as astrometry_router
from api.routes.observations import router as observations_router
from api.routes.users import router as users_router
from api.routes.public_users import router as public_users_router
from api.routes import search, events, subscriptions
from api.utils import email
from api import auth
from api.utils.scheduler import start_scheduler

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")

app = FastAPI(title="Cosmorum API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/images", StaticFiles(directory="static/images"), name="images")
app.mount("/exports", StaticFiles(directory="exports"), name="exports")

# Routers
app.include_router(upload_router, prefix="/upload", tags=["Upload"])
app.include_router(astrometry_router, prefix="/astrometry", tags=["Astrometry"])
app.include_router(observations_router, prefix="/observations", tags=["Observations"])
app.include_router(users_router, prefix="/users", tags=["Users"])
app.include_router(events.router)
app.include_router(search.router)
app.include_router(public_users_router)
app.include_router(subscriptions.router)
app.include_router(email.router)
app.include_router(auth.router, prefix="/auth", tags=["Auth"])


@app.on_event("startup")
def startup_event():
    start_scheduler()