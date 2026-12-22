"""YTDown Auth — site + API do YouTube Downloader.

Rotas de página (HTML):
  GET  /                 -> redireciona para /dashboard ou /login
  GET  /login            -> formulário de login
  GET  /register         -> formulário de cadastro
  GET  /dashboard        -> painel do usuário (key + tempo restante)
  GET  /admin            -> painel admin (só is_admin)

Rotas de API (JSON):
  POST /api/register
  POST /api/login
  POST /api/redeem       (precisa token)
  GET  /api/me           (precisa token)
  POST /api/validate     (usado pelo app desktop)
  GET  /api/admin/keys
  POST /api/admin/keys
  GET  /api/admin/users
  POST /api/admin/ban/{id}
"""
import datetime as dt
import os
from typing import Optional

from fastapi import Cookie, Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import (FileResponse, HTMLResponse, JSONResponse,
                               RedirectResponse)
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session as OrmSession

import auth
import config
import i18n
import keys as keys_mod
from database import Key, SessionLocal, User, get_db, init_db

# instalador do aplicativo (fiche em downloads/ ou use a URL do GitHub Releases)
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_EXE = os.path.join(_BASE_DIR, "downloads", "Setup_YouTubeDownloader.exe")

# URL publica do instalador (GitHub Releases). Vazio = usar o arquivo local.
APP_URL = os.getenv(
    "APP_DOWNLOAD_URL",
    "https://github.com/JoelSafado/youtubedownloader/releases/latest/download/Setup_YouTubeDownloader.exe",
)


def app_disponivel() -> bool:
    return bool(APP_URL) or os.path.exists(APP_EXE)

app = FastAPI(title="YTDown Auth")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
def _startup():
    init_db()
    # cria o admin se não existir
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.username == config.ADMIN_USER).first()
        if not u:
            u = User(
                username=config.ADMIN_USER,
                email=None,
                password_hash=auth.hash_password(config.ADMIN_PASS),
                is_admin=True,
            )
            db.add(u)
            db.commit()
            print(f"[init] admin criado: {config.ADMIN_USER}")
        elif not u.is_admin:
            u.is_admin = True
            db.commit()
    finally:
        db.close()


# ========================================================================
#  HELPERS
# ========================================================================
def current_user(request: Request, token: Optional[str] = None):
    """Pega o usuário do cookie ou do header Authorization: Bearer <token>."""
    if not token:
        token = request.cookies.get("access_token", "")
        if token.startswith("Bearer "):
            token = token[7:]
    if not token:
        authz = request.headers.get("authorization", "")
        if authz.lower().startswith("bearer "):
            token = authz[7:].strip()
    if not token:
        return None
    payload = auth.decode_token(token)
    if not payload:
        return None
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.id == int(payload["sub"])).first()
        if u is None or u.is_banned:
            return None
        db.expunge(u)
        return u
    finally:
        db.close()


def require_user(request: Request):
    u = current_user(request)
    if not u:
        raise HTTPException(401, "Não autenticado")
    return u


def require_admin(request: Request):
    u = current_user(request)
    if not u or not u.is_admin:
        raise HTTPException(403, "Acesso negado")
    return u


def render(request: Request, name: str, ctx: dict, status_code: int = 200):
    """Wrapper para TemplateResponse com a API nova do Starlette (>=0.29 / 1.x).

    Injeta automaticamente o idioma atual (cookie > Accept-Language)
    e a lista de idiomas disponiveis para o seletor.
    """
    lang = i18n.current(request)
    base = {
        "lang": lang,
        "langs": i18n.LANGS,
        "lang_names": i18n.LANG_NAMES,
        "lang_short": i18n.LANG_SHORT,
        "t": i18n.make_getter(lang),
    }
    base.update(ctx)
    return templates.TemplateResponse(
        request=request, name=name, context=base, status_code=status_code,
    )


def set_lang_cookie(response, lang: str):
    """Grava o idioma por 1 ano."""
    response.set_cookie("lang", lang, max_age=60 * 60 * 24 * 365,
                        samesite="lax")
    return response


def user_status(u: User) -> dict:
    active = auth.is_active(u.expires_at)
    left = auth.days_left(u.expires_at)
    secs = 0
    if u.expires_at:
        secs = int((u.expires_at - dt.datetime.utcnow()).total_seconds())
        if secs < 0:
            secs = 0
    return {
        "username": u.username,
        "is_admin": bool(u.is_admin),
        "active": active,
        "days_left": left if active else 0,
        "expires_at": u.expires_at.strftime("%d/%m/%Y %H:%M") if u.expires_at else None,
        "seconds_left": secs,
    }


# ========================================================================
#  PÁGINAS
# ========================================================================
@app.get("/lang/{code}")
def set_language(code: str, request: Request, next: str = "/dashboard"):
    """Troca o idioma e volta para a pagina anterior."""
    lang = i18n.normalize(code)
    # so aceita caminhos internos (evita open redirect)
    dest = next if next.startswith("/") and not next.startswith("//") else "/dashboard"
    r = RedirectResponse(dest, status_code=302)
    return set_lang_cookie(r, lang)


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    u = current_user(request)
    if u:
        return RedirectResponse("/dashboard", status_code=302)
    return RedirectResponse("/login", status_code=302)


@app.get("/login", response_class=HTMLResponse)
def page_login(request: Request):
    return render(request, "login.html", {"erro": None})


@app.get("/register", response_class=HTMLResponse)
def page_register(request: Request):
    return render(request, "register.html", {"erro": None})


@app.get("/dashboard", response_class=HTMLResponse)
def page_dashboard(request: Request):
    u = current_user(request)
    if not u:
        return RedirectResponse("/login", status_code=302)
    return render(request, "dashboard.html",
                  {**user_status(u), "app_available": app_disponivel()})


@app.get("/download/app")
def download_app(request: Request):
    """Redireciona para o instalador. Exige login."""
    u = current_user(request)
    if not u:
        return RedirectResponse("/login", status_code=302)
    if APP_URL:
        return RedirectResponse(APP_URL, status_code=302)
    if not os.path.exists(APP_EXE):
        raise HTTPException(404, "Aplicativo ainda não disponível")
    return FileResponse(
        APP_EXE,
        media_type="application/vnd.microsoft.portable-executable",
        filename="Setup_YouTubeDownloader.exe",
    )


@app.get("/admin", response_class=HTMLResponse)
def page_admin(request: Request):
    u = current_user(request)
    if not u:
        return RedirectResponse("/login", status_code=302)
    if not u.is_admin:
        return RedirectResponse("/dashboard", status_code=302)
    return render(request, "admin.html",
                  {**user_status(u), "durations": keys_mod.DURATIONS})


@app.get("/logout")
def logout():
    r = RedirectResponse("/login", status_code=302)
    r.delete_cookie("access_token")
    return r


# ========================================================================
#  FORMULÁRIOS (POST de página)
# ========================================================================
@app.post("/login")
def form_login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: OrmSession = Depends(get_db),
):
    username = username.strip()
    u = db.query(User).filter(User.username == username).first()
    if not u or not auth.verify_password(password, u.password_hash):
        return render(request, "login.html",
                      {"erro": i18n.t("err_bad_login", i18n.current(request))}, 401)
    if u.is_banned:
        return render(request, "login.html",
                      {"erro": i18n.t("err_banned", i18n.current(request))}, 403)
    u.last_login = dt.datetime.utcnow()
    db.commit()

    token = auth.create_token(u.id, u.username, u.is_admin)
    r = RedirectResponse("/admin" if u.is_admin else "/dashboard", status_code=302)
    r.set_cookie("access_token", token, httponly=True, samesite="lax",
                 max_age=60 * 60 * 24 * 7)
    return r


@app.post("/register")
def form_register(
    request: Request,
    username: str = Form(...),
    email: str = Form(""),
    password: str = Form(...),
    password2: str = Form(...),
    db: OrmSession = Depends(get_db),
):
    username = username.strip()
    email = email.strip().lower() or None

    lang = i18n.current(request)

    def err(msg_key):
        return render(request, "register.html",
                      {"erro": i18n.t(msg_key, lang)}, 400)

    if len(username) < 3 or len(username) > 20:
        return err("err_user_len")
    if not username.replace("_", "").isalnum():
        return err("err_user_chars")
    if len(password) < 6:
        return err("err_pass_len")
    if password != password2:
        return err("err_pass_match")
    if db.query(User).filter(User.username == username).first():
        return err("err_user_exists")
    if email and db.query(User).filter(User.email == email).first():
        return err("err_email_exists")

    u = User(username=username, email=email,
             password_hash=auth.hash_password(password))
    db.add(u)
    db.commit()

    token = auth.create_token(u.id, u.username, False)
    r = RedirectResponse("/dashboard", status_code=302)
    r.set_cookie("access_token", token, httponly=True, samesite="lax",
                 max_age=60 * 60 * 24 * 7)
    return r


@app.post("/redeem")
def form_redeem(
    request: Request,
    code: str = Form(...),
    user: User = Depends(require_user),
    db: OrmSession = Depends(get_db),
):
    # recarrega na sessão que vai commitar
    u2 = db.query(User).filter(User.id == user.id).first()
    ok, msg = keys_mod.redeem(db, u2, code, lang=i18n.current(request))
    db.refresh(u2)
    return render(request, "dashboard.html",
                  {**user_status(u2),
                   "app_available": app_disponivel(),
                   "msg_ok": msg if ok else None,
                   "msg_erro": None if ok else msg})


# ========================================================================
#  API JSON
# ========================================================================
class RegIn(BaseModel):
    username: str
    password: str
    email: Optional[str] = None


class LoginIn(BaseModel):
    username: str
    password: str


class RedeemIn(BaseModel):
    code: str


class NewKeyIn(BaseModel):
    duration_days: int = 7
    quantity: int = 1
    note: Optional[str] = ""


@app.post("/api/register")
def api_register(body: RegIn, db: OrmSession = Depends(get_db)):
    username = body.username.strip()
    if len(username) < 3:
        raise HTTPException(400, "Usuário muito curto")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(400, "Usuário já existe")
    u = User(username=username, email=(body.email or None),
             password_hash=auth.hash_password(body.password))
    db.add(u)
    db.commit()
    return {"ok": True, "token": auth.create_token(u.id, u.username, False),
            **user_status(u)}


@app.post("/api/login")
def api_login(body: LoginIn, db: OrmSession = Depends(get_db)):
    u = db.query(User).filter(User.username == body.username.strip()).first()
    if not u or not auth.verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Usuário ou senha incorretos")
    if u.is_banned:
        raise HTTPException(403, "Conta bloqueada")
    u.last_login = dt.datetime.utcnow()
    db.commit()
    return {"ok": True, "token": auth.create_token(u.id, u.username, u.is_admin),
            **user_status(u)}


@app.get("/api/me")
def api_me(user: User = Depends(require_user)):
    return {"ok": True, **user_status(user)}


@app.post("/api/redeem")
def api_redeem(body: RedeemIn, request: Request, db: OrmSession = Depends(get_db)):
    user = require_user(request)
    # recarrega DENTRO da sessão que vai commitar (evita instância desanexada)
    u2 = db.query(User).filter(User.id == user.id).first()
    if u2 is None:
        raise HTTPException(401, "Usuário não encontrado")
    ok, msg = keys_mod.redeem(db, u2, body.code)
    db.refresh(u2)
    if not ok:
        raise HTTPException(400, msg)
    return {"ok": True, "message": msg, **user_status(u2)}


@app.post("/api/validate")
def api_validate(request: Request):
    """O APP DESKTOP chama isso antes de baixar.

    Retorna 200 se a key está ativa, 403 se expirou.
    Também devolve o AVISO de versão (mensagem que o cliente vê no app).
    """
    user = current_user(request)
    if not user:
        raise HTTPException(401, "Faça login novamente")
    st = user_status(user)
    if not st["active"]:
        raise HTTPException(403, "Sua chave expirou")

    return {"ok": True, **st, "notice": status_aviso(request)}


# ========================================================================
#  AVISO DE VERSAO (o que o cliente ve dentro do app)
# ========================================================================
# Configure no Railway:
#   APP_VERSION_OK  = "1.0.4"      -> versao atual publicada
#   APP_NOTICE_MODE = "ok"|"update" -> forca o estado (opcional)
#
# O app manda a versao dele em ?build=1.0.4. Se for diferente da atual,
# mostra "baixe novamente e reinstale". Se igual, "tudo atualizado".

APP_VERSION_OK = os.getenv("APP_VERSION_OK", "1.0.4")


def _confirmar_versao() -> str:
    """Le a versao mais recente do GitHub (cache de 10 min)."""
    global _VER_CACHE
    import time as _t
    agora = _t.time()
    if _VER_CACHE and (agora - _VER_CACHE[0]) < 600:
        return _VER_CACHE[1]
    try:
        import json
        import urllib.request
        url = ("https://api.github.com/repos/JoelSafado/youtubedownloader"
               "/releases/latest")
        req = urllib.request.Request(url, headers={"User-Agent": "ytdown"})
        with urllib.request.urlopen(req, timeout=5) as r:
            tag = json.loads(r.read().decode()).get("tag_name", "")
        versao = tag.lstrip("vV") or APP_VERSION_OK
    except Exception:
        versao = APP_VERSION_OK
    _VER_CACHE = (agora, versao)
    return versao


_VER_CACHE = None


def status_aviso(request: Request) -> dict:
    """Monta o aviso que aparece embaixo do tempo restante no app."""
    lang = i18n.normalize(request.query_params.get("lang")
                          or request.headers.get("accept-language", "en"))
    cliente = (request.query_params.get("build") or "").strip()
    modo = (os.getenv("APP_NOTICE_MODE") or "").strip().lower()

    if modo in ("ok", "update"):
        atualizado = modo == "ok"
    elif not cliente:
        atualizado = True          # app antigo nao manda versao -> nao incomoda
    else:
        atualizado = cliente == _confirmar_versao()

    site = (config.PUBLIC_URL or "").rstrip("/")

    if atualizado:
        texto = i18n.t("notice_ok", lang)
    else:
        texto = i18n.t("notice_update", lang)

    return {
        "ok": atualizado,
        "text": texto,
        "url": site + "/",
        "version_current": _confirmar_versao(),
        "version_client": cliente or None,
    }


@app.get("/api/status")
def api_status(request: Request):
    """Aviso sem precisar de login (usado pela tela de login do app)."""
    return status_aviso(request)


# ========================================================================
#  ADMIN
# ========================================================================
@app.get("/api/admin/keys")
def admin_keys(admin: User = Depends(require_admin), db: OrmSession = Depends(get_db)):
    rows = db.query(Key).order_by(Key.created_at.desc()).limit(500).all()
    out = []
    for k in rows:
        owner = None
        if k.used_by:
            ou = db.query(User).filter(User.id == k.used_by).first()
            owner = ou.username if ou else "?"
        out.append({
            "id": k.id, "code": k.code, "days": k.duration_days,
            "used": k.used_by is not None, "owner": owner,
            "created_at": k.created_at.strftime("%d/%m/%Y %H:%M") if k.created_at else "",
        })
    return {"ok": True, "keys": out}


@app.post("/api/admin/keys")
def admin_new_key(body: NewKeyIn, admin: User = Depends(require_admin),
                  db: OrmSession = Depends(get_db)):
    qty = max(1, min(body.quantity, 100))
    made = [keys_mod.new_key(db, body.duration_days, body.note or "").code
            for _ in range(qty)]
    return {"ok": True, "codes": made}


@app.get("/api/admin/users")
def admin_users(admin: User = Depends(require_admin), db: OrmSession = Depends(get_db)):
    rows = db.query(User).order_by(User.created_at.desc()).limit(1000).all()
    out = []
    for u in rows:
        st = user_status(u)
        out.append({
            "id": u.id, "username": u.username, "email": u.email,
            "admin": bool(u.is_admin), "banned": bool(u.is_banned),
            "active": st["active"], "days_left": st["days_left"],
            "expires_at": st["expires_at"],
            "created_at": u.created_at.strftime("%d/%m/%Y") if u.created_at else "",
        })
    return {"ok": True, "users": out}


@app.post("/api/admin/ban/{user_id}")
def admin_ban(user_id: int, admin: User = Depends(require_admin),
              db: OrmSession = Depends(get_db)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, "Usuário não encontrado")
    u.is_banned = not u.is_banned
    db.commit()
    return {"ok": True, "banned": u.is_banned}


@app.post("/api/admin/give/{user_id}")
def admin_give(user_id: int, days: int = Form(7),
               admin: User = Depends(require_admin),
               db: OrmSession = Depends(get_db)):
    """Dá dias direto para um usuário (sem key)."""
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, "Usuário não encontrado")
    now = dt.datetime.utcnow()
    base = u.expires_at if (u.expires_at and u.expires_at > now) else now
    u.expires_at = base + dt.timedelta(days=days)
    db.commit()
    return {"ok": True, **user_status(u)}


@app.get("/health")
def health():
    return {"ok": True, "app": config.APP_NAME}
