"""Recursos MCP para acceso declarativo al esquema de la base de datos."""
import json
from src.db.inspector import DatabaseInspector
from src.db.connection import db_manager


def register_schema_resources(mcp) -> None:
    """Registra recursos MCP (URI db://...) para lectura declarativa."""

    @mcp.resource("db://schema/summary")
    def get_db_summary_resource() -> str:
        """Resumen global del motor y catálogo de tablas en formato JSON."""
        summary = {
            "connection": db_manager.test_connection(),
            "tables": DatabaseInspector.list_tables(include_views=True)
        }
        return json.dumps(summary, indent=2, ensure_ascii=False)

    @mcp.resource("db://schema/{table_name}")
    def get_table_schema_resource(table_name: str) -> str:
        """Especificación técnica de una tabla específica consultable como recurso persistente."""
        try:
            desc = DatabaseInspector.describe_table(table_name)
            return json.dumps(desc, indent=2, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, indent=2)
