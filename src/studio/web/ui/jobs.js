// The list of commands: one runs, the others wait. Drawn on the film page.
import { $, clock, el, icon, toast } from "./dom.js";
import { get, post } from "./api.js";
import { voiceProgress } from "./progress.js";

const NAMES = { plan: "Plan", stills: "Cadre", video: "Randare", check: "Verificare", script: "Scenariu", voice: "Alegerea vocii", voices: "Voci",
  eleven: "Voci ElevenLabs", "eleven-test": "Test ElevenLabs",
  words: "Transcriere", cuts: "Tăieturi", draft: "Schița scenelor", prep: "Decuparea persoanei", sound: "Sunet",
  variety_deal: "Idei la întâmplare", variety_check: "Verificarea repetărilor", variety_used: "Idee notată", variety_rejected: "Idee respinsă" };
const nodes = new Map(); // a node stays while its state stays, so focus and open logs are kept
let queue = { job: null, waiting: [], done: [] }, slug = "", titleOf = s => s, finished = () => {};
let timer, last = null, spoken = "";

const keyOf = job => job.id ?? job.log;
const lastLine = text => text.trimEnd().split("\n").at(-1).trim();

function describe(job) {
  if (job.running === undefined && job.code === undefined) return ["wait", "În așteptare"];
  if (job.running) return ["run", "Rulează"];
  if (job.stopped) return ["stopped", "Oprită"];
  return job.code === 0 ? ["ok", "S-a terminat"] : ["bad", "A eșuat"];
}

async function send(path, body, refused = toast) {
  try {
    show(await post(path, body));
    return true;
  } catch (error) {
    refused(error.message);
    refresh();
    return false;
  }
}
/** `refused` gets the reason; without it the reason passes as a toast. */
export const order = (body, refused) => send("/api/queue", body, refused);

function row(job) {
  const [state, word] = describe(job);
  const time = el("span", { className: "dim time" }), said = el("p", { className: "note cut" }), log = el("pre");
  const own = job.id !== undefined;
  const mark = { run: () => el("span", { className: "spinner" }), wait: () => icon("wait"), ok: () => icon("check"), stopped: () => icon("stop"), bad: () => icon("alert") }[state]();
  const title = `${NAMES[job.action] || job.action}${job.slug ? ", " + titleOf(job.slug) : ""}`;
  const node = el("li", { className: "job " + state }, mark, el("div", { className: "job-body" },
    el("p", {}, el("strong", {}, title), " ", el("span", { className: "job-state" }, word), " ", time), said,
    state !== "wait" && el("details", { className: "more", open: state === "bad" }, el("summary", {}, icon("chevron"), "Jurnal"), log)),
    state === "run" && own && el("button", { type: "button", className: "button", "aria-label": `Oprește: ${title}`, onclick: () => send("/api/stop", { id: job.id }) }, icon("stop"), "Stop"),
    state === "run" && !own && el("span", { className: "note" }, "Pornită din chat"),
    state === "wait" && el("button", { type: "button", className: "button quiet", "aria-label": `Scoate din așteptare: ${title}`, onclick: () => send("/api/stop", { id: job.id }) }, "Scoate"));
  const update = j => {
    if (j.running && j.started) time.textContent = clock(Math.max(0, Date.now() / 1000 - j.started));
    const text = j.tail || "";
    said.textContent = j.warning || (j.action === "eleven" && state !== "wait" ? voiceProgress(j).text : state === "run" || state === "bad" ? lastLine(text) : "");
    said.hidden = !said.textContent;
    if (log.textContent !== text) log.textContent = text || "Încă nu a scris nimic.";
  };
  return { node, state, update };
}

function draw() {
  const active = queue.job?.running ? [queue.job] : [];
  const past = [...(queue.job && !queue.job.running ? [queue.job] : []), ...queue.done].filter(j => j.slug === slug).slice(0, 3);
  const jobs = [...active, ...queue.waiting, ...past];
  const keep = new Set(jobs.map(keyOf));
  for (const key of nodes.keys()) if (!keep.has(key)) nodes.delete(key);
  const drawn = jobs.map(job => {
    let made = nodes.get(keyOf(job));
    if (!made || made.state !== describe(job)[0]) nodes.set(keyOf(job), made = row(job));
    made.update(job);
    return made.node;
  });
  const now = [...$("queue").children];
  if (now.length !== drawn.length || now.some((n, i) => n !== drawn[i])) $("queue").replaceChildren(...drawn);
  $("queue").hidden = !drawn.length;
  drawMaking();
}

/** The same progress beside the voices. Without a command in the list (the panel was restarted), what the film's files say. */
let ready = "", then = "";
function drawMaking() {
  const job = [...queue.waiting, ...(queue.job ? [queue.job] : []), ...queue.done].find(j => j.slug === slug && j.action === "eleven");
  const { state, text, value } = job ? voiceProgress(job) : { state: "ok", text: ready, value: null };
  const box = $("making"), going = state === "run" || state === "wait";
  box.hidden = !text;
  box.className = "making " + state;
  if (!box.children.length) box.append(el("p", {}, el("strong", {}, "Voci ElevenLabs"), " ", el("span")), el("progress", { max: 1, "aria-label": "Crearea vocilor ElevenLabs" }));
  const [line, bar] = box.children;
  if (line.lastChild.textContent !== text + (state === "ok" ? then : "")) line.lastChild.textContent = text + (state === "ok" ? then : "");
  bar.hidden = !going;
  if (value === null) bar.removeAttribute("value");
  else bar.value = value;
}
/** `after`: what is still to do once the voices are made. */
export function voicesReady(text, after) { ready = text; then = after; drawMaking(); }

function show(next) {
  queue = next;
  const job = queue.job, ended = JSON.stringify([job && !job.running && keyOf(job), queue.done.map(keyOf)]);
  draw();
  const news = job ? `${NAMES[job.action] || job.action}: ${describe(job)[1]}.` : "";
  if (news !== spoken) $("queueStatus").textContent = spoken = news;
  if (last !== null && last !== ended) finished();
  last = ended;
}

export async function refresh() {
  clearTimeout(timer);
  let wait = 5000;
  try {
    show(await get("/api/queue"));
    if (queue.job?.running || queue.waiting.length) wait = 1000;
  } catch { /* the film page already says when the panel is gone; try again */ }
  clearTimeout(timer);
  timer = setTimeout(refresh, document.hidden ? 10000 : wait);
}

/** Chooses whose finished commands are listed; running and waiting ones are always there. */
export function follow(film) { slug = film; nodes.clear(); draw(); }
export function startJobs(names, whenFinished) { titleOf = names; finished = whenFinished; refresh(); }
document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
