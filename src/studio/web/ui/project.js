// Screen 1b: a new edit of real footage, or a new ad. Saved as videos/<film>/brief.md.
import { $, check, el, toast } from "./dom.js";
import { get, post } from "./api.js";
import { projectStyles } from "./styles.js";

const PAGES = {
  montaj: { title: "Montaj nou", lead: "Pornește de la o filmare reală.", skill: "video-edit",
    needs: { title: "Scrie un titlu.", source: "Alege filmarea.", message: "Scrie ce trebuie să rămână.", rights: "Scrie a cui e filmarea." } },
  reclame: { title: "Reclamă nouă", lead: "Pornește de la un produs și un brief.", skill: "video-ad",
    needs: { title: "Scrie numele produsului.", product: "Scrie ce face produsul.", promise: "Scrie promisiunea." } }
};
const source = $("m-source");
let planned = 0; // the row of the series that this form fills in
const megabytes = bytes => `${Math.max(1, Math.round(bytes / 1e6))} MB`;

async function loadFootage() {
  const before = source.value;
  const { footage } = await get("/api/footage");
  source.replaceChildren(el("option", { value: "" }, footage.length ? "Alege filmarea" : "Nicio filmare încă"),
    ...footage.map(f => el("option", { value: f.path }, `${f.path.replace("raw/", "")} (${megabytes(f.size)})`)));
  source.value = footage.some(f => f.path === before) ? before : "";
}
$("footageAgain").addEventListener("click", () => loadFootage().catch(error => toast(error.message)));

for (const form of document.querySelectorAll("form.project")) {
  const direction = form.dataset.direction, { needs } = PAGES[direction];
  form.addEventListener("submit", async e => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(form)), button = form.querySelector("[type=submit]");
    const wrong = Object.entries(needs).filter(([name, message]) => !check(form.elements[name], data[name].trim() ? "" : message));
    if (wrong.length) return form.elements[wrong[0][0]].focus();
    button.disabled = true;
    try {
      const { slug } = await post("/api/projects", { ...data, direction });
      form.reset();
      if (planned && await post("/api/series/fill", { id: planned, slug }).then(() => true, error => toast(error.message))) {
        toast("Dosarul este salvat și așteaptă în serie.");
        location.hash = "#serie";
      } else {
        if (!planned) toast("Dosarul este salvat.");
        location.hash = "#film/" + slug;
      }
    } catch (error) { toast(error.message); }
    button.disabled = false;
  });
}

/** `state`: what the panel knows about this direction, from /api/studio. A row of the series brings its style and number. */
export async function showProject(direction, state, [look, row] = []) {
  planned = +row || 0;
  const page = PAGES[direction];
  $("projectTitle").textContent = page.title;
  $("projectLead").textContent = page.lead;
  $("projectState").hidden = !!state?.skill;
  $("projectState").textContent = `Comanda /${page.skill} nu este gata încă. Poți salva dosarul acum; îl pornești din pagina lui când apare comanda.`;
  for (const form of document.querySelectorAll("form.project")) form.hidden = form.dataset.direction !== direction;
  const list = document.querySelector(`form[data-direction="${direction}"] [data-styles]`);
  const before = list.querySelector("input:checked")?.value;
  list.replaceChildren(...await projectStyles(direction));
  const kept = [...list.querySelectorAll("input")].find(i => i.value === before && !i.disabled);
  if (kept) kept.checked = true;
  const wanted = look && [...list.querySelectorAll("input")].find(i => i.value === look && !i.disabled);
  if (wanted) wanted.checked = true;
  if (direction === "montaj") await loadFootage();
  return page.title;
}
