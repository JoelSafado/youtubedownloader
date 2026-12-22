# YouTube Downloader — Site + API

Sistema de login e chaves de ativação para o app YouTube Downloader.

## 🌐 Site no ar

**https://web-production-75012386.up.railway.app**

| Página | Link |
|---|---|
| Criar conta | https://web-production-75012386.up.railway.app/register |
| Entrar | https://web-production-75012386.up.railway.app/login |
| Meu painel | https://web-production-75012386.up.railway.app/dashboard |
| Admin | https://web-production-75012386.up.railway.app/admin |

Banco: **PostgreSQL** (Railway) — os dados não somem em redeploy.

## O que faz

- Cadastro e login com usuário/senha
- Resgate de chaves (`XXXX-XXXX-XXXX`) com duração de 5 / 7 / 30 / 90 / 365 dias
- Painel do usuário mostrando **dias restantes até expirar**
- Painel admin: gerar chaves em lote, ver usuários, dar dias, banir
- API para o app desktop validar acesso a cada download

## Stack

- **FastAPI** + Jinja2 (HTML server-rendered)
- **SQLAlchemy** (SQLite em dev, PostgreSQL em produção)
- **JWT** em cookie httpOnly
- **bcrypt** para senhas

## Rodar local

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
uvicorn main:app --reload
```

Abre http://127.0.0.1:8000

Admin padrão (dev): `admin` / `admin123`

## Variáveis de ambiente

| Variável | Obrigatória | Descrição |
|---|---|---|
| `SECRET_KEY` | **produção** | chave para assinar o JWT. Gere uma aleatória longa. |
| `DATABASE_URL` | produção | Railway injeta automaticamente ao criar o PostgreSQL |
| `ADMIN_USER` | não | padrão `admin` |
| `ADMIN_PASS` | não | padrão `admin123` — **troque em produção** |
| `PUBLIC_URL` | não | URL pública do site, exibida no app |

Gerar SECRET_KEY:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## API (usada pelo app desktop)

| Método | Rota | Body | Retorno |
|---|---|---|---|
| POST | `/api/register` | `{username, password, email?}` | `{ok, token, active, days_left, ...}` |
| POST | `/api/login` | `{username, password}` | `{ok, token, active, days_left, ...}` |
| GET | `/api/me` | — (Bearer) | `{ok, active, days_left, expires_at, ...}` |
| POST | `/api/redeem` | `{code}` (Bearer) | `{ok, message, days_left, ...}` |
| POST | `/api/validate` | — (Bearer) | `200` se ativo, `403` se expirado |

O app desktop chama `/api/validate` antes de baixar. Se retornar **403**, mostra
`"Sua chave expirou"` e bloqueia tudo.

### Exemplo

```bash
curl -X POST https://SEU-SITE/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

## Deploy no Railway

1. Crie um projeto → **Deploy from GitHub repo**
2. Adicione **PostgreSQL** (New → Database → PostgreSQL)
3. Em **Variables**, adicione `SECRET_KEY` (e troque `ADMIN_PASS`)
4. O Railway injeta `DATABASE_URL` automaticamente
5. Deploy

## Fluxo

```
usuário cria conta  →  resgata chave  →  site mostra "X dias restantes"
                                     ↓
                        app pede /api/validate
                                     ↓
                       200 → baixa   |   403 → "Sua chave expirou"
```

---

## App desktop

O código do app fica em `ytdown/` (fora deste repositório). Ele usa `api_client.py`
para:

- fazer login neste site
- salvar o token em `session.json`
- chamar `/api/validate` **antes de cada download**

Se a chave expirou, o app mostra **"Sua chave expirou"** e bloqueia tudo.

### Apontar o app para o site

Crie `ytdown/api_config.txt` com a URL:

```
https://SEU-SITE.up.railway.app
```

Sem esse arquivo, o app usa `http://127.0.0.1:8899` (teste local).

### Fluxo completo

```
usuário abre o app
      ↓
tela de login (ou sessão salva)
      ↓
app pergunta ao site: /api/validate
      ↓
   200 → liberado        |   403 → "Sua chave expirou"
      ↓
   baixa normalmente
```
