// Requests to the panel. Errors carry a Romanian message that can be shown as it is.
async function ask(path, options) {
  let response, data;
  try {
    response = await fetch(path, options);
    data = await response.json();
  } catch {
    throw Object.assign(new Error("Panoul nu răspunde. Verifică dacă mai este pornit."), { status: 0 });
  }
  if (!response.ok) throw Object.assign(new Error(data.error || "Panoul a răspuns cu o eroare."), { status: response.status, changed: data.changed });
  return data;
}

export const get = path => ask(path);
export const post = (path, body) => ask(path, { method: "POST", headers: { "Content-Type": "application/json", "X-Studio": "1" }, body: JSON.stringify(body) });
/** Address of a file from videos/ or output/, given as the panel writes it. */
export const fileUrl = path => "/files/" + path.split("/").map(encodeURIComponent).join("/");
