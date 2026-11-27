import { KeyboardEvent, PointerEvent, useEffect, useRef, useState } from "react";
import { ScatterSample } from "../lib/analysis";
import { niceTicks, tickLabels } from "../lib/chart";
import { formatShort } from "../lib/format";

const MARGIN = { top: 12, bottom: 28 };
const CHAR_WIDTH = 7; // largura aproximada de um dígito em 12px
const HOVER_RADIUS = 24;
const TABLE_ROWS = 100;

type Props = {
  scatter: ScatterSample;
  xName: string;
  yName: string;
  onChange: (xName: string, yName: string) => void;
  caption: string;
  years: Set<string>;
};

/** Dispersão de duas colunas numéricas, com eixos escolhidos pelo usuário (Spec 0060). */
export default function ScatterPlot({
  scatter,
  xName,
  yName,
  onChange,
  caption,
  years,
}: Props) {
  const showX = (value: number) => formatShort(value, years.has(xName));
  const showY = (value: number) => formatShort(value, years.has(yName));
  const boxRef = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(600);
  const [active, setActive] = useState<number | null>(null);

  useEffect(() => {
    const box = boxRef.current;
    if (!box) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(box);
    return () => observer.disconnect();
  }, []);

  useEffect(() => setActive(null), [xName, yName]);

  const xIndex = scatter.columns.indexOf(xName);
  const yIndex = scatter.columns.indexOf(yName);
  const points = scatter.rows
    .map((row) => [row[xIndex], row[yIndex]])
    .filter((pair): pair is [number, number] => pair[0] !== null && pair[1] !== null)
    .sort((a, b) => a[0] - b[0]);

  const height = Math.max(240, Math.min(380, Math.round(width * 0.6)));
  const plotHeight = height - MARGIN.top - MARGIN.bottom;

  const xTicks = points.length ? niceTicks(points[0][0], points[points.length - 1][0]) : [0, 1];
  const yValues = points.map((point) => point[1]);
  const yTicks = points.length ? niceTicks(Math.min(...yValues), Math.max(...yValues)) : [0, 1];
  const xLabels = tickLabels(xTicks, years.has(xName));
  const yLabels = tickLabels(yTicks, years.has(yName));
  const textWidth = (labels: string[]) =>
    Math.max(...labels.map((label) => label.length)) * CHAR_WIDTH;
  // As margens acompanham o tamanho dos números para nada ficar cortado.
  const left = Math.max(36, textWidth(yLabels) + 12);
  const right = Math.max(16, textWidth(xLabels) / 2 + 4);
  const plotWidth = Math.max(width - left - right, 50);
  const scale = (value: number, ticks: number[], size: number) =>
    ((value - ticks[0]) / (ticks[ticks.length - 1] - ticks[0])) * size;
  const px = (value: number) => left + scale(value, xTicks, plotWidth);
  const py = (value: number) => MARGIN.top + plotHeight - scale(value, yTicks, plotHeight);
  // Em telas estreitas pula rótulos para não colidirem.
  const labelEvery = Math.max(
    1,
    Math.ceil((textWidth(xLabels) + 12) / (plotWidth / (xTicks.length - 1))),
  );

  /** Destaca o ponto mais próximo do ponteiro. */
  function handleMove(event: PointerEvent<SVGSVGElement>) {
    const bounds = event.currentTarget.getBoundingClientRect();
    const x = event.clientX - bounds.left;
    const y = event.clientY - bounds.top;
    let best: number | null = null;
    let bestDistance = HOVER_RADIUS;
    points.forEach((point, index) => {
      const distance = Math.hypot(px(point[0]) - x, py(point[1]) - y);
      if (distance < bestDistance) {
        best = index;
        bestDistance = distance;
      }
    });
    setActive(best);
  }

  function handleKey(event: KeyboardEvent<SVGSVGElement>) {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const step = event.key === "ArrowRight" ? 1 : -1;
    setActive((current) =>
      current === null ? 0 : Math.min(points.length - 1, Math.max(0, current + step)),
    );
  }

  const point = active === null ? undefined : points[active];

  return (
    <section className="panel">
      <h3>Dispersão</h3>
      <div className="axis-pickers">
        <label>
          Eixo horizontal
          <select value={xName} onChange={(event) => onChange(event.target.value, yName)}>
            {scatter.columns.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Eixo vertical
          <select value={yName} onChange={(event) => onChange(xName, event.target.value)}>
            {scatter.columns.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
      </div>

      <p className="axis-title">↑ {yName}</p>
      <div className="scatter-box" ref={boxRef}>
        <svg
          width={width}
          height={height}
          role="img"
          aria-label={`Dispersão de ${yName} em função de ${xName}. Use as setas para percorrer os pontos.`}
          tabIndex={0}
          onPointerMove={handleMove}
          onPointerDown={handleMove}
          onPointerLeave={() => setActive(null)}
          onKeyDown={handleKey}
          onBlur={() => setActive(null)}
        >
          {yTicks.map((tick, index) => (
            <g key={`y-${tick}`}>
              <line
                className="gridline"
                x1={left}
                x2={left + plotWidth}
                y1={py(tick)}
                y2={py(tick)}
              />
              <text x={left - 8} y={py(tick) + 4} textAnchor="end">
                {yLabels[index]}
              </text>
            </g>
          ))}
          {xTicks.map((tick, index) =>
            index % labelEvery === 0 ? (
              <text key={`x-${tick}`} x={px(tick)} y={height - 8} textAnchor="middle">
                {xLabels[index]}
              </text>
            ) : null,
          )}
          <line
            className="baseline"
            x1={left}
            x2={left + plotWidth}
            y1={MARGIN.top + plotHeight}
            y2={MARGIN.top + plotHeight}
          />
          {points.map((item, index) => (
            <circle
              key={index}
              className="scatter-point"
              cx={px(item[0])}
              cy={py(item[1])}
              r={width < 420 ? 4 : 5}
            />
          ))}
          {point && (
            <circle className="scatter-active" cx={px(point[0])} cy={py(point[1])} r={7} />
          )}
        </svg>
        {point && (
          <div
            className={px(point[0]) > width / 2 ? "chart-tooltip left" : "chart-tooltip"}
            style={{ left: px(point[0]), top: py(point[1]) }}
            role="status"
          >
            <span>
              <strong>{showX(point[0])}</strong> {xName}
            </span>
            <span>
              <strong>{showY(point[1])}</strong> {yName}
            </span>
          </div>
        )}
      </div>
      <p className="axis-title end">{xName} →</p>

      <p className="chart-caption">
        {caption}
        {scatter.total_rows > scatter.rows.length &&
          ` Amostra de ${scatter.rows.length} das ${scatter.total_rows.toLocaleString("pt-BR")} linhas.`}
      </p>
      <details>
        <summary>Ver os pontos em tabela</summary>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{xName}</th>
                <th>{yName}</th>
              </tr>
            </thead>
            <tbody>
              {points.slice(0, TABLE_ROWS).map((item, index) => (
                <tr key={index}>
                  <td>{showX(item[0])}</td>
                  <td>{showY(item[1])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {points.length > TABLE_ROWS && (
          <p className="chart-caption">
            Primeiros {TABLE_ROWS} de {points.length} pontos.
          </p>
        )}
      </details>
    </section>
  );
}
