import os
import tempfile

from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.ingestion.cas_parser import ingest_cas_data, parse_cas_csv

router = APIRouter()


@router.post("/ingest")
async def ingest(mfd_id: str, file: UploadFile = File(...)):
    suffix = os.path.splitext(file.filename or "")[1] or ".csv"

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        records = parse_cas_csv(tmp_path)
        result = ingest_cas_data(records, mfd_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to ingest CAS file: {e}")
    finally:
        os.remove(tmp_path)

    return {
        "status": "success",
        "clients_upserted": result["clients_upserted"],
        "portfolios_upserted": result["portfolios_upserted"],
    }
