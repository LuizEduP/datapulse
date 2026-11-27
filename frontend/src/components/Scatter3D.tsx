import { KeyboardEvent, PointerEvent, useEffect, useRef, useState } from "react";
import { ScatterSample } from "../lib/analysis";
import { groupOf, groups } from "../lib/categories";
import { niceTicks, tickLabels } from "../lib/chart";
import { formatShort } from "../lib/format";
import { project, rotate, Vec3, View } from "../lib/projection";

const AXES = [
  { letter: "X", label: "Eixo X (horizontal)" },
  { letter: "Y", label: "Eixo Y (vertical)" },
  { letter: "Z", label: "Eixo Z (profundidade)" },
];
const INITIAL_VIEW: View = { yaw: -35, pitch: 20, zoom: 1 };
const HOVER_RADIUS = 20;
const DRAG_THRESHOLD = 4;
const DEGREES_PER_PIXEL = 0.5;
const MIN_EDGE = 60; // eixo mais curto que isso na tela fica sem rótulos
const CHAR_WIDTH = 7;
const NAME_LIMIT = 22;
const NARROW = 460;
const TABLE_ROWS = 100;

type Anchor = "start" | "middle" | "end";

const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value));

function turn(view: View, yaw: number, pitch: number, zoom = 1): View {
  return {
    yaw: (view.yaw + yaw) % 360,
    pitch: clamp(view.pitch + pitch, -90, 90),
    zoom: clamp(view.zoom * zoom, 0.6, 2),
  };
}

/** Mantém os eixos escolhidos que continuam marcados e completa os outros. */
function resolveAxes(chosen: string[], available: string[]): string[] {
  const kept = AXES.map((_, i) => (available.includes(chosen[i]) ? chosen[i] : null));
  const unused = available.filter((name) => !kept.includes(name));
  return kept.map((name) => name ?? unused.shift()!);
}

/** Vetor 3D montado a partir de pares [eixo, valor]. */
function vector(...entries: [number, number][]): Vec3 {
  const result: Vec3 = [0, 0, 0];
  for (const [axis, value] of entries) result[axis] = value;
  return result;
}

/** Mantém um texto dentro da área do gráfico. */
function inside(x: number, y: number, anchor: Anchor, text: string, width: number, height: number) {
  const size = text.length * CHAR_WIDTH;
  const before = anchor === "start" ? 0 : anchor === "middle" ? size / 2 : size;
  return {
    x: clamp(x, before + 2, Math.max(before + 2, width - (size - before) - 2)),
    y: clamp(y, 12, height - 4),
    textAnchor: anchor,
  };
}

/** Dispersão 3D de três colunas numéricas, que gira com o mouse ou o teclado (Spec 0061). */
export default function Scatter3D({
  scatter,
  years,
}: {
  scatter: ScatterSample;
  years: Set<string>;
}) {
  const boxRef = useRef<HTMLDivElement>(null);
  const drag = useRef<{ x: number; y: number; view: View; moved: boolean } | null>(null);
  const [width, setWidth] = useState(600);
  const [chosen, setChosen] = useState<string[]>([]);
  const [colorBy, setColorBy] = useState<string | null>(null); // null = escolha automática
  const [view, setView] = useState(INITIAL_VIEW);
  const [active, setActive] = useState<number | null>(null);

  const names = resolveAxes(chosen, scatter.columns);
  const axesKey = JSON.stringify(names);

  useEffect(() => {
    const box = boxRef.current;
    if (!box) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(box);
    return () => observer.disconnect();
  }, []);

  useEffect(() => setActive(null), [axesKey, scatter]);

  /** Escolher uma coluna já usada em outro eixo troca os dois de lugar. */
  function chooseAxis(axis: number, name: string) {
    const next = [...names];
    const other = next.indexOf(name);
    if (other >= 0) next[other] = next[axis];
    next[axis] = name;
    setChosen(next);
  }

  const indices = names.map((name) => scatter.columns.indexOf(name));
  const kept = scatter.rows
    .map((row, sample) => ({ sample, values: indices.map((i) => row[i]) }))
    .filter((item): item is { sample: number; values: number[] } =>
      item.values.every((value) => value !== null),
    );
  const points = kept.map((item) => item.values);

  // Sem escolha, colore pela primeira coluna com até quatro categorias.
  const categories = scatter.categories ?? [];
  const colorName = colorBy ?? categories.find((item) => item.values.length <= 4)?.name ?? "";
  const category = categories.find((item) => item.name === colorName);
  const palette = category ? groups(category.values) : [];
  const codes = category ? kept.map((item) => category.codes[item.sample]) : [];
  const pointGroups = codes.map(groupOf);
  const legend = palette
    .map((group, id) => ({ ...group, id, count: pointGroups.filter((g) => g === id).length }))
    .filter((group) => group.count > 0);
  const paint = (index: number) => {
    const group = palette[pointGroups[index]];
    return group.hollow
      ? { fill: "#ffffff", stroke: group.color, strokeWidth: 1.5 }
      : { fill: group.color };
  };
  const categoryLabel = (index: number) => {
    const code = codes[index];
    return code === null ? "sem valor" : category!.values[code];
  };

  const ticks = AXES.map((_, axis) => {
    if (points.length === 0) return [0, 1];
    let min = Infinity;
    let max = -Infinity;
    for (const values of points) {
      min = Math.min(min, values[axis]);
      max = Math.max(max, values[axis]);
    }
    return niceTicks(min, max, 4);
  });
  const labels = ticks.map((axis, i) => tickLabels(axis, years.has(names[i])));
  /** Leva o valor para o intervalo [-1, 1] do cubo. */
  const normalize = (value: number, axis: number) => {
    const first = ticks[axis][0];
    const last = ticks[axis][ticks[axis].length - 1];
    return ((value - first) / (last - first)) * 2 - 1;
  };

  const height = clamp(Math.round(width * 0.7), 300, 460);
  const toScreen = (point: Vec3) => project(point, view, width, height);

  // Em cada eixo, o lado do cubo mais distante recebe a grade (fica atrás dos pontos).
  const far = AXES.map((_, axis) => (rotate(vector([axis, 1]), view)[2] > 0 ? -1 : 1));

  const gridlines = AXES.flatMap((_, face) => {
    const others = [0, 1, 2].filter((axis) => axis !== face);
    return others.flatMap((axis) => {
      const across = others.find((item) => item !== axis)!;
      return ticks[axis].map((tick, index) => {
        const base: [number, number][] = [
          [face, far[face]],
          [axis, normalize(tick, axis)],
        ];
        return {
          key: `${face}-${axis}-${index}`,
          edge: index === 0 || index === ticks[axis].length - 1,
          from: toScreen(vector(...base, [across, -1])),
          to: toScreen(vector(...base, [across, 1])),
        };
      });
    });
  });

  // Aresta que recebe os rótulos de cada eixo: X e Z na frente do "chão"; Y à esquerda.
  const verticalEdges: [number, number][] = [
    [-1, -1],
    [-1, 1],
    [1, -1],
    [1, 1],
  ];
  const [leftX, leftZ] = verticalEdges.reduce((best, edge) =>
    toScreen([edge[0], 0, edge[1]]).x < toScreen([best[0], 0, best[1]]).x ? edge : best,
  );
  const edgePoint = [
    (value: number): Vec3 => [value, far[1], -far[2]],
    (value: number): Vec3 => [leftX, value, leftZ],
    (value: number): Vec3 => [-far[0], far[1], value],
  ];

  const axisTexts = AXES.map(({ letter }, axis) => {
    const start = toScreen(edgePoint[axis](-1));
    const end = toScreen(edgePoint[axis](1));
    const length = Math.hypot(end.x - start.x, end.y - start.y);
    if (length < MIN_EDGE) return null;

    const middle = toScreen(edgePoint[axis](0));
    // Os textos saem da aresta para fora do cubo.
    const outX = axis === 1 ? -1 : middle.x - width / 2;
    const outY = axis === 1 ? 0 : middle.y - height / 2;
    const size = Math.hypot(outX, outY) || 1;
    const [dx, dy] = [outX / size, outY / size];
    const anchor: Anchor = dx > 0.35 ? "start" : dx < -0.35 ? "end" : "middle";

    const longest = Math.max(...labels[axis].map((label) => label.length)) * CHAR_WIDTH;
    const flatness = Math.abs(end.x - start.x) / length;
    const needed = flatness * longest + (1 - flatness) * 14 + 6;
    const every = Math.max(1, Math.ceil(needed / (length / (ticks[axis].length - 1))));

    const name =
      names[axis].length > NAME_LIMIT ? `${names[axis].slice(0, NAME_LIMIT - 1)}…` : names[axis];
    // Em telas estreitas vai só a letra: os seletores acima dizem qual é a coluna.
    const title = width < NARROW ? letter : `${letter}: ${name}`;
    const reach = axis === 1 ? longest + 16 : 36;

    return (
      <g key={letter}>
        {ticks[axis].map((tick, index) => {
          if (index % every !== 0) return null;
          const position = normalize(tick, axis);
          const at = toScreen(edgePoint[axis](position));
          const text = labels[axis][index];
          // No canto do "chão", o número vertical sobe um pouco para não bater no vizinho.
          const nudge = axis === 1 && Math.abs(position - far[1]) < 1e-9 ? far[1] * 7 : 0;
          const place = inside(
            at.x + dx * 13,
            at.y + dy * 13 + 4 + nudge,
            anchor,
            text,
            width,
            height,
          );
          return (
            <text key={index} {...place}>
              {text}
            </text>
          );
        })}
        <text
          className="axis-name"
          {...inside(
            middle.x + dx * reach,
            // O nome do eixo vertical fica acima dele, para não cobrir os números.
            axis === 1 ? Math.min(start.y, end.y) - 14 : middle.y + dy * reach + 4,
            axis === 1 ? "middle" : anchor,
            title,
            width,
            height,
          )}
        >
          <title>{names[axis]}</title>
          {title}
        </text>
      </g>
    );
  });

  const radius = width < 420 ? 3.5 : 4.5;
  const drawn = points
    .map((values, index) => ({
      index,
      ...toScreen([normalize(values[0], 0), normalize(values[1], 1), normalize(values[2], 2)]),
    }))
    .sort((a, b) => a.depth - b.depth); // os de trás são desenhados primeiro

  const activeValues = active === null ? undefined : points[active];
  const activePoint = drawn.find((point) => point.index === active);
  const shadow =
    activeValues &&
    toScreen([normalize(activeValues[0], 0), far[1], normalize(activeValues[2], 2)]);

  /** Ponto mais próximo do ponteiro (no empate, o da frente). */
  function nearest(event: PointerEvent<SVGSVGElement>): number | null {
    const bounds = event.currentTarget.getBoundingClientRect();
    const x = event.clientX - bounds.left;
    const y = event.clientY - bounds.top;
    let best: number | null = null;
    let bestDistance = HOVER_RADIUS;
    for (const point of drawn) {
      const distance = Math.hypot(point.x - x, point.y - y);
      if (distance <= bestDistance) {
        best = point.index;
        bestDistance = distance;
      }
    }
    return best;
  }

  function handleDown(event: PointerEvent<SVGSVGElement>) {
    if (event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = { x: event.clientX, y: event.clientY, view, moved: false };
    setActive(nearest(event));
  }

  function handleMove(event: PointerEvent<SVGSVGElement>) {
    const start = drag.current;
    if (!start) {
      setActive(nearest(event));
      return;
    }
    const x = event.clientX - start.x;
    const y = event.clientY - start.y;
    if (!start.moved && Math.hypot(x, y) < DRAG_THRESHOLD) return;
    start.moved = true;
    setActive(null);
    // No toque, o gesto vertical rola a página; a inclinação fica nos botões.
    const tilt = event.pointerType === "touch" ? 0 : y * DEGREES_PER_PIXEL;
    setView(turn(start.view, x * DEGREES_PER_PIXEL, tilt));
  }

  const endDrag = () => {
    drag.current = null;
  };

  function handleKey(event: KeyboardEvent<SVGSVGElement>) {
    const actions: Record<string, (current: View) => View> = {
      ArrowLeft: (current) => turn(current, -10, 0),
      ArrowRight: (current) => turn(current, 10, 0),
      ArrowUp: (current) => turn(current, 0, 10),
      ArrowDown: (current) => turn(current, 0, -10),
      "+": (current) => turn(current, 0, 0, 1.15),
      "=": (current) => turn(current, 0, 0, 1.15),
      "-": (current) => turn(current, 0, 0, 1 / 1.15),
      Home: () => INITIAL_VIEW,
    };
    const action = actions[event.key];
    if (!action || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    setView(action);
  }

  const control = (label: string, text: string, next: (current: View) => View) => (
    <button
      type="button"
      className="secondary"
      aria-label={label}
      title={label}
      onClick={() => setView(next)}
    >
      {text}
    </button>
  );

  return (
    <section className="panel">
      <h3>Visualização 3D</h3>
      <div className="axis-pickers">
        {AXES.map(({ letter, label }, axis) => (
          <label key={letter}>
            {label}
            <select value={names[axis]} onChange={(event) => chooseAxis(axis, event.target.value)}>
              {scatter.columns.map((name) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
          </label>
        ))}
        {categories.length > 0 && (
          <label>
            Cor por
            <select value={colorName} onChange={(event) => setColorBy(event.target.value)}>
              <option value="">Nenhuma (cor única)</option>
              {categories.map((item) => (
                <option key={item.name} value={item.name}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <div className="view-controls">
        {control("Girar para a esquerda", "←", (current) => turn(current, -15, 0))}
        {control("Girar para a direita", "→", (current) => turn(current, 15, 0))}
        {control("Ver mais de cima", "↑", (current) => turn(current, 0, 15))}
        {control("Ver mais de baixo", "↓", (current) => turn(current, 0, -15))}
        {control("Aproximar", "+", (current) => turn(current, 0, 0, 1.15))}
        {control("Afastar", "−", (current) => turn(current, 0, 0, 1 / 1.15))}
        {control("Voltar à posição inicial", "Posição inicial", () => INITIAL_VIEW)}
      </div>

      {category && (
        <ul className="chart-legend" aria-label={`Cores por ${category.name}`}>
          {legend.map((group) => (
            <li key={group.id}>
              <span
                className="chart-swatch"
                style={{
                  borderColor: group.color,
                  background: group.hollow ? "#ffffff" : group.color,
                }}
              />
              {group.label} <span className="chart-legend-count">({group.count})</span>
            </li>
          ))}
        </ul>
      )}

      <div className="scatter3d-box" ref={boxRef}>
        <svg
          width={width}
          height={height}
          role="img"
          aria-label={`Dispersão 3D de ${names.join(", ")}${category ? `, com cores por ${category.name}` : ""}. Arraste ou use as setas para girar; as teclas + e − mudam o zoom.`}
          tabIndex={0}
          onPointerDown={handleDown}
          onPointerMove={handleMove}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
          onPointerLeave={(event) => {
            if (!drag.current && event.pointerType !== "touch") setActive(null);
          }}
          onKeyDown={handleKey}
        >
          {gridlines.map((line) => (
            <line
              key={line.key}
              className={line.edge ? "edge" : "gridline"}
              x1={line.from.x}
              y1={line.from.y}
              x2={line.to.x}
              y2={line.to.y}
            />
          ))}
          {axisTexts}
          {activePoint && shadow && (
            <g>
              <line
                className="dropline"
                x1={activePoint.x}
                y1={activePoint.y}
                x2={shadow.x}
                y2={shadow.y}
              />
              <circle className="shadow" cx={shadow.x} cy={shadow.y} r={3} />
            </g>
          )}
          {drawn.map((point, order) => (
            <circle
              // A chave segue a ordem de desenho: ao girar, só os atributos mudam.
              key={order}
              className="scatter3d-point"
              cx={point.x}
              cy={point.y}
              r={radius * point.scale}
              style={category ? paint(point.index) : undefined}
              // Com cores, a transparência é menor para não confundir as categorias.
              opacity={
                category
                  ? clamp(0.92 + point.depth * 0.08, 0.8, 1)
                  : clamp(0.72 + point.depth * 0.2, 0.45, 1)
              }
            />
          ))}
          {activePoint && (
            <circle
              className="scatter-active"
              cx={activePoint.x}
              cy={activePoint.y}
              r={7}
              style={category ? { ...paint(activePoint.index), stroke: "#191919" } : undefined}
            />
          )}
        </svg>
        {activePoint && activeValues && (
          <div
            className={activePoint.x > width / 2 ? "chart-tooltip left" : "chart-tooltip"}
            style={{ left: activePoint.x, top: activePoint.y }}
            role="status"
          >
            {names.map((name, axis) => (
              <span key={name}>
                <strong>{formatShort(activeValues[axis], years.has(name))}</strong> {name}
              </span>
            ))}
            {category && (
              <span key="cor">
                <strong>{categoryLabel(activePoint.index)}</strong> {category.name}
              </span>
            )}
          </div>
        )}
      </div>

      <p className="chart-caption">
        Arraste para girar. Pontos maiores estão mais perto de você; para ler valores, passe
        o mouse ou toque num ponto.
        {category &&
          category.values.length > 4 &&
          " Só três cores se distinguem bem com os pontos misturados; as demais categorias ficam em cinza, com o nome ao passar o mouse."}
        {categories.length === 0 && " Esta base não tem coluna de categoria para colorir."}
        {points.length === 0 && " Nenhuma linha tem os três valores preenchidos."}
        {scatter.total_rows > scatter.rows.length &&
          ` Amostra de ${scatter.rows.length} das ${scatter.total_rows.toLocaleString("pt-BR")} linhas.`}
      </p>
      <details>
        <summary>Ver os pontos em tabela</summary>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                {names.map((name) => (
                  <th key={name}>{name}</th>
                ))}
                {category && <th>{category.name}</th>}
              </tr>
            </thead>
            <tbody>
              {points.slice(0, TABLE_ROWS).map((values, index) => (
                <tr key={index}>
                  {values.map((value, axis) => (
                    <td key={axis}>{formatShort(value, years.has(names[axis]))}</td>
                  ))}
                  {category && <td>{categoryLabel(index)}</td>}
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
