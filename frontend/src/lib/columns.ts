import { ColumnProfile } from "./analysis";

/** Palavras do nome da coluna: "latest_rate_year" ou "AnoModelo" viram partes soltas. */
function words(name: string): string[] {
  return name
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .split(/[^a-z]+/);
}

const has = (profile: ColumnProfile, list: string[]) =>
  words(profile.name).some((word) => list.includes(word));

const within = (profile: ColumnProfile, low: number, high: number) =>
  typeof profile.min === "number" &&
  typeof profile.max === "number" &&
  profile.min >= low &&
  profile.max <= high;

/** Ano ou século: precisa do nome e de valores inteiros com cara de ano. */
export function isYear(profile: ColumnProfile): boolean {
  return (
    has(profile, ["year", "years", "ano", "anos", "century", "seculo"]) &&
    within(profile, 1000, 2999) &&
    Number.isInteger(profile.min) &&
    Number.isInteger(profile.max)
  );
}

function isCoordinate(profile: ColumnProfile): boolean {
  return (
    (has(profile, ["latitude", "lat"]) && within(profile, -90, 90)) ||
    (has(profile, ["longitude", "lon", "lng"]) && within(profile, -180, 180))
  );
}

/** Colunas que situam o registro (quando, onde) em vez de medir algo. */
export const isReference = (profile: ColumnProfile) => isYear(profile) || isCoordinate(profile);

/** Nomes das colunas de ano, que são escritas sem separador de milhar. */
export const yearColumns = (profiles: ColumnProfile[]) =>
  new Set(profiles.filter(isYear).map((profile) => profile.name));
