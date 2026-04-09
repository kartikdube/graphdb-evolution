from fastapi import APIRouter, BackgroundTasks, HTTPException
from ingestion.pipeline import run_pipeline

router = APIRouter()

_ingestion_status = {"running": False, "done": False, "result": None, "error": None}


@router.post("/ingest")
async def ingest(background_tasks: BackgroundTasks, clear: bool = True):
    """
    Trigger the full ingestion pipeline.
    Runs in the background (Ollama extraction takes ~30–60s).
    Poll /ingest/status to check progress.
    """
    if _ingestion_status["running"]:
        return {"status": "already_running"}

    def _run():
        _ingestion_status["running"] = True
        _ingestion_status["done"] = False
        _ingestion_status["error"] = None
        try:
            result = run_pipeline(clear=clear)
            _ingestion_status["result"] = result
            _ingestion_status["done"] = True
        except Exception as e:
            _ingestion_status["error"] = str(e)
        finally:
            _ingestion_status["running"] = False

    background_tasks.add_task(_run)
    return {"status": "started"}


@router.get("/ingest/status")
async def ingest_status():
    return _ingestion_status
