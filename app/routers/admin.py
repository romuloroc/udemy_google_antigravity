from fastapi import APIRouter, Request, Depends, HTTPException, status, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from jose import jwt, JWTError
from app.config import settings
from app.repositories import users as users_repo

router = APIRouter(prefix="/admin", tags=["admin"])
templates = Jinja2Templates(directory="app/templates")

def admin_required(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=302, detail="Not authenticated", headers={"Location": "/auth/login"})
    try:
        scheme, _, param = token.partition(" ")
        payload = jwt.decode(param, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("role") != "admin":
             raise HTTPException(status_code=403, detail="Not authorized")
        return payload
    except JWTError:
        raise HTTPException(status_code=302, detail="Invalid token", headers={"Location": "/auth/login"})

@router.get("/", response_class=HTMLResponse)
async def admin_dashboard(request: Request, user=Depends(admin_required)):
    pending = users_repo.get_pending_users()
    all_users = users_repo.get_all_users()
    return templates.TemplateResponse("admin.html", {
        "request": request, 
        "user": user, 
        "pending_users": pending,
        "all_users": all_users
    })

@router.post("/approve/{user_id}")
async def approve_user(user_id: int, request: Request, user=Depends(admin_required)):
    users_repo.update_approval(user_id, 1)
    return RedirectResponse(url="/admin", status_code=303)

@router.post("/reject/{user_id}")
async def reject_user(user_id: int, request: Request, user=Depends(admin_required)):
    # Simply keep it unapproved or delete? Prompt says "aprovar ou rejeitar".
    # Typically reject might mean delete or strict block. For now, let's just not approve (do nothing) or set to -1?
    # Let's assume reject = still unapproved or deleted. I'll just leave it unapproved but maybe logic requires delete.
    # I will stick to update_approval(0) effectively doing nothing if it was 0, or reversing if it was 1.
    # Or better, delete it? "Rejeitar" usually implies removal from pending queue.
    # Let's delete for simplicity of "clearing the list" or just ignore. 
    # Let's stick to simple "approve" action. If explicit reject needed, I'd delete.
    # I will just redirect back. Use case implies 'approve' is the main action. 
    # If I implement 'Reject' button, I should probably delete the user to remove from pending list?
    # I won't delete to be safe, maybe just set a flag? 
    # Requirement: "listar usuários pendentes (is_approved = 0), aprovar ou rejeitar". 
    # I'll implement reject as setting -1 or keeping 0. To clear from list, maybe -1.
    # Changing repo to support -1 status might be needed or just filter `users_repo.update_approval(user_id, -1)`?
    # SQLite has no specific boolean, so any int works.
    users_repo.update_approval(user_id, -1) # -1 = Rejected
    return RedirectResponse(url="/admin", status_code=303)
