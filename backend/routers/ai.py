from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.ai.content_pipeline import ContentPipeline
from backend.compliance.checker import ComplianceChecker
from backend.db.supabase_client import get_supabase

router = APIRouter()

_pipeline = ContentPipeline()
_checker = ComplianceChecker()


class GenerateRequest(BaseModel):
    template_name: str
    vars: dict


class ComplianceCheckRequest(BaseModel):
    content: str
    vars: dict = {}


@router.post("/ai/generate")
def generate(req: GenerateRequest):
    try:
        draft = _pipeline.generate(req.template_name, req.vars)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    return {
        "template_name": draft.template_name,
        "raw_llm_output": draft.raw_llm_output,
        "compliance_badge": draft.compliance_result.badge,
        "blocked": draft.blocked,
        "final_content": draft.final_content,
        "reasons": draft.compliance_result.reasons,
    }


@router.post("/ai/compliance-check")
def compliance_check(req: ComplianceCheckRequest):
    result = _checker.check(req.content, req.vars, intended_mfd_name=req.vars.get('mfd_name'))

    return {
        "compliance_badge": result.badge,
        "blocked": result.blocked,
        "reasons": result.reasons,
        "final_content": result.final_content,
    }


@router.get("/audit-log")
def audit_log(rm_id: str | None = None):
    supabase = get_supabase()

    query = supabase.table("rm_action_log").select("*").order("dispatched_at", desc=True)
    if rm_id:
        query = query.eq("rm_id", rm_id)

    res = query.execute()
    return res.data
