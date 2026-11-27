import { useEffect, useRef, useState } from "react";
import { ColumnProfile, DatasetAnalysis, HistogramBin, KIND_LABELS } from "../lib/analysis";
import { isYear } from "../lib/columns";
import { formatCell, formatNumber, plural } from "../lib/format";
import BoxPlots from "./BoxPlots";
import Comparison from "./Comparison";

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
  if (abs > 0 && abs < 0.001) return value.toExponential(1).replace(".", ",");
  const digits = abs >= 10 ? 1 : abs >= 1 ? 2 : 4;
  const text = value
    .toFixed(digits)
    .replace(/0+$/, "")
    .replace(/\.$/, "");
  return text.replace(".", ",");
}

// Larguras aproximadas, em px, para decidir se os rótulos cabem sob as barras.
const BAR_GAP = 4;
const textWidth = (text: string, digit: number) =>
  [...text].reduce((sum, char) => sum + (/\d/.test(char) ? digit : digit * 0.55), 0);

/** Limites do eixo: números grandes ficam compactos ("200 mi") se não repetirem. */
function edgeFormatter(bins: HistogramBin[]): (value: number) => string {
  const edges = [...new Set(bins.flatMap((bin) => [bin.start, bin.end]))];
  const largest = Math.max(...edges.map(Math.abs));
  if (largest >= 10000 && largest < 1e15) {
    const compact = new Intl.NumberFormat("pt-BR", {
      notation: "compact",
      maximumFractionDigits: 1,
    });
    if (new Set(edges.map((edge) => compact.format(edge))).size === edges.length) {
      return (value) => compact.format(value);
    }
  }
  return formatEdge;
}

/**
 * Gráfico de distribuição (histograma) de uma coluna numérica contínua (Spec 0007).
 * As faixas vêm prontas do backend (`build_histogram` com larguras redondas);
 * aqui renderiza: eixo de ocorrências, barras com altura proporcional à contagem,
 * faixa de valores sob cada barra (intervalo completo quando couber, senão só o
 * valor inicial, pulando rótulos se preciso), tooltip com contagem/percentual e
 * legenda com média, mediana, desvio e nº de valores não nulos. Quando as
 * contagens não cabem lado a lado, elas ficam na vertical.
 */
function Histogram({ profile }: { profile: ColumnProfile }) {
  const bins = profile.histogram ?? [];
  const chartRef = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(260);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(chart);
    return () => observer.disconnect();
  }, []);

  if (bins.length === 0) return null;

  const maxCount = Math.max(...bins.map((bin) => bin.count), 1);
  const totalCount = bins.reduce((sum, bin) => sum + bin.count, 0) || 1;
  const first = bins[0];
  const last = bins[bins.length - 1];
  const edge = edgeFormatter(bins);
  const slot = (width + BAR_GAP) / bins.length;
  const widest = (texts: string[], digit: number) =>
    Math.max(...texts.map((text) => textWidth(text, digit)));
  const counts = bins.map((bin) => bin.count.toLocaleString("pt-BR"));
  const upright = widest(counts, 7.2) + 1 > slot;
  // `start === end` é uma barra de um único valor.
  const ranges = bins.map((bin) =>
    bin.start === bin.end ? edge(bin.start) : `${edge(bin.start)}–${edge(bin.end)}`,
  );
  const labels =
    widest(ranges, 5.6) + 3 <= slot ? ranges : bins.map((bin) => edge(bin.start));
  const every = Math.max(1, Math.ceil((widest(labels, 5.6) + 3) / slot));
  const yearly = isYear(profile);

  return (
    <div className="histogram-block">
      <div className="histogram-axis">
        <span>↑ ocorrências (nº de linhas na faixa)</span>
        <span>máx. {maxCount.toLocaleString("pt-BR")}</span>
      </div>
      <div
        ref={chartRef}
        className={upright ? "histogram upright" : "histogram"}
        role="img"
        aria-label={`Distribuição de ${profile.name}: faixas de ${formatEdge(first.start)} a ${formatEdge(last.end)} com contagem de linhas`}
      >
        {bins.map((bin, index) => {
          const pct = (bin.count / totalCount) * 100;
          const values =
            bin.start === bin.end
              ? formatEdge(bin.start)
              : `entre ${formatEdge(bin.start)} e ${formatEdge(bin.end)}`;
          return (
            <div key={index} className="histogram-col">
              <div className="histogram-bar-area">
                <div
                  className="histogram-bar"
                  style={{ height: `${(bin.count / maxCount) * 100}%` }}
                  title={`${profile.name}: ${plural(bin.count, "linha", "linhas")} (${pct.toFixed(1).replace(".", ",")}%) com valor ${values}`}
                />
              </div>
              <span className="histogram-count">{counts[index]}</span>
              <span className="histogram-range" title={`${profile.name}: ${values}`}>
                {index % every === 0 ? labels[index] : "\u00a0"}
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
          {edge(first.start)} – {edge(last.end)}
        </span>
      </div>
      <p className="chart-caption">
        média {formatNumber(profile.mean, yearly)} · mediana{" "}
        {formatNumber(profile.median, yearly)} · desvio {formatNumber(profile.std)} ·{" "}
        {plural(profile.non_null, "valor", "valores")}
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

  const long = values.some((item) => item.value.length > 10);

  return (
    <ul className={long ? "top-values long" : "top-values"}>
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
              {item.count.toLocaleString("pt-BR")}{" "}
              <span className="top-value-pct">({pct}%)</span>
            </span>
          </li>
        );
      })}
    </ul>
  );
}

/** Resumo, perfil por coluna, gráficos e pré-visualização de uma base (Spec 0007). */
export default function AnalysisView({ analysis }: { analysis: DatasetAnalysis }) {
  return (
    <>
      <section className="summary-grid">
        <SummaryCard
          label={analysis.rows === 1 ? "Linha" : "Linhas"}
          value={analysis.rows.toLocaleString("pt-BR")}
        />
        <SummaryCard
          label={analysis.columns === 1 ? "Coluna" : "Colunas"}
          value={analysis.columns.toLocaleString("pt-BR")}
        />
        <SummaryCard
          label={analysis.missing_cells === 1 ? "Célula ausente" : "Células ausentes"}
          value={analysis.missing_cells.toLocaleString("pt-BR")}
          hint={`${analysis.missing_pct.toLocaleString("pt-BR")}% da base`}
        />
        <SummaryCard
          label={analysis.duplicate_rows === 1 ? "Linha duplicada" : "Linhas duplicadas"}
          value={analysis.duplicate_rows.toLocaleString("pt-BR")}
        />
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
                  <td>{profile.non_null.toLocaleString("pt-BR")}</td>
                  <td className={profile.missing > 0 ? "missing" : undefined}>
                    {profile.missing > 0
                      ? `${profile.missing.toLocaleString("pt-BR")} (${profile.missing_pct.toLocaleString("pt-BR")}%)`
                      : "0"}
                  </td>
                  <td>{profile.unique.toLocaleString("pt-BR")}</td>
                  <td>{formatNumber(profile.mean, isYear(profile))}</td>
                  <td>{formatNumber(profile.min, isYear(profile))}</td>
                  <td>{formatNumber(profile.max, isYear(profile))}</td>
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
                cada barra conta as linhas com esse valor ·{" "}
                {plural(profile.non_null, "linha não nula", "linhas não nulas")} na coluna
              </p>
            </div>
          ))}
      </section>

      {analysis.correlation && analysis.scatter ? (
        <Comparison
          profiles={analysis.profiles}
          correlation={analysis.correlation}
          scatter={analysis.scatter}
        />
      ) : (
        <BoxPlots profiles={analysis.profiles} />
      )}

      <section className="panel">
        <h3>
          Pré-visualização (
          {analysis.preview.length === 1
            ? "primeira linha"
            : `primeiras ${analysis.preview.length} linhas`}
          )
        </h3>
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
                    <td key={name}>{formatCell(row[name])}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
