"""Herramienta MCP para ejecución segura de consultas de lectura."""
from typing import Any, Dict, Optional
from src.security.validator import SQLSecurityValidator
from src.db.executor import QueryExecutor


def register_query_tools(mcp) -> None:
    """Registra en el servidor MCP la herramienta de consultas SELECT."""

    @mcp.tool()
    def read_query(sql: str, limit: Optional[int] = 100) -> Dict[str, Any]:
        """Ejecuta una consulta SQL de solo lectura (SELECT, SHOW, DESCRIBE, EXPLAIN, PRAGMA) de forma segura.
        
        Esta herramienta rechaza tajantemente cualquier instrucción que altere datos (INSERT, UPDATE, DELETE, DROP, etc.).
        
        Args:
            sql: Consulta SQL de lectura a ejecutar.
            limit: Cantidad máxima de registros a retornar (por defecto 100, máx 1000).
        """
        is_valid, reason = SQLSecurityValidator.validate_read_only(sql)
        if not is_valid:
            return {
                "error": True,
                "type": "SecurityValidationError",
                "message": reason
            }

        try:
            result = QueryExecutor.execute_read_query(sql_query=sql, limit=limit)
            return {
                "error": False,
                **result
            }
        except Exception as e:
            return {
                "error": True,
                "type": "DatabaseExecutionError",
                "message": str(e)
            }
