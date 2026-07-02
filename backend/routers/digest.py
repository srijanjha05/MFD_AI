from fastapi import APIRouter, HTTPException

from backend.digest.platform_intelligence import PlatformIntelligenceDigest

router = APIRouter()
_digest = PlatformIntelligenceDigest()


@router.get("/digest/platform/latest")
def get_latest_platform_digest(rm_id: str):
    digest = _digest.get_latest_for_rm(rm_id)
    if not digest:
        return {
            "digest": None,
            "message": "No digest yet — run the weekly job to generate one",
            "can_generate": True,
        }
    return digest


@router.get("/digest/platform/history")
def get_platform_digest_history(rm_id: str, limit: int = 4):
    return _digest.get_history_for_rm(rm_id, limit=limit)


@router.post("/digest/platform/generate")
def generate_platform_digest(rm_id: str):
    try:
        return _digest.run_for_rm(rm_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate digest: {e}")
