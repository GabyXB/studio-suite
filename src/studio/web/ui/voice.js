// Screen 4: the ElevenLabs key, kept by the panel outside the project, and a short paid test.
import { $, check, el, toast } from "./dom.js";
import { get, post } from "./api.js";
import { refresh } from "./jobs.js";

const sound = $("voiceSound");
let known = null, state = { key: false, limit: 150, sample: null }, waiting = false;

/** The account's voices, asked once per key. Rejects with a message that can be shown. */
export const voiceList = () => known ??= get("/api/voice/list").catch(error => { known = null; throw error; });
const voiceOption = (v, chosen) => el("option", { value: v.id, selected: v.id === chosen },
  v.name + ([v.accent && `accent ${v.accent}`, v.about].filter(Boolean).length ? ` (${[v.accent && `accent ${v.accent}`, v.about].filter(Boolean).join(", ").replaceAll("_", " ")})` : ""));
/** Voices that ElevenLabs lists for Romanian come first, in a group of their own. */
export function voiceOptions(voices, chosen) {
  const ours = voices.filter(v => (v.languages || []).some(code => /^ro/.test(code))), rest = voices.filter(v => !ours.includes(v));
  const lost = chosen && !voices.some(v => v.id === chosen);
  return [el("option", { value: "" }, "Alege vocea"), lost && el("option", { value: chosen, selected: true }, "Vocea aleasă (nu mai apare în cont)"),
    ...[["Verificate în română", ours], [ours.length ? "Celelalte" : "Nicio voce din cont nu e marcată pentru română", rest]].filter(([, list]) => list.length)
      .map(([label, list]) => el("optgroup", { label }, list.map(v => voiceOption(v, chosen))))].filter(Boolean);
}
export const VOICE_NOTE = "Vocile pot citi și română, dar accentul lor rămâne cel scris în listă.";

function draw() {
  $("keyState").textContent = state.key ? "Cheia este setată." : "Cheia nu este setată.";
  $("keyForget").hidden = !state.key;
  $("keySave").textContent = state.key ? "Înlocuiește cheia" : "Salvează cheia";
  $("voiceTest").hidden = !state.key;
  $("voiceText").maxLength = state.limit;
  $("voiceSay").disabled = waiting;
  count();
  sound.hidden = !state.sample;
  const url = state.sample ? "/api/voice/sample?" + state.sample : "";
  if (url && !sound.src.endsWith(url)) sound.src = url;
}
function count() {
  $("voiceCount").textContent = `${$("voiceText").value.length} din cel mult ${state.limit} de caractere. Testul consumă credite, cam unul pe caracter.`;
}
$("voiceText").addEventListener("input", count);

async function drawVoices() {
  $("voiceAccount").textContent = "Citesc vocile din cont.";
  try {
    const { voices, account } = await voiceList();
    $("voicePick").replaceChildren(...voiceOptions(voices, $("voicePick").value));
    $("voiceAccount").textContent = (account?.limit ? `Plan ${account.tier}: ${account.used} din ${account.limit} credite folosite.` : "Cheia nu poate citi creditele contului.")
      + (account?.tier === "free" ? " Planul gratuit nu dă drept de folosire comercială." : "");
  } catch (error) { $("voiceAccount").textContent = error.message; }
}

async function setKey(key) {
  known = null;
  try {
    state.key = (await post("/api/voice/key", { key })).key;
    $("keyForm").reset();
    check($("voiceKey"), "");
    toast(state.key ? "Cheia este salvată pe calculatorul acesta." : "Cheia este ștearsă.");
    draw();
    if (state.key) drawVoices();
  } catch (error) { check($("voiceKey"), error.message); }
}
$("keyForm").addEventListener("submit", e => {
  e.preventDefault();
  const key = $("voiceKey").value.trim();
  if (check($("voiceKey"), key ? "" : "Lipește cheia.")) setKey(key);
});
$("keyForget").addEventListener("click", () => { if (confirm("Șterg cheia ElevenLabs de pe acest calculator?")) setKey(null); });

const pause = () => new Promise(done => setTimeout(done, 700));
$("voiceTest").addEventListener("submit", async e => {
  e.preventDefault();
  const voice = $("voicePick").value, text = $("voiceText").value.trim();
  if (!voice || !text) return void ($("voiceResult").textContent = voice ? "Scrie replica." : "Alege vocea.");
  waiting = true;
  draw();
  $("voiceResult").textContent = "În lucru. Dacă rulează altă comandă, testul așteaptă după ea.";
  try {
    let queue = await post("/api/voice/test", { voice, text }), mine = null;
    const all = () => [...(queue.job ? [queue.job] : []), ...queue.waiting, ...queue.done];
    const id = Math.max(...all().filter(j => j.action === "eleven-test").map(j => j.id));
    refresh();
    while ((mine = all().find(j => j.id === id)) && (mine.running || mine.code === undefined)) {
      await pause();
      queue = await get("/api/queue");
    }
    $("voiceResult").textContent = mine?.stopped ? "Testul a fost oprit." : mine?.tail.trim().split("\n").at(-1) || "Testul nu a mai rulat.";
    known = null;
    state = await get("/api/voice");
    if (state.key) drawVoices();
  } catch (error) { $("voiceResult").textContent = error.message; }
  waiting = false;
  draw();
});

export async function showVoice() {
  state = await get("/api/voice");
  draw();
  if (state.key) drawVoices();
  return "Voce ElevenLabs";
}
export function leaveVoice() {
  sound.pause();
  $("keyForm").reset(); // a pasted key does not stay in the page
}
