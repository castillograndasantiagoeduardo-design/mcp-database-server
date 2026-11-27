"""Herramientas MCP de mutación con patrón Human-in-the-Loop y doble confirmación."""
from typing import Any, Dict, Optional
from src.security.validator import SQLSecurityValidator
from src.security.pending_actions import pending_action_store
from src.db.executor import QueryExecutor
from src.db.inspector import DatabaseInspector


def register_mutation_tools(mcp) -> None:
    """Registra las herramientas de preparación de mutaciones y confirmación."""

    @mcp.tool()
    def prepare_insert(table_name: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Prepara una inserción (INSERT) de un nuevo registro en una tabla sin ejecutarla directamente.
        
        Devuelve un token de confirmación temporal y un resumen legible.
        Requiere invocar confirm_mutation con el token para aplicar los cambios.
        
        Args:
            table_name: Nombre de la tabla destino.
            data: Diccionario con los nombres de columna y sus valores a insertar.
        """
        if not data:
            return {"error": True, "message": "El diccionario de datos a insertar no puede estar vacío."}

        # Validar existencia de la tabla
        try:
            table_meta = DatabaseInspector.describe_table(table_name)
        except Exception as e:
            return {"error": True, "message": f"Error validando tabla: {str(e)}"}

        valid_columns = {col["name"] for col in table_meta["columns"]}
        invalid_cols = [k for k in data.keys() if k not in valid_columns]
        if invalid_cols:
            return {
                "error": True,
                "message": f"Las siguientes columnas no existen en la tabla '{table_name}': {invalid_cols}"
            }

        # Generar SQL parametrizado
        cols = list(data.keys())
        params_placeholders = [f":param_{i}" for i in range(len(cols))]
        cols_joined = ", ".join(cols)
        placeholders_joined = ", ".join(params_placeholders)

        sql = f"INSERT INTO {table_name} ({cols_joined}) VALUES ({placeholders_joined})"
        parameters = {f"param_{i}": val for i, val in enumerate(data.values())}

        summary = f"INSERT en tabla '{table_name}' con {len(data)} campos."

        action = pending_action_store.register_action(
            operation="INSERT",
            table_name=table_name,
            sql_statement=sql,
            parameters=parameters,
            summary=summary,
            affected_records_preview=data,
            affected_rows_count=1
        )

        return {
            "status": "REQUIRES_CONFIRMATION",
            "confirmation_token": action.token,
            "operation": action.operation,
            "table": action.table_name,
            "summary": action.summary,
            "data_to_insert": data,
            "ttl_seconds": int(action.expires_at - action.created_at),
            "instructions": (
                "La inserción NO se ha ejecutado en la base de datos. "
                "Presente este resumen al usuario y, tras su aprobación explícita, "
                f"llame a la herramienta confirm_mutation(confirmation_token='{action.token}')."
            )
        }

    @mcp.tool()
    def prepare_update(
        table_name: str,
        values: Dict[str, Any],
        where_clause: str,
        allow_unfiltered_dangerously: bool = False
    ) -> Dict[str, Any]:
        """Prepara una actualización (UPDATE) de registros existentes sin ejecutarla directamente.
        
        Inspecciona previamente qué registros se verán afectados mediante un SELECT previo
        y genera un token de confirmación temporal.
        
        Args:
            table_name: Nombre de la tabla a modificar.
            values: Columnas y sus nuevos valores a actualizar.
            where_clause: Condición WHERE (sin la palabra 'WHERE'). Obligatoria por seguridad.
            allow_unfiltered_dangerously: Bandera requerida solo si se desea deliberadamente omitir la cláusula WHERE.
        """
        if not values:
            return {"error": True, "message": "El diccionario de valores a actualizar no puede estar vacío."}

        is_valid_where, where_msg = SQLSecurityValidator.validate_where_clause(
            where_clause, allow_unfiltered_dangerously
        )
        if not is_valid_where:
            return {"error": True, "type": "UnsafeMutationBlocked", "message": where_msg}

        where_sql = f" WHERE {where_clause}" if where_clause.strip() else ""

        # Previsualizar registros afectados con un SELECT previo
        try:
            preview_query = f"SELECT * FROM {table_name}{where_sql} LIMIT 20"
            preview_res = QueryExecutor.execute_read_query(preview_query)
            affected_preview = preview_res["data"]
            total_affected = preview_res["row_count"]
        except Exception as e:
            return {
                "error": True,
                "message": f"Error al previsualizar registros afectados con la condición WHERE '{where_clause}': {str(e)}"
            }

        if total_affected == 0:
            return {
                "status": "NOOP",
                "message": f"Ningún registro en la tabla '{table_name}' coincide con la condición WHERE '{where_clause}'. Ninguna acción preparada."
            }

        # Construir sentencia UPDATE parametrizada
        set_clauses = []
        parameters = {}
        for i, (col, val) in enumerate(values.items()):
            param_key = f"val_{i}"
            set_clauses.append(f"{col} = :{param_key}")
            parameters[param_key] = val

        sql = f"UPDATE {table_name} SET {', '.join(set_clauses)}{where_sql}"
        summary = f"UPDATE en tabla '{table_name}' sobre registros que cumplan: {where_clause or 'TODOS (peligroso)'}."

        action = pending_action_store.register_action(
            operation="UPDATE",
            table_name=table_name,
            sql_statement=sql,
            parameters=parameters,
            summary=summary,
            affected_records_preview=affected_preview,
            affected_rows_count=total_affected
        )

        return {
            "status": "REQUIRES_CONFIRMATION",
            "confirmation_token": action.token,
            "operation": action.operation,
            "table": action.table_name,
            "summary": action.summary,
            "changes_to_apply": values,
            "affected_records_sample": affected_preview,
            "sample_count": total_affected,
            "ttl_seconds": int(action.expires_at - action.created_at),
            "instructions": (
                "La modificación NO se ha aplicado aún en la base de datos. "
                "Muestre los registros que serán modificados al usuario y pida confirmación antes "
                f"de invocar confirm_mutation(confirmation_token='{action.token}')."
            )
        }

    @mcp.tool()
    def prepare_delete(
        table_name: str,
        where_clause: str,
        allow_unfiltered_dangerously: bool = False
    ) -> Dict[str, Any]:
        """Prepara una eliminación (DELETE) de registros sin ejecutarla directamente.
        
        Inspecciona previamente las filas que serán eliminadas para mostrarlas al usuario y genera un token temporal.
        
        Args:
            table_name: Nombre de la tabla donde se eliminarán filas.
            where_clause: Condición WHERE (sin la palabra 'WHERE'). Obligatoria por seguridad.
            allow_unfiltered_dangerously: Bandera requerida solo si se desea deliberadamente vaciar toda la tabla.
        """
        is_valid_where, where_msg = SQLSecurityValidator.validate_where_clause(
            where_clause, allow_unfiltered_dangerously
        )
        if not is_valid_where:
            return {"error": True, "type": "UnsafeMutationBlocked", "message": where_msg}

        where_sql = f" WHERE {where_clause}" if where_clause.strip() else ""

        # Previsualizar registros a eliminar
        try:
            preview_query = f"SELECT * FROM {table_name}{where_sql} LIMIT 20"
            preview_res = QueryExecutor.execute_read_query(preview_query)
            affected_preview = preview_res["data"]
            total_affected = preview_res["row_count"]
        except Exception as e:
            return {
                "error": True,
                "message": f"Error al previsualizar registros a eliminar con la condición WHERE '{where_clause}': {str(e)}"
            }

        if total_affected == 0:
            return {
                "status": "NOOP",
                "message": f"Ningún registro en '{table_name}' coincide con la condición WHERE '{where_clause}'. Ninguna acción preparada."
            }

        sql = f"DELETE FROM {table_name}{where_sql}"
        summary = f"DELETE en tabla '{table_name}' de registros con condición: {where_clause or 'TODOS (peligroso)'}."

        action = pending_action_store.register_action(
            operation="DELETE",
            table_name=table_name,
            sql_statement=sql,
            parameters={},
            summary=summary,
            affected_records_preview=affected_preview,
            affected_rows_count=total_affected
        )

        return {
            "status": "REQUIRES_CONFIRMATION",
            "confirmation_token": action.token,
            "operation": action.operation,
            "table": action.table_name,
            "summary": action.summary,
            "records_to_be_deleted_sample": affected_preview,
            "sample_count": total_affected,
            "ttl_seconds": int(action.expires_at - action.created_at),
            "instructions": (
                "ADVERTENCIA CRÍTICA: Los registros mostrados serán ELIMINADOS PERMANENTEMENTE si se confirma. "
                "Solicite confirmación explícita del usuario antes de invocar "
                f"confirm_mutation(confirmation_token='{action.token}')."
            )
        }

    @mcp.tool()
    def confirm_mutation(confirmation_token: str) -> Dict[str, Any]:
        """Ejecuta de forma definitiva y atómica una mutación (INSERT/UPDATE/DELETE) previamente preparada.
        
        Requiere el token de confirmación temporal generado por prepare_insert, prepare_update o prepare_delete.
        Si la transacción falla, se revierte automáticamente con ROLLBACK.
        
        Args:
            confirmation_token: Token de confirmación válido y no expirado.
        """
        action = pending_action_store.pop_action(confirmation_token)
        if not action:
            return {
                "error": True,
                "type": "InvalidOrExpiredTokenError",
                "message": (
                    f"El token '{confirmation_token}' no existe o ha expirado (tiempo de expiración: 5 minutos). "
                    "Por favor prepara nuevamente la operación."
                )
            }

        try:
            execution_res = QueryExecutor.execute_transactional_mutation(
                sql_statement=action.sql_statement,
                parameters=action.parameters
            )
            return {
                "error": False,
                "status": "EXECUTED",
                "operation": action.operation,
                "table": action.table_name,
                "rows_affected": execution_res["rows_affected"],
                "summary": action.summary,
                "message": f"Operación {action.operation} completada exitosamente con COMMIT en la base de datos."
            }
        except Exception as e:
            return {
                "error": True,
                "type": "TransactionExecutionError",
                "message": f"Falló la ejecución de la mutación. Se aplicó ROLLBACK: {str(e)}"
            }

    @mcp.tool()
    def cancel_mutation(confirmation_token: str) -> Dict[str, Any]:
        """Cancela y descarta una acción de mutación pendiente sin ejecutar ningún cambio en la base de datos.
        
        Args:
            confirmation_token: Token de la acción pendiente a descartar.
        """
        canceled = pending_action_store.cancel_action(confirmation_token)
        if canceled:
            return {
                "status": "CANCELED",
                "message": f"La mutación con token '{confirmation_token}' ha sido cancelada y purgada exitosamente."
            }
        return {
            "status": "NOT_FOUND",
            "message": f"No se encontró ninguna acción pendiente asociada al token '{confirmation_token}'."
        }
