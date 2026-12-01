import {
  Activity,
  ArrowRight,
  Beaker,
  Braces,
  ChartNoAxesColumnIncreasing,
  CheckCheck,
  FlaskConical,
  GitBranch,
  Layers3,
  Plus,
  Terminal,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  fmt,
  when,
  type Mode,
  type Page,
  type Summary,
  type Row,
  type Metric,
} from "./api";

export function HistoryTable({
  items,
  select,
}: {
  items: Summary[];
  select: (id: string) => void;
}) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {["Programa", "Estrategia", "Origen", "Estado", "Fecha", ""].map(
              (s, i) => (
                <th key={i}>{s}</th>
              ),
            )}
          </tr>
        </thead>
        <tbody>
          {items.map((r) => (
            <tr key={r.id}>
              <td>
                <b>{r.settings.case}</b>
                <small>{r.id.slice(0, 8)}</small>
              </td>
              <td>{r.settings.strategy.split("").join(" + ")}</td>
              <td>
                <span className={"tag " + r.settings.mode}>
                  {r.settings.mode === "demo" ? "Demostración" : "Real"}
                </span>
              </td>
              <td>{r.status}</td>
              <td>{when(r.date)}</td>
              <td>
                <button
                  className="icon"
                  aria-label={"Abrir " + r.id}
                  onClick={() => select(r.id)}
                >
                  <ArrowRight size={16} />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {!items.length && (
        <div className="empty">
          <FlaskConical />
          <p>Aún no hay experimentos en esta vista.</p>
        </div>
      )}
    </div>
  );
}
export function mean(rows: Row[], key: Metric) {
  const values = rows.map((r) => r[key]).filter((x): x is number => x != null);
  return values.length
    ? values.reduce((a, b) => a + b, 0) / values.length
    : null;
}
export function Overview({
  items,
  mode,
  setMode,
  go,
  select,
}: {
  items: Summary[];
  mode: Mode;
  setMode: (m: Mode) => void;
  go: (p: Page) => void;
  select: (id: string) => void;
}) {
  const group = items.filter((x) => x.settings.mode === mode),
    complete = group.filter((x) => x.status === "completo"),
    rows = complete.flatMap((x) => x.rows);
  const hasControl = rows.some((r) => r.strategy === "C");
  const chart = (["line", "branch", "valid_rate"] as const).map((k) => ({
    C: mean(
      rows.filter((r) => r.strategy === "C"),
      k,
    ),
    name: { line: "Líneas", branch: "Ramas", valid_rate: "Válidas" }[k],
    A: mean(
      rows.filter((r) => r.strategy === "A"),
      k,
    ),
    B: mean(
      rows.filter((r) => r.strategy === "B"),
      k,
    ),
  }));
  const tiles = [
    { label: "Experimentos", value: complete.length, icon: Beaker },
    {
      label: "Pruebas generadas",
      value: rows.reduce((n, r) => n + (r.count ?? 0), 0),
      icon: Braces,
    },
    {
      label: "Cobertura media",
      value: fmt(mean(rows, "line"), "%"),
      icon: ChartNoAxesColumnIncreasing,
    },
    {
      label: "Mutación media",
      value: fmt(mean(rows, "mutation"), "%"),
      icon: GitBranch,
    },
    {
      label: "Pruebas válidas",
      value: fmt(mean(rows, "valid_rate"), "%"),
      icon: CheckCheck,
    },
  ];
  return (
    <>
      <div className="hero">
        <div className="hero-copy">
          <div className="hero-kicker">
            <FlaskConical size={16} /> Laboratorio de pruebas unitarias
          </div>
          <h2>
            Generación directa y<br />
            con retroalimentación
          </h2>
          <button className="light" onClick={() => go("Nuevo experimento")}>
            <Plus size={16} /> Nuevo experimento
          </button>
        </div>
        <div
          className="diagram"
          aria-label="Un módulo Python se evalúa con las estrategias A y B"
        >
          <span className="source-node">
            <Terminal size={25} />
            <code>subject.py</code>
          </span>
          <div className="fork" />
          <div className="strategies">
            <span>
              <i>A</i>Directa
            </span>
            <span>
              <i>B</i>Con revisión
            </span>
          </div>
        </div>
      </div>
      <div className="section-head">
        <h2>
          <Activity size={18} /> Indicadores
        </h2>
        <div className="seg">
          {(["real", "demo"] as const).map((m) => (
            <button
              key={m}
              className={m === mode ? "on" : ""}
              onClick={() => setMode(m)}
            >
              {m === "real" ? "Datos reales" : "Demostración"}
            </button>
          ))}
        </div>
      </div>
      <div className="tiles">
        {tiles.map(({ label, value, icon: Icon }) => (
          <div className="tile" key={label}>
            <Icon size={18} />
            <strong>{value}</strong>
            <span>{label}</span>
          </div>
        ))}
      </div>
      <div className="overview-grid">
        <section className="card">
          <div className="section-head">
            <h3>Comparación de estrategias</h3>
            <div className="legend">
              <i /> A <i style={{ background: "#57b7bb" }} /> B{" "}
              {hasControl && (
                <>
                  <i style={{ background: "#9061ab" }} /> C
                </>
              )}
            </div>
          </div>
          {rows.length ? (
            <ResponsiveContainer width="100%" height={190}>
              <BarChart data={chart} barGap={4}>
                <CartesianGrid vertical={false} strokeDasharray="3 4" />
                <XAxis dataKey="name" />
                <YAxis domain={[0, 100]} unit="%" />
                <Tooltip />
                <Bar
                  isAnimationActive={false}
                  dataKey="A"
                  fill="#3066d6"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  isAnimationActive={false}
                  dataKey="B"
                  fill="#57b7bb"
                  radius={[4, 4, 0, 0]}
                />
                {hasControl && (
                  <Bar
                    isAnimationActive={false}
                    dataKey="C"
                    fill="#9061ab"
                    radius={[4, 4, 0, 0]}
                  />
                )}
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="empty grid-bg">
              <ChartNoAxesColumnIncreasing />
              <p>La comparación aparecerá al completar una ejecución.</p>
            </div>
          )}
        </section>
        <section className="card">
          <h3>Condiciones del experimento</h3>
          <div className="method">
            <i>A</i>
            <div>
              <b>Generación directa</b>
              <p>Una solicitud al modelo y evaluación de la suite inicial.</p>
            </div>
          </div>
          <div className="method">
            <i>B</i>
            <div>
              <b>Con retroalimentación</b>
              <p>
                Revisión iterativa con errores de ejecución y cobertura
                pendiente.
              </p>
            </div>
          </div>
        </section>
      </div>
      <section className="card">
        <div className="section-head">
          <h3>
            <Layers3 size={17} /> Historial reciente
          </h3>
          <button className="link" onClick={() => go("Historial")}>
            Ver historial <ArrowRight size={14} />
          </button>
        </div>
        <HistoryTable items={group.slice(0, 4)} select={select} />
      </section>
    </>
  );
}
