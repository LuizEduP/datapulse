# Roadmap de Desenvolvimento — DataPulse

| Item | Descrição |
|------|-----------|
| **Produto** | DataPulse — SaaS de Análise e Limpeza de Bases de Dados |
| **Documento relacionado** | [Visão do Produto](visao-do-produto.md) |
| **Data** | 24/09/2026 |
| **Versão** | 1.1 |
| **Status** | Aprovado para planejamento |

---

## 1. Como ler este documento

Cada fase está organizada por **funcionalidades**, e cada funcionalidade é detalhada em **Specs** com numeração global e contínua (Spec 0001, Spec 0002...).

Formato de cada Spec:

> **Spec 0004 — Tela de login:** Frontend: página de login com validação; API: `POST /auth/login`. **CA:** credencial válida cria sessão. **Prioridade:** P0.

Onde:

- **Frontend/API/Job/Infra** — o que será construído em cada camada.
- **CA (Critérios de Aceite)** — condição objetiva para considerar a Spec pronta.
- **Prioridade** — **P0** = obrigatório na fase; **P1** = importante; **P2** = desejável.

Além das Specs, cada fase mantém **Critérios de Saída** e **Dependências e Riscos**.

---

## 2. Visão Geral do Roadmap

| Fase | Nome | Duração estimada | Specs | Funcionalidades |
|------|------|------------------|-------|-----------------|
| 0 | Fundação | 1–2 semanas | Spec 0001–0010, 0058 | Autenticação, Análise exploratória, Workspace e Planos (infra adiada para deploy) |
| 1 | MVP — Profiling | 4–6 semanas | Spec 0011–0022 | Ingestão, Profiling, Qualidade de Dados, Histórico |
| 2 | Limpeza de Dados | 4–6 semanas | Spec 0023–0034 | Editor de Pipeline, Transformações, Preview/Exportação |
| 3 | ML Supervisionado | 4–6 semanas | Spec 0035–0041 | Configuração, Treino, Avaliação |
| 4 | Conexão a Bancos + Planos Pagos | 4 semanas | Spec 0042–0049 | Conexões, Cobrança/Planos, Infra de Execução |
| 5 | v2 (contínua) | Contínuo | Spec 0050–0055 | ML não supervisionado, API pública, Integrações |

**Linha do tempo estimada (MVP comercializável ao final da Fase 2):**

```
Fase 0 ──► Fase 1 ──► Fase 2 ──► Fase 3 ──► Fase 4 ──► Fase 5 (contínua)
  2–3s     4–6s       4–6s       4–6s       4s         ...
           └──────────┘
           MVP inicial  └──────────────┘
                          Produto comercializável
```

---

## 3. Fase 0 — Fundação do SaaS

### 3.1 Objetivo
Criar a base do produto rodando **100% local** para apresentação: estrutura mínima do projeto, autenticação, workspace por usuário e plano Free.

> **Decisão de escopo (24/09/2026):** para a apresentação local, a Fase 0 **começa pela Spec 0004 (login)**. A Spec 0001 fica simplificada (estrutura mínima com `backend/` e `frontend/` rodando localmente) e as Specs 0002 (Docker Compose) e 0003 (CI/CD) ficam **adiadas** para a fase de deploy/produção — elas não bloqueiam nenhuma funcionalidade.
>
> **Banco local:** SQLite para desenvolvimento/apresentação (zero instalação); PostgreSQL continua sendo o alvo de produção — a troca é apenas na URL de conexão.

### 3.2 Specs por Funcionalidade

#### Funcionalidade: Estrutura do Projeto (infra adiada)

- **Spec 0001 — Estrutura mínima do projeto (simplificada):** Infra: pastas `backend/` e `frontend/` com README de execução local (`uvicorn` + `npm run dev`); banco local SQLite com migrações (Alembic). **CA:** projeto sobe localmente seguindo apenas o README. **Prioridade:** P0. **Status:** ✅ Aplicada — ver [spec-0001](specs/spec-0001-estrutura-minima-do-projeto.md).

- **Spec 0002 — Ambiente Docker Compose:** **ADIADA** para a fase de deploy/produção. Infra: `docker compose up` com API, Web, PostgreSQL e Redis. **CA:** ambiente reproduzível em máquina nova. **Prioridade:** P2 (não bloqueia).

- **Spec 0003 — Pipeline de CI/CD:** **ADIADA** para a fase de deploy/produção. Infra: lint, testes e build no push; deploy automático em staging. **CA:** PR bloqueado se lint/testes falharem. **Prioridade:** P2 (não bloqueia).

#### Funcionalidade: Autenticação

- **Spec 0004 — Tela de login:** Frontend: página `/login` com campos e-mail/senha, validação e mensagens de erro; API: `POST /auth/login` retorna JWT (access 15 min + refresh 7 dias). **CA:** credencial válida cria sessão; credencial inválida retorna erro genérico. **Prioridade:** P0. **Status:** ✅ Aplicada — ver [spec-0004](specs/spec-0004-tela-de-login.md).

- **Spec 0005 — Tela de cadastro:** Frontend: página `/register` com e-mail e senha; API: `POST /auth/register` cria usuário e já associa o plano Free. **CA:** e-mail duplicado retorna erro amigável; senha mínima de 8 caracteres. **Prioridade:** P0. **Status:** ✅ Aplicada — ver [spec-0005](specs/spec-0005-tela-de-cadastro.md).

- **Spec 0006 — Logout e renovação de sessão:** Frontend: botão de sair e renovação automática do token; API: `POST /auth/logout` (invalida refresh) e `POST /auth/refresh`. **CA:** refresh rotativo funciona; logout invalida a sessão. **Prioridade:** P0. **Status:** 🟡 Parcial — o botão "Sair" (logout local) já existe na SPA; as rotas `POST /auth/refresh` e `POST /auth/logout` seguem pendentes.

- **Spec 0058 — Recuperação de senha:** Frontend: páginas "esqueci minha senha" e redefinição; API: `POST /auth/forgot-password` e `POST /auth/reset-password` com token de uso único por e-mail. **CA:** link expira em 1 h; token não reutilizável. **Prioridade:** P1. *(Renumerada: o **Spec 0007** passou a designar o Dashboard de análise do MVP local — ver abaixo.)*

#### Funcionalidade: Análise exploratória (adiantada no MVP local)

- **Spec 0007 — Dashboard de análise:** Frontend: dashboard com upload de CSV/XLSX, resumo da base, perfis por coluna, gráficos, consulta filtrada, presets de exportação e botão "Sair"; API: análise pontual (`GET /analysis/iris`, `POST /analysis/upload`) e as rotas de `/datasets` (persistência, consulta e export — Specs 0056/0057). **CA:** upload analisa a base e exibe resumo, perfis e gráficos; exportação filtrada em CSV/XLSX. **Prioridade:** P0 (MVP local). **Status:** ✅ Aplicada — sem arquivo de spec; descrição registrada aqui e no [README](../README.md).

#### Funcionalidade: Workspace e Planos

- **Spec 0008 — Workspace e isolamento por usuário:** Backend: todos os recursos (datasets, relatórios, pipelines) pertencem a um `workspace_id`; API: `GET /me` retorna dados do usuário e workspace; filtro de tenant aplicado em todas as queries. **CA:** teste automatizado comprova que usuário A não acessa dados do usuário B. **Prioridade:** P0.

- **Spec 0009 — Tela de plano e limites:** Frontend: página de configurações mostrando plano vigente, armazenamento usado/disponível e nº de bases do mês; API: `GET /me/usage`. **CA:** dados exibidos refletem o consumo real do usuário. **Prioridade:** P1.

- **Spec 0010 — Landing page institucional:** Frontend: página pública com proposta de valor, planos e CTA de cadastro/login. **CA:** página responsiva e com links funcionais. **Prioridade:** P1.

### 3.3 Critérios de Saída
- [x] Cadastro → login → logout funcionando localmente (`uvicorn` + `npm run dev`).
- [ ] Teste automatizado de isolamento entre tenants passando.
- [x] Banco SQLite com migrações aplicáveis (Alembic).
- [x] README permite subir o projeto local do zero.

### 3.4 Dependências e Riscos
- **Dependências:** nenhuma fase anterior.
- **Riscos:** escolha de stack; mitigar mantendo a arquitetura desacoplada (API independente do frontend).

---

## 4. Fase 1 — MVP: Profiling e Diagnóstico

### 4.1 Objetivo
Permitir que o usuário envie um arquivo (CSV, Excel, JSON) e receba automaticamente um diagnóstico completo: contagens, tipos, duplicados, valores vazios, outliers, distribuições e score de qualidade.

### 4.2 Specs por Funcionalidade

#### Funcionalidade: Ingestão de Arquivos

- **Spec 0011 — Tela de upload de arquivos:** Frontend: página de importação com drag-and-drop e barra de progresso; API: `POST /datasets` (multipart) recebe o arquivo e valida plano/limites. **CA:** aceita CSV, Excel e JSON; arquivo inválido ou acima do limite mostra erro claro. **Prioridade:** P0.

- **Spec 0012 — Detecção automática de formato:** Backend: detecção de separador, encoding (`charset-normalizer`) e tipo de arquivo antes do parse; suporte a XLSX (`openpyxl`) e JSON. **CA:** detecta corretamente vírgula/ponto e vírgula, UTF-8/Latin-1 em bases de teste. **Prioridade:** P0.

- **Spec 0013 — Preview pré-importação:** Frontend: exibe até 100 primeiras linhas e permite ajustar separador, encoding e cabeçalho; API: endpoint de preview que processa apenas a amostra. **CA:** usuário confirma ou ajusta a leitura antes de importar. **Prioridade:** P0.

- **Spec 0014 — Job assíncrono de profiling com progresso:** Job: Celery `profile_dataset(dataset_id)` publica progresso no Redis; API: `GET /datasets/{id}/progress` (SSE/WebSocket); Frontend: barra de progresso em tempo real. **CA:** usuário acompanha o status (pendente/processando/concluído/erro) sem travar a tela. **Prioridade:** P0.

#### Funcionalidade: Profiling

- **Spec 0015 — Visão geral da base:** Frontend: cards com total de registros, colunas, tamanho e uso de memória; API: `GET /datasets/{id}/profile`. **CA:** números exibidos em até 5 s após o job concluir; contagens exatas para base ≤ 1 GB. **Prioridade:** P0.

- **Spec 0016 — Perfil por coluna:** Frontend: tabela/lista por coluna com tipo detectado, nº de vazios, nº de únicos, top valores e estatísticas (min/max/média/mediana/desvio para numéricos); API: `GET /datasets/{id}/profile/columns`. **CA:** perfil completo para todas as colunas; ordenação e filtro por nome/tipo. **Prioridade:** P0.

- **Spec 0017 — Gráficos automáticos:** Frontend: histogramas, boxplots, barras de frequência e matriz de correlação (Recharts/ECharts) gerados sem configuração; Backend: agregações com amostragem para bases > 1M de linhas. **CA:** gráficos renderizam em < 3 s usando amostra. **Prioridade:** P1.

#### Funcionalidade: Qualidade de Dados

- **Spec 0018 — Detecção de duplicados:** Backend: contagem de linhas duplicadas exatas e por subconjunto de colunas escolhido; Frontend: tela de duplicados com nº total e amostra dos registros. **CA:** contagem exata em base de teste; filtro por chave funciona. **Prioridade:** P0.

- **Spec 0019 — Detecção de valores vazios:** Backend: nº e % de nulos por coluna e padrões de ausência; Frontend: ranking de colunas mais vazias com alerta para > 30% de nulos. **CA:** valores exibidos por coluna; alertas visíveis. **Prioridade:** P0.

- **Spec 0020 — Detecção de outliers:** Backend: IQR (1.5×) e z-score (|z| > 3) para colunas numéricas; Frontend: contagem e lista dos valores sinalizados. **CA:** outlier conhecido em base de teste é sinalizado. **Prioridade:** P1.

- **Spec 0021 — Score de qualidade da base:** Backend: score 0–100 ponderado por nulos, duplicados e tipos inconsistentes, com regras auditáveis; Frontend: exibe o score e a composição. **CA:** regras exibidas na UI; score é reprodutível. **Prioridade:** P1.

#### Funcionalidade: Histórico

- **Spec 0022 — Histórico de bases importadas:** Frontend: lista com nome, data, tamanho, nº de registros e status; API: `GET /datasets`; ação de reabrir relatório. **CA:** histórico persistente entre sessões; relatório reabre com dados salvos. **Prioridade:** P1.

### 4.3 Critérios de Saída
- [ ] Base CSV de 100 MB processada com relatório completo em < 30 s (hardware de referência).
- [ ] Cálculos de duplicados, nulos e outliers cobertos por testes unitários.
- [ ] Relatório de profiling navegável sem documentação.
- [ ] Histórico de bases persistente e reabrir relatório funcional.

### 4.4 Dependências e Riscos
- **Dependências:** Fase 0 (auth, workspace, Redis/PostgreSQL).
- **Riscos:** arquivos malformados e bases grandes; mitigar com validação de upload, limites por plano e processamento assíncrono.

---

## 5. Fase 2 — Limpeza de Dados

### 5.1 Objetivo
Permitir que o usuário aplique transformações de limpeza com preview antes/depois, exporte a base tratada e gere relatório de qualidade.

### 5.2 Specs por Funcionalidade

#### Funcionalidade: Editor de Pipeline

- **Spec 0023 — Editor de pipeline de limpeza:** Frontend: lista de passos com adicionar, reordenar, remover, desfazer/refazer; API: `POST /datasets/{id}/pipeline/steps` e `DELETE .../steps/{step_id}`; Backend: pipeline serializado como DAG JSON `{steps: [{id, op, params, columns, order}]}`. **CA:** qualquer combinação de passos é salva e reordenável; cada `op` é uma função pura testável. **Prioridade:** P0.

#### Funcionalidade: Transformações

- **Spec 0024 — Remover duplicados:** Backend: remoção por base inteira ou por conjunto de colunas; Frontend: painel de parâmetros com preview do nº de linhas removidas. **CA:** preview mostra impacto antes de aplicar. **Prioridade:** P0.

- **Spec 0025 — Tratar valores vazios:** Backend: por coluna — remover linhas, remover coluna, preencher com média/mediana/moda/constante; Frontend: seletor de estratégia por coluna. **CA:** cada estratégia coberta por teste unitário; preview mostra nº de linhas afetadas. **Prioridade:** P0.

- **Spec 0026 — Corrigir tipos de dados:** Backend: converter texto→número, texto→data, número→categoria; sinaliza valores inválidos com opções forçar/ignorar/NaN; Frontend: painel de conversão por coluna. **CA:** conversões com valores inválidos não quebram o pipeline. **Prioridade:** P0.

- **Spec 0027 — Normalizar texto:** Backend: trim, caixa baixa/alta, remover acentos, substituir caracteres; Frontend: opções aplicáveis a colunas texto. **CA:** cada operação testada; acentuação removida corretamente. **Prioridade:** P1.

- **Spec 0028 — Tratar outliers:** Backend: remover, limitar (clamp) ou substituir por média/mediana em colunas numéricas; Frontend: seleção de método e limite (IQR/z-score). **CA:** aplicação reproduzível e testada. **Prioridade:** P1.

- **Spec 0029 — Padronizar datas:** Backend: unificar formato de data/hora com formato de saída configurável; inválidos contabilizados; Frontend: seletor de formato. **CA:** base com datas em formatos mistos é padronizada; inválidos sinalizados. **Prioridade:** P1.

- **Spec 0030 — Renomear e derivar colunas:** Backend: renomear colunas, criar coluna calculada com expressões básicas (ex.: `A * B`) e binning numérico em faixas; Frontend: editor de expressões com validação. **CA:** expressão inválida retorna erro claro antes de aplicar. **Prioridade:** P2.

#### Funcionalidade: Preview, Exportação e Relatórios

- **Spec 0031 — Preview antes/depois de cada passo:** Frontend: tabela comparativa (amostra de 100 linhas) mostrando o diff do passo; Backend: preview síncrono em amostra ≤ 100 mil linhas; API: `POST /datasets/{id}/pipeline/preview`. **CA:** preview de cada passo < 5 s; desfazer/refazer funciona. **Prioridade:** P0.

- **Spec 0032 — Exportação da base tratada:** Backend: job Celery gera CSV, Excel e Parquet no MinIO; API: `POST /datasets/{id}/pipeline/apply` e `GET /datasets/{id}/exports`; Frontend: botão de exportação com link de download. **CA:** download válido por 24 h; notificação ao concluir. **Prioridade:** P0.

- **Spec 0033 — Relatório de qualidade:** Backend: geração HTML (Jinja2) + PDF (WeasyPrint) com score, problemas encontrados e transformações aplicadas; API: `GET /datasets/{id}/quality-report`. **CA:** relatório gerado em < 15 s e com gráficos embutidos. **Prioridade:** P1.

- **Spec 0034 — Pipelines salvos e reaplicáveis:** Backend: salvar pipeline com nome; reaplicar a outra base compatível (mesmas colunas); Frontend: tela "meus pipelines" com ação de aplicar. **CA:** reaplicação em teste automatizado; incompatibilidade de colunas gera erro claro. **Prioridade:** P1.

### 5.3 Critérios de Saída
- [ ] 8 transformações disponíveis com testes unitários por transformação.
- [ ] Preview antes/depois funcional para todos os passos.
- [ ] Exportação em 3 formatos com download validado.
- [ ] Pipeline salvo reaplicado com sucesso em teste automatizado.

### 5.4 Dependências e Riscos
- **Dependências:** Fase 1 (base importada e perfil disponível).
- **Riscos:** transformações destrutivas sem controle; mitigar com preview obrigatório, undo/redo e log de auditoria de cada passo.

---

## 6. Fase 3 — Aprendizado Supervisionado

### 6.1 Objetivo
Permitir que o usuário treine modelos de classificação e regressão com pipeline automático de pré-processamento, seleção de algoritmos, validação cruzada e avaliação completa via interface.

### 6.2 Specs por Funcionalidade

#### Funcionalidade: Configuração

- **Spec 0035 — Wizard de configuração da tarefa:** Frontend: wizard em 3 passos — selecionar coluna-alvo, tipo de tarefa (classificação/regressão) e métrica principal (acurácia, F1, ROC-AUC, RMSE, MAE, R²); Backend: valida compatibilidade do alvo com a tarefa. **CA:** alvo categórico em regressão é bloqueado com mensagem clara. **Prioridade:** P0.

#### Funcionalidade: Treino

- **Spec 0036 — Pipeline automático de pré-processamento:** Backend: `scikit-learn` com `Pipeline` + `ColumnTransformer` — imputação por tipo (média/mediana/moda), One-Hot/Target Encoding para categóricas e StandardScaler para numéricas. **CA:** colunas numéricas e categóricas mistas processadas sem erro. **Prioridade:** P0.

- **Spec 0037 — Treino de classificação:** Backend: modelos Regressão Logística, Random Forest e Gradient Boosting (HistGradientBoosting); validação cruzada `StratifiedKFold` e divisão treino/teste configurável (padrão 80/20); métricas acurácia, precisão, recall, F1 e ROC-AUC (binária); Job: Celery com timeout de 10 min e cancelamento; API: `POST /datasets/{id}/ml/train`. **CA:** classificação binária e multiclasse treinam e retornam métricas por fold. **Prioridade:** P0.

- **Spec 0038 — Treino de regressão:** Backend: modelos Linear/Ridge, Random Forest e Gradient Boosting; validação `KFold`; métricas RMSE, MAE e R². **CA:** regressão treina e retorna métricas por fold; alvo numérico contínuo. **Prioridade:** P0.

#### Funcionalidade: Avaliação e Exportação

- **Spec 0039 — Ranking comparativo de modelos:** Frontend: tabela com modelos ordenados pela métrica principal, métricas secundárias e tempo de treino; destaque do melhor modelo; API: `GET /ml/experiments/{id}`. **CA:** ranking atualiza ao concluir o treino. **Prioridade:** P0.

- **Spec 0040 — Relatório de avaliação:** Frontend: matriz de confusão (classificação), curva ROC/PR (binária), gráfico de resíduos (regressão) e importância de variáveis; API: `GET /ml/experiments/{id}/runs/{run_id}`. **CA:** gráficos renderizam com dados reais do run. **Prioridade:** P1.

- **Spec 0041 — Exportação de modelo e relatório:** Backend: serialização do modelo (joblib/pickle) no MinIO e relatório PDF/HTML; API: `GET /ml/runs/{run_id}/export`; Frontend: botões de download. **CA:** download do modelo e do relatório validados. **Prioridade:** P1.

### 6.3 Critérios de Saída
- [ ] Classificação binária, multiclasse e regressão funcionais de ponta a ponta.
- [ ] Métricas validadas com datasets de referência (ex.: Iris, Boston/Tips).
- [ ] Job de treino com timeout, cancelamento e log de progresso.
- [ ] Exportação de modelo e relatório validada.

### 6.4 Dependências e Riscos
- **Dependências:** Fases 1 e 2 (dados importados e limpos).
- **Riscos:** treinos longos ou resultados ruins; mitigar com limite de tempo, seleção enxuta de modelos e exibição transparente de limitações.

---

## 7. Fase 4 — Conexão a Bancos de Dados + Planos Pagos

### 7.1 Objetivo
Expandir a ingestão para bancos PostgreSQL e MySQL, ativar o modelo de receita (planos pagos) e garantir execuções escaláveis em background.

### 7.2 Specs por Funcionalidade

#### Funcionalidade: Conexões

- **Spec 0042 — Tela de conexões:** Frontend: página para cadastrar e listar conexões (host, porta, usuário, senha, banco) com teste antes de salvar; API: `POST /connections`, `GET /connections`, `POST /connections/{id}/test`; Backend: senha criptografada (KMS/Vault) e mascarada na API/UI. **CA:** senha nunca é exibida após salvar; teste de conexão retorna sucesso/erro claro. **Prioridade:** P0.

- **Spec 0043 — Conector PostgreSQL:** Backend: `SQLAlchemy` + driver `psycopg`; leitura de schema, tabelas e execução de query com limite de linhas. **CA:** conexão testada em ambiente controlado com base de exemplo. **Prioridade:** P0.

- **Spec 0044 — Conector MySQL:** Backend: `SQLAlchemy` + driver `PyMySQL`; mesmas capacidades do PostgreSQL; arquitetura de conectores plugável. **CA:** conexão testada em ambiente controlado com base de exemplo. **Prioridade:** P0.

- **Spec 0045 — Listagem de tabelas e preview:** Frontend: árvore schema/tabelas com preview de até 100 linhas; API: `GET /connections/{id}/tables`. **CA:** navegação e preview funcionais para os dois bancos. **Prioridade:** P0.

- **Spec 0046 — Importação de tabela ou query:** Backend: importar tabela inteira ou resultado de `SELECT` (limite de linhas configurável) em job Celery; API: `POST /connections/{id}/import`; Frontend: modal de importação com progresso. **CA:** importação de 1M de linhas concluída em background sem travar a UI. **Prioridade:** P0.

#### Funcionalidade: Cobrança e Planos

- **Spec 0047 — Checkout e assinatura:** Backend: integração Stripe (internacional) e/ou Mercado Pago (Brasil) com webhook assinado e idempotente; API: `POST /billing/checkout` e `POST /billing/webhook`; Frontend: página de checkout e de gestão da assinatura. **CA:** pagamento confirmado atualiza o plano automaticamente. **Prioridade:** P0.

- **Spec 0048 — Limites por plano aplicados:** Backend: middleware de limites (upload, armazenamento, nº de execuções) consultando `usage_events`; Frontend: tela de uso com opção de upgrade. **CA:** exceder limite exibe mensagem clara; dados já processados não são perdidos. **Prioridade:** P1.

#### Funcionalidade: Infra de Execução

- **Spec 0049 — Filas com retry e monitoramento:** Infra: Celery com filas por tipo (profiling, cleaning, ml, import), retry exponencial, dead-letter queue e métricas (tempo, erros) no monitor. **CA:** job com falha transitória é reprocessado; falha permanente vai para DLQ com alerta. **Prioridade:** P1.

### 7.3 Critérios de Saída
- [ ] Conexão com PostgreSQL e MySQL testada em ambiente controlado.
- [ ] Importação de tabela de 1M de linhas concluída em background.
- [ ] Webhook de pagamento atualiza o plano automaticamente.
- [ ] Testes de limites por plano (upload, armazenamento, execuções) passando.

### 7.4 Dependências e Riscos
- **Dependências:** Fases 0–3 (funcionalidades e plano Free).
- **Riscos:** segurança de credenciais e variações entre bancos; mitigar com cofre de segredos, teste de conexão e conectores plugáveis.

---

## 8. Fase 5 — v2 (Contínua)

Direções previstas, a serem detalhadas em documento próprio quando priorizadas.

#### Funcionalidade: ML Não Supervisionado

- **Spec 0050 — Clusterização:** KMeans e DBSCAN com seleção de features, gráficos de agrupamento e exportação dos rótulos. **Prioridade:** P2 (v2).

- **Spec 0051 — Redução de dimensionalidade:** PCA e t-SNE com visualização 2D/3D para exploração. **Prioridade:** P2 (v2).

#### Funcionalidade: Integrações e API

- **Spec 0052 — API pública:** tokens de API, documentação OpenAPI e webhooks de eventos (ex.: profiling concluído). **Prioridade:** P2 (v2).

- **Spec 0053 — Integrações cloud:** BigQuery, Snowflake e Amazon S3 como fontes/destinos. **Prioridade:** P2 (v2).

#### Funcionalidade: Operação e Ecossistema

- **Spec 0054 — MLOps básico:** versionamento de modelos, monitoramento de drift e re-treino agendado. **Prioridade:** P2 (v2).

- **Spec 0055 — Colaboração e marketplace:** compartilhamento de bases, pipelines e relatórios entre membros do workspace; marketplace de transformações da comunidade. **Prioridade:** P2 (v2).

---

## 9. Definição de Pronto (Definition of Done) Global

Para qualquer Spec, a entrega só é considerada **pronta** quando:

1. Código revisado e aprovado (PR review).
2. Testes automatizados (unitários + integração) passando — no CI quando existir, ou localmente (pytest/vitest) enquanto a Spec 0003 estiver adiada.
3. Cobertura mínima de 70% nas funcionalidades novas.
4. Documentação de API atualizada (OpenAPI).
5. Migração de banco versionada e aplicável (quando houver mudança de schema).
6. Funcionalidade validada em ambiente local (staging passa a valer quando houver deploy — Spec 0003).
7. Riscos de segurança revisados (credenciais, dados sensíveis).
8. Métricas/telemetria básica adicionadas (tempo de execução, erros).

---

## 10. Dependências entre Fases

```
Fase 0 ──────► Fase 1 ──────► Fase 2 ──────► Fase 3
                  │              │
                  └──► (parcial) └──► Fase 4 (pode iniciar após Fase 2)
```

- **Fase 1** depende de **Fase 0** (auth e workspace).
- **Fase 2** depende de **Fase 1** (perfil e dados importados).
- **Fase 3** depende de **Fase 1** e **Fase 2** (dados prontos para modelar).
- **Fase 4** pode iniciar após **Fase 2** (produto comercializável) e depende de **Fase 0** para planos/cobrança.
- **Fase 5** é contínua e independente, ativada por priorização de negócio.

---

## 11. Próximos Passos

1. Fechar o **backlog detalhado** da Fase 0, começando pelas Specs 0004–0010 (login, cadastro, sessão, dashboard, workspace, plano, landing) e Spec 0058 (recuperação de senha).
2. Definir **stack final** e iniciar a estrutura mínima (`backend/` + `frontend/` rodando localmente com SQLite).
3. Prototipar as **telas principais** do fluxo (importação → profiling → limpeza).
4. Deixar Docker/CI/CD (Specs 0002–0003) para a fase de deploy/produção, antes do lançamento comercial.

---

## 12. Specs Adiantadas no MVP Local (0056–0057)

Evoluções priorizadas durante o desenvolvimento do MVP local, fora da numeração original das fases (a numeração global permanece contínua a partir da Spec 0055):

| Spec | Nome | Origem no roadmap | Status |
|------|------|-------------------|--------|
| **0056** | Persistência e listagem de datasets | Pré-requisito da Fase 1 (Spec 0011 — upload) | ✅ Aplicada |
| **0057** | Exportação customizada de planilhas (colunas + filtros + presets) | Evolução da Fase 2 (Spec 0032 — exportação de relatórios) | ✅ Aplicada |

**Justificativa:** o upload era stateless (arquivo descartado após a análise), o que impedia voltar a uma base, exportar ou usar múltiplas bases — e a Spec 0032 previa exportação genérica, sem seleção de colunas/filtros. A persistência (0056) foi o pré-requisito natural para a exportação customizada (0057).

Detalhes em [`specs/spec-0056-persistencia-e-listagem-de-datasets.md`](specs/spec-0056-persistencia-e-listagem-de-datasets.md) e [`specs/spec-0057-exportacao-customizada-de-planilhas.md`](specs/spec-0057-exportacao-customizada-de-planilhas.md).
