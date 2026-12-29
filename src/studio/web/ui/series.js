// Screen 0b: films made one after another (series.py), and the daily ones.
import { $, count, el, icon, toast } from "./dom.js";
import { get, post } from "./api.js";
import { designs, named } from "./data.js";
import { loadStyles } from "./styles.js";

const form = $("seriesForm"), NAMES = { shorts: "Short", montaj: "Montaj", reclame: "Reclamă" };
const WORDS = { waiting: ["wait", "În așteptare"], working: ["run", "Claude lucrează"], stopped: ["stop", "Oprit"], failed: ["alert", "A eșuat"], done: ["check", "Claude a terminat"], draft: ["wait", ""] };
const NEEDS = { montaj: ["Alege filmarea și scrie mesajul", "Alege filmarea"], reclame: ["Scrie produsul și promisiunea", "Scrie produsul"] };
let films = [], state = null, timer, open = false, drawn = "";

function row(item, n) {
  const film = films.find(f => f.slug === item.slug), [sign, word] = WORDS[item.state], order = item.order || {};
  const next = item.state === "done" ? film?.need?.text || (film ? "Gata." : "Vezi în conversație ce a făcut.") : item.note;
  const draft = item.state === "draft";
  const style = named(order.type)?.name, title = item.title || style || "Film nou";
  const about = [NAMES[item.direction], item.title ? style : "ideea o alege Claude", !draft && ((order.language || film?.language) === "ro" ? "română" : "engleză"), item.daily && "zilnic"].filter(Boolean).join(", ");
  return el("li", { className: "row series is-" + item.state }, el("span", { className: "dim time" }, `${n + 1}.`),
    sign === "run" ? el("span", { className: "spinner" }) : icon(sign),
    el("div", { className: "row-text" }, el("strong", {}, title), el("span", { className: "note" }, about),
      el("span", {}, el("span", { className: "job-state" }, draft ? NEEDS[item.direction][0] : word), next ? ` · ${next}` : "")),
    item.state === "draft" && el("a", { className: "button", href: `#${item.direction}/${item.look}/${item.id}` }, NEEDS[item.direction][1]),
    item.slug && el("a", { className: "button quiet", href: `#film/${encodeURIComponent(item.slug)}${item.state === "done" && film?.need ? "/" + film.need.stage : ""}` }, "Filmul"),
    item.chat && el("a", { className: "button quiet", href: "#chat/" + item.chat }, "Conversația"),
    item.state !== "working" && el("button", { type: "button", className: "icon", title: "Scoate din listă", "aria-label": `Scoate din listă: ${title}`, onclick: () => change("remove", { id: item.id }) }, icon("close")));
}
function draw() {
  if (drawn === (drawn = JSON.stringify([state, films]))) return;
  const { items, running, note, daily } = state, left = items.filter(i => i.state === "waiting").length, busy = items.some(i => i.state === "working");
  $("seriesRows").replaceChildren(...items.map(row), ...(items.length ? [] : [el("li", { className: "row note" }, "Seria e goală. Adaugă mai jos câte un film din fiecare fel.")]));
  $("seriesRun").textContent = running ? busy ? "Oprește după filmul curent" : "Oprește seria" : "Pornește seria";
  $("seriesRun").classList.toggle("primary", !running);
  $("seriesRun").disabled = !running && !left;
  $("seriesNote").hidden = !note;
  $("seriesNote").textContent = note;
  $("dailyOn").checked = daily.on;
  if (!$("dailyLimit").children.length) $("dailyLimit").replaceChildren(...Array.from({ length: daily.max }, (_, n) => el("option", { value: n + 1 }, count(n + 1, "un film", "filme"))));
  $("dailyLimit").value = daily.limit;
  $("dailyLanguage").value = daily.language;
  $("dailyNote").textContent = daily.on ? `Pornit. Azi: ${daily.today} din ${daily.limit}. Merge cât timp panoul e deschis.`
    : "Oprit. Pornit, consumă zilnic din limita abonamentului, cât timp panoul e deschis. Nimic nu se publică.";
}
async function change(what, body, refused = toast) {
  try {
    state = await post("/api/series/" + what, body);
    draw();
    plan();
    return true;
  } catch (error) { refused(error.message); return false; }
}
function plan() {
  clearTimeout(timer);
  if (open) timer = setTimeout(look, state?.items.some(i => i.state === "working") || state?.running ? 3000 : 15000);
}
async function look() {
  try {
    const next = await get("/api/series");
    if (JSON.stringify(next) !== JSON.stringify(state)) films = (await get("/api/studio")).films;
    state = next;
    if (open) draw();
  } catch { /* the page already says when the panel is gone */ }
  plan();
}

$("seriesRun").addEventListener("click", () => {
  const left = state.items.filter(i => i.state === "waiting").length;
  if (!state.running && !confirm(`Claude lucrează singur, pe rând, la ${count(left, "un film", "filme")} și consumă din limita abonamentului. Pornesc?`)) return;
  change("run", { on: !state.running });
});
function saved() {
  const kind = form.elements.kind.value, short = kind === "shorts";
  $("seriesShort").hidden = !short;
  $("seriesSaved").hidden = short;
  $("seriesError").hidden = true;
  if (short) return;
  const mine = films.filter(f => f.direction === kind && !f.final && !f.state.startsWith("Copie"));
  $("s-film").replaceChildren(el("option", { value: "" }, mine.length ? "Alege dosarul" : "Niciun dosar nefăcut"), ...mine.map(f => el("option", { value: f.slug }, f.title)));
  $("s-filmNote").replaceChildren("Stilul și limba se aleg în dosar. ", el("a", { href: "#" + kind }, kind === "montaj" ? "Fă un montaj nou" : "Fă o reclamă nouă"), ", apoi întoarce-te aici.");
}
form.addEventListener("change", e => { if (e.target.name === "kind") saved(); });
form.addEventListener("submit", async e => {
  e.preventDefault();
  const said = text => { $("seriesError").textContent = text; $("seriesError").hidden = !text; };
  said("");
  let body = { slug: $("s-film").value };
  if (form.elements.kind.value === "shorts") {
    const [type, look = ""] = $("s-type").value.split("|");
    body = { type, look, language: form.elements.language.value, direction: $("s-idea").value };
  } else if (!body.slug) return said("Alege dosarul.");
  $("seriesAdd").disabled = true;
  if (await change("add", body, said)) { $("s-idea").value = ""; toast("Adăugat în serie."); }
  $("seriesAdd").disabled = false;
});
$("dailyForm").addEventListener("submit", e => e.preventDefault());
$("dailyForm").addEventListener("change", async e => {
  const on = $("dailyOn").checked, body = { on, limit: +$("dailyLimit").value, language: $("dailyLanguage").value };
  const back = () => { drawn = ""; draw(); };
  if (e.target === $("dailyOn") && on && !confirm(`Claude începe acum și face singur până la ${count(body.limit, "un short", "shorts")} pe zi, din limita abonamentului. Pornesc?`)) return back();
  if (!await change("daily", body)) back();
});

export function leaveSeries() { open = false; clearTimeout(timer); }
export async function showSeries(list) {
  const { styles } = await loadStyles();
  films = list;
  if (!$("s-type").children.length) {
    const more = styles.filter(s => s.direction === "shorts");
    $("s-type").replaceChildren(el("optgroup", { label: "Designuri" }, designs.map(d => el("option", { value: d.type }, d.name))),
      ...(more.length ? [el("optgroup", { label: "Alte stiluri" }, more.map(s => el("option", { value: `${s.type}|${s.id}` }, s.name + (s.ready ? "" : " (doar descriere)"))))] : []));
  }
  state = await get("/api/series");
  open = true;
  drawn = "";
  draw();
  saved();
  plan();
  return "Serie de filme";
}
