/**
 * graph.js — Cytoscape.js graph visualization.
 *
 * Visual conventions:
 *   Node color  → entity type (PERSON/PLACE/ORG/OBJECT)
 *   Node size   → scales with connection degree
 *   Edge width  → scales with relationship weight
 *   New nodes   → gold pulsing ring (class: cy-new-node)
 *   New edges   → gold animated dash (class: cy-new-edge)
 *   Strengthened edges → orange+thicker (class: cy-stronger-edge)
 */

import cytoscape from "cytoscape";
import coseBilkent from "cytoscape-cose-bilkent";

cytoscape.use(coseBilkent);

// ─── Color map ───────────────────────────────────────────────
const TYPE_COLORS = {
  PERSON: "#818cf8",
  PLACE:  "#34d399",
  ORG:    "#fbbf24",
  OBJECT: "#fb7185",
};

const DEFAULT_COLOR = "#9ba3af";

function nodeColor(type) {
  return TYPE_COLORS[type?.toUpperCase()] ?? DEFAULT_COLOR;
}

// ─── Cytoscape stylesheet ────────────────────────────────────
const STYLESHEET = [
  // Default node
  {
    selector: "node",
    style: {
      "background-color": "data(color)",
      "border-width": 2,
      "border-color": "data(borderColor)",
      "label": "data(label)",
      "color": "#e8e2d9",
      "font-size": "11px",
      "font-family": "Inter, sans-serif",
      "text-valign": "bottom",
      "text-halign": "center",
      "text-margin-y": 4,
      "text-background-color": "#0d1117",
      "text-background-opacity": 0.7,
      "text-background-padding": "3px",
      "text-background-shape": "roundrectangle",
      "width": "data(size)",
      "height": "data(size)",
      "overlay-padding": "6px",
      "z-compound-depth": "orphan",
      "transition-property": "border-color, border-width, background-color, opacity",
      "transition-duration": "250ms",
      "transition-timing-function": "ease",
    },
  },
  // Default edge
  {
    selector: "edge",
    style: {
      "width": "data(edgeWidth)",
      "line-color": "#2d3748",
      "target-arrow-color": "#2d3748",
      "target-arrow-shape": "triangle",
      "arrow-scale": 0.7,
      "curve-style": "bezier",
      "label": "data(label)",
      "font-size": "9px",
      "font-family": "Inter, sans-serif",
      "color": "#6b7280",
      "text-rotation": "autorotate",
      "text-background-color": "#0d1117",
      "text-background-opacity": 0.7,
      "text-background-padding": "2px",
      "opacity": 0.7,
      "transition-property": "line-color, width, opacity",
      "transition-duration": "250ms",
    },
  },
  // New node — gold glow
  {
    selector: "node.cy-new-node",
    style: {
      "border-color": "#fbbf24",
      "border-width": 4,
      "background-color": "data(color)",
    },
  },
  // New edge — gold
  {
    selector: "edge.cy-new-edge",
    style: {
      "line-color": "#f59e0b",
      "target-arrow-color": "#f59e0b",
      "width": "data(edgeWidth)",
      "opacity": 1,
      "line-style": "dashed",
      "line-dash-pattern": [8, 4],
    },
  },
  // Strengthened edge — orange + thicker
  {
    selector: "edge.cy-stronger-edge",
    style: {
      "line-color": "#f97316",
      "target-arrow-color": "#f97316",
      "width": "data(edgeWidthStrong)",
      "opacity": 1,
    },
  },
  // Hover / selected
  {
    selector: "node:selected",
    style: {
      "border-color": "#d4a853",
      "border-width": 4,
    },
  },
  {
    selector: "edge:selected",
    style: {
      "line-color": "#d4a853",
      "target-arrow-color": "#d4a853",
      "opacity": 1,
    },
  },
];

// ─── Layout config ───────────────────────────────────────────
const LAYOUT_CONFIG = {
  name: "cose-bilkent",
  animate: true,
  animationDuration: 600,
  animationEasing: "ease-out",
  randomize: false,
  nodeRepulsion: 8000,
  idealEdgeLength: 120,
  edgeElasticity: 0.45,
  nestingFactor: 0.1,
  gravity: 0.35,
  numIter: 2500,
  tile: true,
  tilingPaddingVertical: 20,
  tilingPaddingHorizontal: 20,
};

// ─── Module state ────────────────────────────────────────────
let cy = null;

// ─── Init ─────────────────────────────────────────────────────
export function initGraph(container) {
  cy = cytoscape({
    container,
    elements: [],
    style: STYLESHEET,
    layout: { name: "preset" },
    minZoom: 0.2,
    maxZoom: 3,
    wheelSensitivity: 0.4,
  });
  return cy;
}

// ─── Render ──────────────────────────────────────────────────
export function renderGraph(graphData, diffData) {
  if (!cy) return;

  const { nodes, edges } = graphData;
  const diff = diffData ?? { new_nodes: [], new_edges: [], strengthened_edges: [] };

  const newNodeIds = new Set(diff.new_nodes.map((n) => n.id));
  const newEdgeKeys = new Set(
    diff.new_edges.map((e) => `${e.source}||${e.target}||${e.rel_type}`)
  );
  const strongerEdgeKeys = new Set(
    diff.strengthened_edges.map((e) => `${e.source}||${e.target}||${e.rel_type}`)
  );

  // Build degree map for node sizing
  const degreeMap = {};
  edges.forEach((e) => {
    degreeMap[e.source] = (degreeMap[e.source] ?? 0) + 1;
    degreeMap[e.target] = (degreeMap[e.target] ?? 0) + 1;
  });

  // Build cytoscape elements
  const cyNodes = nodes.map((n) => {
    const degree = degreeMap[n.id] ?? 0;
    const size = Math.max(28, Math.min(60, 28 + degree * 4));
    const color = nodeColor(n.type);
    return {
      data: {
        id: n.id,
        label: n.name,
        type: n.type,
        color,
        borderColor: newNodeIds.has(n.id) ? "#fbbf24" : color + "80",
        size,
        first_seen: n.first_seen_section,
      },
      classes: newNodeIds.has(n.id) ? "cy-new-node" : "",
    };
  });

  const cyEdges = edges.map((e) => {
    const key = `${e.source}||${e.target}||${e.rel_type}`;
    const isNew = newEdgeKeys.has(key);
    const isStronger = strongerEdgeKeys.has(key);
    const baseWidth = Math.max(1, Math.min(6, 1 + e.weight * 0.5));
    return {
      data: {
        id: `${e.source}__${e.target}__${e.rel_type}`,
        source: e.source,
        target: e.target,
        label: e.rel_type ?? "",
        weight: e.weight,
        edgeWidth: baseWidth,
        edgeWidthStrong: baseWidth + 2,
        description: e.description ?? "",
      },
      classes: isNew
        ? "cy-new-edge"
        : isStronger
        ? "cy-stronger-edge"
        : "",
    };
  });

  // Replace graph elements with animation
  cy.startBatch();
  cy.elements().remove();
  cy.add([...cyNodes, ...cyEdges]);
  cy.endBatch();

  // Run layout
  cy.layout(LAYOUT_CONFIG).run();
}

// ─── Fit / re-layout ─────────────────────────────────────────
export function fitGraph() {
  cy?.fit(undefined, 40);
}

export function reLayout() {
  cy?.layout(LAYOUT_CONFIG).run();
}

// ─── Tooltip helpers ─────────────────────────────────────────
export function bindTooltip(tooltipEl) {
  if (!cy) return;

  cy.on("mouseover", "node", (evt) => {
    const node = evt.target;
    const { label, type, first_seen } = node.data();
    const degree = node.connectedEdges().length;
    tooltipEl.classList.remove("hidden");
    tooltipEl.innerHTML = `
      <div class="tooltip-title">${label}</div>
      <div class="tooltip-meta">${type} · First seen §${first_seen} · ${degree} connection${degree !== 1 ? "s" : ""}</div>
    `;
  });

  cy.on("mousemove", "node", (evt) => {
    const r = evt.renderedPosition;
    const offset = cy.container().getBoundingClientRect();
    tooltipEl.style.left = `${offset.left + r.x + 12}px`;
    tooltipEl.style.top  = `${offset.top  + r.y - 8}px`;
  });

  cy.on("mouseout", "node", () => {
    tooltipEl.classList.add("hidden");
  });

  cy.on("mouseover", "edge", (evt) => {
    const edge = evt.target;
    const { label, weight, description } = edge.data();
    tooltipEl.classList.remove("hidden");
    tooltipEl.innerHTML = `
      <div class="tooltip-title">${label}</div>
      <div class="tooltip-meta">Weight: ${weight?.toFixed(1)} ${description ? `· ${description}` : ""}</div>
    `;
  });

  cy.on("mousemove", "edge", (evt) => {
    const r = evt.renderedPosition;
    const offset = cy.container().getBoundingClientRect();
    tooltipEl.style.left = `${offset.left + r.x + 12}px`;
    tooltipEl.style.top  = `${offset.top  + r.y - 8}px`;
  });

  cy.on("mouseout", "edge", () => {
    tooltipEl.classList.add("hidden");
  });
}

export function getCy() {
  return cy;
}
