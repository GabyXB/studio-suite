// Shell: routes, side menu, theme.
import { $, el, hideToast, phone } from "./dom.js";
import { fileUrl, get } from "./api.js";
import { drawDesigns, showNew } from "./new.js";
import { leaveFilm, reload, showFilm } from "./film.js";
import { showProject } from "./project.js";
import { showStyle } from "./newstyle.js";
import { fresh } from "./styles.js";
import { drawHome, showHome } from "./home.js";
import { leaveSeries, showSeries } from "./series.js";
import { leaveVoice, showVoice } from "./voice.js";
import { startJobs } from "./jobs.js";
import { closePanel, onVerdict, panelOpen, player, setFilm } from "./panel.js";
import { leaveChat, setFilms, showChat, startChat } from "./chat.js";

const VIEWS = ["acasa", "serie", "nou", "proiect", "stil", "film", "chat", "voce"];
const DIRECTIONS = { shorts: ["nou", "Film nou", "Shorts"], montaj: ["montaj", "Montaj nou", "Montaje"], reclame: ["reclame", "Reclamă nouă", "Reclame"] };
const TABS = { shorts: "Shorts", montaj: "Montaj", reclame: "Reclame" };
let direction = "shorts", ready = {};
let first = true, films = [], lastFilm = "", lastTalk = "nou", current = "acasa", turn = 0;

// ---- side menu ----
function markCurrent() {
  for (const link of document.querySelectorAll("[data-nav]")) {
    if (link.dataset.nav === current) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
}
function failed(message) {
  $("failure").hidden = !message;
  $("failureText").textContent = message;
}
/** The menu shows one direction at a time; the three never mix. */
function drawFilms() {
  const [page, name, plural] = DIRECTIONS[direction], mine = films.filter(f => f.direction === direction);
  $("sideNew").href = "#" + page;
  $("sideNew").dataset.nav = page;
  $("sideNewName").textContent = name;
  $("sideFilms").textContent = plural;
  $("films").replaceChildren(...mine.map(f => el("li", {},
    el("a", { className: "side-film", href: "#film/" + encodeURIComponent(f.slug), "data-nav": "film/" + f.slug, title: f.title },
      f.thumb ? el("img", { src: fileUrl(f.thumb), alt: "", width: 27, height: 48, loading: "lazy" }) : el("span", { className: "no-thumb" }),
      el("span", { className: "side-text" }, el("span", { className: "cut" }, f.title), el("span", { className: "dim" }, f.state))))),
    ...(mine.length ? [] : [el("li", { className: "note side-note" }, "Niciunul încă")]));
  for (const link of document.querySelectorAll("[data-direction]:is(a)")) {
    const waiting = films.filter(f => f.direction === link.dataset.direction && f.state === "Te așteaptă").length;
    link.replaceChildren(TABS[link.dataset.direction], ...(waiting ? [" ", el("b", { className: "waiting", title: "Filme care te așteaptă" }, String(waiting))] : []));
    if (link.dataset.direction === direction) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
  markCurrent();
}
function setDirection(next) {
  if (!DIRECTIONS[next] || next === direction) return;
  direction = next;
  drawFilms();
}
let shown = "";
async function loadList() {
  try {
    const data = await get("/api/studio");
    films = data.films;
    ready = data.directions;
    fresh();
    drawDesigns(data.gallery);
    if (shown === (shown = JSON.stringify(films))) return;
    drawHome(films);
    drawFilms();
    setFilms(films);
  } catch (error) {
    failed(error.status === 404 ? "Interfața se deschide acum din panou, la adresa /ui/. Aici lipsesc datele filmelor." : error.message);
  }
}

const narrow = matchMedia("(max-width: 1100px)");
function menu(open, back = true) {
  const drawer = narrow.matches;
  $("side").inert = drawer && !open;
  $("side").classList.toggle("open", drawer && open);
  $("scrim").hidden = !(drawer && open);
  $("menuOpen").setAttribute("aria-expanded", String(drawer && open));
  if (!drawer) return;
  if (open) $("menuClose").focus();
  else if (back) $("menuOpen").focus();
}
$("menuOpen").addEventListener("click", () => menu(true));
$("menuClose").addEventListener("click", () => menu(false));
$("scrim").addEventListener("click", () => menu(false));
$("side").addEventListener("keydown", e => { if (e.key === "Escape" && narrow.matches) menu(false); });
$("side").addEventListener("click", e => { if (e.target.closest("a")) menu(false, false); });
narrow.addEventListener("change", () => menu(false, false));

// ---- theme ----
const saved = document.documentElement.dataset.theme || "";
$("theme").querySelector(`input[value="${saved}"]`).checked = true;
$("theme").addEventListener("change", e => {
  const value = e.target.value;
  if (value) document.documentElement.dataset.theme = value;
  else delete document.documentElement.dataset.theme;
  try { value ? localStorage.setItem("studio-tema", value) : localStorage.removeItem("studio-tema"); } catch { /* private window */ }
});

// ---- the film beside the chat ----
let beside = "", reading = 0; // "": this conversation is about no film
const inChat = () => $("app").dataset.view === "chat";
function drawPanel() {
  $("filmPanel").hidden = !beside || !panelOpen();
  $("panelToggle").hidden = !beside;
  $("topSwitch").hidden = !beside;
  $("topSwitch").href = "#film/" + encodeURIComponent(beside);
}
async function filmBeside(slug) {
  const mine = ++reading;
  if (slug !== beside) player.pause();
  beside = slug;
  if (slug) lastFilm = slug;
  if (slug) {
    try {
      const page = await get("/api/film/" + encodeURIComponent(slug));
      if (mine !== reading || $("app").dataset.view === "film") return;
      setFilm(page);
    } catch {
      if (mine === reading) beside = "";
    }
  }
  if (mine === reading && inChat()) drawPanel();
}
$("panelToggle").addEventListener("click", () => closePanel(panelOpen()));
$("panelClose").addEventListener("click", () => { closePanel(true); $("panelToggle").focus(); });

function titled(name, id) {
  if (!inChat()) return;
  lastTalk = id || "nou";
  current = "chat/" + lastTalk;
  document.title = name + " · Studio Suite";
  $("topTitle").textContent = name;
  markCurrent();
}

// ---- routes: #acasa, #serie, #nou[/ideea], #montaj, #reclame, #film/<slug>[/<stage>], #chat/nou, #chat/<conversation>, #voce ----
async function route() {
  let parts;
  try { parts = decodeURIComponent(location.hash.slice(1)).split("/"); } catch { parts = []; }
  const [name, ...rest] = parts, mine = ++turn;
  const project = name === "montaj" || name === "reclame";
  if (project) fresh();
  const view = project ? "proiect" : name !== "proiect" && VIEWS.includes(name) ? name : "acasa";
  hideToast();
  failed("");

  let title = "";
  if (view !== "film") leaveFilm();
  if (view !== "chat") leaveChat();
  if (view !== "voce") leaveVoice();
  if (view !== "serie") leaveSeries();
  const talk = view === "chat" && rest[0] && rest[0] !== "nou" ? rest[0] : "";
  if (view === "nou") {
    title = showNew(rest[0] === "ideea" ? "own" : "auto");
    fresh();
    drawDesigns();
  }
  if (view !== "nou") {
    if (view === "film") lastFilm = rest[0] || films.find(f => f.direction === direction)?.slug || "";
    try {
      title = view === "acasa" ? showHome() : view === "stil" ? showStyle(rest[0]) : view === "serie" ? await showSeries(films) : view === "voce" ? await showVoice() : project ? await showProject(name, ready[name], rest) : view === "film" ? await showFilm(lastFilm, rest[1]) : await showChat(talk, lastFilm || films[0]?.slug || "");
    } catch (error) {
      title = "";
      if (mine === turn) failed(error.message);
    }
    if (mine !== turn) return;
  }
  const broken = !title, changed = $("app").dataset.view !== view;
  $("app").dataset.view = view;
  for (const v of VIEWS) $("view-" + v).hidden = v !== view || broken;
  $("topSwitch").textContent = view === "chat" ? "Filmul" : "Chat";
  setDirection(project ? name : view === "nou" ? "shorts" : view === "film" ? films.find(f => f.slug === lastFilm)?.direction : direction);
  current = view === "film" ? "film/" + lastFilm : project ? name : view;
  document.title = (title || "Film") + " · Studio Suite";
  $("topTitle").textContent = title || "Film";
  $("filmPanel").hidden = view !== "film" || broken;
  $("topSwitch").hidden = view !== "film";
  $("topSwitch").href = "#chat/" + lastTalk;
  if (view === "chat" && !broken) {
    drawPanel();
    titled(title, talk);
  }
  markCurrent();
  if (!first && changed && !broken) {
    scrollTo(0, 0);
    if (!phone() || view !== "film") $("view-" + view).querySelector("h1").focus({ preventScroll: true });
  }
  first = false;
}

$("skip").addEventListener("click", () => document.querySelector(".view:not([hidden]) h1")?.focus());
$("retry").addEventListener("click", async () => { await loadList(); route(); });
addEventListener("hashchange", async () => {
  await route();
  if (lastFilm && !films.some(f => f.slug === lastFilm)) { // a new idea is a new film
    await loadList();
    if ($("app").dataset.view === "film") setDirection(films.find(f => f.slug === lastFilm)?.direction);
  }
});
menu(false, false);
const again = () => {
  loadList();
  if (inChat()) filmBeside(beside);
  else reload();
};
onVerdict(again);
await loadList();
await startChat({ film: filmBeside, changed: again, titled, listed: markCurrent,
  created: id => history.replaceState(null, "", "#chat/" + id) });
if ($("failure").hidden) await route();
startJobs(slug => films.find(f => f.slug === slug)?.title || slug, again);
