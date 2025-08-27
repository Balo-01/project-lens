# backend.py
from __future__ import annotations
from pathlib import Path
from typing import Optional, List, Dict
import json

# Contract & orchestrator
from utils.message_history.history_store import HistoryStore
from utils.message_history.tracker import ChatHistoryTracker

# Low-level JSON utils
from utils.json_chat_memory import (
    initialize_conversation_file,
    load_conversation_from_json,
)
# (opțional) dacă ai și save_message_to_json, nu-l folosim aici ca să păstrăm timestamp-ul tracker-ului

# -------------------- Storage adapter --------------------

class JsonFileHistoryStore(HistoryStore):
    """
    Implementare HistoryStore peste fișiere JSON (un fișier per session_id),
    folosind utilitare din json_chat_memory.py.
    """
    def __init__(self, base_dir: str = "conversations") -> None:
        self.base = Path(base_dir)
        self.base.mkdir(parents=True, exist_ok=True)

    def _file(self, session_id: str) -> Path:
        return self.base / f"{session_id}.json"

    def append(self, user_id: Optional[str], session_id: str, message: Dict) -> None:
        fp = self._file(session_id)
        if not fp.exists():
            initialize_conversation_file(str(fp), session_id, user_id or "anonymous")

        data = load_conversation_from_json(str(fp))
        data.setdefault("session_id", session_id)
        data.setdefault("user_id", user_id)
        data.setdefault("messages", [])
        # păstrăm exact structura message_history.types.Message (role/message/timestamp)
        data["messages"].append({
            "role": message["role"],
            "message": message["message"],
            "timestamp": message["timestamp"],
        })
        fp.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def list_messages(self, user_id: Optional[str], session_id: str) -> List[Dict]:
        fp = self._file(session_id)
        data = load_conversation_from_json(str(fp))
        msgs = data.get("messages", [])
        # mapăm la formatul simplu cerut de UI/OpenAI: {"role", "content"}
        return [{"role": m.get("role", "user"), "content": m.get("message", "")} for m in msgs]

    # helper extra pentru reset
    def clear(self, session_id: str) -> int:
        fp = self._file(session_id)
        if not fp.exists():
            return 0
        data = load_conversation_from_json(str(fp))
        n = len(data.get("messages", []))
        skeleton = {
            "session_id": data.get("session_id", session_id),
            "user_id": data.get("user_id", None),
            "messages": [],
        }
        fp.write_text(json.dumps(skeleton, indent=2), encoding="utf-8")
        return n

# Instanțe globale ușor de folosit din app.py
_store = JsonFileHistoryStore(base_dir="conversations")
_tracker = ChatHistoryTracker(_store)

# -------------------- Fațadă simplă pentru UI --------------------

def save_message(session_id: str, role: str, content: str, user_id: Optional[str] = None) -> Dict:
    """
    Validează, timestamp-ează și persistă un mesaj (user sau assistant).
    Returnează mesajul salvat (cu metadata).
    """
    return _tracker.add_message(user_id=user_id, session_id=session_id, role=role, message=content)

def load_history(session_id: str, user_id: Optional[str] = None) -> List[Dict]:
    """
    Încărcă istoricul (în ordine) mapat pe rol/content – gata de afișat sau trimis la model.
    """
    return _store.list_messages(user_id, session_id)

def reset_session(session_id: str) -> int:
    """
    Golește istoricul pentru session_id și returnează câte mesaje au fost șterse.
    """
    return _store.clear(session_id)
