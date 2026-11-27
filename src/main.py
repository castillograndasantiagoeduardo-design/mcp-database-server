"""Punto de entrada principal para el servidor MCP Universal."""
import sys
import logging
from src.mcp_server.server import mcp_server

# Configurar logging hacia stderr para no corromper la comunicación por stdio del protocolo MCP
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s [%(name)s]: %(message)s",
    stream=sys.stderr
)

logger = logging.getLogger("universal-db-mcp")


def main():
    """Ejecuta el servidor MCP sobre transporte stdio estándar."""
    logger.info("Iniciando Universal Database MCP Server en modo stdio...")
    mcp_server.run(transport="stdio")


if __name__ == "__main__":
    main()
