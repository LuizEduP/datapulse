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

export type BoxStats = {
  q1: number;
  median: number;
  q3: number;
  whisker_low: number;
  whisker_high: number;
  outlier_count: number;
  outlier_values: number[];
};

export type Correlation = {
  columns: string[];
  matrix: (number | null)[][];
  total_columns: number;
};

/** `codes` aponta, linha a linha da amostra, para a posição em `values`. */
export type CategoryColumn = {
  name: string;
  values: string[];
  codes: (number | null)[];
};

export type ScatterSample = {
  columns: string[];
  rows: (number | null)[][];
  total_rows: number;
  categories?: CategoryColumn[];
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
  box?: BoxStats | null;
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
  correlation?: Correlation | null;
  scatter?: ScatterSample | null;
};

export const KIND_LABELS: Record<ColumnKind, string> = {
  number: "Numérico",
  text: "Texto",
  boolean: "Booleano",
  datetime: "Data",
  unknown: "Desconhecido",
};
