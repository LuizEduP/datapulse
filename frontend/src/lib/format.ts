// Números gigantes ou minúsculos ficariam ilegíveis por extenso.
const HUGE = 1e15;
const TINY = 1e-6;

function exponential(value: number): string | null {
  const abs = Math.abs(value);
  if (abs < HUGE && (abs === 0 || abs >= TINY)) return null;
  return value.toExponential(1).replace(".", ",");
}

/**
 * Número no padrão brasileiro para tabelas e legendas. `plain` tira o separador de
 * milhar, para anos não virarem "2.023".
 */
export function formatNumber(
  value: number | null | undefined,
  plain = false,
  digits = 2,
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const extreme = exponential(value);
  if (extreme) return extreme;
  const useGrouping = !plain;
  if (Number.isInteger(value)) return value.toLocaleString("pt-BR", { useGrouping });
  // Valores muito pequenos não podem aparecer como "0,00".
  if (Math.abs(value) < 10 ** -digits) {
    return value.toLocaleString("pt-BR", { maximumSignificantDigits: 2 });
  }
  return value.toLocaleString("pt-BR", {
    useGrouping,
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

/** Contagem com a palavra no singular ou no plural: "1 linha", "4.464 linhas". */
export function plural(value: number, one: string, many: string): string {
  return `${value.toLocaleString("pt-BR")} ${value === 1 ? one : many}`;
}

/** Célula das tabelas de pré-visualização: só muda a apresentação, não a precisão. */
export function formatCell(value: string | number | boolean | null | undefined): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "Verdadeiro" : "Falso";
  return typeof value === "number" ? String(value).replace(".", ",") : value;
}

/** Data e hora no padrão brasileiro. */
export function formatDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** Número no padrão brasileiro, curto (gráficos e eixos). `plain` como em formatNumber. */
export function formatShort(value: number, plain = false): string {
  const extreme = exponential(value);
  if (extreme) return extreme;
  const small = value !== 0 && Math.abs(value) < 1;
  return value.toLocaleString("pt-BR", {
    useGrouping: !plain,
    ...(small ? { maximumSignificantDigits: 3 } : { maximumFractionDigits: 2 }),
  });
}
