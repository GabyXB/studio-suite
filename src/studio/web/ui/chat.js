// The conversation, drawn from the panel's events (chat_events.py), and the composer.
import { $, clock, el, icon, toast } from "./dom.js";
import { get, post } from "./api.js";
import { designs, more as styleTypes } from "./data.js";
import { markdown } from "./markdown.js";

const input = $("message"), log = $("log"), thread = $("thread");
const MAX_IMAGE = 5 * 1024 * 1024, MAX_IMAGES = 6, MAX_ALL = 30 * 1024 * 1024; // the server has the same limits
const KINDS = ["image/png", "image/jpeg", "image/webp", "image/gif"];
let options = null, talks = [], shell = {}, films = [];
let open = null, shown = false; // open: the conversation on the page; shown: its screen is visible
const drafts = new Map(); // conversation -> what was typed and attached but not sent

const fresh = id => ({ id, seq: 0, source: null, busy: false, sending: false, texts: new Map(), steps: new Map(), group: null, turn: 0,
  failed: false, last: null, sent: [], film: "", model: "" });

// ---- drawing: a group is everything Claude does between two messages of the user ----
const stay = () => log.scrollHeight - log.scrollTop - log.clientHeight < 60;
const bottom = () => { log.scrollTop = log.scrollHeight; };

function group() {
  if (!open.group) {
    thread.querySelector(".empty")?.remove();
    const working = el("p", { className: "working", hidden: true }, el("span", { className: "spinner" }), "Claude lucrează");
    open.group = { node: el("div", { className: "claude" }, el("span", { className: "hidden-text" }, "Claude:"), working), working };
    thread.append(open.group.node);
  }
  return open.group;
}
function place(node, agent) {
  const owner = agent && open.steps.get(agent);
  if (owner) owner.body.append(node);
  else { group(); (open.group.failure || open.group.working).before(node); } // the end of a cut text comes after its error
}
function drawWorking() {
  if (open.busy) group();
  if (!open.group) return;
  const visible = [...open.texts.values()].some(t => t.live) || [...open.steps.values()].some(s => s.state === "run");
  open.group.working.hidden = !open.busy || visible;
}

const MARKS = { run: () => el("span", { className: "spinner" }), ok: icon.bind(null, "check"), bad: icon.bind(null, "alert"),
  denied: icon.bind(null, "deny"), stopped: icon.bind(null, "stop") };
const WORDS = { bad: "nu a mers", denied: "refuzat", stopped: "oprit" };

function step(event) {
  let made = open.steps.get(event.id);
  if (made) return made;
  const title = el("span", { className: "step-title" }), count = el("span", { className: "dim" }), word = el("span", { className: "dim time" });
  const mark = el("span", { className: "step-mark" }), body = el("div", { className: "step-body" });
  const node = el("details", { className: "step" }, el("summary", {}, mark, title, count, word, el("span", { className: "chevron" }, icon("chevron"))), body);
  made = { node, title, count, word, mark, body, state: "", from: event.time, queued: false, agent: false };
  open.steps.set(event.id, made);
  place(node, event.agent);
  setState(made, "run");
  return made;
}
function setState(made, state, time) {
  if (made.state === state) return;
  made.state = state;
  made.node.className = "step " + state;
  made.mark.replaceChildren(MARKS[state]());
  const took = time - made.from;
  made.word.textContent = WORDS[state] || (state === "ok" && took >= 5 ? clock(took) : "");
  tick();
}
const running = () => open ? [...open.steps.values()].filter(s => s.state === "run") : [];
function tick() {
  for (const s of running()) s.word.textContent = s.queued ? "așteaptă la rând" : "rulează, " + clock(Math.max(0, Date.now() / 1000 - s.from));
}
setInterval(tick, 1000);
const block = (name, text) => el("div", { className: "said" }, el("span", { className: "note" }, name), el("pre", { tabindex: "0" }, text));

function diff(event) {
  const signs = { "+": "ins", "-": "del", " ": "span" };
  return el("div", { className: "diff", role: "group", "aria-label": `Schimbări în ${event.path}` },
    event.diff.map(([sign, text]) => el(signs[sign] || "span", {}, el("span", { className: "sign" }, sign === "-" ? "−" : sign), el("span", {}, text || " "))),
    event.cut && el("span", { className: "note" }, "Restul schimbărilor nu este arătat."));
}

function write(event) {
  let made = open.texts.get(event.id);
  if (!made) {
    made = { node: el("div", { className: "text" }), text: "", live: true, asked: 0 };
    open.texts.set(event.id, made);
    place(made.node, event.agent);
  }
  return made;
}
function redraw(made) {
  const keep = stay();
  made.asked = 0;
  made.node.classList.toggle("writing", made.live);
  made.node.replaceChildren(...markdown(made.text));
  if (keep) bottom();
}

function userMessage(event) {
  const mine = open.sent.findIndex(s => s.text === event.text && s.names.length === event.images.length);
  const pictures = mine >= 0 ? open.sent.splice(mine, 1)[0].pictures : [];
  const text = el("p", { className: "user-text" }, event.text);
  const node = el("div", { className: "user" }, el("span", { className: "hidden-text" }, "Tu:"),
    pictures.length ? el("div", { className: "sent" }, pictures.map(p => p.canvas))
      : event.images.map(name => el("span", { className: "chip named" }, icon("image"), el("span", { className: "cut", title: name }, name))),
    event.text && text);
  if (event.text.length > 600) {
    text.classList.add("folded");
    const more = el("button", { type: "button", className: "button quiet", "aria-expanded": "false", onclick: () => {
      const folded = text.classList.toggle("folded");
      more.textContent = folded ? "Arată tot" : "Arată mai puțin";
      more.setAttribute("aria-expanded", String(!folded));
    } }, "Arată tot");
    node.append(more);
  }
  open.last = { text: event.text, film: event.film || "", names: event.images, pictures };
  return node;
}

const again = () => el("button", { type: "button", className: "button again", onclick: () => {
  const { text, film, names, pictures } = open.last;
  if (names.length && !pictures.length) { // the panel keeps only the names of old pictures
    input.value = text;
    drawSend();
    input.focus();
    return toast("Atașează din nou imaginile, apoi trimite.");
  }
  send(text, pictures, film);
} }, "Încearcă din nou");
function failure(title, text, details) {
  return el("div", { className: "failure" }, icon("alert"), el("div", {}, el("strong", {}, title), el("p", {}, text),
    details && el("details", { className: "more" }, el("summary", {}, icon("chevron"), "Jurnal"), el("pre", {}, details)),
    open.last && again()));
}

const WINDOWS = { five_hour: "limita de 5 ore", seven_day: "limita săptămânală", seven_day_opus: "limita săptămânală pentru Opus", seven_day_sonnet: "limita săptămânală pentru Sonnet" };
function limit(event) {
  const name = WINDOWS[event.window] || "limita abonamentului Claude", date = new Date(event.resetsAt * 1000);
  const when = event.resetsAt && !Number.isNaN(date.getTime())
    ? ` Se reînnoiește ${date.toLocaleString("ro-RO", { weekday: "long", hour: "2-digit", minute: "2-digit" })}.` : "";
  const text = event.status === "rejected" ? `Ai atins ${name}.` : `Ai folosit ${Math.round(event.used * 100)}% din ${name}.`;
  return el("p", { className: "limit" }, icon("alert"), el("span", {}, text + when));
}

const HANDLERS = {
  user(event) {
    thread.querySelector(".empty")?.remove();
    for (const old of thread.querySelectorAll(".again")) old.remove();
    if (open.group) open.group.working.hidden = true;
    open.group = null;
    open.busy = true;
    thread.append(userMessage(event));
    if ((event.film || "") !== open.film) chooseFilm(event.film || "");
    bottom();
  },
  turn(event) {
    if (event.state === "started") { open.busy = true; open.failed = false; return say("Claude lucrează."); }
    open.busy = false;
    for (const s of open.steps.values()) if (s.state === "run") setState(s, event.stopped ? "stopped" : event.ok ? "ok" : "bad", event.time);
    for (const t of open.texts.values()) if (t.live) { t.live = false; redraw(t); }
    if (event.stopped) place(el("p", { className: "note" }, "Oprit de tine."));
    else if (event.error && !open.failed) place(failure("Răspunsul s-a întrerupt", "Ce s-a scris până aici a rămas.", event.error));
    say(event.stopped ? "Oprit." : event.ok ? "Claude a terminat." : "Răspunsul s-a întrerupt.");
    changed();
  },
  text(event) {
    const made = write(event);
    if (!made.live) return; // the finished message is already here
    made.text = made.text.slice(0, event.at) + event.delta;
    made.asked ||= requestAnimationFrame(() => redraw(made));
  },
  message(event) {
    const made = write(event);
    cancelAnimationFrame(made.asked);
    made.text = event.text;
    made.live = false;
    redraw(made);
  },
  tool(event) {
    const made = step(event);
    made.title.textContent = event.label;
    if (event.detail) made.body.prepend(el("p", { className: "detail" }, event.detail));
  },
  agent(event) {
    const made = step(event);
    if (event.state === "started") {
      made.agent = true;
      made.title.textContent = [event.name, event.label].filter(Boolean).join(": ");
      made.count.textContent = "ajutor";
      return;
    }
    if (event.output && !made.body.querySelector(".text")) made.body.append(el("div", { className: "text" }, markdown(event.output)));
    if (made.state === "run") setState(made, event.ok ? "ok" : "bad", event.time);
  },
  tool_done(event) {
    const made = step(event);
    if (!made.title.textContent) made.title.textContent = "Pas";
    if (made.state !== "denied" && !made.changed && event.output) made.body.append(block(event.ok ? "Rezultat" : "Eroare", event.output));
    if (!made.body.childNodes.length) made.body.append(el("p", {}, "Fără text."));
    if (made.state === "run") setState(made, event.ok ? "ok" : "bad", event.time);
  },
  file(event) {
    const made = step(event);
    made.changed = true;
    made.title.textContent = `${event.change === "create" ? "A creat" : "A modificat"} ${event.path}`;
    made.count.textContent = `+${event.added} −${event.removed}`;
    made.body.append(diff(event));
    made.node.open = event.diff.length <= 12;
  },
  job(event) {
    if (!event.id) return;
    const made = step(event);
    made.queued = event.state === "queued";
    if (!made.queued) made.from = event.time;
    tick();
  },
  denied(event) {
    const made = step(event);
    if (!made.title.textContent) made.title.textContent = event.tool || "Pas";
    made.body.append(el("p", {}, event.message));
    made.node.open = true;
    setState(made, "denied");
  },
  limit(event) { place(limit(event)); },
  notice(event) { place(el("p", { className: "note" }, event.text)); },
  error(event) {
    open.failed = true;
    const node = failure("Claude s-a oprit", "Ce s-a scris până aici a rămas. Poți încerca din nou.", event.message);
    place(node);
    open.group.failure = node;
  }
};

function handle(event) {
  if (event.seq !== undefined) { // pieces of a text have no number
    if (event.seq <= open.seq) return;
    if (!open.seq && event.seq > 1) thread.append(el("p", { className: "note" }, "Începutul conversației nu mai este păstrat."));
    open.seq = event.seq;
  }
  const keep = stay();
  try {
    HANDLERS[event.type]?.(event);
  } catch (error) { // one odd event must not hide the rest of the conversation
    console.error(error);
  }
  drawWorking();
  drawSend();
  if (keep) bottom();
}

let later;
/** Claude may have changed films: the lists and the film beside the chat are read again. */
function changed() {
  clearTimeout(later);
  later = setTimeout(() => { loadTalks().catch(() => {}); shell.changed(); }, 200);
}
const say = text => { if ($("chatStatus").textContent !== text) $("chatStatus").textContent = text; };

// ---- the stream ----
function connect() {
  if (!open?.id || !shown || open.source) return;
  const mine = open;
  const source = mine.source = new EventSource(`/api/chats/${mine.id}/events?after=${mine.seq}`); // it reconnects by itself
  source.onopen = () => { $("chatLink").hidden = true; };
  source.onmessage = message => { if (open === mine) handle(JSON.parse(message.data)); };
  source.onerror = () => {
    if (open !== mine || !shown) return;
    $("chatLink").hidden = false;
    if (source.readyState !== EventSource.CLOSED) return;
    mine.source = null; // refused, not only cut: ask again more slowly
    setTimeout(() => { if (open === mine) connect(); }, 5000);
  };
}
function disconnect() {
  open?.source?.close();
  if (open) open.source = null;
  $("chatLink").hidden = true;
}

// ---- conversations ----
let polling;
export async function loadTalks() {
  clearTimeout(polling);
  try {
    const data = await get("/api/chats");
    talks = data.chats;
    if (!options) {
      options = data;
      $("model").replaceChildren(...data.models.map(m => el("option", { value: m.id }, m.name)));
    }
  } catch (error) {
    $("talksNote").textContent = error.status === 404 ? "Repornește panoul ca să meargă chatul." : error.message;
    $("talksNote").hidden = false;
    throw error.status === 404 ? new Error("Panoul pornit este mai vechi decât chatul. Repornește-l.") : error;
  } finally {
    if (talks.some(t => t.busy)) polling = setTimeout(() => loadTalks().catch(() => {}), 5000);
  }
  $("talksNote").textContent = "Nicio conversație încă";
  $("talksNote").hidden = talks.length > 0;
  $("talks").replaceChildren(...talks.map(t => el("li", {}, el("a", { className: "side-link", href: "#chat/" + t.id, "data-nav": "chat/" + t.id, title: t.title },
    el("span", { className: "cut" }, t.title), t.busy && el("span", { className: "spinner", role: "img", "aria-label": "Claude lucrează" })))));
  shell.listed();
  if (open?.id) title();
}
function title() {
  const name = talks.find(t => t.id === open.id)?.title || "Conversație nouă";
  $("talkTitle").textContent = $("talkTitle").title = name;
  $("talkRename").hidden = $("talkDelete").hidden = !open.id;
  if (shown) shell.titled(name, open.id);
  return name;
}

function empty() {
  const film = films.find(f => f.slug === open.film);
  const starters = [...(film ? [`Schimbă o replică în ${film.title}`, "Rezolvă remarcile mele din film"] : []), "Propune trei idei noi"];
  return el("div", { className: "empty" }, el("p", { className: "empty-title" }, "Ce schimbăm?"),
    el("p", { className: "lead" }, "Claude vede toate filmele, dar scrie numai în folderul lor."),
    el("ul", {}, starters.map(s => el("li", {}, el("button", { type: "button", className: "button", onclick: () => {
      input.value = s;
      drawSend();
      input.focus();
    } }, s)))));
}

/** The film that goes along with the next message, also shown beside the chat. */
function chooseFilm(slug) {
  open.film = films.some(f => f.slug === slug) ? slug : "";
  $("about").value = open.film;
  if (thread.querySelector(".empty")) thread.replaceChildren(empty());
  shell.film(open.film);
}
export function setFilms(list) {
  films = list;
  $("about").replaceChildren(el("option", { value: "" }, "Fără film"), ...films.map(f => el("option", { value: f.slug }, f.title)));
  if (open) $("about").value = open.film;
}

let turns = 0;
/** Shows a conversation, or an empty one when `id` is "". Returns its title. */
export async function showChat(id, film) {
  const turn = ++turns;
  if (!options || (id && !talks.some(t => t.id === id))) await loadTalks();
  if (turn !== turns) return; // another screen was opened meanwhile
  const known = talks.find(t => t.id === id);
  if (id && !known) throw new Error("Nu există conversația.");
  shown = true;
  if (!open || open.id !== id) {
    disconnect();
    if (open) drafts.set(open.id, { text: input.value, attached: attached.splice(0) });
    open = fresh(id);
    open.model = $("model").value = known?.model || options.model;
    const draft = drafts.get(id);
    input.value = draft?.text || "";
    attached.push(...(draft?.attached || []));
    drawAttached();
    closeSkills();
    thread.replaceChildren(...(id ? [] : [empty()]));
    chooseFilm(id ? "" : film); // an old conversation brings its film with its messages
  } else shell.film(open.film);
  connect();
  drawSend();
  requestAnimationFrame(() => { drawSend(); bottom(); }); // the height of the box is known once it is visible
  return title();
}
export function leaveChat() { turns++; shown = false; disconnect(); }

$("talkRename").addEventListener("click", async () => {
  const id = open.id, name = prompt("Numele conversației", $("talkTitle").textContent)?.trim();
  if (!name) return;
  try { await post(`/api/chats/${id}/title`, { title: name }); await loadTalks(); } catch (error) { toast(error.message); }
});
$("talkDelete").addEventListener("click", async () => {
  const id = open.id;
  if (!confirm(`Ștergi conversația „${$("talkTitle").textContent}”? Filmele rămân. Conversația nu se mai poate recupera în panou.`)) return;
  try {
    await post(`/api/chats/${id}/delete`, {});
    drafts.delete(id);
    location.hash = "#chat/nou";
    await loadTalks();
  } catch (error) { toast(error.message); }
});

// ---- composer ----
const attached = []; // { name, type, data, canvas }
function drawSend() {
  const busy = !!open?.busy;
  const written = input.value.trim() || attached.length;
  $("send").hidden = busy && !written; // a message sent while Claude works waits for its turn
  $("send").title = busy ? "Trimite; Claude îl citește când ajunge la el" : "Trimite";
  $("stop").hidden = !busy;
  $("send").disabled = !!open?.sending || !written;
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 220) + "px";
}

function drawAttached() {
  $("attached").replaceChildren(...attached.map((a, n) => el("span", { className: "chip" }, a.canvas,
    el("span", { className: "cut", title: a.name }, a.name),
    el("button", { type: "button", className: "icon", "aria-label": `Scoate ${a.name}`, onclick: () => {
      attached.splice(n, 1);
      drawAttached();
      input.focus();
    } }, icon("close")))));
  drawSend();
}

const base64 = file => new Promise((done, fail) => {
  const reader = new FileReader();
  reader.onload = () => done(reader.result.slice(reader.result.indexOf(",") + 1));
  reader.onerror = () => fail(reader.error);
  reader.readAsDataURL(file);
});
async function attach(file) {
  if (!file) return;
  const mine = open;
  if (!KINDS.includes(file.type)) return toast("Imaginile pot fi PNG, JPEG, WebP sau GIF.");
  if (file.size > MAX_IMAGE) return toast(`${file.name} are peste 5 MB.`);
  if (attached.length >= MAX_IMAGES) return toast(`Cel mult ${MAX_IMAGES} imagini la un mesaj.`);
  try {
    // Drawn on a canvas: the panel's security policy does not allow blob: pictures.
    const picture = await createImageBitmap(file), data = await base64(file);
    if (open !== mine) return;
    if (attached.reduce((sum, a) => sum + a.data.length, data.length) > MAX_ALL) return toast("Imaginile sunt prea mari împreună. Trimite-le pe rând.");
    const scale = 96 / picture.height;
    const canvas = el("canvas", { width: Math.max(1, Math.min(200, Math.round(picture.width * scale))), height: 96, role: "img", "aria-label": file.name });
    canvas.getContext("2d").drawImage(picture, 0, 0, picture.width * scale, 96);
    attached.push({ name: file.name, type: file.type, data, canvas });
    drawAttached();
  } catch {
    toast(`Nu pot deschide imaginea ${file.name}.`);
  }
}

/** Returns true when the panel took the message; the message is then drawn from its event. */
async function send(text, pictures, film) {
  const mine = open;
  if (mine.sending) return false;
  mine.sending = true;
  drawSend();
  const sent = { text, pictures, names: pictures.map(p => p.name) };
  try {
    if (!mine.id) {
      const made = await post("/api/chats", { model: mine.model });
      mine.id = made.id;
      drafts.delete("");
      talks.unshift(made);
      if (open === mine && shown) { shell.created(made.id); connect(); }
    }
    mine.sent.push(sent);
    await post(`/api/chats/${mine.id}/send`, { text, film, images: pictures.map(({ name, type, data }) => ({ name, type, data })) });
    loadTalks().catch(() => {});
    return true;
  } catch (error) {
    mine.sent = mine.sent.filter(s => s !== sent);
    toast(error.message);
    return false;
  } finally {
    mine.sending = false;
    if (open === mine) drawSend();
  }
}

$("composer").addEventListener("submit", async e => {
  e.preventDefault();
  if ($("send").disabled) return;
  closeSkills();
  const mine = open, typed = input.value, pictures = [...attached];
  if (!await send(typed.trim(), pictures, mine.film)) return;
  if (open === mine) {
    if (input.value === typed) input.value = "";
    attached.splice(0, attached.length, ...attached.filter(a => !pictures.includes(a)));
    drawAttached();
  } else drafts.delete(mine.id);
});
$("stop").addEventListener("click", async () => {
  $("stop").disabled = true;
  try { await post(`/api/chats/${open.id}/stop`, {}); say("Se oprește."); } catch (error) { toast(error.message); }
  $("stop").disabled = false;
  input.focus();
});
$("model").addEventListener("change", async () => {
  const mine = open, model = $("model").value;
  try {
    if (mine.id) await post(`/api/chats/${mine.id}/model`, { model });
    mine.model = model;
    const known = talks.find(t => t.id === mine.id);
    if (known) known.model = model;
  } catch (error) {
    toast(error.message);
    if (open === mine) $("model").value = mine.model;
  }
});
$("about").addEventListener("change", () => chooseFilm($("about").value));
$("attach").addEventListener("click", () => $("file").click());
$("file").addEventListener("change", async e => { const files = [...e.target.files]; e.target.value = ""; for (const file of files) await attach(file); });
input.addEventListener("paste", async e => {
  const files = [...e.clipboardData.files].filter(f => f.type.startsWith("image/"));
  if (files.length) { e.preventDefault(); for (const file of files) await attach(file); }
});

// ---- "/" list ----
const ABOUT = { compact: "Rezumă conversația, ca să încapă mai mult.", context: "Arată cât loc mai are conversația.", usage: "Arată cât ai folosit din abonament.",
  "video-edit": "Montaj dintr-o filmare reală.", "video-ad": "Reclamă dintr-un produs și un brief.",
  ...Object.fromEntries(designs.map(d => ["video-" + d.type, d.name + ". " + d.good])),
  ...Object.fromEntries(styleTypes.map(d => ["video-" + d.type, d.name + "."])) };
const list = $("skills");
let found = [], active = 0;
function openSkills(filter) {
  found = (options?.commands || []).filter(name => name.includes(filter));
  active = 0;
  list.replaceChildren(...found.map((name, n) => el("div", { className: "skill", id: "skill-" + n, role: "option",
    onpointerdown: e => { e.preventDefault(); pick(n); } },
    el("strong", {}, "/" + name), el("span", { className: "dim" }, ABOUT[name] || ""))));
  if (!found.length) return closeSkills();
  list.hidden = false;
  input.setAttribute("aria-expanded", "true");
  point(0);
}
function point(n) {
  active = (n + found.length) % found.length;
  [...list.children].forEach((o, i) => o.setAttribute("aria-selected", String(i === active)));
  list.children[active].scrollIntoView({ block: "nearest" });
  input.setAttribute("aria-activedescendant", "skill-" + active);
}
function closeSkills() {
  list.hidden = true;
  input.setAttribute("aria-expanded", "false");
  input.removeAttribute("aria-activedescendant");
}
function pick(n) {
  input.value = `/${found[n]} `;
  closeSkills();
  drawSend();
  input.focus();
}
input.addEventListener("input", () => {
  drawSend();
  const typed = input.value.match(/^\/([\w-]*)$/);
  if (typed) openSkills(typed[1]);
  else closeSkills();
});
input.addEventListener("blur", closeSkills);
$("slash").addEventListener("pointerdown", e => e.preventDefault()); // keeps the focus, so blur does not close the list
$("slash").addEventListener("click", () => {
  if (!list.hidden) return closeSkills();
  if (!input.value.trim()) input.value = "/";
  input.focus();
  if (input.value === "/") openSkills("");
  else toast("Un skill se pune la începutul mesajului.");
  drawSend();
});
input.addEventListener("keydown", e => {
  if (e.isComposing) return;
  if (!list.hidden) {
    const act = { ArrowDown: () => point(active + 1), ArrowUp: () => point(active - 1),
      Enter: () => pick(active), Tab: () => pick(active), Escape: closeSkills }[e.key];
    if (act) { e.preventDefault(); return act(); }
  }
  // On a touch keyboard Enter makes a new line; the button sends.
  if (e.key === "Enter" && !e.shiftKey && !matchMedia("(pointer: coarse)").matches) {
    e.preventDefault();
    $("composer").requestSubmit();
  }
});

/** What the shell does for the chat: film(slug), changed(), created(id), titled(name, id), listed(). */
export function startChat(calls) { shell = calls; return loadTalks().catch(() => {}); }
