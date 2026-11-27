import { DatasetOut } from "../lib/datasets";
import { formatDate } from "../lib/format";
import Avatar from "./Avatar";

const MAX_COLUMNS_SHOWN = 4;
// A base Iris não tem dono: pertence ao próprio sistema.
const SYSTEM_OWNER = { name: "DataPulse", picture: null };

type Props = {
  datasets: DatasetOut[];
  selectedId: number | undefined;
  onOpen: (dataset: DatasetOut) => void;
  onRemove: (dataset: DatasetOut) => void;
};

/** Número em pt-BR seguido da palavra no singular ou no plural. */
function Stat({ value, one, many }: { value: number; one: string; many: string }) {
  return (
    <div>
      <dt>{value === 1 ? one : many}</dt>
      <dd>{value.toLocaleString("pt-BR")}</dd>
    </div>
  );
}

/** Aba "Explorar": cada base em uma caixa, com foto e nome de quem enviou (Spec 0059). */
export default function DatasetCards({ datasets, selectedId, onOpen, onRemove }: Props) {
  return (
    <ul className="dataset-cards">
      {datasets.map((dataset) => {
        const owner = dataset.owner ?? SYSTEM_OWNER;
        const hidden = dataset.column_names.length - MAX_COLUMNS_SHOWN;
        return (
          <li
            key={dataset.id}
            className={selectedId === dataset.id ? "dataset-card active" : "dataset-card"}
          >
            <div className="card-author">
              <Avatar user={owner} />
              <div>
                <strong>{owner.name}</strong>
                <span>{formatDate(dataset.created_at)}</span>
              </div>
              {dataset.is_owner && <span className="badge">Sua base</span>}
            </div>

            {/* O botão cobre a caixa toda (CSS), então clicar em qualquer ponto abre. */}
            <button type="button" className="card-title" onClick={() => onOpen(dataset)}>
              {dataset.filename}
            </button>
            <p className={dataset.description ? "card-description" : "card-description empty"}>
              {dataset.description || "Sem análise escrita."}
            </p>

            <ul className="card-columns" aria-label="Colunas">
              {dataset.column_names.slice(0, MAX_COLUMNS_SHOWN).map((name, index) => (
                <li key={index}>{name}</li>
              ))}
              {hidden > 0 && <li>+{hidden}</li>}
            </ul>

            <dl className="card-stats">
              <Stat value={dataset.row_count} one="linha" many="linhas" />
              <Stat value={dataset.column_count} one="coluna" many="colunas" />
              <Stat value={dataset.comment_count} one="comentário" many="comentários" />
            </dl>

            <div className="card-footer">
              <span className="card-format">{dataset.format.toUpperCase()}</span>
              {dataset.is_owner && (
                <button type="button" className="secondary" onClick={() => onRemove(dataset)}>
                  Remover
                </button>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
