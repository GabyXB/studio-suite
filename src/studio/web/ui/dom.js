// Small helpers shared by every screen. Text only ever goes in through append / textContent.
export const $ = id => document.getElementById(id);

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node && !key.includes("-")) node[key] = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter(c => c !== null && c !== undefined && c !== false));
  return node;
}

export function icon(name) {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  const use = document.createElementNS(NS, "use");
  use.setAttribute("href", "#i-" + name);
  svg.setAttribute("aria-hidden", "true");
  svg.append(use);
  return svg;
}

/** `code` and **bold** inside plain text. */
export const rich = text => text.split(/(`[^`]+`|\*\*[^*]+\*\*)/).filter(Boolean).map(part =>
  part.startsWith("`") ? el("code", {}, part.slice(1, -1))
    : part.startsWith("**") ? el("strong", {}, part.slice(2, -2)) : part);

export const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
export const phone = () => matchMedia("(max-width: 800px)").matches;

let timer, since = 0;
export function toast(text) {
  since = Date.now();
  $("toast").textContent = text;
  $("toast").classList.add("on");
  clearTimeout(timer);
  timer = setTimeout(() => $("toast").classList.remove("on"), 6000);
}

/** For a change of page. A message said just now, together with that change, stays. */
export const hideToast = () => { if (Date.now() - since > 1000) $("toast").classList.remove("on"); };

/** Shows or clears the message under a field; returns true when the field is fine. */
export function check(input, message) {
  const note = $(input.id + "Error");
  note.hidden = !message;
  note.textContent = message || "";
  input.toggleAttribute("aria-invalid", !!message);
  if (message) input.setAttribute("aria-invalid", "true");
  return !message;
}
/** "un film", "3 filme", "20 de filme". */
export const count = (n, one, many) => n === 1 ? one : `${n} ${n % 100 >= 20 || (n && n % 100 === 0) ? "de " : ""}${many}`;
