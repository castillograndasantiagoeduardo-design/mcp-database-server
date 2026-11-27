"""Validador sintáctico y de seguridad para consultas SQL."""
import sqlparse
from sqlparse.sql import Statement
from typing import Tuple


FORBIDDEN_READ_KEYWORDS = {
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", 
    "TRUNCATE", "REPLACE", "GRANT", "REVOKE", "EXEC", "EXECUTE"
}

ALLOWED_READ_TYPES = {
    "SELECT", "SHOW", "DESCRIBE", "EXPLAIN", "PRAGMA"
}


class SQLSecurityValidator:
    """Valida la naturaleza de una sentencia SQL para evitar ejecución accidental de mutaciones."""

    @classmethod
    def validate_read_only(cls, sql_query: str) -> Tuple[bool, str]:
        """Verifica que la consulta SQL sea estrictamente de solo lectura."""
        cleaned_sql = sql_query.strip()
        if not cleaned_sql:
            return False, "La consulta SQL no puede estar vacía."

        parsed = sqlparse.parse(cleaned_sql)
        if not parsed:
            return False, "No se pudo interpretar la consulta SQL provista."

        # Validar cada statement si hay múltiples sentencias separadas por ;
        for stmt in parsed:
            # Eliminar comentarios y espacios
            tokens = [t for t in stmt.tokens if not t.is_whitespace]
            if not tokens:
                continue

            first_token = stmt.get_type()
            if first_token.upper() not in ALLOWED_READ_TYPES:
                return False, (
                    f"Consulta rechazada: el tipo de sentencia '{first_token}' no es de solo lectura. "
                    f"Solo se permiten consultas que comiencen con {', '.join(sorted(ALLOWED_READ_TYPES))}."
                )

            # Escaneo profundo de tokens de riesgo
            for token in stmt.flatten():
                token_val = token.value.upper()
                if token_val in FORBIDDEN_READ_KEYWORDS:
                    return False, (
                        f"Consulta rechazada: se detectó la palabra clave prohibida '{token_val}' en una consulta de lectura."
                    )

        return True, "Consulta de lectura válida."

    @classmethod
    def validate_where_clause(cls, where_clause: str, allow_unfiltered_dangerously: bool) -> Tuple[bool, str]:
        """Asegura que las mutaciones como UPDATE o DELETE contengan condiciones WHERE a menos que se apruebe el riesgo."""
        if allow_unfiltered_dangerously:
            return True, "Permiso de operación sin filtro otorgado explícitamente."

        normalized = where_clause.strip()
        if not normalized:
            return False, (
                "Operación rechazada: La cláusula WHERE está vacía. Modificar o eliminar toda la tabla "
                "está bloqueado para evitar pérdida accidental de datos. "
                "Para forzar esta acción sobre toda la tabla, debes especificar 'allow_unfiltered_dangerously=True'."
            )

        # Detectar condiciones triviales que equivalgan a no filtrar (ej: 1=1, true)
        danger_conditions = ["1=1", "1 = 1", "TRUE", "TRUE=TRUE", "'1'='1'"]
        if normalized.upper() in danger_conditions:
            return False, (
                f"Operación rechazada: La cláusula WHERE '{where_clause}' es un filtro trivial siempre verdadero (1=1). "
                "Si realmente deseas afectar a todas las filas, pasa 'allow_unfiltered_dangerously=True'."
            )

        return True, "Cláusula WHERE válida."
