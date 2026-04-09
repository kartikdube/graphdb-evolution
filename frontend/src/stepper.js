/**
 * stepper.js — Section 1–5 stepper navigation.
 *
 * Renders 5 step circles; highlights active + visited.
 * Calls onSelect(n) when user clicks a step.
 */

let _sections = [];
let _activeSection = null;
let _onSelect = null;

export function initStepper(sections, onSelect) {
  _sections = sections;
  _onSelect = onSelect;

  const container = document.getElementById("stepper-steps");
  if (!container) return;

  container.innerHTML = "";

  sections.forEach((sec) => {
    const step = document.createElement("div");
    step.className = "stepper-step";
    step.dataset.section = sec.number;
    step.innerHTML = `
      <div class="step-circle">${sec.number}</div>
      <div class="step-label">${sec.title}</div>
    `;
    step.addEventListener("click", () => selectSection(sec.number));
    container.appendChild(step);
  });

  // Keyboard navigation
  document.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight" || e.key === "ArrowUp") {
      if (_activeSection && _activeSection < 5) selectSection(_activeSection + 1);
    }
    if (e.key === "ArrowLeft" || e.key === "ArrowDown") {
      if (_activeSection && _activeSection > 1) selectSection(_activeSection - 1);
    }
  });
}

export function selectSection(n) {
  _activeSection = n;

  // Update step classes
  document.querySelectorAll(".stepper-step").forEach((step) => {
    const num = parseInt(step.dataset.section, 10);
    step.classList.remove("active", "visited");
    if (num === n) step.classList.add("active");
    else if (num < n) step.classList.add("visited");
  });

  // Update title
  const sec = _sections.find((s) => s.number === n);
  if (sec) {
    document.getElementById("stepper-title").textContent = sec.title;
  }

  if (_onSelect) _onSelect(n);
}

export function getActiveSection() {
  return _activeSection;
}
