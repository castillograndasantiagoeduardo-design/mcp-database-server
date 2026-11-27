"""Inicialización del servidor FastMCP con todas sus Tools y Resources registrados."""
from fastmcp import FastMCP
from src.config import settings
from src.mcp_server.tools.introspection import register_introspection_tools
from src.mcp_server.tools.queries import register_query_tools
from src.mcp_server.tools.mutations import register_mutation_tools
from src.mcp_server.resources.schema_res import register_schema_resources


def create_mcp_server() -> FastMCP:
    """Crea y configura el servidor FastMCP universal."""
    mcp = FastMCP(
        name=settings.MCP_SERVER_NAME,
        instructions=(
            "Servidor MCP Universal para Bases de Datos Relacionales con Introspección y "
            "Doble Confirmación de Mutaciones (Human-in-the-Loop). "
            "Permite consultar esquemas, ejecutar SELECTs seguros y preparar modificaciones "
            "de datos con tokens de confirmación obligatorios."
        )
    )

    # Registrar grupos de herramientas
    register_introspection_tools(mcp)
    register_query_tools(mcp)
    register_mutation_tools(mcp)
    
    # Registrar recursos MCP
    register_schema_resources(mcp)

    return mcp


# Instancia compartida
mcp_server = create_mcp_server()
