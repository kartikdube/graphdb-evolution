/**
 * api.js — Fetch wrappers for the static exported data.
 */

async function apiFetch(path, options = {}) {
  const res = await fetch(`${import.meta.env.BASE_URL}data/${path}`, options);
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`Static API ${path} → ${res.status}: ${err}`);
  }
  return res.json();
}

export const api = {
  health: async () => ({ neo4j: "connected", mode: "static" }),

  sections: () => apiFetch("sections.json"),

  ingest: async () => ({ message: "Static mode: ingestion disabled" }),

  ingestStatus: async () => ({ status: "idle", current_section: 5, total_sections: 5 }),

  graphAt: (n) => apiFetch(`graph_${n}.json`),

  diffAt: (n) => apiFetch(`diff_${n}.json`),

  statsAt: (n) => apiFetch(`stats_${n}.json`),
};
