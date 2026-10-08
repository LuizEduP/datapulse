# Spec 0057 — Exportação Customizada de Planilhas

| Item | Descrição |
|------|-----------|
| **ID** | Spec 0057 |
| **Fase** | Adiantada (evolução da Spec 0032 — exportação de relatórios) |
| **Prioridade** | P0 |
| **Status** | ✅ Aplicada |
| **Data** | 04/10/2026 |
| **Roteiro de origem** | [Roadmap de Desenvolvimento](../roadmap.md) — evolução do MVP local (ver seção 12) |

---

## 1. Objetivo

Permitir que o usuário **monte o download da planilha do jeito que precisa**:

- **Seleção de colunas** (checkboxes, tudo selecionado por padrão).
- **Filtros** combináveis (E lógico) com operadores adequados ao tipo da coluna.
- **Formato** CSV (com BOM, abre direto no Excel) ou XLSX.
- **Pré-visualização** com os mesmos filtros — o usuário vê exatamente o que vai baixar.
- **Presets**: salvar/carregar/excluir a configuração (colunas + filtros + formato) por base.

---

## 2. Decisões Técnicas

| Decisão | Escolha | Justificativa |
|---------|---------|---------------|
| Consulta e exportação compartilham código | `app/core/query.py` (`apply_filters` + `select_columns` + `build_export`) | O preview (`/query`) e o download (`/export`) aplicam exatamente a mesma lógica; o que o usuário vê é o que ele baixa |
| Operadores | `eq`, `ne`, `contains`, `gt`, `gte`, `lt`, `lte`, `between`, `is_null`, `not_null` | Cobrem os casos reais de filtragem; o conjunto oferecido na UI varia por tipo da coluna (número/texto/data/booleano) |
| Semântica de nulos | `ne` exclui nulos (como SQL); `is_null`/`not_null` explícitos | Evita surpresa: "diferente de X" não retorna linhas vazias |
| Comparação numérica | `pd.to_numeric(errors="coerce")` + coerção do valor do filtro | Filtro numérico com valor não numérico retorna `400` com mensagem amigável, nunca casa por acaso |
| CSV com BOM | `to_csv(...).encode("utf-8-sig")` | Excel brasileiro abre acentos sem configuração |
| Preview | até 50 linhas + `total_rows` + `truncated` | Responsivo em bases de 10 MB; a exportação sempre inclui **todas** as linhas |
| Presets | Tabela `export_presets` (JSON de colunas/filtros) por dataset | Recarregar a modal em um clique; validação Pydantic reusada ao salvar/carregar |
| Filtros inválidos | `QueryError` → `400` com a mensagem (`Coluna 'x' não existe nesta base.`) | Mensagens amigáveis consistentes com o restante da API |

---

## 3. Estrutura Criada/Alterada

```
backend/
├── alembic/versions/
│   └── 0004_datasets_e_export_presets.py   # export_presets (junto com datasets)
├── tests/
│   └── test_datasets.py                    # TestConsulta, TestExportacao, TestPresets
└── app/
    ├── core/query.py                       # filtros + seleção + build_export (novo)
    ├── models/dataset.py                   # + ExportPreset
    ├── routers/datasets.py                 # /query, /export, /presets
    └── schemas/dataset.py                  # DatasetFilter, requests/responses

frontend/src/
├── components/ExportModal.tsx              # modal completa (novo)
├── lib/datasets.ts                         # OP_LABELS, opsForKind, tipos
├── pages/DashboardPage.tsx                 # botão "Exportar"
└── index.css                               # estilos da modal
```

---

## 4. API

### `POST /datasets/{id}/query`

**Request:**

```json
{
  "columns": ["sepal_length", "species"],
  "filters": [{ "column": "species", "op": "eq", "value": "setosa" }]
}
```

**Response `200`:** `{ "columns": [...], "rows": [...até 50...], "total_rows": 50, "truncated": false }`

### `POST /datasets/{id}/export`

Mesmo payload de `query` + `"format": "csv" | "xlsx"`.

**Response `200`:** binário do arquivo com headers `Content-Disposition: attachment; filename="iris-export.csv"` e `X-Row-Count`.

**Erros:** `400` (coluna inexistente, valor inválido, formato desconhecido), `404` (dataset).

### Presets

| Rota | Método | Devolve |
|------|--------|---------|
| `/datasets/{id}/presets` | GET | `200` lista de presets |
| `/datasets/{id}/presets` | POST | `201` preset criado (`name`, `columns?`, `filters`, `format`) |
| `/datasets/{id}/presets/{presetId}` | DELETE | `204` / `404` se não pertencer ao dataset |

---

## 5. Critérios de Aceite

- [x] Usuário escolhe colunas e a exportação contém somente essas colunas, na ordem pedida.
- [x] Filtros combinados (E) reduzem as linhas do preview e do arquivo de forma idêntica.
- [x] Operadores oferecidos respeitam o tipo da coluna (numérico vs. texto).
- [x] Preview mostra o total de linhas filtradas e avisa quando truncado.
- [x] CSV sai com BOM (`utf-8-sig`); XLSX é válido (reaberto via `openpyxl` nos testes).
- [x] Presets são salvos, listados, recarregados e removidos.
- [x] Coluna inexistente/filtro inválido retorna `400` com mensagem amigável.
- [x] Testes automatizados passando.

---

## 6. Testes

```bash
cd backend
pytest tests/test_datasets.py -v
```

- `TestConsulta` — amostra, filtros, colunas, erros.
- `TestExportacao` — CSV com filtro/colunas, XLSX válido, coluna inexistente.
- `TestPresets` — CRUD completo e isolamento entre datasets.

---

## 7. Próximos Passos

- **Spec 0032 (completa):** exportação dos relatórios de qualidade (JSON/HTML) via worker — o mesmo formato `export` pode ser reaproveitado.
- **Filtros na UI de análise:** promover o construtor de filtros da modal para a tabela de pré-visualização do dashboard, reutilizando `POST /datasets/{id}/query`.
- **Operadores avançados:** `not contains`, `starts_with`, `in` (lista de valores) e filtros por data (`last_7_days`).
