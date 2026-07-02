from backend.alerts.content_generator import AlertContentGenerator
from backend.alerts.trigger_scanner import TriggerScanner
from backend.db.supabase_client import get_supabase

supabase = get_supabase()
scanner = TriggerScanner()
triggers = scanner.scan()

targets = [
    ("Shalini Bose", "SIP_ANNIVERSARY"),
]

generator = AlertContentGenerator()

for trigger in triggers:
    key = (trigger.client_name, trigger.trigger_type)
    if key not in targets:
        continue

    draft = generator.generate(trigger)

    if draft.blocked:
        print(f"BLOCKED ({draft.compliance_result.badge}): {trigger.trigger_type} for {trigger.client_name} — {draft.compliance_result.reasons}")
        continue

    client = supabase.table("clients").select("preferred_channel").eq("id", trigger.client_id).single().execute().data

    res = supabase.table("campaigns").insert({
        "mfd_id": trigger.mfd_id,
        "client_id": trigger.client_id,
        "type": AlertContentGenerator.TEMPLATE_MAP[trigger.trigger_type],
        "channel": client["preferred_channel"],
        "content": draft.final_content,
        "compliance_badge": draft.compliance_result.badge,
        "status": "pending_approval",
    }).execute()

    print(f"Queued ({draft.compliance_result.badge}): {trigger.trigger_type} for {trigger.client_name} -> campaign id {res.data[0]['id']}")
