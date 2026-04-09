/**
 * sidebar.js — Renders all sidebar panels from stats API data.
 */

const TYPE_CLASS = {
  PERSON: "badge-person",
  PLACE:  "badge-place",
  ORG:    "badge-org",
  OBJECT: "badge-object",
};

function badgeClass(type) {
  return TYPE_CLASS[type?.toUpperCase()] ?? "badge-person";
}

export function renderSidebar(stats) {
  // Section info
  document.getElementById("sidebar-section-name").textContent =
    stats.section_title ?? "—";
  document.getElementById("sidebar-excerpt").textContent =
    stats.section_excerpt
      ? `"${stats.section_excerpt.slice(0, 200)}…"`
      : "No excerpt available.";

  // Stats
  document.getElementById("stat-nodes").textContent = stats.total_entities ?? "—";
  document.getElementById("stat-edges").textContent = stats.total_edges ?? "—";

  // Top connected
  renderEntityList(
    "list-top-connected",
    stats.top_connected ?? [],
    (e) => `
      <li class="entity-list-item">
        <span class="entity-type-badge ${badgeClass(e.type)}">${e.type}</span>
        <span class="entity-name">${e.name}</span>
        <span class="entity-degree">${e.degree}↔</span>
      </li>
    `
  );

  // New entities
  renderEntityList(
    "list-new-entities",
    stats.new_entities ?? [],
    (e) => `
      <li class="entity-list-item">
        <span class="entity-type-badge ${badgeClass(e.type)}">${e.type}</span>
        <span class="entity-name">${e.name}</span>
      </li>
    `
  );

  // New relationships
  renderRelList("list-new-rels", stats.new_relationships ?? []);
}

function renderEntityList(listId, items, template) {
  const el = document.getElementById(listId);
  if (!el) return;
  if (!items.length) {
    el.innerHTML = `<li class="entity-list-empty">None in this section</li>`;
    return;
  }
  el.innerHTML = items.map(template).join("");
}

function renderRelList(listId, rels) {
  const el = document.getElementById(listId);
  if (!el) return;
  if (!rels.length) {
    el.innerHTML = `<li class="entity-list-empty">None in this section</li>`;
    return;
  }
  el.innerHTML = rels
    .map(
      (r) => `
    <li class="rel-list-item">
      <div class="rel-entities">${r.from} → ${r.to}</div>
      <div class="rel-type-tag">${r.type}</div>
      ${r.description ? `<div class="rel-description">${r.description}</div>` : ""}
    </li>
  `
    )
    .join("");
}

export function showIngestProgress(show) {
  const el = document.getElementById("ingest-progress");
  if (el) el.classList.toggle("hidden", !show);
}

export function setSectionTitle(title) {
  document.getElementById("stepper-title").textContent = title ?? "—";
  document.getElementById("sidebar-section-name").textContent = title ?? "—";
}
