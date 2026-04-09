/**
 * main.js — Application entry point and orchestrator.
 *
 * Startup sequence:
 *  1. Check Neo4j health → update status pill
 *  2. Load section metadata from backend
 *  3. Init stepper + graph
 *  4. Load section 1 by default (if data exists)
 *
 * Ingest flow:
 *  - Clicking "Build Graph" triggers POST /ingest (background task)
 *  - Polls /ingest/status every 3s until done
 *  - Then loads section 1
 */

import { api } from "./api.js";
import { initGraph, renderGraph, fitGraph, reLayout, bindTooltip } from "./graph.js";
import { initStepper, selectSection } from "./stepper.js";
import { renderSidebar, showIngestProgress } from "./sidebar.js";

// ─── DOM refs ─────────────────────────────────────────────────
const dbStatusEl     = document.getElementById("db-status");
const dbStatusLabel  = dbStatusEl.querySelector(".status-label");
const btnIngest      = document.getElementById("btn-ingest");
const graphContainer = document.getElementById("graph-container");
const graphEmpty     = document.getElementById("graph-empty");
const graphLegend    = document.getElementById("graph-legend");
const graphToolbar   = document.getElementById("graph-toolbar");
const tooltipEl      = document.getElementById("graph-tooltip");
const btnFit         = document.getElementById("btn-fit");
const btnRelayout    = document.getElementById("btn-relayout");
const confirmModal   = document.getElementById("confirm-modal");
const modalCancel    = document.getElementById("modal-cancel");
const modalConfirm   = document.getElementById("modal-confirm");

// ─── State ────────────────────────────────────────────────────
let currentSection = null;
let pollInterval   = null;

// ─── Startup ─────────────────────────────────────────────────
async function init() {
  checkHealth();
  setupIngestButton();
  setupToolbarButtons();

  // Fetch section metadata to build stepper
  try {
    const sections = await api.sections();
    initStepper(sections, onSectionSelect);

    // Try to load section 1 immediately (graph may already be ingested)
    await onSectionSelect(1);
  } catch (err) {
    console.warn("[init] Could not load sections:", err.message);
    // Backend may not be ready yet — show empty state
  }
}

// ─── Health check ─────────────────────────────────────────────
async function checkHealth() {
  try {
    const { neo4j } = await api.health();
    if (neo4j === "connected") {
      setStatus("ok", "Neo4j connected");
    } else {
      setStatus("error", "Neo4j unreachable");
    }
  } catch {
    setStatus("error", "Backend offline");
  }
  // Re-check every 15s
  setTimeout(checkHealth, 15_000);
}

function setStatus(state, label) {
  dbStatusEl.className = `status-pill status-${state}`;
  dbStatusLabel.textContent = label;
}

// ─── Section select ───────────────────────────────────────────
async function onSectionSelect(n) {
  if (currentSection === n) return;
  currentSection = n;

  try {
    const [graphData, diffData, stats] = await Promise.all([
      api.graphAt(n),
      api.diffAt(n),
      api.statsAt(n),
    ]);

    if (!graphData.nodes || graphData.nodes.length === 0) {
      // Graph not yet ingested
      showEmptyState(true);
      return;
    }

    showEmptyState(false);
    renderGraph(graphData, diffData);
    renderSidebar(stats);

    // Show legend + toolbar
    graphLegend.classList.remove("hidden");
    graphToolbar.classList.remove("hidden");

    // Update stepper title
    selectSection(n);
  } catch (err) {
    console.warn(`[section] Failed to load section ${n}:`, err.message);
    // Graph likely not yet ingested — stay on empty state
    showEmptyState(true);
  }
}

// ─── Empty state ──────────────────────────────────────────────
function showEmptyState(show) {
  graphEmpty.style.display = show ? "flex" : "none";
  graphLegend.classList.toggle("hidden", show);
  graphToolbar.classList.toggle("hidden", show);
}

// ─── Ingest flow ──────────────────────────────────────────────
function setupIngestButton() {
  btnIngest.addEventListener("click", () => {
    confirmModal.classList.add("active");
  });

  modalCancel.addEventListener("click", () => {
    confirmModal.classList.remove("active");
  });

  modalConfirm.addEventListener("click", async () => {
    confirmModal.classList.remove("active");

    try {
      btnIngest.disabled = true;
      btnIngest.textContent = "Building…";
      showIngestProgress(true);

      await api.ingest();
      startPollingIngest();
    } catch (err) {
      alert(`Ingest failed: ${err.message}`);
      resetIngestButton();
    }
  });
}

function startPollingIngest() {
  pollInterval = setInterval(async () => {
    try {
      const status = await api.ingestStatus();

      if (status.error) {
        clearInterval(pollInterval);
        showIngestProgress(false);
        resetIngestButton();
        alert(`Ingestion error: ${status.error}`);
        return;
      }

      if (status.done) {
        clearInterval(pollInterval);
        showIngestProgress(false);
        resetIngestButton();

        // Reload current section
        currentSection = null;
        await onSectionSelect(1);
        selectSection(1);
      }
    } catch (err) {
      console.warn("[poll] Status check failed:", err.message);
    }
  }, 3000);
}

function resetIngestButton() {
  btnIngest.disabled = false;
  btnIngest.innerHTML = `
    <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
      <path d="M7 1v6M4 4l3-3 3 3M2 10h10M2 12h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
    </svg>
    Build Graph
  `;
}

// ─── Toolbar buttons ──────────────────────────────────────────
function setupToolbarButtons() {
  btnFit?.addEventListener("click", fitGraph);
  btnRelayout?.addEventListener("click", reLayout);
}

// ─── Graph init (must happen after DOM is ready) ──────────────
const cy = initGraph(graphContainer);
bindTooltip(tooltipEl);

// ─── Boot ─────────────────────────────────────────────────────
init();
