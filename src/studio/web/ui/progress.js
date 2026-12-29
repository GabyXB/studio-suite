// How far the ElevenLabs voices of a film are, read from the lines that studio.elevenlabs prints.
// No imports: tests/test_web_voice.py runs this file by itself.

/** { state, text, value }. value: 0 to 1, or null while the number of lines is not known yet. */
export function voiceProgress(job) {
  const tail = job.tail || "", said = tail.match(/^\d+ replici, (\d+) de făcut/m);
  const total = said ? +said[1] : null, done = (tail.match(/^voice\/eleven-.+ s, /gm) || []).length;
  const kept = done ? ` ${done} din ${total ?? "?"} sunt gata și nu se plătesc din nou.` : "";
  if (job.running === undefined && job.code === undefined) return { state: "wait", text: "În așteptare: rulează altă comandă.", value: null };
  if (job.running) {
    if (!total) return { state: "run", text: "Se încarcă…", value: null };
    if (done >= total) return { state: "run", text: "100%, se salvează…", value: 1 };
    return { state: "run", text: `${Math.floor(100 * done / total)}%, replica ${done + 1} din ${total}`, value: done / total };
  }
  if (job.stopped) return { state: "stopped", text: "Oprită." + kept, value: null };
  if (job.code === 0) return { state: "ok", text: total ? `Gata: ${total} din ${total} replici.` : "Gata: replicile erau deja făcute.", value: null };
  const last = tail.trim().split("\n").at(-1).trim();
  // a message of ours is a sentence; anything else is a Python error, kept in the log
  const why = !last || /^(voice\/|\d+ replici|[\w.]+(Error|Exception|Interrupt)\b)/.test(last) ? "Eroare neașteptată. Detaliile sunt în Jurnal, sus." : last;
  return { state: "bad", text: `A eșuat: ${why}${kept}`, value: null };
}
