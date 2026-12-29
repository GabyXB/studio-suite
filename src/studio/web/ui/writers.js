// The other agents that can write the lines, when their command is installed.
let found;
export const writers = () => found ||= fetch("/api/writers").then(r => r.ok ? r.json() : { writers: [] })
  .then(data => data.writers, () => []);
