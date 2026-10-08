/** Tipos espelhando os schemas Pydantic do módulo `/analysis` (Spec 0007). */

export type HistogramBin = {
  start: number;
  end: number;
  count: number;
};

export type ValueCount = {
  value: string;
  count: number;
};

export type ColumnKind = "number" | "text" | "boolean" | "datetime" | "unknown";

export type ColumnProfile = {
  name: string;
  kind: ColumnKind;
  non_null: number;
  missing: number;
  missing_pct: number;
  unique: number;
  mean?: number | null;
  std?: number | null;
  min?: number | null;
  max?: number | null;
  median?: number | null;
  top_values?: ValueCount[];
  histogram?: HistogramBin[];
};

export type PreviewCell = string | number | boolean | null;

export type DatasetAnalysis = {
  source: "iris" | "upload";
  filename: string;
  rows: number;
  columns: number;
  column_names: string[];
  missing_cells: number;
  missing_pct: number;
  duplicate_rows: number;
  profiles: ColumnProfile[];
  preview: Record<string, PreviewCell>[];
};

export const KIND_LABELS: Record<ColumnKind, string> = {
  number: "Numérico",
  text: "Texto",
  boolean: "Booleano",
  datetime: "Data",
  unknown: "Desconhecido",
};
