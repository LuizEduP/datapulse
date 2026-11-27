import { Correlation } from "../lib/analysis";
import Breakable from "./Breakable";

// Par divergente: azul (positiva) e vermelho (negativa), cinza neutro no zero.
const NEUTRAL = [239, 239, 239];
const POSITIVE = [35, 112, 205];
const NEGATIVE = [220, 60, 61];

function luminance(rgb: number[]): number {
  const [r, g, b] = rgb.map((channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** Cor da célula e a cor de texto com mais contraste sobre ela. */
function cellStyle(value: number) {
  const pole = value >= 0 ? POSITIVE : NEGATIVE;
  const strength = Math.min(Math.abs(value), 1);
  const rgb = NEUTRAL.map((base, i) => Math.round(base + (pole[i] - base) * strength));
  const light = luminance(rgb);
  const white = 1.05 / (light + 0.05);
  const dark = (light + 0.05) / (luminance([25, 25, 25]) + 0.05);
  return { background: `rgb(${rgb.join(",")})`, color: white > dark ? "#ffffff" : "#191919" };
}

export function formatCorrelation(value: number | null): string {
  return value === null ? "—" : value.toFixed(2).replace(".", ",");
}

type Props = {
  correlation: Correlation;
  xName: string;
  yName: string;
  onSelect: (xName: string, yName: string) => void;
};

/** Matriz de correlação; clicar numa célula mostra o par no gráfico de dispersão. */
export default function CorrelationHeatmap({ correlation, xName, yName, onSelect }: Props) {
  const { columns, matrix } = correlation;

  return (
    <section className="panel">
      <h3>Correlação entre colunas numéricas</h3>
      <p className="chart-caption">Clique num valor para ver o par no gráfico de dispersão.</p>
      <div className="table-scroll">
        <table className="heatmap">
          <thead>
            <tr>
              <td />
              {columns.map((name) => (
                <th key={name} scope="col" title={name}>
                  <Breakable text={name} />
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {columns.map((row, i) => (
              <tr key={row}>
                <th scope="row" title={row}>
                  <Breakable text={row} />
                </th>
                {columns.map((column, j) => {
                  const value = matrix[i][j];
                  if (i === j) {
                    return (
                      <td key={column}>
                        <span className="heatmap-self">1</span>
                      </td>
                    );
                  }
                  const label = `${row} e ${column}: correlação ${formatCorrelation(value)}`;
                  return (
                    <td key={column}>
                      <button
                        type="button"
                        className={column === xName && row === yName ? "active" : undefined}
                        style={value === null ? undefined : cellStyle(value)}
                        title={label}
                        aria-label={label}
                        onClick={() => onSelect(column, row)}
                      >
                        {formatCorrelation(value)}
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="heatmap-legend">
        <span>−1 · uma sobe, a outra desce</span>
        <span className="heatmap-scale" aria-hidden="true" />
        <span>+1 · sobem juntas</span>
      </div>
      <p className="chart-caption">
        Perto de 0 não há relação em linha reta. Correlação não significa causa.
      </p>
    </section>
  );
}
