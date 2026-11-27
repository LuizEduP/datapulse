import { useEffect, useMemo, useState } from "react";
import { ColumnProfile } from "../lib/analysis";
import { apiFetch } from "../lib/api";
import {
  DatasetFilter,
  DatasetOut,
  DatasetQueryResponse,
  ExportFormat,
  ExportPresetOut,
  FilterOp,
  NULLARY_OPS,
  OP_LABELS,
  opsForKind,
} from "../lib/datasets";
import { plural } from "../lib/format";

/** Rascunho de filtro com valores sempre como string (inputs da UI). */
type FilterDraft = {
  column: string;
  op: FilterOp;
  value: string;
  minValue: string;
  maxValue: string;
};

type Props = {
  dataset: DatasetOut;
  profiles: ColumnProfile[];
  onClose: () => void;
};

const PREVIEW_DEBOUNCE_MS = 400;

/** Cria um rascunho de filtro para a coluna usando o operador padrão do tipo dela. */
function newDraft(column: string, kindOps: FilterOp[]): FilterDraft {
  return { column, op: kindOps[0], value: "", minValue: "", maxValue: "" };
}

/**
 * Modal de exportação customizada (Spec 0057): escolha de colunas, filtros
 * combináveis (com operadores por tipo de coluna), pré-visualização ao vivo da
 * query (com debounce), presets salvos no backend e download em CSV/XLSX.
 * Tudo passa pelas rotas /datasets/{id}/query, /presets e /export.
 */
export default function ExportModal({ dataset, profiles, onClose }: Props) {
  const kindByColumn = useMemo(() => {
    const map = new Map<string, ColumnProfile>();
    profiles.forEach((profile) => map.set(profile.name, profile));
    return map;
  }, [profiles]);

  const [selectedColumns, setSelectedColumns] = useState<string[]>(
    dataset.column_names,
  );
  const [drafts, setDrafts] = useState<FilterDraft[]>([]);
  const [format, setFormat] = useState<ExportFormat>("csv");

  const [preview, setPreview] = useState<DatasetQueryResponse | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);

  const [presets, setPresets] = useState<ExportPresetOut[]>([]);
  const [presetName, setPresetName] = useState("");
  const [presetError, setPresetError] = useState<string | null>(null);

  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  /** Lista os operadores válidos para uma coluna a partir do tipo (`kind`) dela. */
  function opsFor(column: string): FilterOp[] {
    return opsForKind(kindByColumn.get(column)?.kind ?? "text");
  }

  /** Converte os rascunhos da UI no payload de filtros da API. */
  function buildFilters(): { filters: DatasetFilter[]; error: string | null } {
    const filters: DatasetFilter[] = [];
    for (const draft of drafts) {
      if (NULLARY_OPS.includes(draft.op)) {
        filters.push({ column: draft.column, op: draft.op });
        continue;
      }
      if (draft.op === "between") {
        const minValue = Number(draft.minValue);
        const maxValue = Number(draft.maxValue);
        if (
          draft.minValue.trim() === "" ||
          draft.maxValue.trim() === "" ||
          Number.isNaN(minValue) ||
          Number.isNaN(maxValue)
        ) {
          return { filters: [], error: `Filtro "entre" em "${draft.column}" precisa de dois números.` };
        }
        filters.push({ column: draft.column, op: "between", min_value: minValue, max_value: maxValue });
        continue;
      }
      if (draft.value.trim() === "") {
        return { filters: [], error: `O filtro de "${draft.column}" precisa de um valor.` };
      }
      const isNumericOp = ["gt", "gte", "lt", "lte"].includes(draft.op);
      const isNumericColumn = kindByColumn.get(draft.column)?.kind === "number";
      if (isNumericOp || (isNumericColumn && draft.op !== "contains")) {
        const number = Number(draft.value);
        if (Number.isNaN(number)) {
          return { filters: [], error: `O filtro de "${draft.column}" precisa de um número.` };
        }
        filters.push({ column: draft.column, op: draft.op, value: number });
        continue;
      }
      filters.push({ column: draft.column, op: draft.op, value: draft.value });
    }
    return { filters, error: null };
  }

  // Pré-visualização com debounce: usa exatamente os filtros/colunas do export.
  useEffect(() => {
    const built = buildFilters();
    if (built.error) {
      setPreview(null);
      setPreviewError(built.error);
      return;
    }
    if (selectedColumns.length === 0) {
      setPreview(null);
      setPreviewError("Selecione ao menos uma coluna.");
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(() => {
      apiFetch(`/datasets/${dataset.id}/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ columns: selectedColumns, filters: built.filters }),
        signal: controller.signal,
      })
        .then(async (response) => {
          const data = await response.json();
          if (!response.ok) {
            setPreview(null);
            setPreviewError(
              typeof data.detail === "string" ? data.detail : "Não foi possível consultar a base.",
            );
            return;
          }
          setPreview(data as DatasetQueryResponse);
          setPreviewError(null);
        })
        .catch(() => {
          // Requisição cancelada por uma mudança posterior não vira erro.
        });
    }, PREVIEW_DEBOUNCE_MS);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedColumns, drafts, dataset.id]);

  useEffect(() => {
    apiFetch(`/datasets/${dataset.id}/presets`)
      .then((response) => (response.ok ? response.json() : []))
      .then((data) => setPresets(data as ExportPresetOut[]))
      .catch(() => setPresets([]));
  }, [dataset.id]);

  /** Marca/desmarca uma coluna, preservando a ordem original do dataset. */
  function toggleColumn(name: string) {
    setSelectedColumns((current) =>
      current.includes(name)
        ? current.filter((item) => item !== name)
        : dataset.column_names.filter(
            (item) => current.includes(item) || item === name,
          ),
    );
  }

  /** Atualiza parcialmente um rascunho de filtro (coluna, operador ou valores). */
  function updateDraft(index: number, patch: Partial<FilterDraft>) {
    setDrafts((current) =>
      current.map((draft, i) => (i === index ? { ...draft, ...patch } : draft)),
    );
  }

  /** Adiciona um filtro vazio apontando para a primeira coluna do dataset. */
  function addFilter() {
    const column = dataset.column_names[0];
    if (!column) return;
    setDrafts((current) => [...current, newDraft(column, opsFor(column))]);
  }

  /** Troca a coluna de um filtro; se o operador atual não existir no novo tipo, volta ao padrão. */
  function changeFilterColumn(index: number, column: string) {
    const ops = opsFor(column);
    setDrafts((current) =>
      current.map((draft, i) =>
        i === index
          ? {
              ...draft,
              column,
              op: ops.includes(draft.op) ? draft.op : ops[0],
              value: "",
            }
          : draft,
      ),
    );
  }

  /** Salva a combinação atual (nome + colunas + filtros + formato) como preset no backend. */
  async function savePreset() {
    const name = presetName.trim();
    if (name === "") {
      setPresetError("Dê um nome para o preset antes de salvar.");
      return;
    }
    const built = buildFilters();
    if (built.error) {
      setPresetError(built.error);
      return;
    }
    try {
      const response = await apiFetch(`/datasets/${dataset.id}/presets`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          columns: selectedColumns.length === dataset.column_names.length ? null : selectedColumns,
          filters: built.filters,
          format,
        }),
      });
      if (!response.ok) throw new Error();
      const preset = (await response.json()) as ExportPresetOut;
      setPresets((current) => [preset, ...current]);
      setPresetName("");
      setPresetError(null);
    } catch {
      setPresetError("Não foi possível salvar o preset.");
    }
  }

  /** Aplica um preset salvo à UI: restaura colunas, filtros e formato. */
  function loadPreset(preset: ExportPresetOut) {
    setSelectedColumns(preset.columns ?? dataset.column_names);
    setDrafts(
      preset.filters.map((filter) => ({
        column: filter.column,
        op: filter.op,
        value: filter.value === null || filter.value === undefined ? "" : String(filter.value),
        minValue: filter.min_value === null || filter.min_value === undefined ? "" : String(filter.min_value),
        maxValue: filter.max_value === null || filter.max_value === undefined ? "" : String(filter.max_value),
      })),
    );
    if (preset.format === "csv" || preset.format === "xlsx") setFormat(preset.format);
    setPresetError(null);
  }

  /** Remove um preset salvo no backend e da lista exibida. */
  async function removePreset(preset: ExportPresetOut) {
    try {
      const response = await apiFetch(
        `/datasets/${dataset.id}/presets/${preset.id}`,
        { method: "DELETE" },
      );
      if (!response.ok) throw new Error();
      setPresets((current) => current.filter((item) => item.id !== preset.id));
    } catch {
      setPresetError("Não foi possível remover o preset.");
    }
  }

  /**
   * Gera o arquivo no backend (POST /export com colunas, filtros e formato) e
   * dispara o download no navegador a partir do blob retornado, usando o nome
   * de arquivo definido pelo `content-disposition`.
   */
  async function handleExport() {
    const built = buildFilters();
    if (built.error) {
      setExportError(built.error);
      return;
    }
    if (selectedColumns.length === 0) {
      setExportError("Selecione ao menos uma coluna.");
      return;
    }
    setExporting(true);
    setExportError(null);
    try {
      const response = await apiFetch(`/datasets/${dataset.id}/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          columns: selectedColumns,
          filters: built.filters,
          format,
        }),
      });
      if (!response.ok) {
        const data = await response.json();
        throw new Error(
          typeof data.detail === "string" ? data.detail : "Não foi possível gerar o arquivo.",
        );
      }
      const blob = await response.blob();
      const disposition = response.headers.get("content-disposition") ?? "";
      const match = disposition.match(/filename="([^"]+)"/);
      const filename = match?.[1] ?? `${dataset.filename}.${format}`;
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      setExportError(
        error instanceof Error ? error.message : "Não foi possível gerar o arquivo.",
      );
    } finally {
      setExporting(false);
    }
  }

  const allSelected = selectedColumns.length === dataset.column_names.length;

  return (
    <div className="modal-overlay" role="presentation" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={`Exportar ${dataset.filename}`}
        onClick={(event) => event.stopPropagation()}
      >
        <header className="modal-header">
          <div>
            <h3>Exportar planilha</h3>
            <p className="status">
              {dataset.filename} · {plural(dataset.row_count, "linha", "linhas")} ·{" "}
              {plural(dataset.column_count, "coluna", "colunas")}
            </p>
          </div>
          <button className="secondary" type="button" onClick={onClose}>
            Fechar
          </button>
        </header>

        <section className="modal-section">
          <h4>Colunas</h4>
          <div className="column-checks">
            <label className="column-check">
              <input
                type="checkbox"
                checked={allSelected}
                onChange={() => setSelectedColumns(dataset.column_names)}
              />
              Todas
            </label>
            {dataset.column_names.map((name) => (
              <label className="column-check" key={name}>
                <input
                  type="checkbox"
                  checked={selectedColumns.includes(name)}
                  onChange={() => toggleColumn(name)}
                />
                {name}
              </label>
            ))}
          </div>
        </section>

        <section className="modal-section">
          <h4>Filtros</h4>
          {drafts.length === 0 && (
            <p className="status">Sem filtros: a exportação sai completa.</p>
          )}
          {drafts.map((draft, index) => {
            const ops = opsFor(draft.column);
            const needsValue = !NULLARY_OPS.includes(draft.op);
            return (
              <div className="filter-row" key={`filter-${index}`}>
                <select
                  aria-label="Coluna do filtro"
                  value={draft.column}
                  onChange={(event) => changeFilterColumn(index, event.target.value)}
                >
                  {dataset.column_names.map((name) => (
                    <option key={name} value={name}>
                      {name}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Operador do filtro"
                  value={draft.op}
                  onChange={(event) =>
                    updateDraft(index, { op: event.target.value as FilterOp })
                  }
                >
                  {ops.map((op) => (
                    <option key={op} value={op}>
                      {OP_LABELS[op]}
                    </option>
                  ))}
                </select>
                {draft.op === "between" ? (
                  <>
                    <input
                      type="number"
                      placeholder="mínimo"
                      aria-label="Valor mínimo"
                      value={draft.minValue}
                      onChange={(event) =>
                        updateDraft(index, { minValue: event.target.value })
                      }
                    />
                    <input
                      type="number"
                      placeholder="máximo"
                      aria-label="Valor máximo"
                      value={draft.maxValue}
                      onChange={(event) =>
                        updateDraft(index, { maxValue: event.target.value })
                      }
                    />
                  </>
                ) : (
                  needsValue &&
                  (kindByColumn.get(draft.column)?.kind === "boolean" ? (
                    <select
                      aria-label="Valor do filtro"
                      value={draft.value}
                      onChange={(event) =>
                        updateDraft(index, { value: event.target.value })
                      }
                    >
                      <option value="">escolha</option>
                      <option value="true">Verdadeiro</option>
                      <option value="false">Falso</option>
                    </select>
                  ) : (
                    <input
                      type={
                        kindByColumn.get(draft.column)?.kind === "number"
                          ? "number"
                          : "text"
                      }
                      placeholder="valor"
                      aria-label="Valor do filtro"
                      value={draft.value}
                      onChange={(event) =>
                        updateDraft(index, { value: event.target.value })
                      }
                    />
                  ))
                )}
                <button
                  className="secondary"
                  type="button"
                  aria-label="Remover filtro"
                  onClick={() =>
                    setDrafts((current) => current.filter((_, i) => i !== index))
                  }
                >
                  Remover
                </button>
              </div>
            );
          })}
          <button className="secondary" type="button" onClick={addFilter}>
            + Adicionar filtro
          </button>
        </section>

        <section className="modal-section">
          <h4>
            Pré-visualização{" "}
            {preview && (
              <span className="badge">{plural(preview.total_rows, "linha", "linhas")}</span>
            )}
          </h4>
          {previewError && (
            <p className="api-error" role="alert">
              {previewError}
            </p>
          )}
          {!previewError && !preview && <p className="status">Carregando pré-visualização...</p>}
          {preview && (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    {preview.columns.map((name) => (
                      <th key={name}>{name}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {preview.rows.length === 0 && (
                    <tr>
                      <td colSpan={preview.columns.length}>
                        Nenhuma linha corresponde aos filtros.
                      </td>
                    </tr>
                  )}
                  {preview.rows.map((row, index) => (
                    <tr key={index}>
                      {preview.columns.map((name) => (
                        <td key={name}>
                          {row[name] === null || row[name] === undefined
                            ? "—"
                            : String(row[name])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {preview?.truncated && (
            <p className="chart-caption">
              Mostrando as primeiras {preview.rows.length} de{" "}
              {preview.total_rows.toLocaleString("pt-BR")} linhas;
              a exportação inclui todas.
            </p>
          )}
        </section>

        <section className="modal-section">
          <h4>Presets salvos</h4>
          {presetError && (
            <p className="api-error" role="alert">
              {presetError}
            </p>
          )}
          {presets.length === 0 ? (
            <p className="status">Nenhum preset salvo para esta base.</p>
          ) : (
            <ul className="preset-list">
              {presets.map((preset) => (
                <li key={preset.id}>
                  <span title={preset.name}>{preset.name}</span>
                  <span className="badge">{preset.format}</span>
                  <button className="secondary" type="button" onClick={() => loadPreset(preset)}>
                    Carregar
                  </button>
                  <button
                    className="secondary"
                    type="button"
                    onClick={() => void removePreset(preset)}
                  >
                    Excluir
                  </button>
                </li>
              ))}
            </ul>
          )}
          <div className="preset-save">
            <input
              type="text"
              placeholder="Nome do preset (ex.: SP sem idade)"
              maxLength={100}
              value={presetName}
              onChange={(event) => setPresetName(event.target.value)}
            />
            <button className="secondary" type="button" onClick={() => void savePreset()}>
              Salvar preset
            </button>
          </div>
        </section>

        <footer className="modal-footer">
          <label className="format-select">
            Formato
            <select
              value={format}
              onChange={(event) => setFormat(event.target.value as ExportFormat)}
            >
              <option value="csv">CSV</option>
              <option value="xlsx">Excel (XLSX)</option>
            </select>
          </label>
          <button
            className="primary"
            type="button"
            onClick={() => void handleExport()}
            disabled={exporting}
          >
            {exporting ? "Gerando..." : "Baixar planilha"}
          </button>
        </footer>
        {exportError && (
          <p className="api-error" role="alert">
            {exportError}
          </p>
        )}
      </div>
    </div>
  );
}

