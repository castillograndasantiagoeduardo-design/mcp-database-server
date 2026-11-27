"""Herramientas MCP de introspección relacional y visualización de esquemas."""
from typing import Any, Dict, List, Optional
from src.db.inspector import DatabaseInspector
from src.db.connection import db_manager


def register_introspection_tools(mcp) -> None:
    """Registra en el servidor MCP las herramientas de introspección del modelo relacional."""

    @mcp.tool()
    def check_connection() -> Dict[str, Any]:
        """Verifica la conectividad activa hacia la base de datos configurada y retorna el estado del motor."""
        return db_manager.test_connection()

    @mcp.tool()
    def list_tables(include_views: bool = True) -> Dict[str, Any]:
        """Lista todas las tablas y vistas disponibles en la base de datos relacional actual.
        
        Args:
            include_views: Si es True, incluye vistas además de las tablas base.
        """
        return DatabaseInspector.list_tables(include_views=include_views)

    @mcp.tool()
    def describe_table(table_name: str) -> Dict[str, Any]:
        """Obtiene la estructura detallada de una tabla: columnas, tipos de datos, nulabilidad, llaves primarias, llaves foráneas e índices.
        
        Args:
            table_name: Nombre exacto de la tabla o vista a inspeccionar.
        """
        return DatabaseInspector.describe_table(table_name)

    @mcp.tool()
    def get_database_schema(tables: Optional[List[str]] = None) -> Dict[str, Any]:
        """Obtiene el esquema relacional completo o de un subconjunto de tablas, incluyendo el mapa de relaciones para JOINs.
        
        Args:
            tables: Lista opcional de nombres de tablas a incluir. Si no se especifica, analiza todas las tablas.
        """
        return DatabaseInspector.get_full_relational_schema(tables_subset=tables)
