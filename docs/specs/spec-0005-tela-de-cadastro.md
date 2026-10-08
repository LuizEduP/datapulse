# Spec 0005 — Tela de Cadastro

| Item | Descrição |
|------|-----------|
| **ID** | Spec 0005 |
| **Fase** | 0 — Fundação |
| **Prioridade** | P0 |
| **Status** | ✅ Aplicada |
| **Data** | 25/09/2026 |
| **Roteiro de origem** | [Roadmap de Desenvolvimento](../roadmap.md) |

---

## 1. Objetivo

Permitir que um novo usuário crie sua conta na plataforma:

- Frontend: página `/register` com campos e-mail e senha, validação e mensagens de erro.
- API: `POST /auth/register` cria o usuário e já associa o **plano Free**.
- E-mail duplicado retorna **erro amigável**.
- Senha mínima de **8 caracteres**.

---

## 2. Decisões Técnicas

| Decisão | Escolha | Justificativa |
|---------|---------|---------------|
| Plano inicial | Coluna `plan` em `users` (default `free`) | Suficiente para a Fase 0; planos/limites completos chegam nas Specs 0008/0009 |
| Senha mínima | `Field(min_length=8)` no schema Pydantic | Validação na API retorna 422; frontend valida antes para UX |
| E-mail duplicado | `409 Conflict` com mensagem amigável | Semântico e amigável; consulta case-insensitive (e-mail normalizado em minúsculas) |
| Resposta do cadastro | `201 Created` com `UserOut` (id, e-mail, plano) | Sem expor hash/senha; login vem em seguida (fluxo cadastro → login) |
| Fluxo no frontend | Cadastro → redireciona para `/login` com mensagem de sucesso | Mantém o fluxo "cadastro → login" dos critérios de saída da Fase 0 |

---

## 3. Estrutura Criada/Alterada

```
backend/
├── alembic/versions/
│   └── 0003_plano_free_no_users.py   # migração: coluna plan em users
├── tests/
│   └── test_register.py              # 8 testes da Spec 0005
└── app/
    ├── models/user.py                # + campo plan
    ├── routers/auth.py               # + POST /auth/register
    └── schemas/auth.py               # + RegisterRequest; UserOut com plan

frontend/src/
├── App.tsx                           # + rota /register
└── pages/
    ├── RegisterPage.tsx              # formulário de cadastro
    └── LoginPage.tsx                 # + link "Cadastre-se" e banner de sucesso
```

---

## 4. API

### `POST /auth/register`

**Request (JSON):**

```json
{
  "email": "maria@example.com",
  "password": "senha1234"
}
```

**Response `201 Created`:**

```json
{
  "id": 2,
  "email": "maria@example.com",
  "plan": "free"
}
```

**Response `409 Conflict` (e-mail já cadastrado):**

```json
{ "detail": "Este e-mail já está cadastrado. Faça login ou use outro e-mail." }
```

**Response `422 Unprocessable Entity`** — e-mail malformado ou senha com menos de 8 caracteres.

---

## 5. Critérios de Aceite

- [x] `POST /auth/register` cria usuário e associa o plano Free.
- [x] E-mail duplicado retorna erro amigável (409, case-insensitive).
- [x] Senha mínima de 8 caracteres (validada na API e no frontend).
- [x] Página `/register` com validação e mensagens de erro.
- [x] Após o cadastro, usuário é direcionado ao login com mensagem de sucesso.
- [x] Usuário cadastrado consegue logar em seguida.
- [x] Migração de banco versionada (Alembic 0003).
- [x] Testes automatizados passando com cobertura ≥ 70% no código novo.

---

## 6. Testes

```bash
cd backend
pip install -r requirements-dev.txt
pytest tests/ -v
```

- Hoje a suite do backend tem **48 testes** e cobertura de **~87%** do
  pacote `app` (na entrega desta spec: 19 testes — 11 da Spec 0004 + 8 da
  Spec 0005 — e cobertura de 82%, com 100% nos módulos de auth/register).

---

## 7. Próximos Passos

- **Spec 0006 — Logout e renovação de sessão:** `POST /auth/logout` (invalida refresh) e `POST /auth/refresh`.
- **Spec 0058 — Recuperação de senha** (P1) — renumerada; o 0007 passou a
  designar o Dashboard de análise do MVP local (ver [roadmap](../roadmap.md)).
