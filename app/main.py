# app/main.py

import sys
import os
import time
import json
from contextlib import asynccontextmanager

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.d1_client import init_db
from app.routers import auth, admin, dashboard
from app.repositories import users as users_repo
from app.routers.auth import get_password_hash

# Startup Event to Init DB and Admin
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB Tables
    init_db()
    
    # Check/Create Admin
    admin_email = settings.APP_ADMIN_MAIL
    admin_pass = settings.APP_ADMIN_PASS
    
    existing = users_repo.get_by_email(admin_email)
    if not existing:
        print(f"Creating default admin: {admin_email}")
        users_repo.create(
            email=admin_email,
            password_hash=get_password_hash(admin_pass),
            is_admin=1,
            is_approved=1
        )
    
    yield
    # Shutdown logic if any

app = FastAPI(title="App Antigravity", lifespan=lifespan)

# Static Files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Middlewares
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception Handler for 302 redirects from deps
@app.exception_handler(302)
async def redirect_handler(request: Request, exc):
    return RedirectResponse(url=exc.headers["Location"], status_code=302)

# Routers
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(dashboard.router)

@app.get("/")
async def root():
    return RedirectResponse(url="/auth/login")
