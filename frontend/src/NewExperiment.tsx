import { useState } from "react";
import { AlertCircle, Braces, FileCode2, Play, Upload } from "lucide-react";
import { api, type Settings, type Config } from "./api";

export function NewExperiment({
  config,
  opened,
}: {
  config: Config;
  opened: (id: string, mode: Settings["mode"]) => void;
}) {
  const [s, set] = useState<Settings>({
    mode: config.ready ? "real" : "demo",
    case: "piloto",
    strategy: "AB",
    iterations: 3,
    repetitions: 1,
    patience: 2,
    mutants: 8,
  });
  const [name, setName] = useState(""),
    [source, setSource] = useState(""),
    [spec, setSpec] = useState(""),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const change = <K extends keyof Settings>(k: K, v: Settings[K]) =>
    set((prev) => ({ ...prev, [k]: v }));
  const entry = config.cases.find((c) => c.id === s.case);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = {
        ...s,
        ...(s.case === "archivo"
          ? { source, case: name, specification: spec }
          : {}),
      };
      const { id } = await api<{ id: string }>("experiments", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      opened(id, s.mode);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit} className="form-grid">
      <section className="card fields">
        <h2>Configuración experimental</h2>
        <label>
          Modelo de generación
          <select
            value={s.mode}
            onChange={(e) =>
              set({
                ...s,
                mode: e.target.value as Settings["mode"],
                case: "piloto",
              })
            }
          >
            <option value="demo">
              Demostración · ficha sin llamadas al LLM
            </option>
            <option value="real">
              {config.model || "Proveedor real"} ·{" "}
              {config.version || "sin configurar"}
            </option>
          </select>
        </label>
        {s.mode === "real" && !config.ready && (
          <p className="notice">
            <AlertCircle size={17} />
            {config.reason}
          </p>
        )}
        <label>
          Programa Python
          <select
            value={s.case}
            onChange={(e) => change("case", e.target.value)}
          >
            {config.cases
              .filter((c) => s.mode === "real" || c.id === "piloto")
              .map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title} · {c.kind}
                </option>
              ))}
            {s.mode === "real" && (
              <option value="archivo">Cargar archivo .py</option>
            )}
          </select>
        </label>
        {s.case === "archivo" && (
          <>
            <label>
              <Upload size={16} /> Archivo local
              <input
                type="file"
                accept=".py"
                required
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  setSource("");
                  if (f) {
                    if (f.size > 60000 || !f.name.endsWith(".py")) {
                      setError("Seleccione un archivo .py de hasta 60 KB.");
                      return;
                    }
                    setName(f.name.replace(/[^\w.-]/g, "_"));
                    setSource(await f.text());
                    setError("");
                  }
                }}
              />
            </label>
            <label>
              Especificación independiente
              <textarea
                value={spec}
                maxLength={4000}
                onChange={(e) => setSpec(e.target.value)}
              />
            </label>
          </>
        )}
        <label>
          Estrategias
          <select
            value={s.strategy}
            onChange={(e) => change("strategy", e.target.value)}
          >
            <option value="AB">A + B · comparación emparejada</option>
            <option value="ABC">A + B + C · con control de presupuesto</option>
            <option value="A">A · Generación directa</option>
            <option value="B">B · Con retroalimentación</option>
            <option value="C">
              C · Generación directa con presupuesto igualado
            </option>
          </select>
        </label>
        {s.strategy === "ABC" && (
          <p className="muted">
            C repite el prompt original sin diagnósticos y recibe el mismo
            número de llamadas que B en cada repetición.
          </p>
        )}
        <div className="input-grid">
          {(
            [
              ["repetitions", "Repeticiones", 1, 10],
              ["iterations", "Versiones máximas (B/C)", 1, 5],
              ["patience", "Versiones sin mejora", 1, 4],
              ["mutants", "Máximo de mutantes", 0, 24],
            ] as const
          ).map(([key, title, min, max]) => (
            <label key={key}>
              {title}
              <input
                type="number"
                min={min}
                max={max}
                required
                value={s[key]}
                disabled={
                  (s.strategy === "A" &&
                    ["patience", "iterations"].includes(key)) ||
                  (s.mode === "demo" && key === "mutants")
                }
                onChange={(e) => change(key, Number(e.target.value))}
              />
            </label>
          ))}
        </div>
        {error && (
          <p role="alert" className="notice">
            {error}
          </p>
        )}
        <button
          type="submit"
          className="primary"
          disabled={
            busy ||
            (s.mode === "real" && !config.ready) ||
            (s.case === "archivo" && !source)
          }
        >
          <Play size={16} />
          {busy ? "Iniciando…" : "Iniciar experimento"}
        </button>
      </section>
      <section className="card">
        <h2>
          <FileCode2 size={19} /> Código fuente
        </h2>
        <p className="muted">{entry?.spec || spec}</p>
        <div className="code-title">
          <Braces size={15} />
          {s.case === "archivo" ? name : s.case + ".py"}
        </div>
        <pre>{s.case === "archivo" ? source : entry?.source}</pre>
      </section>
    </form>
  );
}
