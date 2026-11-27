/**
 * Cores por categoria nos pontos (Spec 0061). Com os pontos misturados, só três
 * cores da paleta continuam distinguíveis entre si (inclusive para daltônicos);
 * as demais categorias ficam em cinza.
 */
const COLORS = ["#257de0", "#f47230", "#00b894"];
const GRAY = "#7d7d7d";

const OTHER = COLORS.length;
const MISSING = OTHER + 1;

export type Group = { label: string; color: string; hollow: boolean };

/** Grupo de um ponto: 0–2 têm cor própria, depois "outros" e "sem valor". */
export function groupOf(code: number | null): number {
  return code === null ? MISSING : Math.min(code, OTHER);
}

/** Cor e nome de cada grupo, na ordem da legenda. */
export function groups(values: string[]): Group[] {
  const rest = values.length - COLORS.length;
  const named = COLORS.map((color, i) => ({ label: values[i] ?? "", color, hollow: false }));
  return [
    ...named,
    {
      // Sobrando uma só categoria, ela aparece pelo próprio nome.
      label: rest === 1 ? values[OTHER] : `Outras ${rest} categorias`,
      color: GRAY,
      hollow: false,
    },
    { label: "Sem valor", color: GRAY, hollow: true },
  ];
}
