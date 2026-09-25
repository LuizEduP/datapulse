# DataPulse

SaaS de análise e limpeza de bases de dados.

## Estrutura

```
backend/    API em Python (FastAPI + SQLAlchemy + Alembic)
frontend/   Web em React + TypeScript + Vite
docs/       Documentação do projeto (visão, roadmap e specs)
```

## Como executar localmente

### Backend (porta 8000)

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate   # Windows (Git Bash)
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
cp .env.example .env            # opcional: DATABASE_URL já tem default SQLite
alembic upgrade head            # aplica as migrações (cria dev.db)
uvicorn app.main:app --reload
```
(Na primeira vez que for executar é importante rodar todo este bloco de código junto para garantir que tem todas as dependências para rodar, nas vezes seguintes podemos rodar apenas " ./.venv/Scripts/python.exe -m uvicorn app.main:app --reload" após dar o cd backend)

Health check: http://localhost:8000/health

Usuário demo criado no primeiro start (login — Spec 0004):

- E-mail: `demo@datapulse.app`
- Senha: `demo1234`

### Frontend (porta 5173)

```bash
cd frontend
npm install
npm run dev
```

Acesse http://localhost:5173 — a página de login está em http://localhost:5173/login (a SPA chama a API via proxy `/api`).

## Docs

- [Visão do Produto](docs/visao-do-produto.md)
- [Roadmap de Desenvolvimento](docs/roadmap.md)
- [Specs](docs/specs/)
