/** Limite de colunas comparadas por vez, para a matriz continuar legível. */
export const MAX_COMPARED = 12;

type Props = {
  columns: string[];
  selected: string[];
  /** Anos e coordenadas, que não entram na seleção inicial. */
  references: string[];
  totalColumns: number;
  onChange: (selected: string[]) => void;
};

/** Marca quais colunas numéricas entram na comparação (Spec 0061). */
export default function ColumnPicker({
  columns,
  selected,
  references,
  totalColumns,
  onChange,
}: Props) {
  const full = selected.length >= MAX_COMPARED;
  const left = references.filter((name) => !selected.includes(name));

  /** Mantém a ordem original das colunas, qualquer que seja a ordem dos cliques. */
  function toggle(name: string) {
    onChange(
      columns.filter((column) =>
        column === name ? !selected.includes(name) : selected.includes(column),
      ),
    );
  }

  return (
    <section className="panel">
      <h3>Comparar colunas</h3>
      <p className="chart-caption">
        Marque as colunas numéricas que entram no boxplot, na correlação, na dispersão e no
        gráfico 3D.
      </p>
      <div className="column-chips" role="group" aria-label="Colunas comparadas">
        {columns.map((name) => {
          const checked = selected.includes(name);
          return (
            <label key={name} className={checked ? "column-chip checked" : "column-chip"}>
              <input
                type="checkbox"
                checked={checked}
                disabled={!checked && full}
                onChange={() => toggle(name)}
              />
              <span>{name}</span>
            </label>
          );
        })}
      </div>
      <div className="picker-actions">
        <span role="status">
          {selected.length} de {columns.length} marcadas
          {full && columns.length > MAX_COMPARED && ` (máximo de ${MAX_COMPARED} por vez)`}
        </span>
        <button
          type="button"
          className="secondary"
          onClick={() => onChange(columns.slice(0, MAX_COMPARED))}
        >
          {columns.length > MAX_COMPARED ? `Marcar as ${MAX_COMPARED} primeiras` : "Marcar todas"}
        </button>
        <button type="button" className="secondary" onClick={() => onChange([])}>
          Limpar
        </button>
      </div>
      {left.length > 0 && (
        <p className="chart-caption">
          Desmarcadas por indicarem quando ou onde, e não uma medida: {left.join(", ")}.
          Marque se quiser compará-las.
        </p>
      )}
      {totalColumns > columns.length && (
        <p className="chart-caption">
          A base tem {totalColumns} colunas numéricas; as {columns.length} primeiras ficam
          disponíveis aqui.
        </p>
      )}
    </section>
  );
}
