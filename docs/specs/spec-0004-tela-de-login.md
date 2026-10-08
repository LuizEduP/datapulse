# Spec 0004 — Tela de Login

| Item | Descrição |
|------|-----------|
| **ID** | Spec 0004 |
| **Fase** | 0 — Fundação |
| **Prioridade** | P0 |
| **Status** | ✅ Aplicada |
| **Data** | 25/09/2026 |
| **Roteiro de origem** | [Roadmap de Desenvolvimento](../roadmap.md) |

---

## 1. Objetivo

Permitir que um usuário com credenciais válidas inicie sessão na plataforma:

- Frontend: página `/login` com campos e-mail/senha, validação e mensagens de erro.
- API: `POST /auth/login` valida as credenciais e retorna um par de tokens JWT — access de **15 minutos** e refresh de **7 dias**.
- Credencial inválida retorna **erro genérico** (sem revelar se o e-mail existe).

---

## 2. Decisões Técnicas

| Decisão | Escolha | Justificativa |
|---------|---------|---------------|
| Hash de senha | `bcrypt` (uso direto da lib) | Algoritmo consolidado; evita a camada `passlib`, que está desatualizada |
| Tokens | `PyJWT` (HS256) | Biblioteca leve e mantida; segredo configurável via `JWT_SECRET_KEY` |
| Expiração | Access 15 min / refresh 7 dias | Conforme Spec 0004; configurável via `.env` |
| Validação de e-mail | `pydantic[email]` (`EmailStr`) | Validação no schema da API e no frontend |
| Usuário demo | Seed no start da API (`demo@datapulse.app`) | Cadastro real chega na Spec 0005; demo viabiliza a apresentação local |
| Erro de credencial | `401` com `"E-mail ou senha inválidos."` | Anti-enumeração de usuários |
| Sessão no frontend | Tokens em `localStorage` + guarda de rota | Renovação/invalidação no servidor chegam na Spec 0006 |

---

## 3. Estrutura Criada

```
backend/
├── alembic/versions/
│   └── 0002_tabela_users.py        # migração: tabela users
├── tests/
│   ├── conftest.py                 # SQLite em memória + TestClient (sem lifespan)
│   └── test_auth.py                # 11 testes da Spec 0004
├── requirements.txt                # + bcrypt, PyJWT, email-validator
├── requirements-dev.txt            # pytest, httpx, pytest-cov
└── app/
    ├── config.py                   # + JWT + credenciais demo
    ├── main.py                     # lifespan (seed demo) + router auth
    ├── core/
    │   ├── security.py             # hash/verifica senha; emite tokens
    │   └── seed.py                 # cria usuário demo no primeiro start
    ├── models/
    │   └── user.py                 # modelo User (SQLAlchemy)
    ├── routers/
    │   └── auth.py                 # POST /auth/login
    └── schemas/
        └── auth.py                 # LoginRequest, TokenResponse, UserOut

frontend/src/
├── App.tsx                         # rotas /login e / (rota protegida)
├── lib/auth.ts                     # salva/lê/limpa sessão no localStorage
└── pages/
    ├── LoginPage.tsx               # formulário com validação e erros
    └── HomePage.tsx                # home simples pós-login
```

> **Nota:** a `HomePage.tsx` foi substituída depois pelo `DashboardPage.tsx`
> (dashboard MVP — Spec 0007); o trecho acima registra a estrutura no
> momento desta spec.

---

## 4. API

### `POST /auth/login`

**Request (JSON):**

```json
{
  "email": "demo@datapulse.app",
  "password": "demo1234"
}
```

**Response `200 OK`:**

```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 900,
  "user": { "id": 1, "email": "demo@datapulse.app" }
}
```

**Response `401 Unauthorized` (qualquer credencial inválida):**

```json
{ "detail": "E-mail ou senha inválidos." }
```

**Response `422 Unprocessable Entity`** — e-mail malformado ou campos ausentes (validação Pydantic).

---

## 5. Como Executar

```bash
cd backend
alembic upgrade head            # aplica a migração 0002 (tabela users)
uvicorn app.main:app --reload   # cria o usuário demo no primeiro start
```

Frontend:

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173/login
```

Credenciais demo: `demo@datapulse.app` / `demo1234` (configuráveis no `.env`).

---

## 6. Testes

```bash
cd backend
pip install -r requirements-dev.txt
pytest tests/ -v
```

- 11 testes cobrindo: login válido, e-mail case-insensitive, senha inválida, e-mail inexistente (mesmo erro genérico), e-mail malformado, usuário desativado, expiração de access/refresh, subject do token, hash/verificação de senha.
- Cobertura: **80%** do pacote `app` (100% nos módulos novos de auth).

---

## 7. Critérios de Aceite

- [x] Credencial válida cria sessão (`POST /auth/login` retorna access + refresh).
- [x] Credencial inválida retorna erro genérico (sem enumerar usuários).
- [x] Access token expira em 15 min; refresh em 7 dias.
- [x] Página `/login` com validação de campos e mensagens de erro.
- [x] Sessão persiste no navegador e rota `/` protegida.
- [x] Migração de banco versionada (Alembic 0002).
- [x] Testes automatizados passando com cobertura ≥ 70% no código novo.

---

## 8. Próximos Passos

- **Spec 0005 — Tela de cadastro:** ✅ aplicada — ver [spec-0005](spec-0005-tela-de-cadastro.md).
- **Spec 0006 — Logout e renovação de sessão:** `POST /auth/logout` (invalida refresh) e `POST /auth/refresh`.
