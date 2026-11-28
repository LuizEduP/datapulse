# DataPulse

Análise de bases de dados na web: envie uma planilha (CSV ou XLSX) e receba o
perfil de cada coluna, gráficos, os problemas encontrados e a exportação
filtrada.

**Site no ar:** <https://datapulseproduction.up.railway.app> (entrada com conta
Google)

## Equipe

| Integrante | Papel | RM |
|------------|-------|----|
| Thiago Zandonade Fernandes | P.O. | 06010263 |
| Rafael Chagas Martins | Scrum Master | 06010486 |
| Luiz Eduardo Pontes da Rosa | Desenvolvedor | 06010412 |
| Gabriel Castor de Oliveira | Desenvolvedor | 06009642 |
| Gabriel Lepsch Monteiro | Desenvolvedor | 02001770 |
| Lucas Oliveira dos Santos | QA (testes) | 06010486 |
| Gabriel Ribeiro Rodrigues Dutra | QA (testes) | 06010603 |

## Situação-problema

Escolhemos o problema da **preparação de dados**. Antes de analisar uma base, é
preciso conferir os tipos das colunas, contar registros e procurar valores
vazios, linhas duplicadas e valores fora do padrão. Esse trabalho:

- consome boa parte do tempo de quem analisa dados;
- se repete a cada base nova;
- costuma exigir código, e muitas equipes pequenas não têm uma ferramenta
  própria para isso.

O público principal são analistas e cientistas de dados que recebem planilhas
variadas e precisam entender rapidamente o que há nelas. A análise completa do
problema está no [documento de visão](docs/visao-do-produto.md).

## Descrição do MVP

O MVP ataca a etapa de **diagnóstico**: a pessoa entra com a conta Google, envia
um arquivo de até 10 MB e vê o resultado na hora.

- **Resumo da base:** linhas, colunas, células vazias e linhas duplicadas.
- **Perfil por coluna:** tipo, valores ausentes e únicos, média, mínimo e máximo.
- **Gráficos:** distribuição, boxplot com valores atípicos, correlação e
  dispersão em 2D e 3D.
- **Exportação:** escolha de colunas e filtros, com download em CSV ou XLSX.
- **Compartilhamento:** aba Explorar com as bases de todos e comentários.

**Fora deste MVP**, previsto no [roadmap](docs/roadmap.md): limpeza e
transformação dos dados, modelos de aprendizado supervisionado, conexão com
bancos externos e planos pagos.

## Como executar localmente

Para apenas testar, não é preciso instalar nada: use o site no ar. Se o acesso
estiver restrito, peça à equipe para liberar o seu e-mail.

**Pré-requisitos:** Git, Python 3.11 ou mais novo (a publicação usa o 3.13),
Node.js 18 ou mais novo (a publicação usa o 22) e uma conta Google.

### 1. Baixar o código

```bash
git clone https://github.com/LuizEduP/datapulse.git
cd datapulse
```

### 2. Criar o ID do cliente Google (uma vez)

1. Abra o [Google Cloud Console](https://console.cloud.google.com/) e crie ou
   escolha um projeto.
2. Configure a tela de consentimento (página *Branding* / Marca).
3. Em *Clients* (Clientes), crie um cliente do tipo **Aplicativo da Web**.
4. Em **Origens JavaScript autorizadas**, adicione `http://localhost` e
   `http://localhost:5173`.
5. Guarde o ID do cliente para o passo 3.

### 3. Backend (porta 8000)

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate   # Windows (Git Bash)
# .venv\Scripts\activate        # Windows (PowerShell ou cmd)
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements-dev.txt   # inclui as ferramentas de teste
cp .env.example .env
```

Abra `backend/.env`, preencha `GOOGLE_CLIENT_ID` e `JWT_SECRET_KEY` (o próprio
arquivo explica como gerar o segredo) e então rode:

```bash
alembic upgrade head            # cria ou atualiza o banco local (dev.db)
uvicorn app.main:app --reload
```

Nas próximas vezes, basta entrar em `backend`, ativar o ambiente virtual e rodar
o `uvicorn`. Depois de atualizar o código, rode também `alembic upgrade head`.

- Verificação da API e do banco: http://localhost:8000/health
- Documentação interativa da API: http://localhost:8000/docs

### 4. Frontend (porta 5173), em outro terminal

```bash
cd frontend
npm install
npm run dev
```

Acesse http://localhost:5173. O site chama a API pelo proxy `/api` do Vite, que
aponta para `http://localhost:8000`.

### Testes e build

```bash
# na pasta backend, com o ambiente virtual ativado (usa SQLite em memória)
python -m pytest -q

# na pasta frontend: conferência de tipos (tsc) e build (vite)
npm run build
```

## Informações adicionais

- **Publicação:** o `Dockerfile` junta o site e a API num só serviço, no
  Railway, com banco PostgreSQL. Passo a passo em
  [PUBLICAR_NO_RAILWAY.md](PUBLICAR_NO_RAILWAY.md).
- **Privacidade:** toda base enviada fica visível para quem estiver logado. Os
  outros veem o nome e a foto de quem enviou, nunca o e-mail. Não envie dados
  pessoais ou sigilosos.
- **Limitações conhecidas:** valores como `R$ 10,00` ou `12,5%` são lidos como
  texto, e a vírgula decimal não é convertida em arquivos separados por
  tabulação.

### Tecnologias

- **Backend**: Python, FastAPI, SQLAlchemy 2 + Alembic, pandas/numpy,
  openpyxl (XLSX), PyJWT, SQLite (local) e PostgreSQL (publicado), pytest.
- **Frontend**: React + TypeScript + Vite, React Router, CSS puro.

<details>
<summary><b>Funcionalidades em detalhe</b></summary>

### 1. Login com Google (Spec 0059)

- Entrada **somente com a conta Google**; não há senha nem cadastro próprio.
- O backend valida o token do Google (assinatura, cliente, emissor, validade e
  e-mail verificado) e devolve um **access token JWT de 8 horas**.
- Rotas de análise e de bases exigem login; sessão expirada volta para `/login`.
- `ALLOWED_EMAILS` limita quem entra (e-mails ou `@domínio`). Vazio, **qualquer
  conta Google** entra (Spec 0062).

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
- **Boxplot** das colunas contínuas, com valores atípicos (Spec 0060).
- **Correlação** entre colunas numéricas e gráfico de **dispersão** com eixos à
  escolha (Spec 0060).
- **Escolha das colunas comparadas** e **dispersão 3D** que gira com o mouse, o
  toque ou o teclado, com cor por categoria (Spec 0061).
- Colunas de ano, século, latitude e longitude começam **desmarcadas** na
  comparação (basta marcar). Números no padrão brasileiro; anos sem separador
  de milhar.
- **Pré-visualização** das 10 primeiras linhas.
- CSV separado por `,`, `;`, tabulação ou `|`, com datas `dd/mm/aaaa`. Números
  com vírgula decimal (`1.234,56`) são reconhecidos em arquivos separados por
  `;` ou de uma coluna só.

**Como o backend decide** (`backend/app/core/analysis.py`):

1. O arquivo é lido (`files.py` detecta o separador) e cada coluna é classificada (`kind`): bool →
   numérica → data (tentativa) → texto.
2. Numérica com **≤ 8 valores inteiros distintos** → lista de frequências
   (0/1, notas 1–5, anos…), sem histograma.
   Inteiros num intervalo de até 15 (ex.: notas 0–10) ganham uma barra por valor.
3. Numérica contínua → `build_histogram()`: escolhe largura “redonda”
   (inteiros usam 1, 2, 5, 10, 20…; decimais usam 1, 2, 2,5, 5 ou 10 × 10ᵏ),
   alinha a primeira borda ao mínimo e cobre o máximo — a UI mostra faixas
   legíveis.
4. Texto/booleano/data → top 8 valores com contagem.
5. Tudo convertido para tipos JSON-safe antes de sair da API.

### 3. Bases compartilhadas e comentários (Specs 0056/0059)

- Uploads ficam **salvos** (arquivo + metadados no banco de dados), com o nome de quem
  enviou e uma análise escrita opcional.
- **Toda base é pública para usuários logados**: qualquer um pode abrir,
  comentar e baixar. Não envie dados pessoais ou sigilosos.
- Aba **Minhas bases**: enviar, reabrir, editar a análise e remover.
- Aba **Explorar**: cada base aparece em uma caixa com a foto e o nome de quem
  enviou, o início da análise, as primeiras colunas e os totais. Pesquisa por
  arquivo, análise, autor ou nome de coluna.
- Só o dono edita a análise ou remove a base. Um comentário pode ser excluído
  por quem o escreveu ou pelo dono da base.
- A base demo Iris é persistida uma única vez, sem dono.

### 4. Consulta e exportação customizada (Spec 0057)

- O botão **Exportar** abre um modal com: seleção de colunas, **filtros
  combináveis** (igual/diferente/contém, comparações numéricas, entre,
  vazio/não vazio — operadores adequados ao tipo da coluna), **pré-visualização
  ao vivo** da query (debounce de 400 ms), **presets** salvos no backend
  (privados de cada usuário) e download em **CSV ou XLSX**.
- Textos que a planilha poderia executar como fórmula (iniciados por `=`, `+`,
  `-`, `@`) são exportados como texto.
- O backend valida colunas e filtros contra o schema real do dataset: coluna
  inexistente → 400 (com o nome da coluna); valor de filtro ausente → 422.

</details>

<details>
<summary><b>Arquitetura, fluxo dos dados e rotas da API</b></summary>

```
Navegador (React SPA, porta 5173)
   │  fetch("/api/...")  →  proxy do Vite
   ▼
FastAPI (porta 8000)
   ├─ /auth        login Google + JWT da API (PyJWT)
   ├─ /analysis    análise pontual (base demo Iris / upload temporário)
   ├─ /datasets    persistência, busca, comentários, query, export e presets
   ▼
pandas  →  lê CSV/XLSX, perfis por coluna, histogramas, duplicatas
   ▼
SQLite no computador (dev.db) ou PostgreSQL no site publicado
   (guardam também os arquivos enviados)       ← migrações com Alembic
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
| GET | `/auth/config` | ID do cliente Google usado pelo frontend |
| POST | `/auth/google` | valida o token do Google e devolve o da API |
| GET | `/analysis/iris` | analisa a base demo Iris embutida |
| POST | `/analysis/upload` | analisa CSV/XLSX temporário (sem persistir) |
| POST | `/datasets` | persiste upload e devolve metadados + análise |
| POST | `/datasets/iris` | persiste a Iris (idempotente) |
| GET | `/datasets?scope=mine\|all&q=` | lista e pesquisa as bases |
| GET | `/datasets/{id}` | metadados da base (DatasetOut) |
| GET | `/datasets/{id}/analysis` | reprocessa e devolve a análise |
| POST | `/datasets/{id}/query` | amostra com colunas/filtros + total de linhas |
| POST | `/datasets/{id}/export` | gera CSV/XLSX com colunas/filtros (download) |
| GET/POST | `/datasets/{id}/presets` | lista/salva presets de exportação |
| DELETE | `/datasets/{id}/presets/{pid}` | remove um preset |
| PATCH | `/datasets/{id}` | edita a análise do autor (só o dono) |
| GET/POST | `/datasets/{id}/comments` | lista/cria comentários |
| DELETE | `/datasets/{id}/comments/{cid}` | exclui um comentário |
| DELETE | `/datasets/{id}` | remove a base (só o dono) |

Com exceção de `/health` e `/auth/*`, as rotas exigem
`Authorization: Bearer <token>`.

</details>

<details>
<summary><b>Estrutura do projeto</b></summary>

```
backend/
  app/
    main.py            # app FastAPI, CORS (localhost:5173), /health
    server.py          # publicação: entrega o site e a API (em /api)
    config.py          # settings via .env (DATABASE_URL, JWT_SECRET_KEY…)
    database.py        # engine/session SQLAlchemy
    models/            # User, Dataset, ExportPreset, DatasetComment
    schemas/           # schemas Pydantic (request/response da API)
    routers/           # auth, analysis, datasets
    core/
      security.py      # validação do token Google + JWT da API
      deps.py          # usuário logado (proteção das rotas)
      analysis.py      # perfis de coluna, histograma redondo, top values
      files.py         # validação e leitura de CSV/XLSX (inclui padrão brasileiro)
      query.py         # colunas/filtros → DataFrame (query e export)
    data/iris.csv      # base de demonstração
  alembic/versions/    # migrações 0001..0005
  tests/               # auth, análise, leitura, datasets, export, publicação
frontend/
  src/
    pages/             # LoginPage, DashboardPage
    components/        # AnalysisView, gráficos, Comments, ExportModal…
    lib/               # api, auth (sessão), google, tipos e formatação
    index.css          # estilos (dashboard, gráficos, modal)
docs/
  visao-do-produto.md  roadmap.md  specs/   # Specs 0001–0062
Dockerfile             # imagem usada na publicação
```

</details>

### Documentação

- [Visão do Produto](docs/visao-do-produto.md)
- [Roadmap de Desenvolvimento](docs/roadmap.md)
- [Specs](docs/specs/) — 0001 estrutura, 0004 login, 0005 cadastro,
  0056 persistência de bases, 0057 exportação customizada,
  0059 login Google e compartilhamento, 0060 leitura brasileira e gráficos,
  0061 escolha de colunas e gráfico 3D, 0062 publicação no Railway
