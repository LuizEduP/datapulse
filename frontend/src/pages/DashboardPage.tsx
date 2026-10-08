import { FormEvent, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import ExportModal from "../components/ExportModal";
import { clearSession, getSessionUser } from "../lib/auth";
import { ColumnProfile, DatasetAnalysis, KIND_LABELS } from "../lib/analysis";
import { DatasetCreated, DatasetOut } from "../lib/datasets";

const ALLOWED_EXTENSIONS = [".csv", ".xlsx"];
const FORMAT_ERROR = "Formato não suportado. Envie um arquivo .csv ou .xlsx.";

/** Formata números decimais de forma curta para a UI. */
function formatNumber(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return Number.isInteger(value) ? String(value) : value.toFixed(digits);
}

/** Formata a data de criação de um dataset para a listagem. */
function formatDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** Cartão de resumo numérico exibido na grade de topo (linhas, colunas, ausentes…). */
function SummaryCard({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="summary-card">
      <span className="summary-value">{value}</span>
      <span className="summary-label">{label}</span>
      {hint && <span className="summary-hint">{hint}</span>}
    </div>
  );
}

/** Formata um limite de faixa do histograma de forma curta (ex.: 18 · 4,3 · 0,031). */
function formatEdge(value: number): string {
  if (Number.isInteger(value)) return String(value);
  const abs = Math.abs(value);
  const digits = abs >= 10 ? 1 : abs >= 1 ? 2 : 4;
  const text = value
    .toFixed(digits)
    .replace(/0+$/, "")
    .replace(/\.$/, "");
  return text.replace(".", ",");
}

/**
 * Gráfico de distribuição (histograma) de uma coluna numérica contínua (Spec 0007).
 * As faixas vêm prontas do backend (`build_histogram` com larguras redondas);
 * aqui renderiza: eixo de ocorrências, barras com altura proporcional à contagem,
 * faixa de valores sob cada barra (intervalo completo quando couber no rótulo,
 * senão só o valor inicial), tooltip com contagem/percentual e legenda com
 * média, mediana, desvio e nº de valores não nulos.
 */
function Histogram({ profile }: { profile: ColumnProfile }) {
  const bins = profile.histogram ?? [];
  if (bins.length === 0) return null;

  const maxCount = Math.max(...bins.map((bin) => bin.count), 1);
  const totalCount = bins.reduce((sum, bin) => sum + bin.count, 0) || 1;
  const first = bins[0];
  const last = bins[bins.length - 1];
  // Mostra o intervalo completo em cada barra quando ele couber no rótulo;
  // para números longos (ex.: 2000–3000) fica só o valor inicial de cada faixa.
  const showRanges =
    Math.max(
      ...bins.map(
        (bin) => formatEdge(bin.start).length + 1 + formatEdge(bin.end).length,
      ),
    ) <= 7;

  return (
    <div className="histogram-block">
      <div className="histogram-axis">
        <span>↑ ocorrências (nº de linhas na faixa)</span>
        <span>máx. {maxCount}</span>
      </div>
      <div
        className="histogram"
        role="img"
        aria-label={`Distribuição de ${profile.name}: faixas de ${formatEdge(first.start)} a ${formatEdge(last.end)} com contagem de linhas`}
      >
        {bins.map((bin, index) => {
          const pct = (bin.count / totalCount) * 100;
          return (
            <div key={index} className="histogram-col">
              <div className="histogram-bar-area">
                <div
                  className="histogram-bar"
                  style={{ height: `${(bin.count / maxCount) * 100}%` }}
                  title={`${profile.name}: ${bin.count} linhas (${pct.toFixed(1)}%) com valor entre ${formatEdge(bin.start)} e ${formatEdge(bin.end)}`}
                />
              </div>
              <span className="histogram-count">{bin.count}</span>
              <span
                className="histogram-range"
                title={`${profile.name}: de ${formatEdge(bin.start)} a ${formatEdge(bin.end)}`}
              >
                {showRanges
                  ? `${formatEdge(bin.start)}–${formatEdge(bin.end)}`
                  : formatEdge(bin.start)}
              </span>
            </div>
          );
        })}
      </div>
      <div className="histogram-axis">
        <span>
          → valores de <strong>{profile.name}</strong>
        </span>
        <span>
          {formatEdge(first.start)} – {formatEdge(last.end)}
        </span>
      </div>
      <p className="chart-caption">
        média {formatNumber(profile.mean)} · mediana {formatNumber(profile.median)} ·
        desvio {formatNumber(profile.std)} · {profile.non_null} valores
      </p>
    </div>
  );
}

/**
 * Lista "valores mais frequentes" (top N com contagem e %) — usada para colunas
 * textuais/booleanas/datetimes e para numéricas discretas com poucos valores
 * distintos (ex.: coluna 0/1), onde um histograma de faixas não faria sentido.
 */
function TopValues({ profile }: { profile: ColumnProfile }) {
  const values = profile.top_values ?? [];
  if (values.length === 0) return null;

  const maxCount = Math.max(...values.map((item) => item.count), 1);
  const total =
    profile.non_null || values.reduce((sum, item) => sum + item.count, 0) || 1;

  return (
    <ul className="top-values">
      {values.map((item) => {
        const pct = Math.round((item.count / total) * 100);
        return (
          <li key={item.value}>
            <span className="top-value-name" title={item.value}>
              {item.value}
            </span>
            <span className="top-value-track">
              <span
                className="top-value-fill"
                style={{ width: `${(item.count / maxCount) * 100}%` }}
              />
            </span>
            <span className="top-value-count">
              {item.count} <span className="top-value-pct">({pct}%)</span>
            </span>
          </li>
        );
      })}
    </ul>
  );
}

/**
 * Dashboard principal (Specs 0007, 0056 e 0057).
 *
 * Fluxo: ao montar carrega a base Iris demo + lista de bases salvas; o usuário
 * pode enviar CSV/XLSX (que o backend persiste e analisa), reabrir/remover bases,
 * ver resumo (linhas/colunas/duplicadas), tabela de perfis por coluna, gráficos
 * (distribuição e valores frequentes) e exportar com filtros via `ExportModal`.
 */
export default function DashboardPage() {
  const navigate = useNavigate();
  const user = getSessionUser();

  const [analysis, setAnalysis] = useState<DatasetAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Spec 0056 — bases persistidas e base ativa (para a exportação da Spec 0057).
  const [datasets, setDatasets] = useState<DatasetOut[]>([]);
  const [currentDataset, setCurrentDataset] = useState<DatasetOut | null>(null);
  const [exportOpen, setExportOpen] = useState(false);

  /** Recarrega a listagem de bases persistidas; falha aqui não derruba a página. */
  async function refreshDatasets() {
    try {
      const response = await fetch("/api/datasets");
      if (response.ok) setDatasets((await response.json()) as DatasetOut[]);
    } catch {
      // Listagem é secundária: falha não derruba o dashboard.
    }
  }

  /**
   * Logout local: limpa a sessão do localStorage e volta para /login
   * (a invalidação do refresh token no backend fica para a Spec 0006).
   */
  function handleLogout() {
    clearSession();
    navigate("/login", { replace: true });
  }

  /**
   * Carrega a base Iris demo: POST /datasets/iris persiste (uma única vez) e
   * devolve metadados + análise prontos para renderizar no dashboard.
   */
  async function loadIris() {
    setLoading(true);
    setError(null);
    try {
      // Persiste a base demo (Spec 0056) para que ela também possa ser
      // consultada/exportada como qualquer upload.
      const response = await fetch("/api/datasets/iris", { method: "POST" });
      if (!response.ok) throw new Error("iris");
      const payload = (await response.json()) as DatasetCreated;
      setAnalysis(payload.analysis);
      setCurrentDataset(payload.dataset);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      void refreshDatasets();
    } catch {
      setError("Não foi possível carregar a base Iris. Verifique se o backend está rodando.");
    } finally {
      setLoading(false);
    }
  }

  // Ao montar, já carrega a base Iris e a lista de bases salvas.
  useEffect(() => {
    void loadIris();
    void refreshDatasets();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /** Abre uma base já salva: busca a análise (reprocessada) e marca como ativa. */
  async function openDataset(datasetId: number) {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`/api/datasets/${datasetId}/analysis`);
      if (!response.ok) throw new Error("load");
      setAnalysis((await response.json()) as DatasetAnalysis);
      setCurrentDataset(datasets.find((item) => item.id === datasetId) ?? null);
    } catch {
      setError("Não foi possível abrir esta base. Verifique se o backend está rodando.");
    } finally {
      setLoading(false);
    }
  }

  /** Remove uma base salva (DELETE); se era a base ativa, limpa análise e modal. */
  async function removeDataset(datasetId: number) {
    try {
      const response = await fetch(`/api/datasets/${datasetId}`, { method: "DELETE" });
      if (!response.ok) throw new Error("delete");
      if (currentDataset?.id === datasetId) {
        setAnalysis(null);
        setCurrentDataset(null);
        setExportOpen(false);
      }
      void refreshDatasets();
    } catch {
      setError("Não foi possível remover a base.");
    }
  }

  /**
   * Envia a planilha escolhida: valida extensão (.csv/.xlsx), POST multipart em
   * /datasets (que persiste o arquivo e devolve metadados + análise) e atualiza
   * a listagem de bases.
   */
  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedFile) {
      setError("Escolha uma planilha (.csv ou .xlsx) antes de analisar.");
      return;
    }

    const extension = selectedFile.name.includes(".")
      ? `.${selectedFile.name.split(".").pop()!.toLowerCase()}`
      : "";
    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      setError(FORMAT_ERROR);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      // Spec 0056: a rota persiste a base e devolve metadados + análise.
      const response = await fetch("/api/datasets", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();

      if (!response.ok) {
        setError(
          typeof data.detail === "string"
            ? data.detail
            : "Não foi possível analisar o arquivo.",
        );
        return;
      }
      const payload = data as DatasetCreated;
      setAnalysis(payload.analysis);
      setCurrentDataset(payload.dataset);
      void refreshDatasets();
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
    } catch {
      setError("Não foi possível conectar à API. Verifique se o backend está rodando.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <h1>DataPulse</h1>
          <p className="status">
            Olá, <strong>{user?.email ?? "usuário"}</strong>. Analise suas bases de dados.
          </p>
        </div>
        <button className="secondary" onClick={handleLogout}>
          Sair
        </button>
      </header>

      <section className="upload-card">
        <form onSubmit={handleUpload}>
          <label htmlFor="dataset-file">Enviar planilha (.csv ou .xlsx)</label>
          <div className="upload-row">
            <input
              id="dataset-file"
              ref={fileInputRef}
              type="file"
              accept=".csv,.xlsx"
              onChange={(event) => {
                setSelectedFile(event.target.files?.[0] ?? null);
                setError(null);
              }}
            />
            <button className="primary" type="submit" disabled={loading}>
              {loading ? "Analisando..." : "Analisar"}
            </button>
            <button
              className="secondary"
              type="button"
              onClick={() => void loadIris()}
              disabled={loading}
            >
              Usar base Iris (demo)
            </button>
          </div>
        </form>
        {error && (
          <p className="api-error" role="alert">
            {error}
          </p>
        )}
      </section>

      {datasets.length > 0 && (
        <section className="panel">
          <h3>
            Suas bases <span className="badge">{datasets.length}</span>
          </h3>
          <ul className="dataset-list">
            {datasets.map((dataset) => (
              <li
                key={dataset.id}
                className={currentDataset?.id === dataset.id ? "active" : undefined}
              >
                <button
                  type="button"
                  className="dataset-link"
                  onClick={() => void openDataset(dataset.id)}
                >
                  <strong>{dataset.filename}</strong>
                  <span>
                    {dataset.row_count} linhas · {dataset.column_count} colunas ·{" "}
                    {formatDate(dataset.created_at)}
                  </span>
                </button>
                <button
                  type="button"
                  className="secondary"
                  onClick={() => void removeDataset(dataset.id)}
                >
                  Remover
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {loading && !analysis && <p className="status">Carregando análise...</p>}

      {analysis && (
        <>
          <section className="dataset-meta">
            <h2>{analysis.filename}</h2>
            <span className="badge">
              {analysis.source === "iris" ? "Base de demonstração" : "Upload"}
            </span>
            {currentDataset && (
              <button className="secondary" type="button" onClick={() => setExportOpen(true)}>
                Exportar
              </button>
            )}
          </section>

          <section className="summary-grid">
            <SummaryCard label="Linhas" value={String(analysis.rows)} />
            <SummaryCard label="Colunas" value={String(analysis.columns)} />
            <SummaryCard
              label="Células ausentes"
              value={String(analysis.missing_cells)}
              hint={`${analysis.missing_pct}% da base`}
            />
            <SummaryCard label="Linhas duplicadas" value={String(analysis.duplicate_rows)} />
          </section>

          <section className="panel">
            <h3>Colunas</h3>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Coluna</th>
                    <th>Tipo</th>
                    <th>Não nulos</th>
                    <th>Ausentes</th>
                    <th>Únicos</th>
                    <th>Média</th>
                    <th>Mín</th>
                    <th>Máx</th>
                  </tr>
                </thead>
                <tbody>
                  {analysis.profiles.map((profile) => (
                    <tr key={profile.name}>
                      <td className="col-name">{profile.name}</td>
                      <td>
                        <span className={`badge badge-${profile.kind}`}>
                          {KIND_LABELS[profile.kind]}
                        </span>
                      </td>
                      <td>{profile.non_null}</td>
                      <td className={profile.missing > 0 ? "missing" : undefined}>
                        {profile.missing > 0
                          ? `${profile.missing} (${profile.missing_pct}%)`
                          : "0"}
                      </td>
                      <td>{profile.unique}</td>
                      <td>{formatNumber(profile.mean)}</td>
                      <td>{formatNumber(profile.min)}</td>
                      <td>{formatNumber(profile.max)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="charts-grid">
            {analysis.profiles
              .filter(
                (profile) =>
                  profile.kind === "number" && (profile.histogram?.length ?? 0) > 0,
              )
              .map((profile) => (
                <div className="panel" key={`hist-${profile.name}`}>
                  <h3>
                    {profile.name} <span className="badge">distribuição</span>
                  </h3>
                  <Histogram profile={profile} />
                </div>
              ))}

            {analysis.profiles
              .filter((profile) => (profile.top_values?.length ?? 0) > 0)
              .map((profile) => (
                <div className="panel" key={`top-${profile.name}`}>
                  <h3>
                    {profile.name}{" "}
                    <span className="badge">valores mais frequentes</span>
                  </h3>
                  <TopValues profile={profile} />
                  <p className="chart-caption">
                    cada barra conta as linhas com esse valor · {profile.non_null} linhas não
                    nulas na coluna
                  </p>
                </div>
              ))}
          </section>

          <section className="panel">
            <h3>Pré-visualização (primeiras {analysis.preview.length} linhas)</h3>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    {analysis.column_names.map((name) => (
                      <th key={name}>{name}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {analysis.preview.map((row, index) => (
                    <tr key={index}>
                      {analysis.column_names.map((name) => (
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
          </section>
        </>
      )}

      {exportOpen && currentDataset && analysis && (
        <ExportModal
          dataset={currentDataset}
          profiles={analysis.profiles}
          onClose={() => setExportOpen(false)}
        />
      )}
    </main>
  );
}
