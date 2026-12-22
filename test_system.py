import json, urllib.request, urllib.error, http.cookiejar, sys

BASE = "http://127.0.0.1:8899"


def call(path, method="GET", body=None, token=None, opener=None):
    url = BASE + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        op = opener or urllib.request.build_opener()
        r = op.open(req, timeout=15)
        raw = r.read().decode()
        try:
            return r.status, json.loads(raw)
        except Exception:
            return r.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw


ok = 0
fail = 0


def check(label, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  [OK]   {label} {extra}")
    else:
        fail += 1
        print(f"  [FAIL] {label} {extra}")


print("=" * 68)
print(" TESTE COMPLETO DO SISTEMA")
print("=" * 68)

# 1 ---------------------------------------------------------------- admin
print("\n1. LOGIN ADMIN")
s, d = call("/api/login", "POST", {"username": "admin", "password": "admin123"})
check("admin loga", s == 200 and d.get("ok"), f"admin={d.get('is_admin')}")
check("admin e admin", d.get("is_admin") is True)
admin_token = d.get("token")

# 2 ---------------------------------------------------------------- gerar keys
print("\n2. GERAR CHAVES (admin)")
s, d = call("/api/admin/keys", "POST", {"duration_days": 7, "quantity": 3}, admin_token)
check("gera 3 chaves de 7 dias", s == 200 and len(d.get("codes", [])) == 3, d.get("codes"))
k7 = d["codes"][0]

s, d = call("/api/admin/keys", "POST", {"duration_days": 5, "quantity": 1}, admin_token)
k5 = d["codes"][0]
check("gera 1 chave de 5 dias", s == 200, k5)

s, d = call("/api/admin/keys", "POST", {"duration_days": 30, "quantity": 1}, admin_token)
k30 = d["codes"][0]
check("gera 1 chave de 30 dias", s == 200, k30)

s, d = call("/api/admin/keys", "GET", None, admin_token)
check("lista chaves", s == 200 and len(d.get("keys", [])) >= 5, f"total={len(d.get('keys', []))}")

# 3 ---------------------------------------------------------------- usuario novo
print("\n3. CRIAR USUARIO")
s, d = call("/api/register", "POST", {"username": "cliente1", "password": "abc123"})
check("registra cliente1", s == 200 and d.get("ok"))
user_token = d.get("token")
check("sem chave = inativo", d.get("active") is False, f"active={d.get('active')}")

# 4 ---------------------------------------------------------------- validate bloqueado
print("\n4. VALIDATE SEM CHAVE (deve bloquear)")
s, d = call("/api/validate", "POST", None, user_token)
check("403 sem chave", s == 403, f"msg={d.get('detail')}")

# 5 ---------------------------------------------------------------- resgatar
print("\n5. RESGATAR CHAVE DE 7 DIAS")
s, d = call("/api/redeem", "POST", {"code": k7}, user_token)
check("resgata com sucesso", s == 200 and d.get("ok"), d.get("message"))
check("agora ativo", d.get("active") is True)
check("days_left = 7", d.get("days_left") == 7, f"days_left={d.get('days_left')}")
check("expires_at preenchido", bool(d.get("expires_at")), d.get("expires_at"))

# 6 ---------------------------------------------------------------- validate liberado
print("\n6. VALIDATE COM CHAVE (deve liberar)")
s, d = call("/api/validate", "POST", None, user_token)
check("200 com chave", s == 200, f"days_left={d.get('days_left')}")

# 7 ---------------------------------------------------------------- reusar key
print("\n7. TENTAR REUSAR A MESMA CHAVE")
s, d = call("/api/redeem", "POST", {"code": k7}, user_token)
check("rejeita chave ja usada", s == 400, d.get("detail"))

# 8 ---------------------------------------------------------------- chave invalida
print("\n8. CHAVE INVALIDA")
s, d = call("/api/redeem", "POST", {"code": "XXXX-XXXX-XXXX"}, user_token)
check("rejeita inexistente", s == 400, d.get("detail"))

s, d = call("/api/redeem", "POST", {"code": "abc"}, user_token)
check("rejeita formato errado", s == 400, d.get("detail"))

# 9 ---------------------------------------------------------------- somar tempo
print("\n9. RESGATAR SEGUNDA CHAVE (deve somar)")
s, d = call("/api/redeem", "POST", {"code": k5}, user_token)
check("resgata 2a chave", s == 200, d.get("message"))
check("days_left = 12 (7+5)", d.get("days_left") == 12, f"days_left={d.get('days_left')}")

# 10 --------------------------------------------------------------- formato flexivel
print("\n10. FORMATO FLEXIVEL DA CHAVE")
from_keys_clean = k30.replace("-", "").lower()
s, d = call("/api/redeem", "POST", {"code": from_keys_clean}, user_token)
check("aceita minusculo sem hifen", s == 200, d.get("message"))
check("days_left = 42 (12+30)", d.get("days_left") == 42, f"days_left={d.get('days_left')}")

# 11 --------------------------------------------------------------- me
print("\n11. /api/me")
s, d = call("/api/me", "GET", None, user_token)
check("retorna dados", s == 200 and d.get("username") == "cliente1")

# 12 --------------------------------------------------------------- sem auth
print("\n12. SEM TOKEN (deve bloquear)")
s, d = call("/api/validate", "POST", None, None)
check("401 sem token", s == 401, d.get("detail"))

s, d = call("/api/admin/keys", "GET", None, user_token)
check("403 usuario comum no admin", s == 403, d.get("detail"))

# 13 --------------------------------------------------------------- banir
print("\n13. BANIR USUARIO")
s, d = call("/api/admin/users", "GET", None, admin_token)
users = d.get("users", [])
uid = [u["id"] for u in users if u["username"] == "cliente1"]
check("acha cliente1 na lista", len(uid) == 1)

if uid:
    s, d = call(f"/api/admin/ban/{uid[0]}", "POST", None, admin_token)
    check("bane", s == 200 and d.get("banned") is True)

    s, d = call("/api/validate", "POST", None, user_token)
    check("banido nao valida", s == 401, d.get("detail"))

    s, d = call(f"/api/admin/ban/{uid[0]}", "POST", None, admin_token)
    check("desbane", s == 200 and d.get("banned") is False)

    s, d = call("/api/validate", "POST", None, user_token)
    check("desbanido valida de novo", s == 200)

# 14 --------------------------------------------------------------- dar dias
print("\n14. DAR DIAS DIRETO")
if uid:
    s, d = call(f"/api/admin/give/{uid[0]}?days=10", "POST", None, admin_token)
    check("+10 dias", s == 200, f"days_left={d.get('days_left')}")

# 15 --------------------------------------------------------------- admin users
print("\n15. LISTA USUARIOS")
s, d = call("/api/admin/users", "GET", None, admin_token)
check("lista usuarios", s == 200 and len(d.get("users", [])) >= 2,
      f"total={len(d.get('users', []))}")

# 16 --------------------------------------------------------------- duplicado
print("\n16. USUARIO DUPLICADO")
s, d = call("/api/register", "POST", {"username": "cliente1", "password": "outra"})
check("bloqueia duplicado", s == 400, d.get("detail"))

print()
print("=" * 68)
print(f" RESULTADO: {ok} passaram, {fail} falharam")
print("=" * 68)
sys.exit(1 if fail else 0)
