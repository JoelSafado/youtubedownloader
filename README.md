# YouTube Downloader — Site + API

Sistema de login e chaves de ativação para o app YouTube Downloader.

## 🌐 Site no ar

**https://youtubedownload.up.railway.app**

| Página | Link |
|---|---|
| Criar conta | https://youtubedownload.up.railway.app/register |
| Entrar | https://youtubedownload.up.railway.app/login |
| Meu painel | https://youtubedownload.up.railway.app/dashboard |
| Admin | https://youtubedownload.up.railway.app/admin |

Banco: **PostgreSQL** (Railway) — os dados não somem em redeploy.

## O que faz

- Cadastro e login com usuário/senha
- Resgate de chaves (`XXXX-XXXX-XXXX`) com duração de 5 / 7 / 30 / 90 / 365 dias
- Painel do usuário mostrando **dias restantes até expirar**
- Painel admin: gerar chaves em lote, ver usuários, dar dias, banir
- API para o app desktop validar acesso a cada download
- **3 idiomas**: English / Español / Português (botão 🌐 no topo)
- **Aviso de versão** dentro do app (veja abaixo)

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
| `APP_VERSION_OK` | não | versão atual publicada. Ex: `1.0.4` |
| `APP_NOTICE_MODE` | não | força o aviso: `ok` (tudo certo) ou `update` (pede reinstalar). Vazio = automático |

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
| GET | `/api/status` | — | `{ok, text, url, version_current, version_client}` |

O app desktop chama `/api/validate` antes de baixar. Se retornar **403**, mostra
`"Sua chave expirou"` e bloqueia tudo.

### Exemplo

```bash
curl -X POST https://SEU-SITE/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

## 📢 Aviso de versão (mensagem dentro do app)

Abaixo do tempo restante da chave o app mostra **uma das duas mensagens**:

| Situação | Mensagem (pt) | Cor |
|---|---|---|
| App na versão atual | **Software atualizado 100% funcionando!** | 🟢 verde |
| App desatualizado | **Baixe novamente o setup e reinstale para funcionar!** + link do site | 🔴 vermelho |

Traduzida automaticamente nos 3 idiomas.

### Como o app sabe que está atualizado

O app manda a própria versão:

```
GET /api/status?build=1.0.4&lang=pt
```

O servidor compara com a versão do release mais recente no GitHub
(`/releases/latest`, cache de 10 minutos). Se bater → mensagem verde.
Se não bater → mensagem vermelha com link para `PUBLIC_URL`.

### Como mudar a mensagem quando sair uma atualização

**Passo 1** — publique o release com a tag nova no GitHub:

```
https://github.com/JoelSafado/youtubedownloader/releases/new
  Tag: v1.0.5
  Anexo: Setup_YouTubeDownloader.exe
```

**Passo 2** — avise o servidor do novo número (Railway → Variables):

```
APP_VERSION_OK = 1.0.5
```

Pronto. Em até **10 minutos** (cache) todos os apps na versão antiga passam a
mostrar a mensagem vermelha pedindo reinstalação, e quem instalar a nova
versão vê a verde.

### Forçar manualmente (útil para testar)

```
APP_NOTICE_MODE = update   -> todo mundo vê "reinstale"
APP_NOTICE_MODE = ok       -> todo mundo vê "tudo certo"
APP_NOTICE_MODE = (vazio)  -> automático (padrão)
```

### Personalizar o texto

Edite `i18n.py`:

```python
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
```

## Deploy no Railway

1. Crie o projeto, adicione o PostgreSQL
2. Aponte o serviço `web` para este repositório
3. Configure `SECRET_KEY`, `ADMIN_PASS`, `PUBLIC_URL`, `APP_VERSION_OK`
4. O `Procfile` já roda `uvicorn`

## Fluxo

1. Pessoa cria conta no site
2. Você gera chaves no `/admin` (5, 7, 30, 90 ou 365 dias)
3. Pessoa resgata a chave em "Resgatar chave"
4. Instala o app no botão "Baixar e instalar"
5. Faz login no app — o mesmo usuário do site
6. App mostra quantos dias faltam e o aviso de versão
7. Quando a chave expira, o app bloqueia tudo

## App desktop

Instalador (Windows):

```
https://github.com/JoelSafado/youtubedownloader/releases/latest/download/Setup_YouTubeDownloader.exe
```

Esse link é estável: sempre entrega o release mais recente.
