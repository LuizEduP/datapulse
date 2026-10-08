# Spec 0056 — Persistência e Listagem de Datasets

| Item | Descrição |
|------|-----------|
| **ID** | Spec 0056 |
| **Fase** | Adiantada (pré-requisito da Fase 1 / Spec 0011) |
| **Prioridade** | P0 |
| **Status** | ✅ Aplicada |
| **Data** | 04/10/2026 |
| **Roteiro de origem** | [Roadmap de Desenvolvimento](../roadmap.md) — evolução do MVP local (ver seção 12) |

---

## 1. Objetivo

Antes desta Spec o upload era **stateless**: a análise era calculada e o arquivo descartado, impossibilitando voltar a uma base, exportá-la ou trabalhar com múltiplas bases. Agora:

- `POST /datasets` **persiste** o CSV/XLSX enviado (metadados + conteúdo) e devolve a análise completa.
- `POST /datasets/iris` persiste a base demo (reutilizando a existente) para que ela também entre na listagem.
- `GET /datasets` lista as bases salvas; `GET /datasets/{id}/analysis` repete a análise a partir do arquivo salvo.
- `DELETE /datasets/{id}` remove a base (e seus presets de exportação).
- O dashboard ganha a seção **"Suas bases"** para trocar entre bases e removê-las.

---

## 2. Decisões Técnicas

| Decisão | Escolha | Justificativa |
|---------|---------|---------------|
| Onde guardar o arquivo | Coluna `content` (`LargeBinary`) no SQLite | Local/SQLite: mantém tudo transacional e os testes isolados (banco em memória). Em produção pode migrar para object storage sem mudar a API |
| Resumo no upload | `row_count`, `column_count`, `column_names` (JSON) salvos junto | Listagem da UI sem reler/reprocessar o arquivo a cada `GET` |
| Releitura sob demanda | `GET /{id}/analysis` relê o arquivo com `read_table` | Garante que análise e exportação partam sempre do mesmo parse (limite de 10 MB mantido) |
| Base demo | `POST /datasets/iris` cria **ou reutiliza** o dataset `iris.csv` | Evita duplicar a base a cada clique no botão demo e permite exportá-la |
| Leitura compartilhada | `app/core/files.py` (`read_table`) usado por `/analysis/upload` e `/datasets` | Uma única fonte de verdade para extensões, limite de 10 MB e mensagens de erro amigáveis (Spec 0007 preservada) |
| Rotas abertas | Sem JWT nas rotas de `/datasets` | Mesma decisão do MVP de análise (Spec 0007); isolamento por usuário vem na Spec 0006+ |
| Migração | Alembic `0004_datasets_e_export_presets` | Cria `datasets` e `export_presets` (esta última é da Spec 0057) |

---

## 3. Estrutura Criada/Alterada

```
backend/
├── alembic/versions/
│   └── 0004_datasets_e_export_presets.py   # migração: datasets + export_presets
├── tests/
│   └── test_datasets.py                    # testes das Specs 0056/0057
└── app/
    ├── core/
    │   ├── files.py                        # leitura CSV/XLSX compartilhada (novo)
    │   └── query.py                        # filtros/colunas/exportação (novo, Spec 0057)
    ├── models/
    │   ├── dataset.py                      # Dataset + ExportPreset (novo)
    │   └── __init__.py                     # registra os novos modelos
    ├── routers/
    │   ├── datasets.py                     # rotas novas (novo)
    │   └── analysis.py                     # refatorado p/ usar core/files
    └── schemas/
        └── dataset.py                      # schemas Pydantic (novo)

frontend/src/
├── components/
│   └── ExportModal.tsx                     # modal de exportação (novo, Spec 0057)
├── lib/
│   └── datasets.ts                         # tipos do módulo /datasets (novo)
├── pages/
│   └── DashboardPage.tsx                   # + lista de bases, upload persistido
└── index.css                               # + estilos de lista e modal
```

---

## 4. API

### `POST /datasets` (multipart: `file`)

**Response `201 Created`:**

```json
{
  "dataset": {
    "id": 3,
    "filename": "vendas.xlsx",
    "format": "xlsx",
    "source": "upload",
    "row_count": 1200,
    "column_count": 8,
    "column_names": ["data", "produto", "valor"],
    "created_at": "2026-10-04T21:10:00"
  },
  "analysis": { "...": "payload DatasetAnalysis da Spec 0007" }
}
```

**Erros:** `400` formato inválido/planilha ilegível (mensagem amigável), `413` acima de 10 MB.

### Demais rotas

| Rota | Método | Devolve |
|------|--------|---------|
| `/datasets/iris` | POST | `201` com `DatasetCreated` (reutiliza se já existir) |
| `/datasets` | GET | `200` lista `DatasetOut` (mais recentes primeiro) |
| `/datasets/{id}` | GET | `200` metadados / `404` |
| `/datasets/{id}/analysis` | GET | `200` `DatasetAnalysis` / `404` |
| `/datasets/{id}` | DELETE | `204` (remove presets associados) |

---

## 5. Critérios de Aceite

- [x] Upload persiste o arquivo e devolve metadados + análise num único payload.
- [x] Listagem mostra as bases com dimensões e data, sem reler os arquivos.
- [x] É possível reabrir qualquer base salva e ver a mesma análise do upload.
- [x] A base Iris demo é persistida uma única vez e reutilizada.
- [x] Remover uma base remove também seus presets de exportação.
- [x] Formatos/limites/erros idênticos à Spec 0007 (`core/files.py` compartilhado).
- [x] Migração Alembic `0004` aplicada no `dev.db`.
- [x] Testes automatizados passando (novos + existentes).

---

## 6. Testes

```bash
cd backend
pytest tests/ -v
```

- 48 testes no total; os da Specs 0056/0057 estão em `tests/test_datasets.py`.

---

## 7. Próximos Passos

- **Spec 0011 (completa):** versionamento de uploads, dicionário de dados e histórico de análises por base.
- **Isolamento por usuário (Spec 0006+):** cada `Dataset` ganha `user_id` e as rotas passam a exigir JWT.
