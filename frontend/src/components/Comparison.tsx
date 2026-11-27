import { useMemo, useState } from "react";
import { ColumnProfile, Correlation, ScatterSample } from "../lib/analysis";
import { isReference, yearColumns } from "../lib/columns";
import BoxPlots from "./BoxPlots";
import ColumnPicker, { MAX_COMPARED } from "./ColumnPicker";
import Relations from "./Relations";
import Scatter3D from "./Scatter3D";

/** Recorta a matriz e os pontos para as colunas marcadas. */
function pick(correlation: Correlation, scatter: ScatterSample, names: string[]) {
  const inMatrix = names.map((name) => correlation.columns.indexOf(name));
  const inRows = names.map((name) => scatter.columns.indexOf(name));
  return {
    correlation: {
      columns: names,
      matrix: inMatrix.map((i) => inMatrix.map((j) => correlation.matrix[i][j])),
      total_columns: correlation.total_columns,
    },
    scatter: {
      columns: names,
      rows: scatter.rows.map((row) => inRows.map((i) => row[i])),
      total_rows: scatter.total_rows,
      categories: scatter.categories,
    },
  };
}

/**
 * Seleção inicial: anos e coordenadas ficam de fora. Se sobrar menos de 2 colunas,
 * as de referência voltam, na ordem da base, só até completar o par.
 */
function initialSelection(columns: string[], references: string[]) {
  const measures = columns.filter((name) => !references.includes(name));
  const extra = references.slice(0, Math.max(0, 2 - measures.length));
  return columns
    .filter((name) => measures.includes(name) || extra.includes(name))
    .slice(0, MAX_COMPARED);
}

type Props = {
  profiles: ColumnProfile[];
  correlation: Correlation;
  scatter: ScatterSample;
};

/** Gráficos que comparam colunas, todos presos à mesma seleção (Spec 0061). */
export default function Comparison({ profiles, correlation, scatter }: Props) {
  const references = correlation.columns.filter((name) =>
    profiles.some((profile) => profile.name === name && isReference(profile)),
  );
  const years = yearColumns(profiles);
  const [selected, setSelected] = useState(() =>
    initialSelection(correlation.columns, references),
  );
  const subset = useMemo(
    () => pick(correlation, scatter, selected),
    [correlation, scatter, selected],
  );

  return (
    <>
      <ColumnPicker
        columns={correlation.columns}
        selected={selected}
        references={references}
        totalColumns={correlation.total_columns}
        onChange={setSelected}
      />

      <BoxPlots profiles={profiles.filter((profile) => selected.includes(profile.name))} />

      {selected.length >= 2 ? (
        <Relations correlation={subset.correlation} scatter={subset.scatter} years={years} />
      ) : (
        <section className="panel">
          <p className="status">Marque pelo menos 2 colunas para ver correlação e dispersão.</p>
        </section>
      )}

      {selected.length >= 3 ? (
        <Scatter3D scatter={subset.scatter} years={years} />
      ) : (
        <section className="panel">
          <h3>Visualização 3D</h3>
          <p className="status">
            {correlation.columns.length < 3
              ? `O gráfico 3D precisa de 3 colunas numéricas; esta base tem ${correlation.columns.length}.`
              : "Marque pelo menos 3 colunas para ver o gráfico 3D."}
          </p>
        </section>
      )}
    </>
  );
}
