from fastapi import APIRouter, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from passlib.context import CryptContext
from jose import jwt, JWTError
from datetime import datetime, timedelta
from typing import Optional

from app.config import settings
from app.repositories import users as users_repo
from app import rate_limit

router = APIRouter(prefix="/auth", tags=["auth"])
templates = Jinja2Templates(directory="app/templates")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, hashed_password):
    # Bcrypt tem limite de 72 bytes - truncar manualmente se necessário
    # Truncar em bytes e decodificar de volta, ignorando caracteres incompletos
    password_bytes = plain_password.encode('utf-8')[:72]
    truncated_password = password_bytes.decode('utf-8', errors='ignore')
    return pwd_context.verify(truncated_password, hashed_password)

def get_password_hash(password):
    # Bcrypt tem limite de 72 bytes - truncar manualmente se necessário
    # Truncar em bytes e decodificar de volta, ignorando caracteres incompletos
    password_bytes = password.encode('utf-8')[:72]
    truncated_password = password_bytes.decode('utf-8', errors='ignore')
    return pwd_context.hash(truncated_password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@router.post("/register")
async def register(request: Request, email: str = Form(...), password: str = Form(...), confirm_password: str = Form(...)):
    if password != confirm_password:
        return templates.TemplateResponse("register.html", {"request": request, "error": "Senhas não conferem"})
    
    existing = users_repo.get_by_email(email)
    if existing:
        return templates.TemplateResponse("register.html", {"request": request, "error": "Email já cadastrado"})
    
    hashed = get_password_hash(password)
    users_repo.create(email, hashed)
    
    return RedirectResponse(url="/auth/login?msg=registered", status_code=303)

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, msg: Optional[str] = None):
    return templates.TemplateResponse("login.html", {"request": request, "msg": msg})

@router.post("/login")
async def login(request: Request, email: str = Form(...), password: str = Form(...)):
    # 1. Rate Limit Check
    client_ip = request.client.host
    limit_status = rate_limit.check_rate_limit(client_ip)
    
    if not limit_status["allowed"]:
        return templates.TemplateResponse("login.html", {
            "request": request, 
            "error": f"Muitas tentativas. Tente novamente em {limit_status['retry_after']} segundos."
        })

    user = users_repo.get_by_email(email)
    
    # Verify User
    if not user or not verify_password(password, user["password_hash"]):
        rate_limit.record_login_attempt(client_ip, success=False)
        return templates.TemplateResponse("login.html", {"request": request, "error": "Credenciais inválidas"})
    
    # Success
    rate_limit.record_login_attempt(client_ip, success=True)
    
    token = create_access_token({"sub": user["email"], "role": "admin" if user["is_admin"] else "user"})
    
    response = RedirectResponse(url="/dashboard" if not user["is_admin"] else "/admin", status_code=303)
    response.set_cookie(key="access_token", value=f"Bearer {token}", httponly=True)
    return response

@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/auth/login", status_code=303)
    response.delete_cookie("access_token")
    return response
