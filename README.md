# YouTube Downloader â€” Site + API

Sistema de login e chaves de ativaÃ§Ã£o para o app YouTube Downloader.

## ðŸŒ Site no ar

**https://youtubedownload.up.railway.app**

| PÃ¡gina | Link |
|---|---|
| Criar conta | https://youtubedownload.up.railway.app/register |
| Entrar | https://youtubedownload.up.railway.app/login |
| Meu painel | https://youtubedownload.up.railway.app/dashboard |
| Admin | https://youtubedownload.up.railway.app/admin |

Banco: **PostgreSQL** (Railway) â€” os dados nÃ£o somem em redeploy.

## O que faz

- Cadastro e login com usuÃ¡rio/senha
- Resgate de chaves (`XXXX-XXXX-XXXX`) com duraÃ§Ã£o de 5 / 7 / 30 / 90 / 365 dias
- Painel do usuÃ¡rio mostrando **dias restantes atÃ© expirar**
- Painel admin: gerar chaves em lote, ver usuÃ¡rios, dar dias, banir
- API para o app desktop validar acesso a cada download

## Stack

- **FastAPI** + Jinja2 (HTML server-rendered)
- **SQLAlchemy** (SQLite em dev, PostgreSQL em produÃ§Ã£o)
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

Admin padrÃ£o (dev): `admin` / `admin123`

## VariÃ¡veis de ambiente

| VariÃ¡vel | ObrigatÃ³ria | DescriÃ§Ã£o |
|---|---|---|
| `SECRET_KEY` | **produÃ§Ã£o** | chave para assinar o JWT. Gere uma aleatÃ³ria longa. |
| `DATABASE_URL` | produÃ§Ã£o | Railway injeta automaticamente ao criar o PostgreSQL |
| `ADMIN_USER` | nÃ£o | padrÃ£o `admin` |
| `ADMIN_PASS` | nÃ£o | padrÃ£o `admin123` â€” **troque em produÃ§Ã£o** |
| `PUBLIC_URL` | nÃ£o | URL pÃºblica do site, exibida no app |

Gerar SECRET_KEY:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## API (usada pelo app desktop)

| MÃ©todo | Rota | Body | Retorno |
|---|---|---|---|
| POST | `/api/register` | `{username, password, email?}` | `{ok, token, active, days_left, ...}` |
| POST | `/api/login` | `{username, password}` | `{ok, token, active, days_left, ...}` |
| GET | `/api/me` | â€” (Bearer) | `{ok, active, days_left, expires_at, ...}` |
| POST | `/api/redeem` | `{code}` (Bearer) | `{ok, message, days_left, ...}` |
| POST | `/api/validate` | â€” (Bearer) | `200` se ativo, `403` se expirado |

O app desktop chama `/api/validate` antes de baixar. Se retornar **403**, mostra
`"Sua chave expirou"` e bloqueia tudo.

### Exemplo

```bash
curl -X POST https://SEU-SITE/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

## Deploy no Railway

1. Crie um projeto â†’ **Deploy from GitHub repo**
2. Adicione **PostgreSQL** (New â†’ Database â†’ PostgreSQL)
3. Em **Variables**, adicione `SECRET_KEY` (e troque `ADMIN_PASS`)
4. O Railway injeta `DATABASE_URL` automaticamente
5. Deploy

## Fluxo

```
usuÃ¡rio cria conta  â†’  resgata chave  â†’  site mostra "X dias restantes"
                                     â†“
                        app pede /api/validate
                                     â†“
                       200 â†’ baixa   |   403 â†’ "Sua chave expirou"
```

---

## App desktop

O cÃ³digo do app fica em `ytdown/` (fora deste repositÃ³rio). Ele usa `api_client.py`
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
usuÃ¡rio abre o app
      â†“
tela de login (ou sessÃ£o salva)
      â†“
app pergunta ao site: /api/validate
      â†“
   200 â†’ liberado        |   403 â†’ "Sua chave expirou"
      â†“
   baixa normalmente
```
