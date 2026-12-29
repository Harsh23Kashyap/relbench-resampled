import "@fontsource-variable/instrument-sans/standard.css";
import "./base.css";
import "./site.css";
import { loadData, type StudyData, type Entry, type Gap } from "./data";
import { downloadJson } from "./export";
import { readPrefs, writePrefs } from "./prefs";
import { Playback } from "./playback";

const PREFS_KEY = "relbench-resampled-prefs";
const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const pick = document.querySelector<HTMLSelectElement>("#gap-pick")!;
const verdict = document.querySelector<HTMLElement>("#verdict")!;
const facts = document.querySelector<HTMLElement>("#facts")!;
const axis = document.querySelector<HTMLElement>("#gap-axis")!;
const tasksTable = document.querySelector<HTMLTableElement>("#tasks")!;
const exportBtn = document.querySelector<HTMLButtonElement>("#export")!;
const exportStatus = document.querySelector<HTMLElement>("#export-status")!;
const walkBtn = document.querySelector<HTMLButtonElement>("#walk")!;
const sortBtns = [...document.querySelectorAll<HTMLButtonElement>("[data-sort]")];

let data: StudyData | null = null;
let prefs = readPrefs(PREFS_KEY, { gap: 2, sort: "db" as "db" | "size" });
let playback: Playback | null = null;

const f4 = (v: number) => (v < 0 ? "-" : "") + Math.abs(v).toFixed(4);
const short = (name: string) => name.split(" (relational")[0];
const el = (tag: string, text?: string, cls?: string) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};

function reading(g: Gap): string {
  if (g.gap_class === "equivalent") return "a practical tie: the whole interval is inside the chosen tie band";
  if (g.gap_class === "separated") return "separated: the individual 95% interval excludes zero";
  return "indeterminate: the interval includes zero; this does not establish a tie";
}

function drawAxis(g: Gap, band: number): void {
  const w = 560, h = 100, x0 = 16, x1 = w - 16;
  const span = Math.max(Math.abs(g.lo), Math.abs(g.hi), band) * 1.2;
  const x = (v: number) => x0 + ((v + span) / (2 * span)) * (x1 - x0);
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Board-mean gap ${f4(g.diff)}, 95% interval ${f4(g.lo)} to ${f4(g.hi)}, against zero and a tie band of plus or minus ${band}`);
  const add = (name: string, attrs: Record<string, string | number>, text?: string) => {
    const n = document.createElementNS(ns, name);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    svg.appendChild(n);
  };
  add("rect", { class: "gx-band", x: x(-band), y: 12, width: x(band) - x(-band), height: 48 });
  add("line", { class: "gx-zero", x1: x(0), y1: 6, x2: x(0), y2: 66 });
  add("line", { class: g.resolved ? "gx-int gx-int--holds" : "gx-int", x1: x(g.lo), y1: 36, x2: x(g.hi), y2: 36 });
  add("circle", { class: "gx-dot", cx: x(g.diff), cy: 36, r: 6 });
  add("text", { class: "gx-label", x: x(0), y: 82, "text-anchor": "middle" }, "0");
  add("text", { class: "gx-label", x: x(-band), y: 82, "text-anchor": "middle" }, `-${band}`);
  add("text", { class: "gx-label", x: x(band), y: 82, "text-anchor": "middle" }, `${band}`);
  add("text", { class: "gx-label", x: x1, y: 98, "text-anchor": "end" }, "upper minus lower, board-mean AUROC");
  axis.replaceChildren(svg);
}

function drawTasks(g: Gap, up: Entry, low: Entry): void {
  const d = data!;
  const rows = d.tasks.map((t, i) => ({ t, a: up.task_auroc[i], b: low.task_auroc[i], diff: g.task_point_diff[i] }));
  if (prefs.sort === "size") rows.sort((p, q) => Math.abs(q.diff) - Math.abs(p.diff));
  const head = el("thead");
  const hr = el("tr");
  for (const label of ["Task", short(up.name), short(low.name), "Point difference"]) {
    const th = el("th", label);
    th.setAttribute("scope", "col");
    hr.appendChild(th);
  }
  head.appendChild(hr);
  const body = el("tbody");
  for (const r of rows) {
    const tr = el("tr");
    const th = el("th", r.t);
    th.setAttribute("scope", "row");
    tr.append(th, el("td", r.a.toFixed(4)), el("td", r.b.toFixed(4)), el("td", f4(r.diff)));
    body.appendChild(tr);
  }
  tasksTable.setAttribute("aria-label", `Published AUROC on each of the ${d.tasks.length} tasks, ${short(up.name)} against ${short(low.name)}`);
  tasksTable.replaceChildren(head, body);
}

function show(position: number): void {
  const d = data!;
  const g = d.gaps[position - 1];
  const up = d.entries[g.position - 1];
  const low = d.entries[g.position];
  pick.value = String(position);
  verdict.replaceChildren(
    document.createTextNode(`Ranks ${up.rank} and ${low.rank}: `),
    el("span", reading(g), g.resolved ? "holds" : ""),
  );
  const pairs: [string, string][] = [
    ["Board-mean gap", f4(g.diff)],
    ["95% interval", `${f4(g.lo)} to ${f4(g.hi)}`],
    ["After Holm over 26 gaps", g.holm_resolved ? "separated" : "not separated"],
    [`Simultaneous 95%, ${d.simultaneous.pairs} pairs`, `${f4(g.sim_lo)} to ${f4(g.sim_hi)}, ${g.sim_separated ? "separated" : "not separated"}`],
    [`${short(up.name)}, rank interval`, `${up.rank_lo} to ${up.rank_hi}`],
    [`${short(low.name)}, rank interval`, `${low.rank_lo} to ${low.rank_hi}`],
    ["Resamples used", g.n_used.toLocaleString("en-US")],
  ];
  facts.replaceChildren(...pairs.flatMap(([k, v]) => [el("dt", k), el("dd", v)]));
  drawAxis(g, d.tie_band);
  drawTasks(g, up, low);
  prefs = { ...prefs, gap: position };
  writePrefs(PREFS_KEY, prefs);
}

function exportRecord(): void {
  const d = data!;
  const g = d.gaps[prefs.gap - 1];
  const up = d.entries[g.position - 1];
  const low = d.entries[g.position];
  const slim = (e: Entry) => ({ issue: e.issue, name: e.name, rank: e.rank, board_mean: e.board_mean, rank_lo: e.rank_lo, rank_hi: e.rank_hi });
  const filename = `relbench-gap-${up.issue}-${low.issue}.json`;
  downloadJson(filename, {
    kind: "relbench neighbour gap",
    gap: { position: g.position, diff: g.diff, lo: g.lo, hi: g.hi, resolved: g.resolved, holm_resolved: g.holm_resolved, practical_tie: g.practical_tie, n_used: g.n_used,
      gap_class: g.gap_class, sim_separated: g.sim_separated, sim_lo: g.sim_lo, sim_hi: g.sim_hi },
    upper: slim(up), lower: slim(low),
    tasks: d.tasks.map((t, i) => ({ task: t, upper_auroc: up.task_auroc[i], lower_auroc: low.task_auroc[i] })),
    resamples: d.resamples, seed: d.seed, tie_band: d.tie_band,
  }, d, ["C3", "C4", "C5", "C7", "C9", "C11", "C22"]);
  exportStatus.textContent = `Gap record saved as ${filename}`;
}

function setSort(sort: "db" | "size"): void {
  prefs = { ...prefs, sort };
  writePrefs(PREFS_KEY, prefs);
  for (const b of sortBtns) b.setAttribute("aria-pressed", String(b.dataset.sort === sort));
  show(prefs.gap);
}

function render(d: StudyData): void {
  playback?.dispose();
  data = d;
  pick.replaceChildren(...d.gaps.map((g) => {
    const up = d.entries[g.position - 1];
    const low = d.entries[g.position];
    const o = el("option", `Ranks ${up.rank} and ${low.rank}: ${short(up.name)} and ${short(low.name)}`) as HTMLOptionElement;
    o.value = String(g.position);
    return o;
  }));
  const start = Number.isInteger(prefs.gap) && prefs.gap >= 1 && prefs.gap <= d.gaps.length ? prefs.gap : 2;
  if (prefs.sort !== "db" && prefs.sort !== "size") prefs.sort = "db";
  for (const b of sortBtns) b.setAttribute("aria-pressed", String(b.dataset.sort === prefs.sort));
  show(start);
  exportBtn.disabled = false;
  playback = new Playback(d.gaps.length, 1600, (i) => show(i + 1), (s) => {
    walkBtn.textContent = s === "playing" ? "Pause the walk" : "Walk the 26 gaps";
    walkBtn.setAttribute("aria-pressed", String(s === "playing"));
  });
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const d = await loadData();
    render(d);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = `Saved results loaded: ${d.gaps.length} neighbour gaps, ${d.resamples.toLocaleString("en-US")} resamples each`;
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

pick.addEventListener("change", () => { playback?.pause(); show(Number(pick.value)); });
exportBtn.addEventListener("click", exportRecord);
walkBtn.addEventListener("click", () => {
  if (!playback) return;
  if (walkBtn.getAttribute("aria-pressed") === "true") playback.pause();
  else { if (prefs.gap >= data!.gaps.length) playback.jump(0); else playback.jump(prefs.gap - 1); playback.play(); }
});
for (const b of sortBtns) b.addEventListener("click", () => setSort(b.dataset.sort as "db" | "size"));
document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
