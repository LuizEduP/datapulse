# Spec 0001 — Estrutura Mínima do Projeto

| Item | Descrição |
|------|-----------|
| **ID** | Spec 0001 |
| **Fase** | 0 — Fundação |
| **Prioridade** | P0 |
| **Status** | ✅ Aplicada |
| **Data** | 24/09/2026 |
| **Roteiro de origem** | [Roadmap de Desenvolvimento](../roadmap.md) |

---

## 1. Objetivo

Criar a estrutura mínima do projeto rodando **100% local** para apresentação:

- `backend/` — API em Python (FastAPI) com banco SQLite e migrações (Alembic).
- `frontend/` — Web em React + TypeScript (Vite) com proxy para a API.
- README com instruções de execução local.

> **Decisão de escopo:** Docker Compose (Spec 0002) e CI/CD (Spec 0003) ficam **adiados** para a fase de deploy/produção. Eles não bloqueiam nenhuma funcionalidade.

---

## 2. Decisões Técnicas

| Decisão | Escolha | Justificativa |
|---------|---------|---------------|
| Backend | Python 3.11 + FastAPI | Mesma linguagem do ecossistema de dados; async nativo; OpenAPI automático |
| ORM | SQLAlchemy 2.x | Mapeamento objeto-relacional para os modelos (users, datasets etc.) |
| Migrações | Alembic | Versionamento do schema do banco |
| Banco local | SQLite (`sqlite:///./dev.db`) | Zero instalação para apresentação local; PostgreSQL segue como alvo de produção (troca só na URL de conexão) |
| Frontend | React 18 + TypeScript + Vite | SPA leve e rápida para desenvolvimento local; build simples |
| Proxy dev | Vite `/api` → `http://localhost:8000` | Frontend chama `/api/...` sem lidar com CORS na mesma origem |
| Configuração | `pydantic-settings` + `.env` | Configuração por ambiente sem código |

---

## 3. Estrutura Criada

```
backend/
├── .env.example                  # variáveis de ambiente de exemplo
├── alembic.ini                   # configuração do Alembic
├── requirements.txt              # dependências Python
├── alembic/
│   ├── env.py                    # lê a URL do banco via app.config
│   ├── script.py.mako            # template de novas migrações
│   └── versions/
│       └── 0001_baseline_inicial.py   # migração inicial (baseline vazia)
└── app/
    ├── __init__.py
    ├── config.py                 # Settings (app_name, database_url)
    ├── database.py               # engine, SessionLocal, Base, get_db
    └── main.py                   # FastAPI + CORS + GET /health

frontend/
├── index.html
├── package.json
├── tsconfig.json
├── tsconfig.node.json
├── vite.config.ts                # proxy /api → localhost:8000
└── src/
    ├── App.tsx                   # tela inicial com status da API
    ├── index.css
    └── main.tsx

docs/specs/
└── spec-0001-estrutura-minima-do-projeto.md   # este documento
```

---

## 4. Componentes Implementados

### 4.1 Backend

- **`GET /health`** — health check que testa a conexão com o banco (`SELECT 1`) e retorna:
  ```json
  { "status": "ok", "database": "ok" }
  ```
- **CORS** liberado para `http://localhost:5173` (dev).
- **`app/database.py`** — engine SQLAlchemy com `check_same_thread=False` para SQLite; sessão por requisição via `get_db()`.
- **Alembic** — migração inicial `0001` (baseline vazia) que valida a configuração e cria a tabela `alembic_version`. As próximas migrações (ex.: tabela de usuários na Spec 0004) partem dela.

### 4.2 Frontend

- Tela inicial "DataPulse" que consulta `/api/health` e exibe o status da API/banco.
- Vite com proxy `/api` → `http://localhost:8000`.

---

## 5. Como Executar

### Backend

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate      # Windows (Git Bash)
pip install -r requirements.txt
cp .env.example .env               # opcional (default já é SQLite)
alembic upgrade head               # cria dev.db e aplica a migração 0001
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Acesse http://localhost:5173.

---

## 6. Critérios de Aceite

- [x] Projeto sobe localmente seguindo apenas o README.
- [x] Estrutura com `backend/` e `frontend/` separadas.
- [x] Banco SQLite com migrações versionadas (Alembic).
- [x] Health check da API validando a conexão com o banco.
- [x] Frontend comunicando com a API via proxy `/api`.
- [ ] Docker Compose (Spec 0002) — **adiado**.
- [ ] CI/CD (Spec 0003) — **adiado**.

---

## 7. Próximos Passos

- **Spec 0004 — Tela de login:** ✅ aplicada — ver [spec-0004](spec-0004-tela-de-login.md).
- **Spec 0005 — Tela de cadastro:** ✅ aplicada — ver [spec-0005](spec-0005-tela-de-cadastro.md).
- **Spec 0006 — Logout e renovação de sessão** (parcial: logout local na SPA pronto; `POST /auth/refresh` e `POST /auth/logout` pendentes — ver [roadmap](../roadmap.md)).
