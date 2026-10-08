# DataPulse

SaaS de análise e limpeza de bases de dados: envie uma planilha (CSV/XLSX) e
receba, em segundos, um **perfil completo por coluna**, gráficos de distribuição,
detecção de problemas (valores ausentes, linhas duplicadas) e **exportação
filtrada** em CSV/XLSX com presets reutilizáveis.

## Funcionalidades

### 1. Cadastro e login (Specs 0004/0005)

- Contas com e-mail + senha (mínimo de 8 caracteres), validadas no frontend e
  no backend (Pydantic).
- Senhas guardadas como **hash bcrypt** (nunca em texto puro).
- Login devolve **access token JWT (15 min)** e **refresh token (7 dias)**,
  salvos no `localStorage` da SPA; a rota privada é protegida por um guard
  (`RequireAuth`) que redireciona para `/login` sem sessão.
- Mensagem de erro única para e-mail inexistente ou senha errada (não enumera
  usuários). Usuário demo criado no primeiro start: `demo@datapulse.app` /
  `demo1234`.
- Botão **Sair** no dashboard encerra a sessão local (limpa os tokens do
  `localStorage`); a renovação/invalidação de sessão no servidor
  (`POST /auth/refresh`, `POST /auth/logout`) fica para a Spec 0006.

### 2. Dashboard de análise exploratória (Spec 0007)

- **Upload de CSV/XLSX** (ou botão da base demo Iris) → análise imediata.
- **Resumo**: linhas, colunas, células ausentes (% da base) e linhas duplicadas.
- **Tabela de colunas**: tipo (numérico/texto/booleano/data), não nulos,
  ausentes, únicos e média/mín/máx para colunas numéricas.
- **Gráficos por coluna**:
  - *Distribuição* (numéricas contínuas, ex.: idade): histograma com **bordas
    redondas** geradas pelo backend — faixas como `10–20` ou `4–4,5`, nunca
    `18 – 22,7`. Cada barra traz faixa + contagem, tooltip com contagem e
    percentual, eixo de ocorrências e legenda com média · mediana · desvio ·
    nº de valores.
  - *Valores mais frequentes* (texto/booleano/data e **numéricas discretas**,
    ex.: coluna 0/1 = não/sim): barras com valor, contagem e percentual —
    em vez de um histograma sem sentido de `0–1`.
- **Pré-visualização** das 10 primeiras linhas.

**Como o backend decide** (`backend/app/core/analysis.py`):

1. O pandas lê o arquivo e cada coluna é classificada (`kind`): bool →
   numérica → data (tentativa) → texto.
2. Numérica com **≤ 8 valores inteiros distintos** → lista de frequências
   (0/1, notas 1–5, anos…), sem histograma.
3. Numérica contínua → `build_histogram()`: escolhe largura “redonda”
   (inteiros usam 1, 2, 5, 10, 20…; decimais usam 1, 2, 2,5, 5 ou 10 × 10ᵏ),
   alinha a primeira borda ao mínimo e cobre o máximo — a UI mostra faixas
   legíveis.
4. Texto/booleano/data → top 8 valores com contagem.
5. Tudo convertido para tipos JSON-safe antes de sair da API.

### 3. Persistência de bases (Spec 0056)

- Uploads ficam **salvos** (arquivo + metadados no SQLite); a seção “Suas
  bases” do dashboard permite **reabrir** (reprocessa a análise) ou **remover**
  (apaga arquivo e registro).
- A base demo Iris é persistida uma única vez (`POST /datasets/iris` é
  idempotente) e pode ser consultada/exportada como qualquer upload.

### 4. Consulta e exportação customizada (Spec 0057)

- O botão **Exportar** abre um modal com: seleção de colunas, **filtros
  combináveis** (igual/diferente/contém, comparações numéricas, entre,
  vazio/não vazio — operadores adequados ao tipo da coluna), **pré-visualização
  ao vivo** da query (debounce de 400 ms), **presets** salvos no backend e
  download em **CSV ou XLSX**.
- O backend valida colunas e filtros contra o schema real do dataset: coluna
  inexistente → 400 (com o nome da coluna); valor de filtro ausente → 422.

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

Na primeira vez rode **todo** o bloco (dependências + migrações); depois basta:

```bash
cd backend
./.venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

- Health check: http://localhost:8000/health (confere API + banco)
- Swagger (docs interativos): http://localhost:8000/docs
- No primeiro start o usuário demo é criado automaticamente (seed):
  `demo@datapulse.app` / `demo1234`.

### Frontend (porta 5173)

```bash
cd frontend
npm install
npm run dev
```

Acesse http://localhost:5173 (login em `/login`). A SPA chama a API pelo proxy
`/api` configurado no Vite → `http://localhost:8000`.

### Testes e build

```bash
# backend — 48 testes, ~87% de cobertura (pytest + SQLite em memória,
#             sem tocar no dev.db)
cd backend
./.venv/Scripts/python.exe -m pytest -q

# frontend — type-check (tsc) + bundle (vite)
cd frontend
npm run build
```

---

## Arquitetura e fluxo dos dados

```
Navegador (React SPA, porta 5173)
   │  fetch("/api/...")  →  proxy do Vite
   ▼
FastAPI (porta 8000)
   ├─ /auth        cadastro/login + JWT (bcrypt, PyJWT/HS256)
   ├─ /analysis    análise pontual (base demo Iris / upload temporário)
   ├─ /datasets    persistência, análise, query, export e presets
   ▼
pandas  →  lê CSV/XLSX, perfis por coluna, histogramas, duplicatas
   ▼
SQLite (dev.db) + arquivos em disco   ← migrações com Alembic
```

Fluxo de um upload: `POST /datasets` → `read_table()` valida extensão e lê a
planilha → registro + arquivo salvos → `analyze_dataframe()` monta resumo,
perfis e preview → React renderiza cards, tabelas e gráficos. Consulta e
export reusam o mesmo arquivo: `query.py` aplica colunas/filtros no DataFrame
e devolve amostra+total (query) ou o arquivo inteiro CSV/XLSX (export).

### Principais rotas

| Método | Rota | O que faz |
|--------|------|-----------|
| GET | `/health` | health check da API e do banco |
| POST | `/auth/register` | cria conta (senha ≥ 8, hash bcrypt) |
| POST | `/auth/login` | devolve access (15 min) + refresh (7 dias) |
| GET | `/analysis/iris` | analisa a base demo Iris embutida |
| POST | `/analysis/upload` | analisa CSV/XLSX temporário (sem persistir) |
| POST | `/datasets` | persiste upload e devolve metadados + análise |
| POST | `/datasets/iris` | persiste a Iris (idempotente) |
| GET | `/datasets` | lista as bases salvas |
| GET | `/datasets/{id}` | metadados da base (DatasetOut) |
| GET | `/datasets/{id}/analysis` | reprocessa e devolve a análise |
| POST | `/datasets/{id}/query` | amostra com colunas/filtros + total de linhas |
| POST | `/datasets/{id}/export` | gera CSV/XLSX com colunas/filtros (download) |
| GET/POST | `/datasets/{id}/presets` | lista/salva presets de exportação |
| DELETE | `/datasets/{id}/presets/{pid}` | remove um preset |
| DELETE | `/datasets/{id}` | remove a base (arquivo + registro) |

## Estrutura do projeto

```
backend/
  app/
    main.py            # app FastAPI, CORS (localhost:5173), /health, seed demo
    config.py          # settings via .env (DATABASE_URL, JWT_SECRET_KEY…)
    database.py        # engine/session SQLAlchemy
    models/            # User, Dataset, ExportPreset
    schemas/           # schemas Pydantic (request/response da API)
    routers/           # auth, analysis, datasets
    core/
      security.py      # hash bcrypt + emissão de tokens JWT
      analysis.py      # perfis de coluna, histograma redondo, top values
      files.py         # validação e leitura de CSV/XLSX
      query.py         # colunas/filtros → DataFrame (query e export)
      seed.py          # criação do usuário demo no primeiro start
    data/iris.csv      # base de demonstração
  alembic/versions/    # migrações 0001..0004 (users, plan, datasets, presets)
  tests/               # 48 testes (auth, análise, datasets, export)
frontend/
  src/
    pages/             # LoginPage, RegisterPage, DashboardPage
    components/        # ExportModal (colunas, filtros, presets, download)
    lib/               # auth (sessão), analysis/datasets (tipos e helpers)
    index.css          # estilos (dashboard, gráficos, modal)
docs/
  visao-do-produto.md  roadmap.md  specs/   # Specs 0001–0057
```

## Stack

- **Backend**: Python, FastAPI, SQLAlchemy 2 + Alembic, pandas/numpy,
  openpyxl (XLSX), bcrypt + PyJWT, SQLite (default), pytest.
- **Frontend**: React + TypeScript + Vite, React Router, CSS puro.

## Documentação

- [Visão do Produto](docs/visao-do-produto.md)
- [Roadmap de Desenvolvimento](docs/roadmap.md)
- [Specs](docs/specs/) — 0001 estrutura, 0004 login, 0005 cadastro,
  0056 persistência de bases, 0057 exportação customizada

