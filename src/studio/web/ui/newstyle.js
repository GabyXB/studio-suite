// Screen 1c: a new style, from a reference video (file or link) or from a description.
import { $, check, toast } from "./dom.js";
import { post } from "./api.js";

const form = $("styleForm");

async function send(file) {
  const response = await fetch("/api/styles/upload", { method: "POST", headers: { "X-Studio": "1" }, body: file });
  const answer = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(answer.error || "Fișierul nu a ajuns.");
  return answer.upload;
}

form.addEventListener("submit", async e => {
  e.preventDefault();
  const value = name => form.elements[name].value.trim(), file = form.elements.file.files[0];
  const given = file || value("link") || value("description");
  if (!check(form.elements.description, given ? "" : "Alege un film, pune un link sau scrie o descriere.")) return form.elements.description.focus();
  if (file && file.size > 200 * 1024 * 1024) return toast("Filmul are cel mult 200 MB.");
  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  try {
    if (file || value("link")) toast("Aduc filmul și scot cadrele. Poate dura câteva minute.");
    const upload = file ? await send(file) : "";
    const done = await post("/api/styles/new", { direction: value("direction"), name: value("name"), description: value("description"),
      link: file ? "" : value("link"), upload });
    form.reset();
    location.hash = "#chat/" + done.chat;
  } catch (error) { toast(error.message); }
  button.disabled = false;
});

export function showStyle(direction) {
  const wanted = form.querySelector(`input[name="direction"][value="${direction}"]`);
  if (wanted) wanted.checked = true;
  return "Stil nou";
}
