from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from jose import jwt, JWTError
from app.config import settings
from app.services import prices as prices_service
from app.repositories import users as users_repo

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
templates = Jinja2Templates(directory="app/templates")

def user_required(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=302, detail="Not authenticated", headers={"Location": "/auth/login"})
    try:
        scheme, _, param = token.partition(" ")
        payload = jwt.decode(param, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        
        # Check if approved
        email = payload.get("sub")
        user_db = users_repo.get_by_email(email)
        if not user_db or not user_db.get("is_approved"):
             # If logged in but not approved (or deleted), force logout or show error
             raise HTTPException(status_code=403, detail="Account pending approval")
             
        return user_db
    except JWTError:
        raise HTTPException(status_code=302, detail="Invalid token", headers={"Location": "/auth/login"})

@router.get("/", response_class=HTMLResponse)
async def dashboard_page(request: Request, user=Depends(user_required)):
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user_email": user["email"]
    })

@router.get("/api/prices")
async def get_prices(symbol: str, user=Depends(user_required)):
    # Standardize symbol input?
    data = prices_service.get_price_history(symbol.upper())
    
    # Normalize base 100
    if not data:
        return []
    
    # Sort by date just in case
    data.sort(key=lambda x: x["date"])
    
    first_close = data[0]["close"]
    normalized_data = []
    
    for item in data:
        norm_val = (item["close"] / first_close) * 100
        normalized_data.append({
            "date": item["date"],
            "value": norm_val,
            "original_close": item["close"]
        })
        
    return normalized_data
