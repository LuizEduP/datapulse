import { formatShort } from "./format";

/** Marcas "redondas" (1, 2, 5 × 10ᵏ) que cobrem os dados. */
export function niceTicks(min: number, max: number, count = 5): number[] {
  const low = min === max ? min - 1 : min;
  const high = min === max ? max + 1 : max;
  const raw = (high - low) / count;
  const base = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * base).find((candidate) => candidate >= raw)!;
  const first = Math.floor(low / step);
  const last = Math.ceil(high / step);
  return Array.from({ length: last - first + 1 }, (_, i) =>
    Number(((first + i) * step).toPrecision(12)),
  );
}

/** Rótulos do eixo: compactos ("10 mil") nos valores grandes, se não repetirem. */
export function tickLabels(ticks: number[], plain = false): string[] {
  if (plain) return ticks.map((tick) => formatShort(tick, true));
  if (Math.max(...ticks.map(Math.abs)) >= 10000) {
    const compact = new Intl.NumberFormat("pt-BR", {
      notation: "compact",
      maximumFractionDigits: 1,
    });
    const labels = ticks.map((tick) => compact.format(tick));
    if (new Set(labels).size === labels.length) return labels;
  }
  return ticks.map((tick) => formatShort(tick));
}
