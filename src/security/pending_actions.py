"""Gestor de acciones de mutación pendientes con TTL y tokens de confirmación criptográficos."""
import secrets
import time
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field

from src.config import settings


class PendingMutation(BaseModel):
    """Representa una mutación pendiente en espera de confirmación humana."""
    token: str
    operation: str  # INSERT, UPDATE, DELETE
    table_name: str
    sql_statement: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    summary: str
    affected_records_preview: Any = None
    affected_rows_count: Optional[int] = None
    created_at: float = Field(default_factory=time.time)
    expires_at: float

    @property
    def is_expired(self) -> bool:
        return time.time() > self.expires_at


class PendingActionStore:
    """Almacén en memoria de acciones de base de datos pendientes de aprobación."""

    def __init__(self, default_ttl_seconds: Optional[int] = None):
        self.default_ttl = default_ttl_seconds or settings.MCP_TOKEN_EXPIRATION_SECONDS
        self._pending_actions: Dict[str, PendingMutation] = {}

    def _purge_expired(self) -> None:
        """Limpia periódicamente tokens que hayan superado su tiempo de vida."""
        now = time.time()
        expired_keys = [k for k, v in self._pending_actions.items() if now > v.expires_at]
        for k in expired_keys:
            del self._pending_actions[k]

    def register_action(
        self,
        operation: str,
        table_name: str,
        sql_statement: str,
        parameters: Optional[Dict[str, Any]] = None,
        summary: str = "",
        affected_records_preview: Any = None,
        affected_rows_count: Optional[int] = None,
        ttl_seconds: Optional[int] = None
    ) -> PendingMutation:
        """Registra una nueva mutación y genera un token criptográfico único."""
        self._purge_expired()

        token = f"mcp_tx_{secrets.token_urlsafe(16)}"
        ttl = ttl_seconds or self.default_ttl
        now = time.time()

        action = PendingMutation(
            token=token,
            operation=operation.upper(),
            table_name=table_name,
            sql_statement=sql_statement,
            parameters=parameters or {},
            summary=summary,
            affected_records_preview=affected_records_preview,
            affected_rows_count=affected_rows_count,
            created_at=now,
            expires_at=now + ttl
        )

        self._pending_actions[token] = action
        return action

    def get_action(self, token: str) -> Optional[PendingMutation]:
        """Recupera la acción si existe y no ha expirado."""
        self._purge_expired()
        action = self._pending_actions.get(token)
        if action and action.is_expired:
            del self._pending_actions[token]
            return None
        return action

    def pop_action(self, token: str) -> Optional[PendingMutation]:
        """Extrae y elimina la acción registrada para consumirla una única vez."""
        self._purge_expired()
        action = self._pending_actions.pop(token, None)
        if action and action.is_expired:
            return None
        return action

    def cancel_action(self, token: str) -> bool:
        """Descarta una acción pendiente."""
        return self._pending_actions.pop(token, None) is not None


# Instancia compartida global
pending_action_store = PendingActionStore()
