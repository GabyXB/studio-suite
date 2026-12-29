// The styles of every direction, each with what it can do today and the film it comes from.
import { calm, el, icon } from "./dom.js";
import { fileUrl, get } from "./api.js";

let known = null;
/** { designs: { type: works }, groups, references, styles } from styles.py. */
export const fresh = () => { known = null; }; // a style added in a conversation appears without a reload
export const loadStyles = () => known ??= get("/api/styles").catch(error => { known = null; throw error; });

/** "film": it has made one; "ready": the package can, not tried; "idea": only described. */
const BADGES = { film: "Poate produce un film", ready: "Implementat, neprobat", idea: "Doar descriere", missing: "Neimplementat",
  pending: "În analiză", broken: "Neterminat" };
export const badge = state => el("span", { className: "badge " + state }, BADGES[state]);
export const stateOf = style => style.state && style.state !== "ready" ? style.state : style.works ? "film" : style.ready ? "ready" : style.needs ? "missing" : "idea";

const link = (href, text, name) => el("a", { href, target: "_blank", rel: "noopener noreferrer", "aria-label": `${text}: ${name}` }, text);
/** Where to see the style: the user's own video, or a page on the web. */
function seen(style, references) {
  if (style.url) return [link(style.url, "Vezi exemplul", style.name)];
  const from = style.refs ? references.filter(r => style.refs.includes(r.id)) : [style];
  const videos = from.filter(r => r.video);
  if (style.custom) return style.chat ? [el("a", { href: "#chat/" + style.chat }, "Vezi analiza")] : [];
  return videos.map((r, n) => link("/api/reference/" + r.id, videos.length > 1 ? `Exemplul ${n + 1}` : "Vezi exemplul", r.name));
}

/** One style as a radio button. The links stay outside the label, so they do not choose it. */
export function styleRow(group, style, references, chosen, onchange) {
  return el("div", { className: "style-row" },
    el("label", {}, el("input", { type: "radio", name: group, value: style.id, defaultChecked: chosen, disabled: !!style.needs, onchange }),
      el("span", {}, el("strong", {}, style.name), style.works === undefined ? null : badge(stateOf(style)),
        style.look && el("span", { className: "note" }, style.look[0].toUpperCase() + style.look.slice(1)), style.note && el("span", { className: "note limit" }, style.note))),
    el("span", { className: "style-links" }, seen(style, references)));
}

/** The picture of a style: a finished film of its type, the reference it comes from, or its name. */
export function picture(style, references, film) {
  const still = (src, at) => el("video", { src: `${src}#t=${at}`, muted: true, loop: true, playsInline: true, preload: "metadata", tabIndex: -1, "aria-hidden": "true", "data-at": at });
  if (film) return still(fileUrl(film.path), film.still);
  if (style.custom) return style.poster ? el("img", { src: `/api/styles/poster/${style.id}`, alt: "", loading: "lazy" }) : null;
  if (style.type === "looks") return el("img", { src: `look-${style.id}.jpg`, alt: "", loading: "lazy" });
  if (style.still) return el("img", { src: `poster-${style.id}.jpg`, alt: "", loading: "lazy" });
  if (style.poster === false) return null; // its references look nothing like what it makes
  const from = (style.refs || [style.id]).map(id => references.find(r => r.id === id)).find(r => r?.video);
  return from ? still("/api/reference/" + from.id, 3) : null;
}

/** One choice as a picture card. The links stay outside the label, so they do not choose it. */
export function styleCard(group, { value, name, good, note, media, state, links = [], checked, disabled, onchange }) {
  const input = el("input", { type: "radio", name: group, value, defaultChecked: checked, disabled, onchange });
  const label = el("label", { className: "design" }, input,
    el("span", { className: "poster" }, media || el("span", { className: "no-picture" }, name), el("span", { className: "picked" }, icon("check"))),
    el("span", { className: "design-name" }, name), state ? badge(state) : null,
    el("span", { className: "design-good" }, good), note && el("span", { className: "design-good limit" }, note));
  // A picture that the server cannot give (older server still open) leaves the name, not a hole.
  if (media?.tagName === "IMG") media.addEventListener("error", () => media.replaceWith(el("span", { className: "no-picture" }, name)));
  if (media?.tagName === "VIDEO") {
    // Moves only while pointed at or reached with the keyboard; otherwise one still frame.
    const play = () => { if (!calm()) media.play().catch(() => {}); };
    const rest = () => {
      if (label.matches(":hover") || input.matches(":focus-visible")) return;
      media.pause();
      media.currentTime = +media.dataset.at;
    };
    label.addEventListener("pointerenter", play);
    label.addEventListener("pointerleave", rest);
    input.addEventListener("focus", () => { if (input.matches(":focus-visible")) play(); });
    input.addEventListener("blur", rest);
  }
  return el("div", { className: "card" }, label, links.length ? el("span", { className: "style-links" }, links) : null);
}

const sentence = text => text && text[0].toUpperCase() + text.slice(1);
/** A card for a style of styles.json or one that the user added. */
export const cardFor = (group, style, references, more) => styleCard(group, { value: style.id, name: style.name, good: sentence(style.look),
  note: style.note, media: picture(style, references), state: stateOf(style), links: seen(style, references),
  disabled: !!style.needs || (!!style.state && style.state !== "ready"), ...more });

/** One bad style loses only its own card. */
export const safely = make => { try { return make(); } catch (error) { console.error(error); return null; } };

/** [{ name, items: [{ key, custom, card }] }]: the user's own first, then the groups of styles.json. */
export function grouped(groups, items) {
  items = items.filter(i => i.card);
  const byKey = new Map(items.map(i => [i.key, i]));
  const placed = new Set(groups.flatMap(g => g.styles));
  const sets = [
    { name: "Stilurile tale", list: items.filter(i => i.custom) },
    ...groups.map(g => ({ name: g.name, list: g.styles.map(k => byKey.get(k)).filter(Boolean) })),
    { name: "Altele", list: items.filter(i => !i.custom && !placed.has(i.key)) }
  ];
  return sets.filter(s => s.list.length).flatMap(s => [el("h2", { className: "group-head" }, s.name), el("div", { className: "designs" }, s.list.map(i => i.card))]);
}

/** The styles of edits or ads, grouped; the first that can be chosen is checked. */
export async function projectStyles(direction) {
  const { groups, references, styles } = await loadStyles();
  const all = [...styles.filter(s => s.direction === direction),
    ...references.filter(r => r.directions.includes(direction)).map(r => ({ ...r, works: false }))];
  const first = all.find(s => s.works) || all.find(s => s.ready) || all.find(s => !s.needs && !s.state);
  return grouped(groups[direction], all.map(s => ({ key: s.id, custom: s.custom, card: safely(() => cardFor("look", s, references, { checked: s === first })) })));
}
