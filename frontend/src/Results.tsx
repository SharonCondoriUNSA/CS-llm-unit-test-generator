import { useState } from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  Legend,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  XAxis,
  YAxis,
} from "recharts";
import {
  Download,
  FileCode2,
  FileJson,
  FileSpreadsheet,
  FileText,
} from "lucide-react";
import {
  api,
  fmt,
  metricNames,
  when,
  type Detail,
  type Metric,
  type Row,
  type Summary,
} from "./api";

const failureLabels: Record<string, string> = {
  assertion_failure: "Aserción fallida",
  program_error: "Error del módulo probado",
  test_error: "Error de la prueba generada",
  test_setup_error: "Error en setup o teardown",
  suite_collection_error: "Error al recolectar pruebas",
  uncollected: "Prueba no recolectada",
  not_run: "Prueba no ejecutada",
  skipped: "Prueba omitida",
  suite_without_tests: "La suite no contiene pruebas",
  suite_syntax_error: "Error de sintaxis en la suite",
  test_timeout: "Tiempo de ejecución agotado",
  pytest_internal_error: "Error interno de pytest",
  provider_error: "Error del proveedor LLM",
  infrastructure_error: "Error de Docker o del runner",
  evaluation_error: "Error al evaluar la suite",
  service_error: "Error del servicio",
  none: "Sin fallo",
};

function failureLabel(code: string) {
  return failureLabels[code] ?? code;
}

export function Downloads({ d }: { d: Detail }) {
  const formats = [
    ["csv", "Tabla por ejecución", FileSpreadsheet],
    ["programas", "Consolidado por programa", FileSpreadsheet],
    ["estrategias", "Resumen por estrategia", FileSpreadsheet],
    ["json", "Registro reproducible completo", FileJson],
    ["html", "Informe para impresión", FileText],
  ] as const;
  return (
    <section className="card">
      <h2>Archivos del experimento</h2>
      <div className="downloads">
        {formats.map(([type, title, Icon]) => (
          <a
            className="download"
            key={type}
            href={"/api/experiments/" + d.id + "/export/" + type}
          >
            <Icon size={22} />
            <span>
              {title}
              <small>
                {["programas", "estrategias"].includes(type)
                  ? "CSV"
                  : type.toUpperCase()}
              </small>
            </span>
            <Download size={16} />
          </a>
        ))}
      </div>
    </section>
  );
}
export function Comparison({
  d,
  summary,
}: {
  d: Detail;
  summary: Summary | undefined;
}) {
  const [metric, setMetric] = useState<Metric>("line"),
    [strategy, setStrategy] = useState("Todas");
  const data = (summary?.rows ?? [])
    .filter((r) => strategy === "Todas" || r.strategy === strategy)
    .map((r) => ({ ...r, name: r.strategy + " · R" + r.repeat }));
  const evolution = d.runs
    .filter((r) => strategy === "Todas" || r.strategy === strategy)
    .flatMap((r) =>
      r.steps.map((s) => ({
        name: r.strategy + " · R" + r.repeat + " · V" + s.index,
        lines: s.result?.line,
        branches: s.result?.branch,
        mutation: s.result?.mutations?.mutation,
      })),
    );
  const pairMetric = ["line", "branch", "mutation"].includes(metric)
    ? metric
    : null;
  const paired = (r: Row, arm: "A" | "C") =>
    pairMetric
      ? (r[`paired_delta_${arm}_${pairMetric}` as keyof typeof r] as
          | number
          | null
          | undefined)
      : null;
  const pairedRows = (summary?.rows ?? [])
    .filter((r) => r.strategy === "B")
    .map((r) => ({
      name: "B · R" + r.repeat,
      deltaA: paired(r, "A"),
      deltaC: paired(r, "C"),
    }));
  return (
    <>
      <section className="card">
        <div className="section-head">
          <h2>Métricas por ejecución</h2>
          <div className="filters">
            <label>
              Estrategia
              <select
                value={strategy}
                onChange={(e) => setStrategy(e.target.value)}
              >
                {["Todas", "A", "B", "C"].map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <label>
              Indicador
              <select
                value={metric}
                onChange={(e) => setMetric(e.target.value as Metric)}
              >
                {Object.entries(metricNames).map(([k, n]) => (
                  <option key={k} value={k}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </div>
        {data.some((r) => r[metric] != null) ? (
          <ResponsiveContainer width="100%" height={210}>
            <BarChart data={data}>
              <CartesianGrid vertical={false} strokeDasharray="3 4" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar
                dataKey={metric}
                name={metricNames[metric]}
                fill="#3471cf"
                radius={[5, 5, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <p className="empty">Medición no disponible para esta selección.</p>
        )}
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Ejecución",
                  "Indicador",
                  "B−A pareado (pp)",
                  "B−C pareado (pp)",
                  "Δ líneas (pp)",
                  "Δ ramas (pp)",
                  "Δ mutación (pp)",
                ].map((t) => (
                  <th key={t}>{t}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((r) => (
                <tr key={r.name}>
                  <td>{r.name}</td>
                  <td>{fmt(r[metric])}</td>
                  <td>{fmt(paired(r, "A"))}</td>
                  <td>{fmt(paired(r, "C"))}</td>
                  <td>{fmt(r.delta_line)}</td>
                  <td>{fmt(r.delta_branch)}</td>
                  <td>{fmt(r.delta_mutation)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section className="card">
        <h2>Diferencias pareadas de B por repetición</h2>
        {pairMetric &&
        pairedRows.some((r) => r.deltaA != null || r.deltaC != null) ? (
          <ResponsiveContainer width="100%" height={210}>
            <BarChart data={pairedRows}>
              <CartesianGrid vertical={false} strokeDasharray="3 4" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="deltaA" name="B−A (pp)" fill="#3471cf" />
              <Bar dataKey="deltaC" name="B−C (pp)" fill="#21868b" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <p className="empty">
            No hay repeticiones B pareadas para el indicador seleccionado.
          </p>
        )}
      </section>
      <section className="card">
        <h2>Evolución por versión</h2>
        {d.runs
          .filter((r) => strategy === "Todas" || r.strategy === strategy)
          .map((r) => (
            <div key={r.strategy + r.repeat}>
              <p className="muted">
                {r.strategy} · Repetición {r.repeat} · {r.stop}
              </p>
              <ResponsiveContainer width="100%" height={155}>
                <LineChart
                  data={evolution.filter((s) =>
                    s.name.startsWith(r.strategy + " · R" + r.repeat + " ·"),
                  )}
                >
                  <CartesianGrid strokeDasharray="3 4" />
                  <XAxis dataKey="name" />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Line dataKey="lines" name="Líneas (%)" stroke="#3066d6" />
                  <Line dataKey="branches" name="Ramas (%)" stroke="#21868b" />
                  <Line
                    dataKey="mutation"
                    name="Mutación (%)"
                    stroke="#854eaa"
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ))}
      </section>
    </>
  );
}
export function Tests({ d, refresh }: { d: Detail; refresh: () => void }) {
  const [runIndex, chooseRun] = useState(0),
    [version, chooseVersion] = useState(-1),
    [tab, setTab] = useState("Código");
  const run = d.runs[runIndex],
    steps = run?.steps ?? [],
    step = steps[version] ?? steps.at(-1);
  const [msg, setMsg] = useState(""),
    [mutant, setMutant] = useState(0),
    [why, setWhy] = useState(""),
    [decision, setDecision] = useState("distinto");
  function download() {
    if (!step?.code) return;
    const u = URL.createObjectURL(
        new Blob([step.code], { type: "text/x-python" }),
      ),
      a = document.createElement("a");
    a.href = u;
    a.download =
      "test_" +
      d.settings.case.replace(/\.py$/, "") +
      "_" +
      run.strategy +
      "_v" +
      step.index +
      ".py";
    a.click();
    setTimeout(() => URL.revokeObjectURL(u), 1000);
  }
  async function review() {
    try {
      await api("experiments/" + d.id + "/equivalence", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mutant, decision, rationale: why }),
      });
      setMsg("Revisión guardada.");
      refresh();
    } catch (e) {
      setMsg(String(e));
    }
  }
  const result = step?.result,
    mut = result?.mutations;
  return (
    <>
      <section className="card">
        <div className="section-head">
          <h2>
            <FileCode2 size={18} /> Suite generada
          </h2>
          <button
            className="secondary"
            disabled={!step?.code}
            onClick={download}
          >
            <Download size={15} /> Descargar .py
          </button>
        </div>
        <div className="filters">
          <label>
            Estrategia y repetición
            <select
              value={runIndex}
              onChange={(e) => {
                chooseRun(+e.target.value);
                chooseVersion(-1);
              }}
            >
              {d.runs.map((r, i) => (
                <option key={i} value={i}>
                  {r.strategy} · Repetición {r.repeat}
                </option>
              ))}
            </select>
          </label>
          <label>
            Versión
            <select
              value={step ? steps.indexOf(step) : ""}
              onChange={(e) => chooseVersion(+e.target.value)}
            >
              {steps.map((s, i) => (
                <option key={i} value={i}>
                  Versión {s.index}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="tabs">
          {["Código", "Diferencias", "Resultados", "Mutantes", "Prompt"].map(
            (t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={tab === t ? "active" : ""}
              >
                {t}
              </button>
            ),
          )}
        </div>
        {tab === "Código" || tab === "Diferencias" || tab === "Prompt" ? (
          <pre>
            {(tab === "Código"
              ? step?.code
              : tab === "Diferencias"
                ? (step?.initial_diff ?? step?.diff)
                : step?.prompt) || "Sin contenido disponible."}
          </pre>
        ) : tab === "Resultados" ? (
          <>
            <p>
              {fmt(result?.count)} casos · {fmt(result?.valid_rate, "%")}{" "}
              válidos · {fmt(result?.pass_rate, "%")} aprobados
            </p>
            {result?.failure_category && (
              <p className="notice">
                Clasificación: {failureLabel(result.failure_category)}
              </p>
            )}
            {result?.diagnostic && <pre>{result.diagnostic}</pre>}
            {!!step?.removed?.length && (
              <p className="notice">
                Casos ausentes en esta versión: {step.removed.join(", ")}
              </p>
            )}
            <ul className="test-list">
              {result?.tests?.map((t, i) => (
                <li key={i}>
                  <b>{t.name}</b>
                  <span>{t.outcome}</span>
                  {t.failure_category && t.failure_category !== "none" && (
                    <small>
                      Clasificación: {failureLabel(t.failure_category)}
                    </small>
                  )}
                  {t.detail && <pre>{t.detail}</pre>}
                </li>
              ))}
            </ul>
            <details>
              <summary>Assertions ({result?.assertions?.length ?? 0})</summary>
              <pre>{result?.assertions?.join("\n")}</pre>
            </details>
          </>
        ) : (
          <>
            <p>
              M3 confirmado: {fmt(mut?.mutation, "%")} · Límite inferior:{" "}
              {fmt(mut?.mutation_lower, "%")}
            </p>
            <p className="muted">{mut?.reason}</p>
            {mut?.records.map((m) => (
              <p key={m.id}>
                #{m.id} · L{m.line} · {m.from} → {m.to} · {m.status} {m.review}
              </p>
            ))}
            {mut?.records.some((m) => m.status === "sobrevive") && (
              <div className="fields">
                <label>
                  ID de sobreviviente
                  <input
                    type="number"
                    min="0"
                    value={mutant}
                    onChange={(e) => setMutant(+e.target.value)}
                  />
                </label>
                <select
                  aria-label="Dictamen"
                  value={decision}
                  onChange={(e) => setDecision(e.target.value)}
                >
                  <option value="distinto">No equivalente</option>
                  <option value="equivalente">Equivalente</option>
                  <option value="pendiente">Pendiente</option>
                </select>
                <label>
                  Justificación
                  <input value={why} onChange={(e) => setWhy(e.target.value)} />
                </label>
                <button
                  className="secondary"
                  disabled={why.trim().length < 4}
                  onClick={review}
                >
                  Guardar dictamen
                </button>
                <p role="status">{msg}</p>
              </div>
            )}
          </>
        )}
      </section>
      <section className="card">
        <h2>
          {d.settings.mode === "real"
            ? "Ficha de replicación"
            : "Ficha de demostración"}
        </h2>
        <dl>
          <dt>Proveedor y modelo</dt>
          <dd>
            {d.settings.mode === "real"
              ? `${d.provider} · ${d.model} · ${d.version}`
              : "Demo local · ficha ilustrativa; no se llamó a un LLM"}
          </dd>
          <dt>Modelo devuelto y fingerprint</dt>
          <dd>
            {d.settings.mode === "real"
              ? `${step?.reported_model || "N/D"} · ${step?.fingerprint || "N/D"}`
              : "No aplica en la demostración"}
          </dd>
          <dt>Parámetros</dt>
          <dd>
            {d.settings.mode === "real"
              ? `Temperatura ${fmt(d.temperature)} · Máximo de tokens ${fmt(d.max_tokens)}`
              : "No aplica en la demostración"}
          </dd>
          <dt>Commit del laboratorio</dt>
          <dd>
            {d.provenance?.repository_commit || "No disponible"}
            {d.provenance?.repository_dirty ? " (con cambios locales)" : ""}
            {d.provenance?.repository_dirty &&
            d.provenance.repository_diff_sha256
              ? ` · diff SHA-256 ${d.provenance.repository_diff_sha256}`
              : ""}
          </dd>
          <dt>Corpus</dt>
          <dd>
            {d.provenance?.source_origin} · {d.provenance?.source_revision}
            {d.provenance?.source_license &&
              ` · ${d.provenance.source_license}`}
            {d.provenance?.source_url && (
              <>
                {" "}
                ·{" "}
                <a href={d.provenance.source_url}>{d.provenance.source_url}</a>
              </>
            )}
          </dd>
          <dt>SHA-256 del módulo</dt>
          <dd>{d.provenance?.source_sha256 || d.sha256}</dd>
          <dt>Imagen Docker</dt>
          <dd>
            {d.settings.mode === "real"
              ? d.provenance?.runner_image_id || "N/D"
              : "No se inició un contenedor en la demostración"}
          </dd>
          <dt>Llamadas físicas únicas en el experimento</dt>
          <dd>
            {d.settings.mode === "real"
              ? fmt(d.physical_calls)
              : "0 · no hubo llamadas al LLM"}
          </dd>
          <dt>Protocolo de prompts</dt>
          <dd>
            {d.settings.mode === "real"
              ? d.prompt_template_version || "N/D"
              : "No se envió ningún prompt a un LLM"}
          </dd>
          <dt>Entorno del runner</dt>
          <dd>
            {d.settings.mode === "real"
              ? `Python ${result?.environment?.python || "N/D"} · pytest ${result?.environment?.pytest || "N/D"} · coverage ${result?.environment?.coverage || "N/D"}`
              : "No se ejecutó pytest ni coverage en la demostración"}
          </dd>
        </dl>
      </section>
      <section className="card">
        <h2>Registro del experimento</h2>
        {d.error && (
          <p role="alert" className="notice">
            {d.error_category && <b>{failureLabel(d.error_category)}: </b>}
            {d.error}
          </p>
        )}
        <ul className="logs">
          {d.events.map((e, i) => (
            <li key={i}>
              <time>{when(e.time)}</time>
              {e.message}
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
