# Sherlock Holmes Temporal Knowledge Graph

A real temporal graph application that visualizes how the character network of A Scandal in Bohemia evolves across 5 narrative sections.

The project is built on **Neo4j** and **FastAPI**, with extraction powered by **Ollama**, but it can be run **100% statically** in the browser without any backend required!

**Stack:** Python · FastAPI · Neo4j · Ollama (`gpt-oss:20b`) · Vite · Cytoscape.js

---

## Architecture

The project is divided into two modes: a heavy **Backend Ingestion Pipeline** and a fast **Static Frontend Viewer**.

### 1. Ingestion Pipeline (Backend & Neo4j)

```text
SH.txt
  └── reader.py       → splits the story into 5 sections
  └── extractor.py    → Ollama LLM extracts entities + relationships per section
  └── writer.py       → writes temporal graph to Neo4j (MERGE + weight tracking)
```

### 2. Static Export & Viewer (Frontend)

```text
FastAPI backend
  └── export_static.py → Queries Neo4j for all 5 sections and saves as JSON files

Vite frontend
  ├── public/data/    → The exported static JSON data (graphs, diffs, stats)
  ├── Cytoscape.js    → Graph visualization with force-directed layout
  ├── Section stepper → Navigate sections 1–5 (keyboard arrows supported)
  └── Sidebar         → Stats, new entities, new relationships, section excerpt
```

---

## 🚀 Quick Start: Static Mode (Recommended)

You can run the full visualizer without Neo4j, Python, or Ollama, using the pre-exported static data!

### Prerequisites
- Node.js 18+

### Run the App

```powershell
cd frontend
npm install
npm run dev
```

Open: [http://localhost:5173](http://localhost:5173). The app will automatically read from the static JSON files in `public/data/`.

---

## ⚙️ Advanced: Dynamic Ingestion Mode

If you want to modify the story, tweak the prompt, or regenerate the graph from scratch, you'll need the full backend stack.

### Prerequisites

- Docker Desktop (for Neo4j)
- Python 3.11+
- Node.js 18+
- Ollama running locally with `gpt-oss:20b` pulled

### 1. Start Neo4j

```powershell
docker compose up -d
```

Wait ~20 seconds for Neo4j to initialize. Verify at http://localhost:7474 (Login: `neo4j` / `sherlockpassword`)

### 2. Set up the backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example .env     # (On windows)
uvicorn main:app --reload --port 8000
```

*Note: In Dynamic mode, you must revert `frontend/src/api.js` to point BASE to `http://localhost:8000` instead of `/data/`.*

### 3. Build & Export the graph

You can trigger the ingestion pipeline by POSTing to the backend:

```powershell
curl -X POST http://localhost:8000/ingest
```

Once ingestion is complete, export the data to make it static again!
```powershell
# Inside backend folder with the API running:
python export_static.py
```
This saves the newly generated data back to `frontend/public/data/`.

---

## Navigating the App

| Action | How |
|--------|-----|
| Move to next section | Click step circle or press `→` |
| Move to previous section | Press `←` |
| Fit graph to screen | Click **⊞ Fit** |
| Re-run layout | Click **↺ Layout** |
| See entity details | Hover over a node |
| See relationship details | Hover over an edge |

### Visual Conventions

| Visual | Meaning |
|--------|---------|
| 🟣 Purple node | Person |
| 🟢 Green node | Place |
| 🟡 Yellow node | Organization |
| 🔴 Pink node | Object |
| ✨ Gold ring | New in this section |
| 🔶 Orange edge | Strengthened (recurring relationship) |
| `- - -` Dashed edge | New in this section |
| Edge thickness | Relationship weight (co-occurrence count) |

---

## Graph Data Model (Neo4j)

```text
(:Story)-[:HAS_SECTION]->(:Section)
(:Section)-[:NEXT]->(:Section)
(:Entity)-[:APPEARS_IN]->(:Section)
(:Entity)-[:RELATED_TO { type, weight, sections[], first_seen_section }]->(:Entity)
```

**Temporal properties:**
- `first_seen_section` — The earliest section the entity/relationship appears.
- `weight` — Increments each time entities co-occur (thicker = stronger).
- `sections[]` — List of section numbers where this relationship applies.

---

## Troubleshooting

**UI stuck on "Neo4j unreachable"**
If you switched back to dynamic mode, make sure your FastAPI backend and Neo4j are running. If you're in static mode, the UI handles this gracefully.

**Ollama extraction fails:**
- Verify Ollama is running: `ollama list`
- Check model is available: `ollama pull gpt-oss:20b`
- Check timeout: large sections may need >120s — increase in `extractor.py`
