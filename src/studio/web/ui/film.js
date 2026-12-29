// Screen 2: one film, from the files in its folder.
import { $, calm, clock, count, el, icon, phone, toast } from "./dom.js";
import { fileUrl, get, post } from "./api.js";
import { writers } from "./writers.js";
import { designs, more as styleTypes, named } from "./data.js";
import { follow, order, voicesReady } from "./jobs.js";
import { markdown } from "./markdown.js";
import { player, seek, setFilm } from "./panel.js";
import { VOICE_NOTE, voiceList, voiceOptions } from "./voice.js";

let film = null, current = "", drawn = {}, asked = 0;
const spoken = () => film.language || "en"; // older films say nothing about it
const names = who => who.slice(0, 1).toUpperCase() + who.slice(1);

/** Draws a part only when its data changed, so typing, focus and sound are not interrupted. */
function part(name, data, draw) {
  const now = JSON.stringify(data);
  if (drawn[name] !== now) { drawn[name] = now; draw(); }
}

// ---- head and stage bar ----
function drawMeta() {
  const design = named(film.type);
  const length = film.final && Number.isFinite(player.duration) && player.duration > 0 && !player.hidden
    ? count(Math.floor(player.duration), "o secundă", "secunde") : "";
  const day = new Date(film.time * 1000).toLocaleDateString("ro-RO", { day: "numeric", month: "long" });
  $("filmMeta").textContent = [{ montaj: "Montaj", reclame: "Reclamă" }[film.direction] || design?.name, film.style && `stilul „${film.style}”`, length, day].filter(Boolean).join(", ");
}
player.addEventListener("loadedmetadata", () => film && drawMeta());

const ideaName = () => film.direction === "shorts" ? "Idee" : "Brief";
function drawStages() {
  $("h-idee").textContent = ideaName();
  for (const section of document.querySelectorAll("#stageBody .stage")) section.hidden = !film.stages.some(s => s.id === section.dataset.stage);
  const label = { idee: ideaName(), replici: "Replici", voci: "Voci", cadre: "Cadre", film: "Film" };
  const look = { done: ["ok", "check"], wait: ["wait", "wait"], none: ["", "none"] };
  $("stages").replaceChildren(...film.stages.map(s => el("a", { href: `#film/${film.slug}/${s.id}`, "data-stage-link": s.id,
    "aria-current": s.id === current ? "step" : undefined },
    el("span", { className: "stage-name" }, label[s.id]),
    el("span", { className: "state " + look[s.state][0] }, icon(look[s.state][1]), s.text))));
}
function mark(id) {
  current = id;
  for (const link of $("stages").children) {
    if (link.dataset.stageLink === id) link.setAttribute("aria-current", "step");
    else link.removeAttribute("aria-current");
  }
}

// ---- commands ----
const COMMANDS = [["plan", "Plan", "Verifică regia și timpii"], ["stills", "Cadre", "Face imagini din film, înainte de randare"], ["video", "Randează", "Face filmul întreg, câteva minute"], ["check", "Verifică", "Controlează filmul randat"]];
async function run(action) {
  if (action === "video" && film.final && !confirm(`Randarea înlocuiește filmul „${film.title}” făcut până acum`
    + (film.final.linked ? ", împreună cu copia lui din output/." : ".") + " Durează câteva minute. Pornesc?")) return;
  if (action === "script" && !confirm("Scrierea scenariului pornește Claude Code și consumă din limita abonamentului Claude. Pornesc?")) return;
  const type = film.type || $("commandType").value;
  if (!type) { toast("Alege întâi tipul filmului."); return $("commandType").focus(); }
  await order({ slug: film.slug, action, type });
}
/** Claude goes on alone from what the film has: its brief or idea, its approved text, its remarks. */
function work() {
  const left = film.remarks.items.filter(r => !r.done).length;
  if (film.final) return left ? { name: "Rezolvă remarcile" } : null;
  if (film.skill) return { name: "Fă filmul", no: film.skill.there ? "" : `Comanda /${film.skill.name} nu este gata încă. Dosarul e salvat.` };
  if (!film.type) return null;
  const waits = film.lines.source === "lines.md" && !film.lines.approved;
  return { name: "Continuă filmul", no: waits ? "Aprobă întâi replicile, apoi Claude continuă cu regia și vocile." : "" };
}
async function goOn(event) {
  const button = event.currentTarget;
  if (!confirm("Claude lucrează singur la filmul acesta și consumă din limita abonamentului. Pornesc?")) return;
  button.disabled = true;
  try {
    const { chat } = await post("/api/continue", { slug: film.slug });
    location.hash = "#chat/" + chat;
  } catch (error) { toast(error.message); }
  button.disabled = false;
}
function drawCommands() {
  const script = film.ownIdea && !film.production, next = work();
  const commands = COMMANDS.filter(([action]) => film.actions.includes(action));
  const goButton = next && el("button", { type: "button", className: "button primary", disabled: !!next.no, onclick: goOn }, next.name);
  if (film.skill && !film.ready) {
    $("commands").replaceChildren(...(goButton ? [goButton] : []));
    $("commandsNote").textContent = next?.no || "";
    $("typeField").hidden = true;
    return;
  }
  $("commands").replaceChildren(...(goButton ? [goButton] : []), ...(script ? [["script", "Scrie scenariul"]] : commands).map(([action, name, title]) =>
    el("button", { type: "button", className: "button", title, onclick: () => run(action),
      disabled: !script && (!film.ready || (action === "check" && !film.final)) }, name)));
  $("commandsNote").textContent = next?.no ? next.no : script ? "„Scrie scenariul” se oprește după text. „Continuă filmul” scrie textul într-o conversație, unde îl poți discuta."
    : !film.ready ? "Comenzile merg după ce filmul are regia scrisă."
      : !film.final ? "Plan verifică regia, Cadre face imagini de probă, Randează face filmul. Verifică merge după randare." : "";
  $("typeField").hidden = !!film.type || !film.ready;
}
$("commandType").append(el("option", { value: "" }, "Alege tipul"), ...[...designs, ...styleTypes].map(d => el("option", { value: d.type }, d.name)));

// ---- idea ----
const FILES = { "cold-read.md": "Citirea la rece", "script.md": "Scenariul de regie", "suggestions.md": "Sugestii" };
const more = (title, ...inside) => el("details", { className: "more" }, el("summary", {}, icon("chevron"), title), ...inside);
function drawIdea() {
  const { own, ownLines, chosen, briefs, files, brief, edit } = film.idea;
  if (brief || edit) {
    return $("ideaBody").replaceChildren(
      ...(edit ? [el("p", { className: "reading" }, `${count(edit.cuts, "O tăietură", "tăieturi")}, ${edit.seconds.toLocaleString("ro-RO")} s din filmare`
        + (edit.source ? ` (${edit.source}).` : ".")), ...(edit.credit ? [el("p", { className: "note" }, edit.credit)] : [])] : []),
      ...(brief ? [el("div", { className: "text brief" }, markdown(brief.replace(/^# .*\n/, "")))] : []));
  }
  const text = own.context || chosen?.text || (ownLines.length ? "Replicile date de tine:" : "");
  $("ideaBody").replaceChildren(
    text ? el("p", { className: "reading" }, text) : el("p", { className: "note" }, "Pentru filmul acesta nu s-a păstrat o idee scrisă separat."),
    ...(own.context ? [] : ownLines.map(l => el("p", { className: "reading", lang: spoken() }, el("strong", {}, l.who + ": "), l.text))),
    ...[["characters", "Personajele"], ["ending", "Finalul"], ["mustHave", "Nu trebuie să lipsească"], ["notes", "Note"]]
      .filter(([key]) => own[key]).map(([key, name]) => el("p", { className: "reading" }, el("strong", {}, name + ": "), own[key])),
    ...(briefs.length ? [more(chosen ? "Celelalte idei propuse" : "Ideile propuse",
      el("dl", { className: "briefs" }, briefs.flatMap(b => [el("dt", {}, b.title), el("dd", {}, b.text)])))] : []),
    ...files.map(f => more(`${FILES[f.name]} (${f.name})`, el("pre", { className: "source", lang: "en", tabIndex: 0 }, f.text))));
}

// ---- lines ----
// What was typed and not saved, per film: { row: { base: {en, ro}, en, ro } }. Survives reloads and other films.
const drafts = new Map();
let areas = [], saving = false;
const typed = () => drafts.get(film.slug) || {};
const grow = area => { area.style.height = "auto"; area.style.height = area.scrollHeight + "px"; };
const growAll = () => areas.flat().forEach(grow);
const same = (a, b) => a.trim() === (b ?? "");

function edit(n) {
  const row = film.lines.rows[n], [en, ro] = areas[n].map(a => a.value), mine = typed();
  if (same(en, row.en) && (row.ro === null || same(ro, row.ro))) delete mine[n];
  else mine[n] = { base: mine[n]?.base || { en: row.en, ro: row.ro }, en, ro };
  drafts.set(film.slug, mine);
  drawEdits();
}

function drawLines() {
  const { rows, source, problem } = film.lines, writable = source === "lines.md", mine = typed();
  for (const n of Object.keys(mine)) if (!rows[n]) delete mine[n];
  areas = writable ? rows.map((row, n) => (row.ro === null ? ["en"] : ["en", "ro"]).map(lang => el("textarea", {
    rows: 1, lang: lang === "en" ? spoken() : lang, value: mine[n]?.[lang] ?? row[lang], maxLength: 500, className: lang,
    "aria-label": `Replica ${n + 1}, ${row.who}, ${lang === "ro" ? "traducerea" : "rostită"}`,
    oninput: e => { grow(e.target); edit(n); },
    onkeydown: e => { if (e.key === "Enter") e.preventDefault(); } // one line stays one line in lines.md
  }))) : [];
  $("lines").replaceChildren(...rows.map((row, n) => {
    const base = mine[n]?.base, moved = base && (base.en !== row.en || base.ro !== row.ro);
    return el("div", { className: "line" + (writable ? row.ro === null ? " solo" : "" : " fixed") },
      el("span", { className: "line-who" }, el("span", { className: "dim" }, String(n + 1)), names(row.who === row.who.toUpperCase() ? row.who.toLowerCase() : row.who)),
      ...(writable ? areas[n] : [el("p", { lang: spoken() }, row.en)]),
      row.inFilm === false && el("p", { className: "line-note state wait" }, icon("wait"), "Încă nu este în film"),
      moved && el("p", { className: "line-note note" }, `Între timp, pe disc a devenit: „${row.en}”`));
  }));
  $("approve").hidden = !writable;
  $("linesProblem").hidden = !problem;
  $("linesProblem").textContent = problem || "";
  const old = rows.filter(r => r.inFilm === false);
  $("linesOld").hidden = !old.length;
  $("linesOld").textContent = `${old.length === 1 ? "O replică schimbată nu este" : count(old.length, "", "replici schimbate nu sunt")} încă în film. `
    + `De refăcut, în ordine: regia, vocile pentru ${[...new Set(old.map(r => names(r.who)))].join(", ")}, cadrele, randarea. `
    + "Cere-i lui Claude, din „Vorbește despre film”.";
  requestAnimationFrame(growAll);
  drawEdits();
}

function drawEdits() {
  const { approved, source, rows } = film.lines, mine = typed(), changed = Object.keys(mine).length;
  const said = Object.entries(mine).filter(([n, d]) => !same(d.en, rows[n]?.en)).length;
  $("savebar").hidden = !changed;
  $("saveText").textContent = (changed === 1 ? "O replică modificată." : `${count(changed, "", "replici")} modificate.`)
    + (!said ? " Filmul nu se schimbă." : (approved ? " Aprobarea se retrage." : "") + (film.production ? " Regia, vocea și filmul rămân de refăcut." : ""));
  $("saveLines").disabled = saving;
  $("approve").disabled = changed > 0 || saving;
  $("approve").textContent = approved ? "Retrage aprobarea" : "Aprob textul";
  $("approve").classList.toggle("primary", !approved);
  $("variantBox").hidden = !$("variantWriter").options.length || source !== "lines.md" || approved || !!film.production || !!film.final || !!film.skill;
  $("variant").disabled = changed > 0 || saving;
  $("linesNote").textContent = source === "lines.md"
    ? approved ? "Text aprobat de tine. Dacă schimbi o replică rostită, îl aprobi din nou."
      : film.lines.claimed ? "Fișierul spune „aprobat”, dar nu din butonul de aici, deci nu contează. Citește replicile, apoi aprobă-le."
        : `Apasă pe orice replică pentru a o schimba. În film se aude ${spoken() === "ro" ? "româna" : "engleza"}.`
    : rows.length ? "Replicile din film. Aici se pot doar citi; ca să schimbi una, spune-i lui Claude din „Vorbește despre film”."
      : film.ownIdea && !film.production ? "Replicile apar aici după ce se scrie scenariul." : "Replicile nu sunt scrise încă.";
}

/** Sends a change of lines.md; when the file changed meanwhile, loads it and keeps what was typed. */
async function change(path, body, done) {
  const slug = film.slug;
  saving = true;
  drawEdits();
  try {
    const next = await post(path, { slug, version: film.lines.version, ...body });
    saving = false;
    done(slug);
    if (film.slug === slug) show(next);
  } catch (error) {
    saving = false;
    if (error.changed) await reload();
    toast(error.changed ? "Replicile s-au schimbat între timp. Am păstrat ce ai scris: verifică și încearcă din nou." : error.message);
  }
  drawEdits();
}
$("approve").addEventListener("click", () => change("/api/approve", { approved: !film.lines.approved }, () => {}));
writers().then(list => $("variantWriter").append(...list.map(w => el("option", { value: w.id }, w.name))));
$("variant").addEventListener("click", async () => {
  const slug = film.slug;
  $("variant").textContent = "Se scrie…";
  saving = true;
  drawEdits();
  try {
    await post("/api/write", { slug, engine: $("variantWriter").value });
    toast("Varianta nouă e scrisă. Cea veche e păstrată în dosar.");
  } catch (error) { toast(error.message); }
  saving = false;
  $("variant").textContent = "Altă variantă";
  if (film.slug === slug) await reload();
  drawEdits();
});
$("discard").addEventListener("click", () => {
  drafts.delete(film.slug);
  drawLines();
  areas[0]?.[0].focus();
});
$("saveLines").addEventListener("click", () => {
  const mine = typed(), empty = Object.keys(mine).find(n => !mine[n].en.trim());
  if (empty !== undefined) { toast("O replică rostită este goală. Completeaz-o sau renunță."); return areas[empty][0].focus(); }
  const lines = Object.entries(mine).map(([n, d]) => film.lines.rows[n].ro === null ? { n: +n, en: d.en } : { n: +n, en: d.en, ro: d.ro });
  change("/api/lines", { lines }, slug => { drafts.delete(slug); toast("Replicile sunt salvate."); $("approve").disabled = false; $("approve").focus(); });
});
addEventListener("beforeunload", e => { if ([...drafts.values()].some(d => Object.keys(d).length)) e.preventDefault(); });

// ---- voices ----
const audio = new Audio();
let playing = null; // { button, urls, at }
function silence() {
  audio.pause();
  if (playing) { playing.button.replaceChildren(icon("play")); playing.button.setAttribute("aria-pressed", "false"); }
  playing = null;
}
function next() {
  if (!playing || playing.at >= playing.urls.length) return silence();
  audio.src = playing.urls[playing.at++];
  audio.play().catch(error => {
    if (error.name === "AbortError") return;
    silence();
    toast("Nu pot reda fișierul de voce.");
  });
}
audio.addEventListener("ended", next);
player.addEventListener("play", silence);
function listen(button, urls) {
  const again = playing?.button === button;
  silence();
  if (again) return;
  player.pause();
  playing = { button, urls, at: 0 };
  button.replaceChildren(icon("pause"));
  button.setAttribute("aria-pressed", "true");
  next();
}
const listenButton = (label, urls) => el("button", { type: "button", className: "icon ring", "aria-label": label, "aria-pressed": "false",
  onclick: e => listen(e.currentTarget, urls) }, icon("play"));
const seconds = s => s === null ? "" : `, ${s.toLocaleString("ro-RO", { minimumFractionDigits: 1 })} s`;

function takeRow(person, take, n) {
  const name = names(person.who), { heard } = take, broken = heard?.lines.length;
  const note = !heard ? "Neverificată." : broken ? `Lipsește replica „${heard.lines[0]}”` : heard.words
    ? `Verificarea automată nu a recunoscut ${count(heard.words, "un cuvânt", "cuvinte")}.` : "Toate cuvintele se înțeleg.";
  return el("li", {},
    listenButton(`Ascultă ${name}, varianta ${n + 1}`, [`/api/take/${encodeURIComponent(film.slug)}/${encodeURIComponent(person.who)}/${n}`]),
    el("div", { className: "take-text" }, el("span", {}, `Varianta ${n + 1}`, el("span", { className: "dim" }, seconds(take.seconds))), el("span", { className: "note" }, note)),
    person.used === n ? el("span", { className: "state ok" }, icon("check"), "În folosință")
      : broken || !heard ? el("span", { className: "state" }, icon("deny"), "Nu se poate folosi")
        : el("button", { type: "button", className: "button", "aria-label": `Folosește varianta ${n + 1} pentru ${name}`, onclick: async e => {
          const button = e.currentTarget;
          button.disabled = true;
          if (await order({ slug: film.slug, action: "voice", who: person.who, take: n })) toast(`Pun varianta ${n + 1} pentru ${name}. Apoi rulează Plan și Randează: lungimile se schimbă.`);
          button.disabled = false;
        } }, "Folosește"));
}

function drawCast() {
  silence();
  const takes = film.cast.some(p => p.takes.length);
  $("voicesNote").textContent = !film.cast.length ? "Filmul nu are replici rostite încă, deci nici voci."
    : takes ? "Variantele sunt alese întâi prin măsurători, nu după ureche. Ascultă-le înainte să le accepți."
      : film.cast.some(p => p.recorded) ? "Pentru filmul acesta nu sunt păstrate variante de voce. Poți asculta vocea din film." : "";
  $("cast").replaceChildren(...film.cast.map(person => el("div", { className: "voice" },
    el("h3", {}, names(person.who)),
    person.persona && el("p", { className: "note", lang: "en" }, person.persona),
    el("ul", { className: "takes" }, person.takes.length ? person.takes.map((take, n) => takeRow(person, take, n))
      : person.parts.length ? el("li", {}, listenButton(`Ascultă ${names(person.who)}, vocea din film`, person.parts.map(p => fileUrl(`videos/${film.slug}/${p}`))),
        el("div", { className: "take-text" }, el("span", {}, "Vocea din film"), el("span", { className: "note" }, count(person.parts.length, "o replică", "replici"))),
        person.parts.length < person.recorded && el("span", { className: "state wait" }, icon("wait"), `Lipsesc ${person.recorded - person.parts.length}`))
        : el("li", {}, el("span", { className: "note" }, person.recorded ? "Fișierele de voce lipsesc." : `Voce Kokoro${person.voice ? ` (${person.voice})` : ""}, făcută la montaj. Nu are variante de ales.`))))));
}

// ---- paid voices, only when chosen here ----
async function chooseVoices(engine, voices, takes) {
  const slug = film.slug;
  const next = await post("/api/voice/film", { slug, engine, voices, takes });
  if (film.slug === slug) show(next);
  return slug;
}
// Why nothing started stays written beside the button, per film, until the next try.
const refusals = new Map();
function explain(slug, text) {
  if (text) refusals.set(slug, text);
  else refusals.delete(slug);
  if (film.slug === slug && $("elevenSaid")) $("elevenSaid").textContent = text;
}
function drawEleven() {
  const { slug } = film, { key, engine, voices, characters, scene, takes, made } = film.eleven, on = engine === "elevenlabs";
  $("eleven").hidden = !film.cast.length;
  $("eleven").open = on;
  if (!key) return $("elevenBody").replaceChildren(el("p", { className: "note" }, "Lipește întâi cheia la ", el("a", { href: "#voce" }, "Voce ElevenLabs"), "."));
  const picks = film.cast.map(p => [p.who, el("select", { "aria-label": `Vocea pentru ${names(p.who)}` }, el("option", { value: voices[p.who] || "" }, "Se încarcă vocile…"))]);
  const fixed = !scene && film.cast.some(p => p.recorded) && on, many = el("select", {}, [1, 2, 3].map(n =>
    el("option", { value: n, selected: n === takes }, `${count(n, "o dublă", "duble")}, cel mult ${count(n * characters, "un credit", "credite")}`)));
  const make = el("button", { type: "button", className: "button", onclick: async () => {
    const n = fixed ? 1 : +many.value;
    const chosen = Object.fromEntries(picks.map(([who, pick]) => [who, pick.value]).filter(([, voice]) => voice));
    const missing = picks.map(([who]) => who).filter(who => !chosen[who]);
    if (missing.length) return explain(slug, `Nu am pornit: alege o voce pentru ${missing.map(names).join(", ")}.`);
    if (!confirm(`Trimit replicile la ElevenLabs. Consumă cel mult ${count(n * characters, "un credit", "credite")}${n > 1 ? `, pentru ${n} duble` : ""}; ce e deja făcut nu se plătește din nou. Pornesc?`))
      return explain(slug, "Nu am pornit: întrebarea de confirmare a fost închisă sau blocată de browser.");
    explain(slug, "");
    make.disabled = true;
    try {
      await chooseVoices("elevenlabs", chosen, n);
      await order({ slug, action: "eleven" }, reason => explain(slug, `Nu am pornit: ${reason}`));
    } catch (error) { explain(slug, `Nu am pornit: ${error.message}`); }
    make.disabled = false;
  } }, "Fă vocile cu ElevenLabs");
  const back = on && el("button", { type: "button", className: "button quiet",
    onclick: () => chooseVoices("local", voices).then(() => { explain(slug, ""); toast("Filmul folosește din nou vocile locale. Rulează Plan și Randează."); }, error => explain(slug, error.message)) }, "Înapoi la vocile locale");
  $("elevenBody").replaceChildren(
    el("p", { className: "note" }, (on ? "Filmul folosește ElevenLabs. " : "Filmul folosește vocile locale. ") + VOICE_NOTE),
    ...picks.map(([who, pick]) => el("label", { className: "field" }, names(who), pick)),
    fixed ? "" : el("label", { className: "field" }, "Câte variante să aud", many),
    el("div", { className: "commands project-end" }, make, back || ""),
    el("p", { className: "error", id: "elevenSaid", role: "status" }, refusals.get(slug) || ""),
    ...Object.entries(made).filter(([, row]) => on && row.takes.length > 1).map(([who, { used, takes: all }]) => el("div", { className: "voice" }, el("h3", {}, `${names(who)}: alege dubla`),
      el("ul", { className: "takes" }, all.map(({ n, url }) => el("li", {}, listenButton(`Ascultă ${names(who)}, dubla ${n}`, [url]),
        el("div", { className: "take-text" }, el("span", {}, `Dubla ${n}`), el("span", { className: "note" }, "Întreagă, cu toate replicile")),
        used === n ? el("span", { className: "state ok" }, icon("check"), "În folosință")
          : el("button", { type: "button", className: "button", "aria-label": `Folosește dubla ${n} pentru ${names(who)}`, onclick: () => post("/api/voice/take", { slug, who, take: n })
            .then(next => { if (film.slug === slug) show(next); toast(`Dubla ${n} este în film. Nu a consumat nimic. Rulează Plan și Randează.`); }, error => explain(slug, error.message)) }, "Folosește")))))));
  const load = () => voiceList().then(list => { for (const [who, pick] of picks) pick.replaceChildren(...voiceOptions(list.voices, pick.value || voices[who])); }, error => {
    for (const [who, pick] of picks) pick.replaceChildren(el("option", { value: voices[who] || "" }, "Vocile nu s-au încărcat"));
    explain(slug, `Nu pot citi vocile: ${error.message}`);
  });
  if ($("eleven").open) load();
  else $("eleven").addEventListener("toggle", load, { once: true });
}

// ---- stills ----
function drawStills() {
  const { images, sheet, old } = film.stills, timed = film.final && images.some(i => i.t !== null);
  $("sheet").hidden = !sheet;
  if (sheet) $("sheet").href = fileUrl(sheet);
  $("stillsNote").textContent = !images.length ? "Nu există cadre desenate."
    : (timed ? "Apasă pe un cadru ca să duci filmul acolo." : "Apasă pe un cadru ca să-l vezi mare.")
      + (old ? " Sunt făcute înainte de ultima schimbare a regiei." : "");
  $("stills").replaceChildren(...images.map((image, n) => {
    const inside = [el("img", { src: fileUrl(image.path), alt: "", width: 270, height: 480, loading: "lazy" }),
      el("span", { className: "time" }, image.t === null ? String(n + 1) : clock(image.t))];
    return timed && image.t !== null
      ? el("button", { type: "button", className: "still", "aria-label": `Cadrul ${n + 1}, la ${clock(image.t)}`,
        onclick: () => { seek(image.t); if (phone()) location.hash = `#film/${film.slug}/film`; } }, inside)
      : el("a", { className: "still", href: fileUrl(image.path), target: "_blank", rel: "noopener", "aria-label": `Cadrul ${n + 1}, mărit` }, inside);
  }));
}

// On a wide screen all stages are one page and the bar follows the scroll; on a phone one stage shows at a time.
const center = document.querySelector("#view-film .center");
center.addEventListener("scroll", () => {
  if (phone() || current === "film") return;
  const line = center.getBoundingClientRect().top + 200;
  const passed = [...document.querySelectorAll("#stageBody .stage")].filter(s => s.getBoundingClientRect().top < line);
  if (passed.length) mark(passed.at(-1).dataset.stage);
}, { passive: true });
center.addEventListener("wheel", () => { if (current === "film") mark("cadre"); }, { passive: true });
new ResizeObserver(growAll).observe($("lines"));

function show(next) {
  film = next;
  setFilm(film);
  $("filmTitle").textContent = film.title;
  drawMeta();
  part("stages", [film.slug, film.stages], drawStages);
  part("commands", [film.slug, film.type, film.ready, film.actions, film.skill, !!film.final, film.ownIdea, film.lines.source, film.lines.approved, film.remarks.items.some(r => !r.done)], drawCommands);
  part("idea", film.idea, drawIdea);
  part("lines", [film.slug, film.lines, film.production, film.language], drawLines);
  part("cast", [film.slug, film.cast], drawCast);
  part("eleven", [film.slug, film.eleven, film.cast.map(p => p.who)], drawEleven);
  const made = film.cast.flatMap(p => p.parts).filter(p => p.startsWith("voice/eleven-")).length, all = film.cast.reduce((n, p) => n + p.lines, 0);
  const last = film.stages.find(s => s.id === "film")?.text;
  voicesReady(film.eleven.engine === "elevenlabs" && made && made === all ? `Gata: ${made} din ${all} replici.` : "",
    last === "Nerandat" || last === "De refăcut" ? " Urmează Plan, apoi Randează." : "");
  part("stills", [film.stills, !!film.final], drawStills);
}

/** Reads the open film again, for example after a command ended. */
export async function reload() {
  if (!film) return;
  const slug = film.slug;
  try {
    const next = await get("/api/film/" + encodeURIComponent(slug));
    if (film?.slug === slug) show(next);
  } catch (error) { toast(error.message); }
}

function goTo(stage, fresh) {
  const id = film.stages.some(s => s.id === stage) ? stage : "";
  mark(id || (phone() ? "film" : "idee"));
  $("app").dataset.stage = current;
  requestAnimationFrame(growAll);
  if (!id) center.scrollTop = 0;
  else if (id === "film") player.focus({ preventScroll: true });
  else {
    const heading = $("h-" + id);
    if (!phone()) requestAnimationFrame(() => heading.closest(".stage").scrollIntoView({ behavior: fresh || calm() ? "auto" : "smooth" }));
    heading.focus({ preventScroll: true });
  }
}

/** Opens a film. Resolves to its title, or to nothing when another page was opened meanwhile. */
export async function showFilm(slug, stage) {
  const turn = ++asked, fresh = film?.slug !== slug;
  if (fresh) {
    silence();
    const next = await get("/api/film/" + encodeURIComponent(slug));
    if (turn !== asked) return;
    show(next);
    follow(slug);
  }
  goTo(stage, fresh);
  return film.title;
}
export function leaveFilm() { asked++; silence(); player.pause(); }
