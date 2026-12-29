// The film types, as the page presents them. Everything about films comes from the panel (api.js).
// slug: the film shown as preview (its folder in videos/); still: the second shown while it is not playing;
// length: seconds, from each type's SKILL.md.
export const designs = [
  { type: "pet-confession", name: "Animalul mărturisește", good: "Comedie cu animalul care își păcălește omul.", length: "30–55", slug: "proba-01", still: 21 },
  { type: "kinetic-speaker", name: "Personaj care vorbește", good: "O mărturisire spusă direct în cameră.", length: "30–65", slug: "nineteenth-fern", still: 22 },
  { type: "paper-collage", name: "Colaj de hârtie", good: "O poveste caldă, din hârtie decupată.", length: "30–65", slug: "lemon-line", still: 18 },
  { type: "plan-to-final", name: "Planul și realitatea", good: "Un plan care nu iese ca pe hârtie.", length: "30–45", slug: "let-go-v2", still: 6 },
  { type: "escalation-story", name: "Minciuna care crește", good: "O greșeală mică ajunsă prea departe.", length: "30–45", slug: "homegrown", still: 34 },
  { type: "motion-reel", name: "Litere în mișcare", good: "Intro, reclamă sau poveste doar din text.", length: "30–45", slug: "full-stop", still: 14 },
  { type: "game-psa", name: "Misiune de joc vechi", good: "Ghid foarte serios pentru un lucru banal.", length: "30–45", slug: "last-bun", still: 26 },
  { type: "scene-build", name: "Scena care prinde viață", good: "Un loc care se luminează pas cu pas.", length: "30–45", slug: "whale-light", still: 26 },
  { type: "visual-essay", name: "Eseu vizual", good: "O idee liniștită despre un obiect obișnuit.", length: "30–45", slug: "empty-chair", still: 34 },
  { type: "what-if", name: "Ce-ar fi dacă", good: "Întrebare prostească, răspuns adevărat.", length: "28–40", slug: "goat-cans", still: 25 },
  { type: "mood-film", name: "Film de atmosferă", good: "Lumini și locuri, aproape fără text.", length: "25–45", slug: "not-waiting-up", still: 12 },
  { type: "painted-documentary", name: "Documentar pictat", good: "O întâmplare istorică, în imagini pictate.", length: "35–70", slug: "umbrella-man-v2", still: 12,
    limit: "Tablourile vechi se caută și se descarcă în afara panoului. De aici, Claude se poate opri după text. Pentru film întreg, pornește-l din Claude Code." }
];

/** The styles that have a package and a type of their own; styles.json says what they look like. */
export const more = [
  { type: "map-fill", name: "Harta care se umple", length: "16–20" },
  { type: "step-build", name: "Construiește pas cu pas", length: "65–100" },
  { type: "quote-answer", name: "Citat, apoi răspunsul", length: "7–11" },
  { type: "evidence", name: "„A cauzat X asta?”", length: "150–210" },
  { type: "chat-story", name: "Conversație de mesaje", length: "15–30" },
  { type: "looks", name: "Stil de animație", length: "5–90" }
];
export const named = type => designs.find(d => d.type === type) || more.find(d => d.type === type);

/** The preview of a design: the film named above, else any finished short of that type.
 *  The number in front of a file (sort_output.py) changes with every new film, so it is ignored. */
export function preview(design, gallery) {
  const end = `_${design.type}.mp4`, name = path => path.split("/").at(-1).replace(/^\d+_/, "");
  const exact = gallery.find(path => name(path) === design.slug + end);
  const path = exact || gallery.find(path => name(path).endsWith(end));
  return path && { path, still: exact ? design.still : 3 };
}
