# Universal Relational Database MCP Server 🚀

Servidor universal compatible con el estándar **Model Context Protocol (MCP)** desarrollado en Python y propulsado por **SQLAlchemy 2.0**. Permite a modelos de lenguaje (LLMs) inspeccionar esquemas relacionales, entender relaciones de llaves foráneas para generar `JOINs`, realizar consultas de solo lectura (`SELECT`) y ejecutar mutaciones (`INSERT`, `UPDATE`, `DELETE`) bajo un **flujo estricto de doble confirmación humana (Human-in-the-Loop)**.

---

## Características Principales

1. **Agnóstico al Motor de Base de Datos:**
   - Soporte nativo para **SQLite**, **PostgreSQL**, **MySQL / MariaDB**, **Microsoft SQL Server**, **Oracle** y cualquier base de datos compatible con SQLAlchemy.
2. **Introspección Relacional Completa:**
   - Lista tablas y vistas.
   - Describe columnas, tipos de datos, nulabilidad, llaves primarias (PK), llaves foráneas (FK) e índices.
   - Genera mapas semánticos de unión (`join_map`) para que el LLM comprenda de inmediato cómo enlazar tablas relacionadas.
3. **Lectura Segura (`read_query`):**
   - Análisis sintáctico mediante AST (`sqlparse`) para rechazar sentencias no permitidas o inyecciones ocultas.
4. **Flujo de Mutación Seguro (Human-in-the-Loop):**
   - **NUNCA** ejecuta un `INSERT`, `UPDATE` o `DELETE` directamente en el primer llamado.
   - Genera un **token temporal criptográfico** (`confirmation_token`) con un tiempo de expiración (TTL de 5 min).
   - Previsualiza previamente los registros afectados (vía `SELECT` previo automático) para mostrarlos al usuario.
   - Bloquea estrictamente sentencias `UPDATE` y `DELETE` sin cláusula `WHERE` (a menos que se suministre explícitamente `allow_unfiltered_dangerously=True`).
   - Aplica `COMMIT` solo cuando el usuario confirma la acción invocando `confirm_mutation(token)`, o revierte automáticamente con `ROLLBACK` si ocurre un error.

---

## Estructura del Proyecto

```text
mcp-accesoDB/
│
├── .env.example                 # Ejemplos de cadenas de conexión
├── pyproject.toml               # Configuración de paquete Python
├── requirements.txt             # Dependencias del proyecto
├── README.md                    # Documentación y configuración
│
└── src/
    ├── config.py                # Ajustes y variables de entorno (Pydantic Settings)
    ├── db/
    │   ├── connection.py        # Pool y Engine de SQLAlchemy
    │   ├── inspector.py         # Introspección relacional y mapas de JOINs
    │   └── executor.py          # Ejecución de lecturas y transacciones atómicas
    ├── security/
    │   ├── validator.py         # Validador de seguridad de sentencias SQL
    │   └── pending_actions.py   # Almacén de mutaciones pendientes y tokens
    ├── mcp_server/
    │   ├── server.py            # Instancia principal de FastMCP
    │   ├── tools/               # Introspección, consultas y mutaciones
    │   └── resources/           # Recursos MCP (db://schema/...)
    └── main.py                  # Entrypoint del servidor MCP (modo stdio)
```

---

## Instalación y Configuración

### 1. Requisitos Previos
- Python 3.10 o superior instalado.

### 2. Crear un Entorno Virtual e Instalar Dependencias

```bash
# Crear entorno virtual
python -m venv venv

# Activar en Windows:
venv\Scripts\activate

# Activar en Linux/macOS:
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

*(Opcional: Si vas a usar Microsoft SQL Server en Windows, asegúrate de tener instalado el [ODBC Driver 17/18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server) e instala `pip install pyodbc`).*

### 3. Configurar la Cadena de Conexión (`.env`)

Copia el archivo `.env.example` a `.env`:

```bash
cp .env.example .env
```

Edita `.env` con la cadena de conexión a tu base de datos:

```ini
# --- Ejemplos según tu motor ---

# SQLite (Local):
DATABASE_URL=sqlite:///./universal_mcp_test.db

# PostgreSQL:
# DATABASE_URL=postgresql+psycopg2://postgres:tu_password@localhost:5432/mi_base_de_datos

# MySQL / MariaDB:
# DATABASE_URL=mysql+pymysql://root:tu_password@localhost:3306/mi_base_de_datos

# SQL Server:
# DATABASE_URL=mssql+pyodbc://sa:tu_password@localhost:1433/mi_base_de_datos?driver=ODBC+Driver+17+for+SQL+Server
```

---

## Catálogo de Herramientas MCP (`Tools`)

| Herramienta | Propósito | Entradas |
| :--- | :--- | :--- |
| `check_connection` | Valida el estado de la conexión a la base de datos y retorna metadatos del motor. | Ninguna |
| `list_tables` | Lista todas las tablas y vistas disponibles. | `include_views: bool = True` |
| `describe_table` | Detalla columnas, tipos, PK, FK e índices de una tabla. | `table_name: str` |
| `get_database_schema`| Mapa relacional completo con relaciones listas para `JOINs`. | `tables: Optional[list[str]] = None` |
| `read_query` | Ejecuta un `SELECT` seguro con validación de solo lectura y límite de registros. | `sql: str`, `limit: int = 100` |
| `prepare_insert` | Prepara una inserción y devuelve un token temporal de confirmación. | `table_name: str`, `data: dict` |
| `prepare_update` | Prepara una actualización, previsualiza las filas a alterar y devuelve un token. | `table_name: str`, `values: dict`, `where_clause: str`, `allow_unfiltered_dangerously: bool = False` |
| `prepare_delete` | Prepara una eliminación, previsualiza los registros a borrar y devuelve un token. | `table_name: str`, `where_clause: str`, `allow_unfiltered_dangerously: bool = False` |
| `confirm_mutation` | **Aplica definitivamente los cambios** con `COMMIT` usando el token válido. | `confirmation_token: str` |
| `cancel_mutation` | Descarta la acción pendiente asociada al token. | `confirmation_token: str` |

---

## Configuración en Clientes MCP (Antigravity, Claude Desktop, etc.)

Para una guía detallada y específica de uso con el asistente y agentes de **Antigravity**, consulta [README_ANTIGRAVITY.md](file:///c:/Users/USUARIO/OneDrive/Pictures/Desktop/mcp-accesoDB/README_ANTIGRAVITY.md).

Para conectar este servidor MCP a clientes como **Antigravity** o **Claude Desktop**, agrega la siguiente configuración a tu archivo de configuración de servidores MCP (`mcp_config.json` o `claude_desktop_config.json`):

### En Windows:
```json
{
  "mcpServers": {
    "universal-db": {
      "command": "c:\\Users\\USUARIO\\OneDrive\\Pictures\\Desktop\\mcp-accesoDB\\venv\\Scripts\\python.exe",
      "args": [
        "-m",
        "src.main"
      ],
      "cwd": "c:\\Users\\USUARIO\\OneDrive\\Pictures\\Desktop\\mcp-accesoDB",
      "env": {
        "DATABASE_URL": "sqlite:///./universal_mcp_test.db"
      }
    }
  }
}
```

### En Linux / macOS:
```json
{
  "mcpServers": {
    "universal-db": {
      "command": "/ruta/a/mcp-accesoDB/venv/bin/python",
      "args": [
        "-m",
        "src.main"
      ],
      "cwd": "/ruta/a/mcp-accesoDB",
      "env": {
        "DATABASE_URL": "postgresql+psycopg2://usuario:password@localhost:5432/mi_base_de_datos"
      }
    }
  }
}
```

---

## Prueba Rápida Local

Puedes inicializar una base de datos SQLite de prueba y verificar el servidor ejecutando:

```bash
python -m src.main
```

El servidor iniciará el protocolo MCP a través de `stdio` listo para recibir mensajes RPC.
