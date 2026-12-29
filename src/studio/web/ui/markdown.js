// Claude's text as page elements. Everything goes in as text, so HTML inside it is only shown, never run.
import { el } from "./dom.js";

const INLINE = /(`+)([^`]|[^`][^\n]*?[^`])\1(?!`)|\*\*(?=\S)([^\n]*?\S)\*\*|\*(?=[^\s*])([^*\n]*[^\s*])\*(?![\w*])|!?\[([^\[\]\n]*)\]\(([^()\s]*)[^()\n]*\)|(https?:\/\/[^\s<>()`*]*[^\s<>()`*.,;:!?"'„”])/;

/** `code`, **bold**, *italic* and links to the web. Any other link stays as its words. */
export function inline(text) {
  const out = [];
  for (let m; (m = INLINE.exec(text)); text = text.slice(m.index + m[0].length)) {
    out.push(text.slice(0, m.index));
    if (m[2] !== undefined) out.push(el("code", {}, m[2]));
    else if (m[3] !== undefined) out.push(el("strong", {}, inline(m[3])));
    else if (m[4] !== undefined) out.push(el("em", {}, inline(m[4])));
    else {
      const [name, address] = m[7] ? [m[7], m[7]] : [m[5] || m[6], m[6]];
      out.push(/^https?:\/\//i.test(address) ? el("a", { href: address, target: "_blank", rel: "noopener noreferrer" }, name) : name);
    }
  }
  return [...out, text].filter(Boolean);
}

const FENCE = /^\s*(```+|~~~+)/, HEAD = /^\s{0,3}(#{1,6})\s+(.*)$/, ITEM = /^(\s*)([-*+]|\d{1,9}[.)])\s+(.*)$/;
const RULE = /^\s*([-*_])(\s*\1){2,}\s*$/, QUOTE = /^\s*>\s?/, DIVIDER = /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/;
const cells = line => line.trim().replace(/^\||\|$/g, "").split(/(?<!\\)\|/).map(c => inline(c.trim().replaceAll("\\|", "|")));
const width = space => space.replaceAll("\t", "    ").length;

/** One list; lines that are indented deeper belong to the item above them. */
function list(lines, depth) {
  const [, space, sign] = ITEM.exec(lines[0]), ordered = /\d/.test(sign), from = width(space);
  const items = [];
  for (const line of lines) {
    const found = ITEM.exec(line);
    if (found && (width(found[1]) <= from || !items.length)) items.push([found[3]]);
    else items.at(-1).push(line);
  }
  return el(ordered ? "ol" : "ul", ordered ? { start: parseInt(sign, 10) } : {}, items.map(([first, ...rest]) => {
    const indent = Math.min(...rest.filter(l => l.trim()).map(l => width(/^\s*/.exec(l)[0])));
    const own = [];
    while (rest.length && rest[0].trim() && !ITEM.test(rest[0]) && !FENCE.test(rest[0])) own.push(rest.shift().trim());
    return el("li", {}, inline([first, ...own].join(" ")), rest.length ? blocks(rest.map(l => l.replaceAll("\t", "    ").slice(indent)), depth + 1) : []);
  }));
}

function blocks(lines, depth = 0) {
  if (depth > 8) return [el("p", {}, lines.join("\n"))];
  const out = [];
  let i = 0;
  const starts = n => FENCE.test(lines[n]) || HEAD.test(lines[n]) || RULE.test(lines[n]) || QUOTE.test(lines[n]) || ITEM.test(lines[n]);
  const table = n => lines[n].includes("|") && n + 1 < lines.length && lines[n + 1].includes("-") && lines[n + 1].includes("|") && DIVIDER.test(lines[n + 1]);
  while (i < lines.length) {
    const line = lines[i], fence = FENCE.exec(line), head = HEAD.exec(line);
    if (!line.trim()) i++;
    else if (fence) {
      const code = [];
      for (i++; i < lines.length && !lines[i].trim().startsWith(fence[1]); i++) code.push(lines[i]);
      i++;
      out.push(el("pre", { tabindex: "0" }, code.join("\n")));
    } else if (head) { out.push(el(head[1].length < 3 ? "h2" : "h3", {}, inline(head[2]))); i++; }
    else if (RULE.test(line)) { out.push(el("hr")); i++; }
    else if (QUOTE.test(line)) {
      const quoted = [];
      for (; i < lines.length && QUOTE.test(lines[i]); i++) quoted.push(lines[i].replace(QUOTE, ""));
      out.push(el("blockquote", {}, blocks(quoted, depth + 1)));
    } else if (ITEM.test(line)) {
      const own = [], from = width(ITEM.exec(line)[1]), ordered = /^\s*\d/.test(line);
      for (; i < lines.length; i++) {
        const found = ITEM.exec(lines[i]), inside = /^\s{2,}/.test(lines[i]) && width(/^\s*/.exec(lines[i])[0]) > from;
        if (found && !inside && ordered !== /\d/.test(found[2])) break;
        if (!found && !inside && (starts(i) || (own.length && !own.at(-1).trim() && lines[i].trim()))) break;
        own.push(lines[i]);
      }
      out.push(list(own, depth));
    } else if (table(i)) {
      const rows = [];
      const top = cells(line);
      for (i += 2; i < lines.length && lines[i].includes("|"); i++) rows.push(cells(lines[i]));
      out.push(el("div", { className: "table", tabindex: "0" }, el("table", {}, el("thead", {}, el("tr", {}, top.map(c => el("th", {}, c)))),
        el("tbody", {}, rows.map(r => el("tr", {}, r.map(c => el("td", {}, c))))))));
    } else {
      const said = [line.trim()];
      for (i++; i < lines.length && lines[i].trim() && !starts(i) && !table(i); i++) said.push(lines[i].trim());
      out.push(el("p", {}, inline(said.join("\n"))));
    }
  }
  return out;
}

export const markdown = text => blocks(text.replaceAll("\r", "").split("\n"));
