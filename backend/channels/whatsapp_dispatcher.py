import logging
import os
from uuid import uuid4

import requests

logger = logging.getLogger(__name__)

GRAPH_API_VERSION = "v19.0"


class WhatsAppDispatcher:
    def send(self, to_phone: str, template_name: str, content: str) -> dict:
        token = os.environ.get("META_WHATSAPP_TOKEN")
        phone_id = os.environ.get("META_PHONE_NUMBER_ID")

        if not token or not phone_id:
            logger.info(
                "[WhatsApp] Credentials not configured — simulating send to %s (template: %s)",
                to_phone, template_name,
            )
            return {"status": "simulated", "meta_message_id": f"SIMULATED_{uuid4().hex[:12]}"}

        url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{phone_id}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "to": to_phone,
            "type": "text",
            "text": {"body": content},
        }
        headers = {"Authorization": f"Bearer {token}"}

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            message_id = response.json()["messages"][0]["id"]
            return {"status": "sent", "meta_message_id": message_id}
        except Exception as e:
            logger.warning("[WhatsApp] Real send failed (%s) — falling back to simulated send", e)
            return {"status": "simulated", "meta_message_id": f"SIMULATED_{uuid4().hex[:12]}"}
