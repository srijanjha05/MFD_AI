from fastapi import APIRouter, HTTPException

from backend.db.supabase_client import get_supabase

router = APIRouter()


def _attach_portfolios(clients: list[dict]) -> list[dict]:
    if not clients:
        return clients

    supabase = get_supabase()
    client_ids = [c["id"] for c in clients]

    portfolios_res = (
        supabase.table("portfolios")
        .select("*")
        .in_("client_id", client_ids)
        .execute()
    )

    portfolio_map = {p["client_id"]: p for p in portfolios_res.data}

    for c in clients:
        c["portfolio"] = portfolio_map.get(c["id"])

    return clients


@router.get("/clients")
def get_clients(mfd_id: str | None = None):
    supabase = get_supabase()

    query = supabase.table("clients").select("*")
    if mfd_id:
        query = query.eq("mfd_id", mfd_id)

    clients_res = query.execute()
    return _attach_portfolios(clients_res.data)


@router.get("/clients/{client_id}")
def get_client(client_id: str):
    supabase = get_supabase()

    client_res = (
        supabase.table("clients")
        .select("*")
        .eq("id", client_id)
        .execute()
    )

    if not client_res.data:
        raise HTTPException(status_code=404, detail="Client not found")

    client = client_res.data[0]

    portfolio_res = (
        supabase.table("portfolios")
        .select("*")
        .eq("client_id", client_id)
        .execute()
    )

    client["portfolio"] = portfolio_res.data[0] if portfolio_res.data else None

    return client
