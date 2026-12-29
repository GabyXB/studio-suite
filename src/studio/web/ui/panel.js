// The film with its remarks, at the right of the film page and of the chat. Remarks live in videos/<film>/remarks.md.
import { $, check, clock, el, icon, toast } from "./dom.js";
import { fileUrl, get, post } from "./api.js";

export const player = $("player");
let film = null, loaded = "", open = true;

export const panelOpen = () => open;
/** Beside the chat the film can be hidden; its own page always has it. */
export function closePanel(close) {
  open = !close;
  $("filmPanel").hidden = close;
  $("panelToggle").setAttribute("aria-expanded", String(open));
  if (close) player.pause();
}

export function seek(seconds) {
  player.currentTime = seconds + 0.05; // just inside the shot, not on the cut
  $("remarkTime").textContent = clock(seconds);
}

const still = t => film.stills.images.findLast(image => image.t !== null && image.t <= t + 0.05);

async function send(body) {
  const slug = film.slug;
  try {
    const next = await post("/api/remarks", { slug, ...body });
    if (film.slug === slug) { setFilm(next); saved(); }
    return true;
  } catch (error) {
    toast(error.changed ? "Remarcile s-au schimbat între timp. Am reîncărcat lista; încearcă din nou." : error.message);
    if (error.changed) get("/api/film/" + encodeURIComponent(slug)).then(next => { if (film.slug === slug) setFilm(next); }, () => {});
    return false;
  }
}

// ---- the user's approval of this very final.mp4 (verdict.py) ----
function drawVerdict() {
  const { approved, at, older } = film.verdict, left = film.remarks.items.some(r => !r.done);
  const day = at && new Date(at + "T12:00").toLocaleDateString("ro-RO", { day: "numeric", month: "long" });
  $("verdict").hidden = !film.final;
  $("verdictText").textContent = approved ? `Aprobat de tine pe ${day}. Îl publici tu; panoul nu publică nimic.`
    : left ? "Mai sunt remarci nerezolvate. Închide-le, apoi poți aproba filmul."
      : older ? "Ai aprobat o versiune mai veche. Filmul s-a randat din nou, deci te așteaptă iar." : "Filmul te așteaptă. Uită-te la el, apoi aprobă-l sau scrie remarci.";
  $("verdictButton").textContent = approved ? "Retrage aprobarea" : "Aprob filmul";
  $("verdictButton").classList.toggle("primary", !approved);
  $("verdictButton").disabled = !approved && left;
  $("download").hidden = !approved;
  if (film.final) $("download").href = fileUrl(film.final.path);
  $("download").download = film.slug + ".mp4";
}
$("verdictButton").addEventListener("click", async () => {
  const slug = film.slug;
  $("verdictButton").disabled = true;
  try {
    const next = await post("/api/verdict", { slug, version: film.verdict.version, approved: !film.verdict.approved });
    if (film.slug === slug) { setFilm(next); saved(); }
  } catch (error) {
    toast(error.message);
    if (error.changed) saved();
    drawVerdict();
  }
});
let saved = () => {};
/** `call` runs after an approval, so the menu and the stages are read again. */
export function onVerdict(call) { saved = call; }

function drawRemarks() {
  const { items, version, problem } = film.remarks;
  const left = items.filter(r => !r.done).length;
  $("remarksTitle").textContent = problem || (!items.length ? "Nicio remarcă încă"
    : !left ? "Remarci, toate rezolvate" : left === 1 ? "Remarci, una nerezolvată" : `Remarci, ${left} nerezolvate`);
  $("remarks").replaceChildren(...items.toSorted((a, b) => a.t - b.t).map(r => {
    const picture = still(r.t);
    return el("li", {},
      el("button", { type: "button", className: "remark-go", "aria-label": `Du filmul la ${clock(r.t)}`, disabled: !film.final, onclick: () => seek(r.t) },
        picture && el("img", { src: fileUrl(picture.path), alt: "", width: 36, height: 64 }),
        el("span", { className: "time" }, clock(r.t))),
      el("div", { className: "remark-text" }, el("p", {}, r.text),
        r.done && el("span", { className: "state ok" }, icon("check"), "Rezolvată"),
        el("button", { type: "button", className: "link", "aria-label": `${r.done ? "Redeschide" : "Marchează rezolvată"}: ${r.text}`,
          onclick: () => send({ version, line: r.line, done: !r.done }) }, r.done ? "Redeschide" : "Marchează rezolvată")));
  }));
}

export function setFilm(next) {
  const other = film?.slug !== next.slug;
  film = next;
  const source = film.final ? `${fileUrl(film.final.path)}?v=${film.final.time}` : "";
  if (source !== loaded) {
    loaded = source;
    if (source) player.src = source;
    else { player.removeAttribute("src"); player.load(); }
  }
  player.hidden = !source;
  $("noFilm").hidden = !!source;
  $("remark").disabled = $("remarkAdd").disabled = !source;
  $("panelTitle").textContent = $("panelTitle").title = film.title;
  $("panelPage").href = "#film/" + encodeURIComponent(film.slug);
  if (other) {
    $("remarkTime").textContent = "0:00";
    $("remark").value = "";
    check($("remark"), "");
  }
  drawVerdict();
  drawRemarks();
}

player.addEventListener("timeupdate", () => { $("remarkTime").textContent = clock(player.currentTime); });
$("remark").addEventListener("focus", () => player.pause()); // the remark keeps the second you saw
$("remark").addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("remarkForm").requestSubmit(); }
});
$("remarkForm").addEventListener("submit", async e => {
  e.preventDefault();
  const text = $("remark").value.trim();
  if (!check($("remark"), text ? "" : "Scrie remarca întâi.")) return $("remark").focus();
  $("remarkAdd").disabled = true;
  const saved = await send({ t: player.currentTime, text });
  $("remarkAdd").disabled = !film.final;
  if (saved && $("remark").value.trim() === text) $("remark").value = "";
});
