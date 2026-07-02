import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.db.supabase_client import get_supabase

router = APIRouter()

DEMO_USERNAME = "rajesh"
DEMO_PASSWORD = "demo123"
DEMO_EMPLOYEE_ID = "CE-RM-001"


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/auth/login")
def login(req: LoginRequest):
    if req.username != DEMO_USERNAME or req.password != DEMO_PASSWORD:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    supabase = get_supabase()
    res = supabase.table("rm_records").select("*").eq("employee_id", DEMO_EMPLOYEE_ID).execute()
    rm = res.data[0]

    payload = {
        "sub": DEMO_USERNAME,
        "rm_id": rm["id"],
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    token = jwt.encode(payload, os.environ["JWT_SECRET"], algorithm="HS256")

    # NOTE: frontend localStorage keys are still named mfd_* from the pre-pivot
    # build (Day 8) — they now hold RM identity, not MFD identity. Left as-is
    # to avoid a wider frontend rename outside today's scope; the value is the RM id.
    return {"token": token, "mfd_id": rm["id"], "mfd_name": rm["rm_name"]}
