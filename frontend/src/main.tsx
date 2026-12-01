import { useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  BookOpen,
  ChartColumn,
  ChevronRight,
  CodeXml,
  Database,
  Download,
  FlaskConical,
  History,
  LayoutDashboard,
  Menu,
  PanelLeftClose,
  Plus,
  ShieldCheck,
  SquareTerminal,
  X,
} from "lucide-react";
import {
  api,
  when,
  type Config,
  type Detail,
  type Mode,
  type Page,
  type Summary,
} from "./api";
import { Overview, HistoryTable } from "./Overview";
import { NewExperiment } from "./NewExperiment";
import { Tests, Comparison, Downloads } from "./Results";
import "./style.css";

const pages = [
  ["Panel general", LayoutDashboard],
  ["Nuevo experimento", FlaskConical],
  ["Pruebas generadas", CodeXml],
  ["Comparación", ChartColumn],
  ["Historial", History],
  ["Exportaciones", Download],
] as const;
const desc: Record<Page, string> = {
  "Panel general":
    "Actividad y resultados del laboratorio de pruebas unitarias.",
  "Nuevo experimento":
    "Define el programa, las estrategias y el presupuesto de generación.",
  "Pruebas generadas":
    "Inspecciona las suites, las assertions y la evidencia de ejecución.",
  Comparación: "Examina las diferencias por estrategia, repetición y versión.",
  Historial: "Consulta los experimentos guardados en este equipo.",
  Exportaciones:
    "Descarga tablas, informes y registros para reproducir el análisis.",
};
function App() {
  const [page, setPage] = useState<Page>("Panel general"),
    [config, setConfig] = useState<Config | null>(null),
    [items, setItems] = useState<Summary[]>([]),
    [id, setId] = useState(""),
    [detail, setDetail] = useState<Detail | null>(null),
    [mode, setMode] = useState<Mode>("real"),
    [error, setError] = useState(""),
    [open, setOpen] = useState(false),
    [query, search] = useState(""),
    [rev, bump] = useState(0);
  const refresh = useCallback(() => bump((n) => n + 1), []);
  useEffect(() => {
    let live = true;
    Promise.all([api<Config>("config"), api<Summary[]>("experiments")])
      .then(([c, h]) => {
        if (live) {
          setConfig(c);
          setItems(h);
          setId((prev) => prev || h[0]?.id || "");
          setError("");
        }
      })
      .catch((e) => {
        if (live) setError(String(e));
      });
    return () => {
      live = false;
    };
  }, [rev]);
  useEffect(() => {
    if (!id) return;
    let live = true;
    let timer: ReturnType<typeof setTimeout>;
    async function load() {
      try {
        const d = await api<Detail>("experiments/" + id);
        if (!live) return;
        setDetail(d);
        if (["pendiente", "en curso"].includes(d.status))
          timer = setTimeout(load, 900);
        else {
          const h = await api<Summary[]>("experiments");
          if (live) setItems(h);
        }
      } catch (e) {
        if (live) setError(String(e));
      }
    }
    load();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [id, rev]);
  function go(p: Page) {
    setPage(p);
    setOpen(false);
    window.scrollTo({ top: 0 });
  }
  function select(key: string) {
    setId(key);
    go("Pruebas generadas");
    refresh();
  }
  const chosen = detail?.id === id ? detail : null,
    active = items.find((x) => x.id === id),
    needsDetail = [
      "Pruebas generadas",
      "Comparación",
      "Exportaciones",
    ].includes(page);
  return (
    <div className="shell">
      {open && (
        <button
          className="scrim"
          aria-label="Cerrar menú"
          onClick={() => setOpen(false)}
        />
      )}
      <aside className={open ? "open" : ""}>
        <div className="brand">
          <span>
            <FlaskConical size={22} />
          </span>
          TestLab <em>AI</em>
        </div>
        <button
          className="mobile-close"
          aria-label="Cerrar"
          onClick={() => setOpen(false)}
        >
          <X />
        </button>
        <div className="nav-label">Espacio de trabajo</div>
        <nav>
          {pages.map(([p, Icon]) => (
            <button
              key={p}
              className={page === p ? "current" : ""}
              onClick={() => go(p)}
            >
              <Icon size={18} />
              {p}
            </button>
          ))}
        </nav>
        <div className="side-foot">
          <ShieldCheck size={20} />
          <div>
            Entorno local
            <small>
              {config?.ready
                ? "Evaluador disponible"
                : "Modo demostración disponible"}
            </small>
          </div>
        </div>
      </aside>
      <div className="workspace">
        <header>
          <button
            className="mobile"
            aria-label="Abrir menú"
            onClick={() => setOpen(true)}
          >
            <Menu size={20} />
          </button>
          <PanelLeftClose className="desk" size={17} />
          <span className="divider" />
          <span>Laboratorio</span>
          <ChevronRight size={13} />
          <b>{page}</b>
          <span className="head-local">
            <i /> SQLite local
          </span>
        </header>
        <main>
          <div className="title">
            <div>
              <h1>{page}</h1>
              <p>{desc[page]}</p>
            </div>
            {page === "Historial" && (
              <button
                className="primary"
                onClick={() => go("Nuevo experimento")}
              >
                <Plus size={16} /> Nuevo experimento
              </button>
            )}
          </div>
          {error && (
            <div className="notice" role="alert">
              {error}
              <button className="link" onClick={refresh}>
                Reintentar
              </button>
            </div>
          )}
          {page === "Panel general" && (
            <Overview
              items={items}
              mode={mode}
              setMode={setMode}
              go={go}
              select={select}
            />
          )}
          {page === "Nuevo experimento" &&
            (config ? (
              <NewExperiment
                config={config}
                opened={(key, origin) => {
                  setMode(origin);
                  select(key);
                }}
              />
            ) : (
              <div className="card">Cargando configuración…</div>
            ))}
          {page === "Historial" && (
            <section className="card">
              <div className="section-head">
                <h2>
                  <Database size={18} /> Experimentos guardados
                </h2>
                <input
                  aria-label="Buscar experimento"
                  placeholder="Buscar programa, ID o modelo"
                  value={query}
                  onChange={(e) => search(e.target.value)}
                />
              </div>
              <HistoryTable
                items={items.filter((i) =>
                  (i.id + i.settings.case + i.model + i.settings.mode)
                    .toLowerCase()
                    .includes(query.toLowerCase()),
                )}
                select={select}
              />
            </section>
          )}
          {needsDetail && (
            <div className="stack">
              {items.length > 0 && (
                <div className="card selector">
                  <label>
                    Experimento
                    <select value={id} onChange={(e) => setId(e.target.value)}>
                      {items.map((i) => (
                        <option value={i.id} key={i.id}>
                          {i.settings.case} ·{" "}
                          {i.settings.mode === "demo" ? "Demostración" : "Real"}{" "}
                          · {when(i.date)} · {i.id.slice(0, 8)}
                        </option>
                      ))}
                    </select>
                  </label>
                  {chosen && (
                    <div>
                      <span className={"tag " + chosen.settings.mode}>
                        {chosen.settings.mode === "demo"
                          ? "Datos demostrativos"
                          : "Datos reales"}
                      </span>{" "}
                      <span className="tag">{chosen.status}</span>
                    </div>
                  )}
                </div>
              )}
              {chosen ? (
                <>
                  {page === "Pruebas generadas" && (
                    <Tests key={id} d={chosen} refresh={refresh} />
                  )}{" "}
                  {page === "Comparación" && (
                    <Comparison key={id} d={chosen} summary={active} />
                  )}{" "}
                  {page === "Exportaciones" && <Downloads d={chosen} />}
                </>
              ) : (
                <div className="card empty">
                  <SquareTerminal />
                  {id
                    ? "Cargando experimento…"
                    : "Todavía no hay experimentos guardados."}
                  <button
                    className="link"
                    onClick={() => go("Nuevo experimento")}
                  >
                    Crear experimento <ChevronRight size={14} />
                  </button>
                </div>
              )}
            </div>
          )}
          <footer>
            <span>
              <Activity size={14} /> TestLab AI
            </span>
            <span>
              <BookOpen size={14} /> Construcción de Software
            </span>
          </footer>
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
import "./layout.css";
