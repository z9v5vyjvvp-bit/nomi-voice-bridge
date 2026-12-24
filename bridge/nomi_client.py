"""
Nomi.ai REST API client
"""

from __future__ import annotations
import requests
from typing import Optional, Dict, Any
from dataclasses import dataclass


@dataclass
class NomiReply:
    sent_text: str
    reply_text: str
    sent_uuid: str
    reply_uuid: str
    raw: Dict[str, Any]


class NomiClient:
    def __init__(self, api_key: str, nomi_uuid: str, base_url: str = "https://api.nomi.ai"):
        self.api_key = api_key
        self.nomi_uuid = nomi_uuid
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        })

    def list_nomis(self) -> list[dict]:
        r = self.session.get(f"{self.base_url}/v1/nomis", timeout=30)
        r.raise_for_status()
        return r.json().get("nomis", [])

    def get_nomi(self, nomi_uuid: Optional[str] = None) -> dict:
        uuid = nomi_uuid or self.nomi_uuid
        r = self.session.get(f"{self.base_url}/v1/nomis/{uuid}", timeout=30)
        r.raise_for_status()
        return r.json()

    def chat(self, message: str, nomi_uuid: Optional[str] = None) -> NomiReply:
        """
        Send a message to the Nomi and return the reply.
        """
        uuid = nomi_uuid or self.nomi_uuid
        if not uuid:
            raise ValueError("No Nomi UUID configured")

        payload = {"messageText": message}
        r = self.session.post(
            f"{self.base_url}/v1/nomis/{uuid}/chat",
            json=payload,
            timeout=60,
        )
        r.raise_for_status()
        data = r.json()

        return NomiReply(
            sent_text=data["sentMessage"]["text"],
            reply_text=data["replyMessage"]["text"],
            sent_uuid=data["sentMessage"]["uuid"],
            reply_uuid=data["replyMessage"]["uuid"],
            raw=data,
        )

    def health(self) -> bool:
        try:
            self.list_nomis()
            return True
        except Exception:
            return False
