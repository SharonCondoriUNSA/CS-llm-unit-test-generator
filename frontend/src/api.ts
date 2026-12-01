export type Mode = "demo" | "real";
export type Page =
  | "Panel general"
  | "Nuevo experimento"
  | "Pruebas generadas"
  | "Comparación"
  | "Historial"
  | "Exportaciones";
export type Config = {
  ready: boolean;
  reason: string;
  model: string;
  version: string;
  cases: {
    id: string;
    title: string;
    kind: string;
    source: string;
    spec: string;
  }[];
};
export type Settings = {
  mode: Mode;
  case: string;
  strategy: string;
  repetitions: number;
  iterations: number;
  mutants: number;
  patience: number;
  source?: string;
  specification?: string;
};
export const metricNames = {
  line: "Cobertura de líneas",
  branch: "Cobertura de ramas",
  mutation: "Puntuación de mutación",
  valid_rate: "Pruebas válidas",
  pass_rate: "Pruebas aprobadas",
  generation_s: "Generación (s)",
  execution_s: "Ejecución (s)",
  feedback_s: "Preparación de retroalimentación (s)",
  mutation_s: "Mutación (s)",
  total_s: "Tiempo total (s)",
  iterations: "Versiones de la suite",
  calls: "Llamadas al modelo",
  calls_physical: "Llamadas físicas únicas",
  tokens_in: "Tokens de entrada",
  tokens_out: "Tokens de salida",
} as const;
export type Metric = keyof typeof metricNames;
export type Row = Record<Metric, number | null> & {
  repeat: number;
  strategy: string;
  count: number | null;
  delta_line: number | null;
  delta_branch: number | null;
  delta_mutation: number | null;
};
export type Summary = {
  id: string;
  date: string;
  status: string;
  settings: Settings;
  model: string;
  version: string;
  sha256: string;
  error: string | null;
  error_category?: string | null;
  rows: Row[];
};
export type Result = {
  count?: number;
  line?: number;
  branch?: number;
  valid_rate?: number;
  pass_rate?: number;
  diagnostic?: string;
  failure_category?: string;
  assertions?: string[];
  tests?: {
    name: string;
    outcome: string;
    failure_category?: string;
    detail?: string;
  }[];
  mutations?: {
    mutation: number | null;
    mutation_lower?: number | null;
    reason: string;
    records: {
      id: number;
      line: number;
      from: string;
      to: string;
      status: string;
      review?: string;
    }[];
  };
};
export type Step = {
  index: number;
  prompt: string;
  code?: string;
  diff?: string;
  initial_diff?: string;
  result?: Result;
  removed?: string[];
  generation_s: number | null;
  execution_s: number | null;
};
export type Detail = Omit<Summary, "rows"> & {
  source: string;
  spec: string;
  runs: {
    repeat: number;
    strategy: string;
    steps: Step[];
    stop: string | null;
  }[];
  events: { time: string; message: string }[];
};
export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch("/api/" + path, options);
  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw Error(
      typeof err.detail === "string"
        ? err.detail
        : "Solicitud rechazada. Revisa los parámetros.",
    );
  }
  return response.json();
}
export const fmt = (value: number | null | undefined, unit = "") =>
  value == null
    ? "N/D"
    : value.toLocaleString("es-PE", { maximumFractionDigits: 2 }) + unit;
export const when = (iso: string) =>
  new Date(iso).toLocaleString("es-PE", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
