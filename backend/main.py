"""
main.py — FastAPI application entry point.

Start with:
  cd backend
  uvicorn main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db import verify_connectivity, close_driver
from routers import ingest, graph

app = FastAPI(
    title="Sherlock Holmes Temporal Graph API",
    description="Graph database API for 'A Scandal in Bohemia' built on Neo4j",
    version="1.0.0",
)

# Allow the Vite dev server to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(ingest.router, tags=["ingestion"])
app.include_router(graph.router, tags=["graph"])


@app.on_event("startup")
async def startup():
    ok = verify_connectivity()
    if ok:
        print("[app] OK - Connected to Neo4j")
    else:
        print("[app] WARN - Neo4j not reachable -- start Docker first")


@app.on_event("shutdown")
async def shutdown():
    close_driver()
    print("[app] Neo4j driver closed")


@app.get("/health")
async def health():
    neo4j_ok = verify_connectivity()
    return {
        "status": "ok" if neo4j_ok else "degraded",
        "neo4j": "connected" if neo4j_ok else "unreachable",
    }
