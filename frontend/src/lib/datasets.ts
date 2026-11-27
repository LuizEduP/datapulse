/** Tipos espelhando os schemas Pydantic do módulo `/datasets` (Specs 0056/0057). */

import { ColumnKind, DatasetAnalysis, PreviewCell } from "./analysis";

export type PublicUser = {
  id: number;
  name: string;
  picture: string | null;
};

export type CommentOut = {
  id: number;
  body: string;
  author: PublicUser;
  can_delete: boolean;
  created_at: string;
};

export type DatasetOut = {
  id: number;
  filename: string;
  format: string;
  source: "iris" | "upload";
  row_count: number;
  column_count: number;
  column_names: string[];
  description: string;
  owner: PublicUser | null;
  is_owner: boolean;
  comment_count: number;
  created_at: string;
};

export type DatasetCreated = {
  dataset: DatasetOut;
  analysis: DatasetAnalysis;
};

export type FilterOp =
  | "eq"
  | "ne"
  | "contains"
  | "gt"
  | "gte"
  | "lt"
  | "lte"
  | "between"
  | "is_null"
  | "not_null";

export type DatasetFilter = {
  column: string;
  op: FilterOp;
  value?: string | number | boolean | null;
  min_value?: number | null;
  max_value?: number | null;
};

export type ExportFormat = "csv" | "xlsx";

export type DatasetQueryResponse = {
  columns: string[];
  rows: Record<string, PreviewCell>[];
  total_rows: number;
  truncated: boolean;
};

export type ExportPresetOut = {
  id: number;
  name: string;
  columns: string[] | null;
  filters: DatasetFilter[];
  format: string;
  created_at: string;
};

export const OP_LABELS: Record<FilterOp, string> = {
  eq: "é igual a",
  ne: "é diferente de",
  contains: "contém",
  gt: "maior que",
  gte: "maior ou igual a",
  lt: "menor que",
  lte: "menor ou igual a",
  between: "entre",
  is_null: "está vazio",
  not_null: "não está vazio",
};

/** Operadores oferecidos para cada tipo de coluna. */
export function opsForKind(kind: ColumnKind): FilterOp[] {
  switch (kind) {
    case "number":
      return ["eq", "ne", "gt", "gte", "lt", "lte", "between", "is_null", "not_null"];
    case "boolean":
      return ["eq", "ne", "is_null", "not_null"];
    case "datetime":
      return ["eq", "contains", "is_null", "not_null"];
    default:
      return ["eq", "ne", "contains", "is_null", "not_null"];
  }
}

/** Operadores que não usam campo de valor. */
export const NULLARY_OPS: FilterOp[] = ["is_null", "not_null"];
