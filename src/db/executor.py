"""Ejecutor de consultas SQL seguras para lectura y mutaciones directas post-confirmación."""
from typing import Any, Dict, List, Optional
from sqlalchemy import text
from src.db.connection import db_manager
from src.config import settings


class QueryExecutor:
    """Ejecuta sentencias SQL contra el engine de SQLAlchemy con manejo estricto de transacciones."""

    @staticmethod
    def execute_read_query(sql_query: str, limit: Optional[int] = None) -> Dict[str, Any]:
        """Ejecuta una consulta SQL de lectura y retorna los resultados como lista de diccionarios."""
        effective_limit = min(limit or settings.DEFAULT_QUERY_LIMIT, settings.MAX_QUERY_LIMIT)
        
        with db_manager.engine.connect() as conn:
            result = conn.execute(text(sql_query))
            
            # Obtener nombres de columnas
            keys = list(result.keys())
            
            # Obtener filas hasta el límite
            rows = result.fetchmany(effective_limit)
            records: List[Dict[str, Any]] = [dict(zip(keys, row)) for row in rows]
            
            has_more = result.fetchone() is not None

            return {
                "columns": keys,
                "row_count": len(records),
                "has_more": has_more,
                "limit_applied": effective_limit,
                "data": records
            }

    @staticmethod
    def execute_transactional_mutation(sql_statement: str, parameters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Ejecuta una sentencia de mutación (INSERT, UPDATE, DELETE) de manera atómica con COMMIT o ROLLBACK."""
        with db_manager.engine.begin() as conn:
            # conn.begin() asegura que si hay excepción, automáticamente hace ROLLBACK
            result = conn.execute(text(sql_statement), parameters or {})
            rows_affected = result.rowcount
            return {
                "success": True,
                "rows_affected": rows_affected,
                "statement": sql_statement
            }
