"""Introspección profunda del modelo relacional de la base de datos."""
from typing import Any, Dict, List, Optional
from sqlalchemy import inspect
from src.db.connection import db_manager


class DatabaseInspector:
    """Extrae metadatos relacionales: tablas, vistas, columnas, PKs, FKs y relaciones semánticas."""

    @staticmethod
    def list_tables(include_views: bool = True) -> Dict[str, Any]:
        """Retorna la lista de todas las tablas y vistas disponibles en la base de datos."""
        insp = inspect(db_manager.engine)
        tables = insp.get_table_names()
        views = insp.get_view_names() if include_views else []

        return {
            "dialect": db_manager.engine.dialect.name,
            "total_tables": len(tables),
            "tables": tables,
            "total_views": len(views),
            "views": views
        }

    @staticmethod
    def describe_table(table_name: str) -> Dict[str, Any]:
        """Retorna la definición exhaustiva de una tabla: columnas, tipos, nulabilidad, PKs, FKs e índices."""
        insp = inspect(db_manager.engine)
        all_tables = set(insp.get_table_names() + insp.get_view_names())
        
        if table_name not in all_tables:
            raise ValueError(f"La tabla o vista '{table_name}' no existe en la base de datos.")

        # Columnas
        columns_raw = insp.get_columns(table_name)
        columns = []
        for col in columns_raw:
            columns.append({
                "name": col["name"],
                "type": str(col["type"]),
                "nullable": col.get("nullable", True),
                "default": str(col.get("default")) if col.get("default") is not None else None,
                "autoincrement": col.get("autoincrement", False)
            })

        # Llave Primaria
        pk_constraint = insp.get_pk_constraint(table_name)
        pk_columns = pk_constraint.get("constrained_columns", [])

        # Llaves Foráneas
        foreign_keys_raw = insp.get_foreign_keys(table_name)
        foreign_keys = []
        for fk in foreign_keys_raw:
            foreign_keys.append({
                "constrained_columns": fk.get("constrained_columns", []),
                "referred_table": fk.get("referred_table"),
                "referred_columns": fk.get("referred_columns", [])
            })

        # Índices
        indexes_raw = insp.get_indexes(table_name)
        indexes = [
            {
                "name": idx.get("name"),
                "columns": idx.get("column_names", []),
                "unique": idx.get("unique", False)
            }
            for idx in indexes_raw
        ]

        return {
            "table_name": table_name,
            "primary_key": pk_columns,
            "columns": columns,
            "foreign_keys": foreign_keys,
            "indexes": indexes
        }

    @classmethod
    def get_full_relational_schema(cls, tables_subset: Optional[List[str]] = None) -> Dict[str, Any]:
        """Genera el esquema relacional completo con un mapa de relaciones explícito para JOINs."""
        insp = inspect(db_manager.engine)
        all_tables = insp.get_table_names()
        
        target_tables = [t for t in (tables_subset or all_tables) if t in all_tables]
        schema_map: Dict[str, Any] = {}
        relationships: List[Dict[str, str]] = []

        for table in target_tables:
            desc = cls.describe_table(table)
            schema_map[table] = desc

            for fk in desc["foreign_keys"]:
                referred = fk["referred_table"]
                for source_col, target_col in zip(fk["constrained_columns"], fk["referred_columns"]):
                    relationships.append({
                        "from": f"{table}.{source_col}",
                        "to": f"{referred}.{target_col}",
                        "relationship_type": f"Foreign Key: {table}.{source_col} -> {referred}.{target_col}"
                    })

        return {
            "dialect": db_manager.engine.dialect.name,
            "tables_analyzed": target_tables,
            "schema": schema_map,
            "join_map": relationships
        }
