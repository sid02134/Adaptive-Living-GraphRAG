"""
Module 5: Backend API
File: session_memory.py
Purpose: Session-isolated conversational memory persisted cleanly on disk for follow-up chat support.
"""

import json
import uuid
import logging
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Dict, Any, List, Optional

try:
    from .config import Module5Config
except (ImportError, ValueError):
    from config import Module5Config


logger = logging.getLogger("backend_logger")


class SessionMemoryManager:
    """Manages isolated chat conversation sessions stored safely as JSON."""

    def __init__(self, storage_path: Optional[Path] = None, max_turns: int = 24) -> None:
        base_dir = Module5Config.BASE_DIR
        self.storage_path = storage_path or (base_dir / "data" / "chat_sessions.json")
        self.max_turns = max_turns
        self._lock = Lock()
        self._sessions: Dict[str, Dict[str, Any]] = self._load()

    def _load(self) -> Dict[str, Dict[str, Any]]:
        try:
            if self.storage_path.exists():
                raw = json.loads(self.storage_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    return raw
        except Exception as e:
            logger.warning("Could not load session store (error type: %s).", type(e).__name__)
        return {}

    def _save(self) -> None:
        try:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            self.storage_path.write_text(
                json.dumps(self._sessions, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )
        except Exception as e:
            logger.warning("Could not persist session store (error type: %s).", type(e).__name__)

    def get_history(self, session_id: str, limit: int = 8) -> List[Dict[str, str]]:
        """Return bounded chat turns `[{role, content}]` for a given session_id."""
        if not session_id:
            return []
        with self._lock:
            session = self._sessions.get(session_id)
            if not session:
                return []
            messages = session.get("messages", [])[-limit:]
            return [
                {"role": m.get("role", "user"), "content": m.get("content", "")}
                for m in messages
                if m.get("content")
            ]

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Return full stored session record or None."""
        if not session_id:
            return None
        with self._lock:
            session = self._sessions.get(session_id)
            return json.loads(json.dumps(session)) if session else None

    def append_exchange(
        self,
        session_id: Optional[str],
        user_query: str,
        assistant_answer: str,
        document_scope: Optional[List[str]] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """Append one user+assistant exchange to an isolated session and return its session_id."""
        sid = session_id or f"session_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            session = self._sessions.setdefault(
                sid,
                {
                    "session_id": sid,
                    "title": user_query.strip()[:60] or "New Conversation",
                    "created_at": now,
                    "updated_at": now,
                    "document_scope": document_scope or [],
                    "messages": [],
                },
            )
            if not session.get("messages") and user_query.strip():
                session["title"] = user_query.strip()[:60]
            if document_scope is not None:
                session["document_scope"] = document_scope
            session["updated_at"] = now
            session["messages"].append({"role": "user", "content": user_query, "timestamp": now})
            session["messages"].append({
                "role": "assistant",
                "content": assistant_answer,
                "citations": citations or [],
                "timestamp": now,
            })
            if len(session["messages"]) > self.max_turns * 2:
                session["messages"] = session["messages"][-(self.max_turns * 2):]
            self._save()
        return sid

    def list_sessions(self) -> List[Dict[str, Any]]:
        """List saved chat sessions sorted by most recently updated."""
        with self._lock:
            summaries = [
                {
                    "session_id": s.get("session_id"),
                    "title": s.get("title", "New Conversation"),
                    "updated_at": s.get("updated_at"),
                    "document_scope": s.get("document_scope", []),
                    "message_count": len(s.get("messages", [])),
                }
                for s in self._sessions.values()
            ]
        summaries.sort(key=lambda s: s.get("updated_at") or "", reverse=True)
        return summaries

    def delete_session(self, session_id: str) -> bool:
        """Delete a stored session cleanly."""
        with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
                self._save()
                return True
        return False
