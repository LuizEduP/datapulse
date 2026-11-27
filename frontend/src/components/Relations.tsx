import { useState } from "react";
import { Correlation, ScatterSample } from "../lib/analysis";
import CorrelationHeatmap, { formatCorrelation } from "./CorrelationHeatmap";
import ScatterPlot from "./ScatterPlot";

/** Par com a correlação mais forte, para o gráfico abrir já mostrando algo útil. */
function strongestPair({ columns, matrix }: Correlation): [string, string] {
  let best: [string, string] = [columns[0], columns[1]];
  let strength = -1;
  for (let i = 0; i < columns.length; i += 1) {
    for (let j = i + 1; j < columns.length; j += 1) {
      const value = matrix[i][j];
      if (value !== null && Math.abs(value) > strength) {
        strength = Math.abs(value);
        best = [columns[i], columns[j]];
      }
    }
  }
  return best;
}

function describe(value: number | null): string {
  if (value === null) return "Sem pares suficientes para calcular a correlação.";
  const size = Math.abs(value);
  const strength =
    size >= 0.7 ? "forte" : size >= 0.4 ? "moderada" : size >= 0.2 ? "fraca" : "quase nenhuma";
  const direction = size < 0.2 ? "" : value > 0 ? " e positiva" : " e negativa";
  return `r = ${formatCorrelation(value)}: relação linear ${strength}${direction}.`;
}

type Props = {
  correlation: Correlation;
  scatter: ScatterSample;
  years: Set<string>;
};

/** Correlação e dispersão compartilham o par de colunas escolhido (Spec 0060). */
export default function Relations({ correlation, scatter, years }: Props) {
  const [chosen, setChosen] = useState<[string, string] | null>(null);
  // Sem escolha, ou com uma coluna do par desmarcada, vale o par mais forte.
  const [xName, yName] = chosen?.every((name) => correlation.columns.includes(name))
    ? chosen
    : strongestPair(correlation);
  const select = (x: string, y: string) => setChosen([x, y]);
  const value =
    correlation.matrix[correlation.columns.indexOf(yName)][correlation.columns.indexOf(xName)];

  return (
    <>
      <CorrelationHeatmap
        correlation={correlation}
        xName={xName}
        yName={yName}
        onSelect={select}
      />
      <ScatterPlot
        scatter={scatter}
        years={years}
        xName={xName}
        yName={yName}
        onChange={select}
        caption={describe(value)}
      />
    </>
  );
}
