import { useState } from "react";
import { apiErrorMessage, apiFetch } from "../lib/api";
import { DatasetOut } from "../lib/datasets";

type Props = {
  dataset: DatasetOut;
  onSaved: (dataset: DatasetOut) => void;
};

/** Análise escrita por quem enviou a base; só o dono edita. */
export default function AuthorNotes({ dataset, onSaved }: Props) {
  const [draft, setDraft] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    if (draft === null) return;
    setSaving(true);
    setError(null);
    try {
      const response = await apiFetch(`/datasets/${dataset.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ description: draft }),
      });
      if (!response.ok) {
        setError(await apiErrorMessage(response, "Não foi possível salvar."));
        return;
      }
      onSaved((await response.json()) as DatasetOut);
      setDraft(null);
    } catch {
      setError("Não foi possível conectar à API.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="panel">
      <h3>Análise do autor</h3>
      {draft === null ? (
        <>
          <p className={dataset.description ? "user-text" : "status"}>
            {dataset.description || "Nenhuma análise escrita para esta base."}
          </p>
          {dataset.is_owner && (
            <button
              className="secondary"
              type="button"
              onClick={() => setDraft(dataset.description)}
            >
              {dataset.description ? "Editar" : "Escrever análise"}
            </button>
          )}
        </>
      ) : (
        <>
          <textarea
            aria-label="Análise do autor"
            rows={5}
            maxLength={5000}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
          />
          <div className="button-row">
            <button className="secondary" type="button" onClick={() => void save()} disabled={saving}>
              {saving ? "Salvando..." : "Salvar"}
            </button>
            <button className="secondary" type="button" onClick={() => setDraft(null)}>
              Cancelar
            </button>
          </div>
        </>
      )}
      {error && (
        <p className="api-error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
