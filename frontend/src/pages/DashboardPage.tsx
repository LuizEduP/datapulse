import { FormEvent, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import AnalysisView from "../components/AnalysisView";
import Breakable from "../components/Breakable";
import AuthorNotes from "../components/AuthorNotes";
import Avatar from "../components/Avatar";
import Comments from "../components/Comments";
import DatasetCards from "../components/DatasetCards";
import ExportModal from "../components/ExportModal";
import { DatasetAnalysis } from "../lib/analysis";
import { apiErrorMessage, apiFetch } from "../lib/api";
import { clearSession, getSessionUser } from "../lib/auth";
import { DatasetCreated, DatasetOut } from "../lib/datasets";
import { formatDate, plural } from "../lib/format";

const ALLOWED_EXTENSIONS = [".csv", ".xlsx"];
const FORMAT_ERROR = "Formato não suportado. Envie um arquivo .csv ou .xlsx.";
const API_OFFLINE = "Não foi possível conectar à API. Verifique se o backend está rodando.";
const SEARCH_DEBOUNCE_MS = 300;

type Tab = "mine" | "explore";

type Selected = {
  dataset: DatasetOut;
  analysis: DatasetAnalysis;
};

/**
 * Dashboard (Specs 0007, 0056, 0057 e 0059).
 *
 * Aba "Minhas bases": enviar planilha com uma análise escrita, reabrir e remover.
 * Aba "Explorar": pesquisar as bases de todos os usuários. Ao abrir uma base:
 * análise do autor, comentários, perfis, gráficos e exportação.
 */
export default function DashboardPage() {
  const navigate = useNavigate();
  const user = getSessionUser();

  const [tab, setTab] = useState<Tab>("mine");
  const [search, setSearch] = useState("");
  const [datasets, setDatasets] = useState<DatasetOut[] | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [listVersion, setListVersion] = useState(0);

  const [selected, setSelected] = useState<Selected | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exportOpen, setExportOpen] = useState(false);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [description, setDescription] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);
  const detailRef = useRef<HTMLElement>(null);
  // Descarta respostas atrasadas quando o usuário já pediu outra base.
  const requestRef = useRef(0);

  const refreshList = () => setListVersion((version) => version + 1);

  useEffect(() => {
    const controller = new AbortController();
    const params = new URLSearchParams({ scope: tab === "mine" ? "mine" : "all" });
    if (tab === "explore" && search.trim()) params.set("q", search.trim());

    const timer = setTimeout(async () => {
      try {
        const response = await apiFetch(`/datasets?${params}`, { signal: controller.signal });
        if (!response.ok) throw new Error();
        setDatasets((await response.json()) as DatasetOut[]);
        setListError(null);
      } catch {
        if (!controller.signal.aborted) setListError("Não foi possível carregar as bases.");
      }
    }, SEARCH_DEBOUNCE_MS);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [tab, search, listVersion]);

  useEffect(() => {
    detailRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [selected?.dataset.id]);

  function closeDataset() {
    requestRef.current += 1;
    setSelected(null);
    setExportOpen(false);
    setLoading(false);
  }

  function changeTab(next: Tab) {
    if (next === tab) return;
    closeDataset();
    setDatasets(null);
    setError(null);
    setTab(next);
  }

  function handleLogout() {
    window.google?.accounts.id.disableAutoSelect();
    clearSession();
    navigate("/login", { replace: true });
  }

  /** Executa um pedido que abre uma base (upload, Iris ou item da lista). */
  async function showDataset(load: () => Promise<Selected | string>) {
    const request = ++requestRef.current;
    setLoading(true);
    setError(null);
    setExportOpen(false);
    try {
      const result = await load();
      if (request !== requestRef.current) return;
      if (typeof result === "string") setError(result);
      else setSelected(result);
    } catch {
      if (request === requestRef.current) setError(API_OFFLINE);
    } finally {
      if (request === requestRef.current) setLoading(false);
    }
  }

  function openDataset(dataset: DatasetOut) {
    void showDataset(async () => {
      const response = await apiFetch(`/datasets/${dataset.id}/analysis`);
      if (!response.ok) return apiErrorMessage(response, "Não foi possível abrir esta base.");
      return { dataset, analysis: (await response.json()) as DatasetAnalysis };
    });
  }

  function loadIris() {
    void showDataset(async () => {
      const response = await apiFetch("/datasets/iris", { method: "POST" });
      if (!response.ok) return apiErrorMessage(response, "Não foi possível carregar a base Iris.");
      const payload = (await response.json()) as DatasetCreated;
      return { dataset: payload.dataset, analysis: payload.analysis };
    });
  }

  function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedFile) {
      setError("Escolha uma planilha (.csv ou .xlsx) antes de enviar.");
      return;
    }
    const extension = selectedFile.name.includes(".")
      ? `.${selectedFile.name.split(".").pop()!.toLowerCase()}`
      : "";
    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      setError(FORMAT_ERROR);
      return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("description", description);

    void showDataset(async () => {
      const response = await apiFetch("/datasets", { method: "POST", body: formData });
      if (!response.ok) return apiErrorMessage(response, "Não foi possível analisar o arquivo.");
      const payload = (await response.json()) as DatasetCreated;
      setSelectedFile(null);
      setDescription("");
      if (fileInputRef.current) fileInputRef.current.value = "";
      refreshList();
      return { dataset: payload.dataset, analysis: payload.analysis };
    });
  }

  async function removeDataset(dataset: DatasetOut) {
    const question = `Remover "${dataset.filename}"? Os comentários também serão apagados.`;
    if (!window.confirm(question)) return;
    try {
      const response = await apiFetch(`/datasets/${dataset.id}`, { method: "DELETE" });
      if (!response.ok) {
        setError(await apiErrorMessage(response, "Não foi possível remover a base."));
        return;
      }
      if (selected?.dataset.id === dataset.id) closeDataset();
      refreshList();
    } catch {
      setError("Não foi possível remover a base.");
    }
  }

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <h1>DataPulse</h1>
          <p className="status">
            Olá, <strong>{user?.name ?? "usuário"}</strong>.
          </p>
        </div>
        <button className="secondary" onClick={handleLogout}>
          Sair
        </button>
      </header>

      <nav className="tabs">
        <button
          type="button"
          className={tab === "mine" ? "active" : undefined}
          onClick={() => changeTab("mine")}
        >
          Minhas bases
        </button>
        <button
          type="button"
          className={tab === "explore" ? "active" : undefined}
          onClick={() => changeTab("explore")}
        >
          Explorar
        </button>
      </nav>

      {tab === "mine" ? (
        <section className="upload-card">
          <form onSubmit={handleUpload}>
            <label htmlFor="dataset-file">Enviar planilha (.csv ou .xlsx)</label>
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
            <label htmlFor="dataset-description">Sua análise ou comentário (opcional)</label>
            <textarea
              id="dataset-description"
              rows={3}
              maxLength={5000}
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />
            <p className="chart-caption">
              Tudo o que você enviar fica visível para qualquer pessoa logada, que também poderá
              baixar a base. Não envie dados pessoais ou sigilosos.
            </p>
            <div className="upload-row">
              <button className="primary" type="submit" disabled={loading}>
                {loading ? "Aguarde..." : "Enviar e analisar"}
              </button>
              <button className="secondary" type="button" onClick={loadIris} disabled={loading}>
                Usar base Iris (demo)
              </button>
            </div>
          </form>
        </section>
      ) : (
        <section className="upload-card">
          <label htmlFor="search">Pesquisar bases</label>
          <input
            id="search"
            type="search"
            maxLength={200}
            placeholder="Nome do arquivo, análise, autor ou coluna"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </section>
      )}

      {error && (
        <p className="api-error" role="alert">
          {error}
        </p>
      )}

      <section className={tab === "mine" ? "panel" : "explore"}>
        <h3>
          {tab === "mine" ? "Suas bases" : "Bases compartilhadas"}
          {datasets && <span className="badge">{datasets.length}</span>}
        </h3>
        {listError && (
          <p className="api-error" role="alert">
            {listError}
          </p>
        )}
        {!datasets && !listError && <p className="status">Carregando...</p>}
        {datasets?.length === 0 && (
          <p className="status">
            {tab === "mine" ? "Você ainda não enviou nenhuma base." : "Nenhuma base encontrada."}
          </p>
        )}
        {tab === "explore" && datasets && (
          <DatasetCards
            datasets={datasets}
            selectedId={selected?.dataset.id}
            onOpen={openDataset}
            onRemove={(dataset) => void removeDataset(dataset)}
          />
        )}
        <ul className="dataset-list">
          {tab === "mine" && datasets?.map((dataset) => (
            <li
              key={dataset.id}
              className={selected?.dataset.id === dataset.id ? "active" : undefined}
            >
              {dataset.owner && <Avatar user={dataset.owner} />}
              <button type="button" className="dataset-link" onClick={() => openDataset(dataset)}>
                <strong>
                  <Breakable text={dataset.filename} />
                </strong>
                <span>
                  {dataset.owner?.name ?? "DataPulse"} ·{" "}
                  {plural(dataset.row_count, "linha", "linhas")} ·{" "}
                  {plural(dataset.column_count, "coluna", "colunas")} ·{" "}
                  {plural(dataset.comment_count, "comentário", "comentários")} ·{" "}
                  {formatDate(dataset.created_at)}
                </span>
                {dataset.description && (
                  <span className="dataset-summary">{dataset.description}</span>
                )}
              </button>
              {dataset.is_owner && (
                <button
                  type="button"
                  className="secondary"
                  onClick={() => void removeDataset(dataset)}
                >
                  Remover
                </button>
              )}
            </li>
          ))}
        </ul>
      </section>

      {loading && <p className="status">Carregando análise...</p>}

      {selected && (
        <>
          <section className="dataset-meta" ref={detailRef}>
            <h2>
              <Breakable text={selected.analysis.filename} />
            </h2>
            <span className="badge">
              {selected.dataset.owner
                ? `por ${selected.dataset.owner.name}`
                : "Base de demonstração"}
            </span>
            <button className="secondary" type="button" onClick={() => setExportOpen(true)}>
              Exportar
            </button>
            <button className="secondary" type="button" onClick={closeDataset}>
              Fechar
            </button>
          </section>

          <AuthorNotes
            key={`notes-${selected.dataset.id}`}
            dataset={selected.dataset}
            onSaved={(dataset) => {
              setSelected((current) =>
                current?.dataset.id === dataset.id ? { ...current, dataset } : current,
              );
              refreshList();
            }}
          />
          <Comments
            key={`comments-${selected.dataset.id}`}
            datasetId={selected.dataset.id}
            onChange={refreshList}
          />
          <AnalysisView key={`analysis-${selected.dataset.id}`} analysis={selected.analysis} />
        </>
      )}

      {exportOpen && selected && (
        <ExportModal
          dataset={selected.dataset}
          profiles={selected.analysis.profiles}
          onClose={() => setExportOpen(false)}
        />
      )}
    </main>
  );
}
