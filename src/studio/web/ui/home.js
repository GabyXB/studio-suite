// Screen 0: what waits for the user, what is being made now.
import { $, count, el, icon } from "./dom.js";
import { fileUrl, get } from "./api.js";

const NAMES = { shorts: "Short", montaj: "Montaj", reclame: "Reclamă" };
const FIRST = 3; // of each kind; the kinds nearest to the end come first
const KINDS = [["film", "Vezi filmul și aprobă-l, sau lasă o remarcă"], ["voci", "Alege și fă vocile"], ["replici", "Citește replicile și aprobă textul"], ["idee", "Începute, de continuat"]];
let films = [], working = [], all = false;

/** One film as a row that leads to the place of the next press. */
export function filmRow(film, text, href, ...end) {
  return el("li", { className: "row" }, el("a", { className: "row-main", href },
    film.thumb ? el("img", { src: fileUrl(film.thumb), alt: "", width: 27, height: 48, loading: "lazy" }) : el("span", { className: "no-thumb" }),
    el("span", { className: "row-text" }, el("strong", {}, film.title), el("span", { className: "note" }, text))), ...end);
}
const day = film => new Date(film.time * 1000).toLocaleDateString("ro-RO", { day: "numeric", month: "long" });
const place = film => `#film/${encodeURIComponent(film.slug)}/${film.need.stage}`;

function draw() {
  const busy = new Set(working.map(i => i.slug)), mine = films.filter(f => f.need && !busy.has(f.slug));
  const groups = KINDS.map(([stage, title]) => [title, mine.filter(f => f.need.stage === stage)]).filter(([, list]) => list.length);
  $("homeLead").textContent = mine.length ? `${count(mine.length, "Un film are", "filme au")} nevoie de o apăsare de la tine.` : "Nimic nu te așteaptă. Pornește un film nou.";
  $("homeNeed").hidden = !films.length;
  $("homeNow").hidden = !working.length;
  $("nowRows").replaceChildren(...working.map(i => filmRow({ title: i.title || "Film nou", thumb: films.find(f => f.slug === i.slug)?.thumb }, "Claude lucrează. Deschide conversația.", "#chat/" + i.chat, el("span", { className: "spinner" }))));
  $("needRows").replaceChildren(...groups.flatMap(([title, list]) => [
    el("h3", { className: "group-head" }, title, " ", el("span", { className: "dim" }, String(list.length))),
    el("ul", { className: "rows" }, (all ? list : list.slice(0, FIRST)).map(f =>
      filmRow(f, f.need.stage === "film" && f.need.text.includes("remarcile") ? f.need.text : day(f), place(f), el("span", { className: "tag" }, NAMES[f.direction]))))]),
    groups.length ? "" : el("p", { className: "row done" }, icon("check"), "Totul e la zi."));
  $("needAll").hidden = groups.every(([, list]) => list.length <= FIRST);
  $("needAll").textContent = all ? "Arată mai puține" : `Arată toate (${mine.length})`;
}
$("needAll").addEventListener("click", () => { all = !all; draw(); });

export function drawHome(next) { films = next; draw(); }
export function showHome() {
  draw();
  get("/api/chats").then(({ chats }) => {
    working = chats.filter(c => c.busy).map(c => ({ chat: c.id, title: c.title }));
    return get("/api/series");
  }).then(({ items }) => {
    const made = items.filter(i => i.state === "working");
    working = [...made, ...working.filter(w => !made.some(i => i.chat === w.chat))];
    draw();
  }).catch(() => { /* an older panel: the list of films is enough */ });
  return "Acasă";
}
