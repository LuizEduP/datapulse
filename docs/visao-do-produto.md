# Documento de Visão — SaaS de Análise e Limpeza de Bases de Dados

| Item | Descrição |
|------|-----------|
| **Nome provisório do produto** | DataPulse (a definir) |
| **Categoria** | SaaS B2B — Data Quality & Machine Learning |
| **Data** | 24/09/2026 |
| **Versão do documento** | 1.0 |
| **Status** | Rascunho para validação |

---

## 1. Visão Geral

O **DataPulse** será uma plataforma SaaS web que permite a analistas e cientistas de dados **carregar, compreender, limpar e modelar bases de dados** de forma rápida e automatizada, sem a necessidade de escrever código do zero.

Em poucos minutos, o usuário deverá ser capaz de:

1. Conectar uma fonte de dados (upload de arquivo ou banco de dados).
2. Obter um **diagnóstico completo da base**: total de registros, duplicados, valores vazios, tipos de dados, outliers e distribuições.
3. Aplicar **transformações de limpeza** com um clique (ou configuráveis).
4. Treinar e avaliar **modelos supervisionados** (classificação e regressão) com boas práticas automáticas.
5. Exportar relatórios, bases tratadas e modelos para uso posterior.

> **Frase de visão:** *Ser a ferramenta padrão de analistas de dados para transformar bases brutas em bases confiáveis e prontas para modelagem em minutos, não em dias.*

---

## 2. Problema e Oportunidade

### 2.1 Problema

- Analistas gastam de 60% a 80% do tempo apenas com **preparação e limpeza de dados**.
- O trabalho é repetitivo: toda nova base exige inspecionar tipos, contagens, nulos, duplicados e inconsistências.
- Pequenas e médias empresas não possuem ferramentas dedicadas de *data quality* (soluções atuais são caras ou complexas).
- O processo de modelagem supervisionada exige conhecimento técnico de bibliotecas, validação cruzada e ajuste de hiperparâmetros.

### 2.2 Oportunidade

- Oferecer uma solução **self-service**, com interface amigável e resultados imediatos.
- Automatizar o diagnóstico e sugerir ações de limpeza baseadas em regras e heurísticas.
- Democratizar o uso de machine learning supervisionado com pipelines prontos e explicáveis.
- Modelo de receita recorrente (SaaS) com planos escalonáveis por volume de dados e recursos.

---

## 3. Público-Alvo e Personas

### 3.1 Público-alvo primário
**Analistas e cientistas de dados** que trabalham com bases variadas (CSV, Excel, bancos relacionais) e precisam acelerar o ciclo de preparação e modelagem.

### 3.2 Persona principal — "Ana, a Analista"

| Característica | Descrição |
|----------------|-----------|
| Cargo | Analista de Dados em empresa de médio porte |
| Dor | Passa horas inspecionando nulos e duplicados; repete o mesmo script em toda base nova |
| Necessidade | Diagnóstico rápido, limpeza confiável e um primeiro modelo sem sair do navegador |
| Critério de compra | Velocidade de entrega, confiança nos resultados e facilidade de uso |
| Nível técnico | Conhece Python/SQL, mas prefere economizar tempo |

### 3.3 Personas secundárias
- **Cientista de Dados:** quer um ponto de partida rápido (profiling + baseline de modelo) antes de refinar em Python.
- **Gestor/PM de dados:** quer relatórios de qualidade das bases para justificar decisões.

---

## 4. Proposta de Valor

- **Diagnóstico em minutos:** a plataforma gera automaticamente um relatório completo de profiling.
- **Limpeza sem código:** aplicação de tratamentos com preview do antes/depois.
- **ML assistido:** pipelines supervisionados prontos com boas práticas (pré-processamento, validação, métricas).
- **Segurança e privacidade:** dados processados em ambiente isolado, com criptografia em trânsito e em repouso.
- **Escalabilidade:** do CSV de 10 MB à conexão com banco corporativo.

---

## 5. Objetivos do Produto

| # | Objetivo | Mensurável por |
|---|----------|----------------|
| O1 | Reduzir o tempo de profiling de uma base de horas para minutos | Tempo médio entre upload e relatório pronto (< 2 min para 1 GB) |
| O2 | Automatizar a detecção de problemas de qualidade | % de problemas detectados automaticamente (nulos, duplicados, outliers) |
| O3 | Permitir limpeza sem código | Nº de transformações disponíveis na UI |
| O4 | Entregar modelos supervisionados com boas práticas | Pipeline classificação/regressão com validação e métricas em < 5 min |
| O5 | Sustentar modelo SaaS multi-inquilino | Isolamento de dados por tenant; cobrança por plano |

---

## 6. Escopo

### 6.1 Incluído nesta visão (v1)

- Ingestão por **upload de arquivos** (CSV, Excel, JSON) e **conexão com bancos de dados** (PostgreSQL, MySQL e outros via SQLAlchemy).
- **Profiling** automático: contagem de registros, colunas, tipos, cardinalidade, distribuição.
- **Qualidade de dados**: detecção de duplicados, valores vazios, valores únicos, outliers e inconsistências de formato.
- **Limpeza de dados**: remover duplicados, tratar nulos (remover/preencher), corrigir tipos, normalizar texto, tratar outliers, padronizar datas.
- **ML supervisionado**: classificação e regressão com pipeline automático (encode, escala, imputação, seleção de modelo, validação cruzada, métricas).
- **Relatórios e exportação**: relatório em PDF/HTML, download da base tratada, download do modelo e métricas.
- **Gestão SaaS**: cadastro, login, planos, workspace por usuário/tenant, histórico de execuções.

### 6.2 Fora de escopo (fase inicial)

- Aprendizado **não supervisionado** (clusterização, redução de dimensionalidade) — previsto para v2.
- Séries temporais, NLP e visão computacional.
- Integração com data warehouses em nuvem (BigQuery, Snowflake) — previsto para fase posterior.
- MLOps completo (monitoramento de modelos em produção).
- Marketplace de modelos/transformações da comunidade.

---

## 7. Funcionalidades por Módulo

### 7.1 Módulo 1 — Ingestão de Dados

- Upload de arquivos com detecção automática de separador, encoding e tipo.
- Conexão com bancos via string de conexão/credenciais criptografadas.
- Preview das primeiras linhas antes de confirmar a importação.
- Definição de nome, descrição e privacidade da base.
- Histórico de bases importadas.

### 7.2 Módulo 2 — Profiling e Análise Exploratória

- **Visão geral:** nº de registros, nº de colunas, tamanho da base, uso de memória.
- **Por coluna:** tipo detectado, nº de valores vazios, nº de valores únicos, valores mais frequentes, min/max/média/mediana/desvio (numéricos).
- **Gráficos automáticos:** histogramas, boxplots, barras de frequência, matriz de correlação.
- **Alertas de qualidade:** colunas com > X% de nulos, colunas constantes, chaves candidatas.

### 7.3 Módulo 3 — Qualidade de Dados

- **Duplicados:** contagem de linhas duplicadas (total, parcial e por chave escolhida).
- **Vazios:** percentual de nulos por coluna e padrão de ausência (ex.: nulos correlacionados).
- **Outliers:** detecção por IQR e/ou z-score, com sinalização para revisão.
- **Inconsistências:** formatos de data, mistura de tipos, espaços extras, caixa alta/baixa, valores fora de domínio.
- **Score de qualidade da base** (0–100) baseado nos problemas encontrados.

### 7.4 Módulo 4 — Limpeza de Dados

| Transformação | Descrição |
|---------------|-----------|
| Remover duplicados | Elimina linhas duplicadas (base inteira ou por chave) |
| Tratar nulos | Remover linhas/colunas ou preencher com média, mediana, moda, valor constante ou interpolação |
| Corrigir tipos | Converter texto→número, texto→data, número→categoria |
| Normalizar texto | Trim, caixa baixa/alta, remover acentos, substituir caracteres especiais |
| Tratar outliers | Remover, limitar (clamp) ou substituir por valor estatístico |
| Padronizar datas | Unificar formato de data/hora |
| Renomear/derivar colunas | Renomear, criar colunas calculadas, binning |

- **Preview antes/depois** de cada transformação com possibilidade de desfazer.
- **Pipeline de limpeza reutilizável:** salvar a sequência de passos e aplicá-la a novas bases.

### 7.5 Módulo 5 — Aprendizado Supervisionado

- **Tipos de tarefa:**
  - Classificação binária e multiclasse.
  - Regressão.
- **Configuração assistida:** seleção da coluna-alvo, definição do tipo de tarefa e da métrica principal (acurácia, F1, ROC-AUC, RMSE, MAE, R²).
- **Pipeline automático:**
  - Divisão treino/teste (com opção de validação cruzada k-fold).
  - Pré-processamento automático (imputação, encoding, escalonamento).
  - Seleção de algoritmos (Regressão Logística, Árvores, Random Forest, Gradient Boosting, SVM etc.).
  - Ajuste básico de hiperparâmetros (grid/random search limitado).
- **Resultados:** ranking de modelos, matriz de confusão, curva ROC/PR, importância de variáveis, métricas detalhadas.
- **Exportação:** download do modelo treinado (formato serializado) e do relatório de métricas.

### 7.6 Módulo 6 — Relatórios e Exportação

- Relatório completo de profiling e qualidade (HTML/PDF).
- Exportação da base tratada (CSV/Excel/Parquet).
- Compartilhamento de relatório via link (opcional, por plano).
- API REST para integração futura (plano Enterprise).

### 7.7 Módulo 7 — Gestão de Conta e Planos (SaaS)

- Cadastro, login, recuperação de senha, autenticação de dois fatores.
- Workspace por usuário/tenant com isolamento de dados.
- Limites por plano (armazenamento, nº de bases, nº de execuções de ML).
- Faturamento recorrente (assinatura mensal/anual).

---

## 8. Requisitos Funcionais (resumo)

| ID | Requisito | Prioridade |
|----|-----------|------------|
| RF-01 | O sistema deve permitir upload de arquivos CSV, Excel e JSON | Alta |
| RF-02 | O sistema deve permitir conexão com bancos PostgreSQL e MySQL | Alta |
| RF-03 | O sistema deve exibir contagem de registros e colunas após a importação | Alta |
| RF-04 | O sistema deve detectar e quantificar registros duplicados | Alta |
| RF-05 | O sistema deve detectar e quantificar valores vazios por coluna | Alta |
| RF-06 | O sistema deve gerar gráficos automáticos de distribuição | Média |
| RF-07 | O sistema deve permitir remoção de duplicados com preview | Alta |
| RF-08 | O sistema deve permitir tratamento de valores vazios (remover/preencher) | Alta |
| RF-09 | O sistema deve permitir correção de tipos de dados | Alta |
| RF-10 | O sistema deve permitir normalização de texto | Média |
| RF-11 | O sistema deve permitir tratamento de outliers | Média |
| RF-12 | O sistema deve treinar modelos de classificação | Alta |
| RF-13 | O sistema deve treinar modelos de regressão | Alta |
| RF-14 | O sistema deve exibir métricas de avaliação dos modelos | Alta |
| RF-15 | O sistema deve exportar base tratada e relatórios | Alta |
| RF-16 | O sistema deve ter autenticação e isolamento por usuário | Alta |
| RF-17 | O sistema deve manter histórico de execuções por usuário | Média |
| RF-18 | O sistema deve permitir salvar e reaplicar pipeline de limpeza | Média |

---

## 9. Requisitos Não Funcionais

| ID | Requisito | Descrição |
|----|-----------|-----------|
| RNF-01 | **Desempenho** | Profiling de base de 1 GB em até 2 minutos (hardware de referência) |
| RNF-02 | **Escalabilidade** | Processamento em background com filas; suporte a execuções concorrentes |
| RNF-03 | **Segurança** | Criptografia TLS em trânsito e AES-256 em repouso; credenciais de banco armazenadas em cofre |
| RNF-04 | **Privacidade** | Isolamento de dados por tenant; conformidade com LGPD (consentimento, exclusão de dados) |
| RNF-05 | **Disponibilidade** | SLA de 99,5% para o painel web |
| RNF-06 | **Usabilidade** | Fluxo principal (importar → diagnosticar → limpar → exportar) completável sem documentação |
| RNF-07 | **Compatibilidade** | Navegadores modernos (Chrome, Edge, Firefox, Safari) |
| RNF-08 | **Auditabilidade** | Log de todas as execuções e transformações aplicadas |
| RNF-09 | **Portabilidade** | API interna desacoplada da interface para futuro uso via API pública |

---

## 10. Arquitetura e Stack Sugerida

```
[Frontend SPA]  →  [API REST/GraphQL]  →  [Fila de Jobs]  →  [Workers de Processamento]
      |                    |                                          |
   React/Next         FastAPI/Django                             Pandas, Polars,
                      (autenticação,                              Scikit-learn,
                       planos, CRUD)                              SQLAlchemy
      |                    |                                          |
      +-------- [Armazenamento de objetos (S3/MinIO)] ←---------------+
                      [Banco de dados da aplicação (PostgreSQL)]
                      [Cache/Resultados (Redis)]
```

| Camada | Sugestão | Justificativa |
|--------|----------|---------------|
| Frontend | React + Next.js (ou Vue) | SPA rápida, ecossistema rico de gráficos (Recharts, ECharts) |
| Backend/API | Python + FastAPI (ou Django) | Mesma linguagem do ecossistema de dados; async nativo |
| Processamento | Pandas/Polars + Scikit-learn | Bibliotecas maduras para profiling, limpeza e ML |
| Fila de jobs | Celery + Redis (ou RQ) | Execuções longas em background com retry |
| Banco da aplicação | PostgreSQL | Metadados, usuários, histórico, planos |
| Armazenamento de arquivos | S3 / MinIO | Bases enviadas, resultados e modelos serializados |
| Conectividade a bancos | SQLAlchemy + drivers | Suporte amplo a PostgreSQL, MySQL, SQLite, etc. |

---

## 11. Modelo de Negócio (SaaS)

### 11.1 Planos sugeridos

| Plano | Público | Recursos | Faixa de preço sugerida |
|-------|---------|----------|-------------------------|
| **Free** | Avaliação | 3 bases/mês, até 10 MB cada, profiling e limpeza básicos | R$ 0 |
| **Pro** | Analistas individuais | Bases ilimitadas até 1 GB, ML supervisionado, relatórios | R$ 49–99/mês |
| **Team** | Times pequenos | Workspace compartilhado, conexão com bancos, pipelines reutilizáveis | R$ 199–399/mês |
| **Enterprise** | Empresas | Volume sob demanda, SSO, API, LGPD/DPA, suporte dedicado | Sob consulta |

### 11.2 Fontes de receita
- Assinaturas recorrentes (principal).
- Add-ons: volume extra de armazenamento/processamento.
- Serviços profissionais: implantação, treinamento, pipelines customizados.

---

## 12. Roadmap

| Fase | Entrega | Prazo estimado |
|------|---------|----------------|
| **Fase 0 — Fundação** | Setup do projeto, autenticação, workspace, plano Free | 2–3 semanas |
| **Fase 1 — MVP** | Upload de arquivos, profiling completo, detecção de duplicados/nulos/outliers | 4–6 semanas |
| **Fase 2 — Limpeza** | Transformações com preview, exportação da base tratada, relatório de qualidade | 4–6 semanas |
| **Fase 3 — ML Supervisionado** | Pipeline de classificação e regressão com métricas e exportação de modelo | 4–6 semanas |
| **Fase 4 — Conexão a bancos** | PostgreSQL/MySQL, execuções em background, planos pagos | 4 semanas |
| **Fase 5 — v2** | ML não supervisionado, API pública, integrações cloud (BigQuery, Snowflake) | Contínuo |

> **Detalhamento completo de cada fase** (objetivos, entregáveis, user stories com critérios de aceite, specs técnicas e critérios de saída): ver [Roadmap de Desenvolvimento](roadmap.md).

---

## 13. Métricas de Sucesso (KPIs)

| KPI | Meta inicial |
|-----|--------------|
| Tempo médio de profiling (base de 100 MB) | < 30 s |
| % de problemas de qualidade detectados automaticamente | ≥ 90% |
| Tempo do usuário para concluir o fluxo completo (importar → limpar → exportar) | < 10 min |
| Conversão Free → Pro | ≥ 5% |
| Churn mensal | < 5% |
| NPS | ≥ 40 |
| Tempo médio de treino de ML (base de 100 mil linhas) | < 5 min |

---

## 14. Riscos e Mitigações

| Risco | Impacto | Mitigação |
|-------|---------|-----------|
| Bases grandes degradarem a experiência | Alto | Processamento em background, amostragem para preview, uso de Polars/Dask para escala |
| Dados sensíveis dos clientes | Crítico | Criptografia, isolamento por tenant, LGPD, opção de processamento regional |
| Complexidade de conexão com bancos heterogêneos | Médio | Começar com PostgreSQL/MySQL; arquitetura de conectores plugável |
| Qualidade insuficiente dos modelos automáticos | Médio | Expor métricas e limitações; permitir ajuste manual; educar o usuário |
| Concorrência de ferramentas estabelecidas | Médio | Foco em simplicidade, preço acessível e fluxo guiado |

---

## 15. Glossário

| Termo | Definição |
|-------|-----------|
| **Profiling** | Análise automática da estrutura e conteúdo da base (tipos, contagens, distribuições) |
| **Qualidade de dados** | Grau em que os dados atendem requisitos de integridade, unicidade, completude e consistência |
| **Duplicado** | Registro idêntico ou parcialmente idêntico a outro na base |
| **Valor vazio (nulo)** | Campo ausente ou sem valor preenchido |
| **Outlier** | Valor atípico que se distancia da distribuição dos demais |
| **Limpeza de dados** | Processo de corrigir, padronizar ou remover dados incorretos/inconsistentes |
| **Aprendizado supervisionado** | Modelos treinados com exemplos rotulados (entrada → saída conhecida) |
| **Tenant** | Cliente/usuário com ambiente isolado na plataforma |
| **Pipeline** | Sequência encadeada de etapas de processamento |

---

## 16. Próximos Passos

1. Validar este documento com os envolvidos e definir o **nome oficial** do produto.
2. Detalhar os **casos de uso** prioritários (documento de requisitos).
3. Definir o **MVP mínimo viável** da Fase 1 (escopo fechado de telas e endpoints).
4. Escolher a stack final e iniciar o **protótipo de navegação**.
5. Estruturar o repositório e o **plano de testes**.
