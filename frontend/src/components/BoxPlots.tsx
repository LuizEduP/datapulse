import { ColumnProfile } from "../lib/analysis";
import { isYear } from "../lib/columns";
import { formatShort, plural } from "../lib/format";

/**
 * Boxplot de cada coluna numérica contínua (Spec 0060). Cada linha usa a própria
 * escala, porque as colunas costumam ter unidades diferentes.
 */
export default function BoxPlots({ profiles }: { profiles: ColumnProfile[] }) {
  const columns = profiles.filter((profile) => profile.box);
  if (columns.length === 0) return null;

  return (
    <section className="panel">
      <h3>Boxplot e valores atípicos</h3>
      <p className="chart-caption">
        A caixa reúne a metade central dos valores e o traço dentro dela é a mediana. A linha
        vai até o último valor típico; os pontos soltos são atípicos. Cada coluna usa a própria
        escala.
      </p>
      <ul className="boxplot-list">
        {columns.map((profile) => {
          const box = profile.box!;
          const show = (value: number) => formatShort(value, isYear(profile));
          const min = profile.min ?? box.whisker_low;
          const max = profile.max ?? box.whisker_high;
          const position = (value: number) =>
            max > min ? ((value - min) / (max - min)) * 100 : 50;
          const span = (from: number, to: number) => ({
            left: `${position(from)}%`,
            width: `${position(to) - position(from)}%`,
          });
          const summary =
            `${profile.name}: 1º quartil ${show(box.q1)}, mediana ` +
            `${show(box.median)}, 3º quartil ${show(box.q3)}, ` +
            plural(box.outlier_count, "atípico", "atípicos");

          return (
            <li key={profile.name}>
              <div className="boxplot-head">
                <strong title={profile.name}>{profile.name}</strong>
                <span>
                  mediana {show(box.median)} ·{" "}
                  {plural(box.outlier_count, "atípico", "atípicos")}
                </span>
              </div>
              <div className="boxplot-track" role="img" aria-label={summary} title={summary}>
                <span className="boxplot-whisker" style={span(box.whisker_low, box.whisker_high)} />
                <span className="boxplot-cap" style={{ left: `${position(box.whisker_low)}%` }} />
                <span className="boxplot-cap" style={{ left: `${position(box.whisker_high)}%` }} />
                <span className="boxplot-box" style={span(box.q1, box.q3)} />
                <span className="boxplot-median" style={{ left: `${position(box.median)}%` }} />
                {box.outlier_values.map((value, index) => (
                  <span
                    key={index}
                    className="boxplot-outlier"
                    style={{ left: `${position(value)}%` }}
                    title={`${profile.name}: valor atípico ${show(value)}`}
                  />
                ))}
              </div>
              <div className="boxplot-scale">
                <span>{show(min)}</span>
                <span>{show(max)}</span>
              </div>
            </li>
          );
        })}
      </ul>
      <details>
        <summary>Ver os números em tabela</summary>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Coluna</th>
                <th>Mín</th>
                <th>1º quartil</th>
                <th>Mediana</th>
                <th>3º quartil</th>
                <th>Máx</th>
                <th>Atípicos</th>
              </tr>
            </thead>
            <tbody>
              {columns.map((profile) => {
                const show = (value: number) => formatShort(value, isYear(profile));
                return (
                  <tr key={profile.name}>
                    <td className="col-name">{profile.name}</td>
                    <td>{show(profile.min ?? 0)}</td>
                    <td>{show(profile.box!.q1)}</td>
                    <td>{show(profile.box!.median)}</td>
                    <td>{show(profile.box!.q3)}</td>
                    <td>{show(profile.max ?? 0)}</td>
                    <td>{profile.box!.outlier_count}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
