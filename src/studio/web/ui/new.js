// Screen 1: choose a design, then let Claude make the film or save your own idea.
import { $, calm, check, el, phone, toast } from "./dom.js";
import { post } from "./api.js";
import { writers } from "./writers.js";
import { designs, named, preview } from "./data.js";
import { badge, cardFor, grouped, loadStyles, picture, safely, stateOf, styleCard, styleRow } from "./styles.js";

const own = $("ownForm"), auto = $("autoForm");
let chosen = designs[0], look = ""; // look: a reference of this design, or a style that is only described
let lists = { designs: {}, groups: { shorts: [] }, references: [], styles: [] };

const card = (design, gallery) => styleCard("design", { value: design.type, name: design.name, good: design.good,
  media: picture({ id: design.type, still: true }, [], preview(design, gallery)), state: lists.designs[design.type] ? null : "ready",
  checked: design === chosen && !described(), onchange: () => choose(design) });

const described = () => lists.styles.find(s => s.id === look);
/** A style with a package of its own. */
function tryStyle(style) {
  choose(named(style.type), style.id);
}
function drawLooks() {
  const mine = lists.references.filter(r => r.type === chosen.type);
  $("lookBox").hidden = !!described() || !mine.length;
  const name = () => { $("lookName").textContent = `Referința: ${mine.find(r => r.id === look)?.name || "niciuna anume"}`; };
  name();
  $("looks").replaceChildren(...[{ id: "", name: "Niciuna anume" }, ...mine].map(r =>
    styleRow("reference", r, r.id ? lists.references : [], r.id === look, () => { look = r.id; name(); })));
}
function choose(design, style = "") {
  chosen = design;
  look = style;
  drawLooks();
  const idea = described();
  for (const box of document.querySelectorAll("[data-chosen]")) {
    box.replaceChildren(el("span", { className: "dim" }, "Design"), el("strong", {}, idea?.name || design.name), badge(idea ? stateOf(idea) : lists.designs[design.type] ? "film" : "ready"),
      ...(idea ? [el("p", { className: "note" }, `${idea.look[0].toUpperCase()}${idea.look.slice(1)}.`), idea.note && el("p", { className: "note limit" }, idea.note)].filter(Boolean) : design.limit ? [el("p", { className: "note limit" }, design.limit)] : []));
  }
  $("lengthNote").textContent = `Pentru acest design: ${design.length} de secunde.`;
}

const givesLines = () => own.elements.kind.value === "lines";
function kind() {
  $("contextLabel").textContent = givesLines() ? "Replicile" : "Ce s-a întâmplat";
  $("contextNote").textContent = givesLines() ? `Câte una pe rând, în ${own.elements.language.value === "ro" ? "română" : "engleză"}. Nume: replica` : "Povestește cum i-ai spune unui prieten.";
  $("keepField").hidden = !givesLines();
  check($("context"), "");
}

/** "Name: line" rows. Returns { lines } or { error }. */
function readLines(text) {
  const lines = [];
  for (const [n, row] of text.split("\n").entries()) {
    if (!row.trim()) continue;
    const at = row.indexOf(":"), who = row.slice(0, at).trim(), said = row.slice(at + 1).trim();
    if (at < 1 || !who || !said) return { error: `Rândul ${n + 1}: scrie Nume: replica.` };
    lines.push({ who, text: said });
  }
  return lines.length ? { lines } : { error: "Adaugă cel puțin o replică." };
}

function toForm() {
  $("recipe").scrollIntoView({ behavior: calm() ? "auto" : "smooth" });
  $("recipe").focus({ preventScroll: true });
}
$("continue").addEventListener("click", toForm);
own.addEventListener("change", e => { if (e.target.name === "kind" || e.target.name === "language") kind(); });
own.addEventListener("submit", async e => {
  e.preventDefault();
  const text = $("context").value.trim(), rows = givesLines() ? readLines(text) : {};
  const title = check($("title"), $("title").value.trim() ? "" : "Scrie un titlu.");
  const context = check($("context"), rows.error || (text ? "" : "Povestește ideea sau întâmplarea."));
  if (!title) return $("title").focus();
  if (!context) return $("context").focus();
  const value = name => own.elements[name].value;
  $("saveIdea").disabled = true;
  try {
    const { slug } = await post("/api/ideas", { kind: value("kind"), type: chosen.type, look, language: value("language"), title: value("title"), context: givesLines() ? "" : text,
      lines: rows.lines || [], keepExact: own.elements.keepExact.checked, characters: value("characters"), ending: value("ending"),
      mustHave: value("mustHave"), notes: value("notes") });
    own.reset();
    kind();
    toast("Ideea este salvată.");
    location.hash = "#film/" + slug;
  } catch (error) { toast(error.message); }
  $("saveIdea").disabled = false;
});

function switchNote() {
  $("switchNote").textContent = $("showLines").checked
    ? "Claude se oprește după text și așteaptă să-l aprobi."
    : "Filmul se face până la capăt, fără opriri. La final îl aprobi tu.";
}
$("showLines").addEventListener("change", switchNote);
$("surprise").addEventListener("click", () => {
  const others = designs.filter(d => d !== chosen && !d.limit);
  const pick = others[Math.floor(Math.random() * others.length)];
  const input = $("designs").querySelector(`input[value="${pick.type}"]`);
  input.checked = true;
  choose(pick);
  input.closest("label").scrollIntoView({ block: "nearest", behavior: calm() ? "auto" : "smooth" });
  toast(`Am ales: ${pick.name}.`);
});
auto.addEventListener("submit", async e => {
  e.preventDefault();
  const value = name => auto.elements[name].value;
  const engine = value("writer");
  const asked = { type: chosen.type, look, language: value("language"), direction: value("direction"), character: value("character"), length: value("length") };
  $("makeFilm").disabled = true;
  try {
    if (engine) toast("Se scrie textul. Poate dura câteva minute.");
    const done = engine ? await post("/api/write", { ...asked, engine })
      : await post("/api/make", { ...asked, showLines: $("showLines").checked });
    auto.reset();
    switchNote();
    location.hash = engine ? "#film/" + done.slug : "#chat/" + done.chat;
  } catch (error) { toast(error.message); }
  $("makeFilm").disabled = false;
});

writers().then(list => {
  $("writerBox").hidden = !list.length;
  $("writer").append(...list.map(w => el("option", { value: w.id }, w.name)));
});

choose(chosen);
switchNote();
kind();

let shown = "";
let films = [];
export async function drawDesigns(gallery) {
  if (gallery) films = gallery;
  else gallery = films;
  try {
    lists = await loadStyles();
  } catch (error) { toast(error.message); }
  if (shown === (shown = JSON.stringify([gallery, lists]))) return;
  choose(chosen, look);
  $("designNote").textContent = "Alege designul. Restul poate rămâne gol.";
  const own = lists.styles.filter(s => s.direction === "shorts");
  const items = [...designs.map(d => ({ key: d.type, card: safely(() => card(d, gallery)) })), ...own.map(s => {
    // many looks share the type "looks": each card is its own, with its own poster
    const many = s.type === "looks", film = !s.custom && !many && preview({ type: s.type }, gallery);
    return { key: s.custom || many ? s.id : s.type, custom: s.custom, card: safely(() => cardFor("design", s, lists.references,
      { checked: s.id === look, onchange: () => tryStyle(s), ...(stateOf(s) === "film" && { state: null }), ...(film && { media: picture(s, [], film) }) })) };
  })];
  $("designs").replaceChildren($("designs").querySelector("legend"), ...grouped(lists.groups.shorts, items));
}

export function showNew(mode) {
  auto.hidden = mode !== "auto";
  own.hidden = mode !== "own";
  for (const link of document.querySelectorAll("[data-mode]")) {
    if (link.dataset.mode === mode) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
  if (mode === "own" && phone()) requestAnimationFrame(toForm);
  return "Film nou";
}
