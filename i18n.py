"""Sistema de idiomas do site (en, es, pt).

O idioma fica num cookie `lang`. Se não existir, usa o Accept-Language.
"""
import os
from typing import Optional

LANGS = ("en", "es", "pt")
DEFAULT_LANG = "en"

LANG_NAMES = {
    "en": "English",
    "es": "Espanol",
    "pt": "Portugues",
}

# rótulo curto para o seletor
LANG_SHORT = {"en": "EN", "es": "ES", "pt": "BR"}


def normalize(code: Optional[str]) -> str:
    """Transforma qualquer coisa ('pt-BR', 'es-419', 'en-US') em 'pt', 'es' ou 'en'."""
    if not code:
        return DEFAULT_LANG
    c = code.strip().lower().replace("_", "-")
    if c.startswith("pt"):
        return "pt"
    if c.startswith("es"):
        return "es"
    if c.startswith("en"):
        return "en"
    return DEFAULT_LANG


def from_header(header: Optional[str]) -> str:
    """Escolhe o melhor idioma a partir do Accept-Language."""
    if not header:
        return DEFAULT_LANG
    # pega o primeiro idioma com peso
    parts = []
    for item in header.split(","):
        item = item.strip()
        if not item:
            continue
        bits = item.split(";")
        tag = bits[0].strip()
        q = 1.0
        for b in bits[1:]:
            b = b.strip()
            if b.startswith("q="):
                try:
                    q = float(b[2:])
                except ValueError:
                    q = 1.0
        parts.append((q, tag))
    parts.sort(key=lambda x: -x[0])
    for _, tag in parts:
        if tag == "*":
            continue
        lang = normalize(tag)
        if lang:
            return lang
    return DEFAULT_LANG


def current(request) -> str:
    """Idioma atual da requisição (cookie > Accept-Language > default)."""
    cookie = request.cookies.get("lang")
    if cookie:
        return normalize(cookie)
    return from_header(request.headers.get("accept-language"))


# ========================================================================
#  TEXTOS
# ========================================================================
T = {
    # ---------------- gerais ----------------
    "app_name": {"en": "YouTube Downloader", "es": "YouTube Downloader", "pt": "YouTube Downloader"},
    "lang_label": {"en": "Language", "es": "Idioma", "pt": "Idioma"},

    # ---------------- navegação ----------------
    "nav_dashboard": {"en": "Dashboard", "es": "Panel", "pt": "Painel"},
    "nav_admin": {"en": "Admin", "es": "Admin", "pt": "Admin"},
    "nav_logout": {"en": "Log out", "es": "Salir", "pt": "Sair"},

    # ---------------- login ----------------
    "login_title": {"en": "Sign in", "es": "Iniciar sesion", "pt": "Entrar"},
    "login_sub": {
        "en": "Sign in to unlock the app.",
        "es": "Accede a tu cuenta para liberar la aplicacion.",
        "pt": "Acesse sua conta para liberar o aplicativo.",
    },
    "label_username": {"en": "Username", "es": "Usuario", "pt": "Usu\u00e1rio"},
    "label_password": {"en": "Password", "es": "Contrasena", "pt": "Senha"},
    "btn_signin": {"en": "SIGN IN", "es": "ENTRAR", "pt": "ENTRAR"},
    "no_account": {"en": "No account?", "es": "No tienes cuenta?", "pt": "N\u00e3o tem conta?"},
    "create_account": {"en": "Create account", "es": "Crear cuenta", "pt": "Criar conta"},

    # ---------------- cadastro ----------------
    "register_title": {"en": "Create account", "es": "Crear cuenta", "pt": "Criar conta"},
    "register_sub": {
        "en": "After signing up, redeem a key to unlock access.",
        "es": "Despues de crear la cuenta, canjea una clave para liberar el acceso.",
        "pt": "Depois de criar, resgate uma chave para liberar o acesso.",
    },
    "label_email": {"en": "Email", "es": "Email", "pt": "Email"},
    "optional": {"en": "(optional)", "es": "(opcional)", "pt": "(opcional)"},
    "label_password2": {"en": "Repeat password", "es": "Repetir contrasena", "pt": "Repetir senha"},
    "ph_username": {
        "en": "3 to 20 characters",
        "es": "de 3 a 20 caracteres",
        "pt": "de 3 a 20 caracteres",
    },
    "ph_password": {
        "en": "minimum 6 characters",
        "es": "minimo 6 caracteres",
        "pt": "m\u00ednimo 6 caracteres",
    },
    "btn_create": {"en": "CREATE ACCOUNT", "es": "CREAR CUENTA", "pt": "CRIAR CONTA"},
    "have_account": {"en": "Already have an account?", "es": "Ya tienes cuenta?", "pt": "J\u00e1 tem conta?"},
    "go_signin": {"en": "Sign in", "es": "Entrar", "pt": "Entrar"},

    # ---------------- painel ----------------
    "dash_title": {"en": "My dashboard", "es": "Mi panel", "pt": "Meu painel"},
    "hello": {"en": "Hello", "es": "Hola", "pt": "Ol\u00e1"},
    "admin_panel_btn": {"en": "Admin panel", "es": "Panel Admin", "pt": "Painel Admin"},
    "your_key": {"en": "Your key", "es": "Tu clave", "pt": "Sua chave"},
    "status_active": {"en": "ACTIVE", "es": "ACTIVA", "pt": "ATIVA"},
    "status_expired": {"en": "EXPIRED", "es": "VENCIDA", "pt": "EXPIRADA"},
    "days_left": {"en": "days left", "es": "dias restantes", "pt": "dias restantes"},
    "day_left": {"en": "day left", "es": "dia restante", "pt": "dia restante"},
    "no_access": {"en": "No access", "es": "Sin acceso", "pt": "Sem acesso"},
    "expires_on": {"en": "Expires on", "es": "Vence el", "pt": "Expira em"},
    "expired_on": {"en": "Expired on", "es": "Vencio el", "pt": "Expirou em"},
    "never_redeemed": {
        "en": "You have not redeemed any key yet.",
        "es": "Todavia no canjeaste ninguna clave.",
        "pt": "Voc\u00ea ainda n\u00e3o resgatou nenhuma chave.",
    },
    "renew_hint": {
        "en": "Renew before it expires so you do not lose access.",
        "es": "Renueva antes del vencimiento para no perder el acceso.",
        "pt": "Atualize antes do vencimento para n\u00e3o perder acesso.",
    },
    "redeem_key": {"en": "Redeem key", "es": "Canjear clave", "pt": "Resgatar chave"},
    "btn_redeem": {"en": "REDEEM", "es": "CANJEAR", "pt": "RESGATAR"},
    "redeem_hint": {
        "en": "Paste the code you received. If you still have active days, the time is added.",
        "es": "Pega el codigo que recibiste. Si aun tienes dias activos, el tiempo se suma.",
        "pt": "Cole o c\u00f3digo que voc\u00ea recebeu. Se j\u00e1 tiver dias ativos, o tempo \u00e9 somado.",
    },
    "your_app": {"en": "Your app", "es": "Tu aplicacion", "pt": "Seu aplicativo"},
    "download_hint": {
        "en": "Download and install. It creates a shortcut on your Desktop.",
        "es": "Descarga e instala. Crea un acceso directo en tu Escritorio.",
        "pt": "Baixe e instale. Ele cria um atalho na sua \u00c1rea de Trabalho.",
    },
    "btn_download": {
        "en": "DOWNLOAD AND INSTALL (136 MB)",
        "es": "DESCARGAR E INSTALAR (136 MB)",
        "pt": "BAIXAR E INSTALAR (136 MB)",
    },
    "after_install": {
        "en": "After installing, open it from the YouTube Downloader shortcut on your Desktop.<br>To uninstall: <b>Control Panel &rarr; Programs</b>.",
        "es": "Despues de instalar, abrelo desde el acceso directo YouTube Downloader en tu Escritorio.<br>Para desinstalar: <b>Panel de control &rarr; Programas</b>.",
        "pt": "Depois de instalar, abra pelo atalho <b>YouTube Downloader</b> na \u00c1rea de Trabalho.<br>Para desinstalar: <b>Painel de Controle &rarr; Programas</b>.",
    },
    "app_soon": {
        "en": "The app will be available soon.",
        "es": "La aplicacion estara disponible pronto.",
        "pt": "O aplicativo estar\u00e1 dispon\u00edvel em breve.",
    },

    # ---------------- admin ----------------
    "admin_title": {"en": "Admin panel", "es": "Panel Admin", "pt": "Painel Admin"},
    "generate_keys": {"en": "Generate keys", "es": "Generar claves", "pt": "Gerar chaves"},
    "ph_note": {"en": "note (optional)", "es": "nota (opcional)", "pt": "nota (opcional)"},
    "btn_generate": {"en": "GENERATE", "es": "GENERAR", "pt": "GERAR"},
    "keys": {"en": "Keys", "es": "Claves", "pt": "Chaves"},
    "users": {"en": "Users", "es": "Usuarios", "pt": "Usu\u00e1rios"},
    "th_code": {"en": "Code", "es": "Codigo", "pt": "C\u00f3digo"},
    "th_days": {"en": "Days", "es": "Dias", "pt": "Dias"},
    "th_status": {"en": "Status", "es": "Estado", "pt": "Status"},
    "th_user": {"en": "User", "es": "Usuario", "pt": "Usu\u00e1rio"},
    "th_created": {"en": "Created", "es": "Creada", "pt": "Criada"},
    "th_key": {"en": "Key", "es": "Clave", "pt": "Chave"},
    "th_expires": {"en": "Expires", "es": "Vence", "pt": "Expira"},
    "th_actions": {"en": "Actions", "es": "Acciones", "pt": "A\u00e7\u00f5es"},
    "tag_used": {"en": "used", "es": "usada", "pt": "usada"},
    "tag_free": {"en": "free", "es": "libre", "pt": "livre"},
    "tag_admin": {"en": "admin", "es": "admin", "pt": "admin"},
    "tag_banned": {"en": "banned", "es": "bloqueado", "pt": "banido"},
    "active_short": {"en": "active", "es": "activo", "pt": "ativo"},
    "no_access_short": {"en": "no access", "es": "sin acceso", "pt": "sem acesso"},
    "btn_release": {"en": "unban", "es": "liberar", "pt": "liberar"},
    "btn_ban": {"en": "ban", "es": "bloquear", "pt": "banir"},
    "no_keys_yet": {"en": "No keys yet.", "es": "Todavia no hay claves.", "pt": "Nenhuma chave ainda."},
    "no_users": {"en": "No users.", "es": "Ningun usuario.", "pt": "Nenhum usu\u00e1rio."},
    "error_label": {"en": "Error", "es": "Error", "pt": "Erro"},
    "days_suffix": {"en": "days", "es": "dias", "pt": "dias"},

    # ---------------- mensagens de erro ----------------
    "err_bad_login": {
        "en": "Wrong username or password.",
        "es": "Usuario o contrasena incorrectos.",
        "pt": "Usu\u00e1rio ou senha incorretos.",
    },
    "err_banned": {
        "en": "Account blocked.",
        "es": "Cuenta bloqueada.",
        "pt": "Conta bloqueada.",
    },
    "err_user_len": {
        "en": "Username must be 3 to 20 characters.",
        "es": "El usuario debe tener entre 3 y 20 caracteres.",
        "pt": "Usu\u00e1rio precisa ter entre 3 e 20 caracteres.",
    },
    "err_user_chars": {
        "en": "Username: letters, numbers and _ only.",
        "es": "Usuario: solo letras, numeros y _",
        "pt": "Usu\u00e1rio: apenas letras, n\u00fameros e _",
    },
    "err_pass_len": {
        "en": "Password must be at least 6 characters.",
        "es": "La contrasena debe tener al menos 6 caracteres.",
        "pt": "Senha precisa ter no m\u00ednimo 6 caracteres.",
    },
    "err_pass_match": {
        "en": "Passwords do not match.",
        "es": "Las contrasenas no coinciden.",
        "pt": "As senhas n\u00e3o conferem.",
    },
    "err_user_exists": {
        "en": "This username already exists.",
        "es": "Este usuario ya existe.",
        "pt": "Este usu\u00e1rio j\u00e1 existe.",
    },
    "err_email_exists": {
        "en": "This email is already registered.",
        "es": "Este email ya esta registrado.",
        "pt": "Este email j\u00e1 est\u00e1 cadastrado.",
    },
    "err_key_format": {
        "en": "Invalid format. Use XXXX-XXXX-XXXX",
        "es": "Formato invalido. Usa XXXX-XXXX-XXXX",
        "pt": "Formato inv\u00e1lido. Use XXXX-XXXX-XXXX",
    },
    "err_key_notfound": {
        "en": "Key not found.",
        "es": "Clave no encontrada.",
        "pt": "Chave n\u00e3o encontrada.",
    },
    "err_key_used": {
        "en": "This key has already been used.",
        "es": "Esta clave ya fue usada.",
        "pt": "Esta chave j\u00e1 foi usada.",
    },
    "ok_key_activated": {
        "en": "Key activated! +{n} days.",
        "es": "Clave activada! +{n} dias.",
        "pt": "Chave ativada! +{n} dias.",
    },

    # ---------------- aviso de versao (aparece no app) ----------------
    "notice_ok": {
        "en": "Software fully updated and working!",
        "es": "Software actualizado 100% funcionando!",
        "pt": "Software atualizado 100% funcionando!",
    },
    "notice_update": {
        "en": "Download the setup again and reinstall to keep it working!",
        "es": "Descarga el setup de nuevo y reinstala para que funcione!",
        "pt": "Baixe novamente o setup e reinstale para funcionar!",
    },

    # ---------------- status no topo do site ----------------
    "status_online": {
        "en": "Status: online",
        "es": "Estado: en linea",
        "pt": "Status: online",
    },
    "status_offline": {
        "en": "Status: offline",
        "es": "Estado: sin conexion",
        "pt": "Status: offline",
    },
}


def t(key: str, lang: str = DEFAULT_LANG, **kw) -> str:
    """Traduz uma chave, com fallback para inglês."""
    entry = T.get(key)
    if not entry:
        return key
    text = entry.get(lang) or entry.get(DEFAULT_LANG) or key
    if kw:
        try:
            text = text.format(**kw)
        except (KeyError, IndexError):
            pass
    return text


def make_getter(lang: str):
    """Devolve uma função t(key) presa a um idioma (usada nos templates)."""
    def _t(key: str, **kw) -> str:
        return t(key, lang, **kw)
    return _t
