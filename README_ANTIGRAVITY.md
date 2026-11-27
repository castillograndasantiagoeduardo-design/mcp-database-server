# Guía de Conexión y Uso con Antigravity

Esta guía explica paso a paso cómo conectar y utilizar el **Universal Relational Database MCP Server** dentro del entorno de desarrollo y agentes de **Antigravity**.

---

## 1. Requisitos Previos

1. Tener clonado o ubicado el proyecto en tu máquina (ej. `c:\Users\USUARIO\OneDrive\Pictures\Desktop\mcp-accesoDB`).
2. Tener configurado el entorno virtual de Python con las dependencias instaladas:
   ```bash
   python -m venv venv
   # En Windows:
   venv\Scripts\activate
   # En Linux/macOS:
   source venv/bin/activate

   pip install -r requirements.txt
   ```
3. Configurar tu archivo `.env` con la cadena de conexión deseada (`DATABASE_URL`).

---

## 2. Configuración en Antigravity

Antigravity soporta servidores MCP directamente a través de su configuración de herramientas o plugins.

### Opción A: Configuración de Servidor MCP Global (`mcp_config.json` o Settings de Antigravity)

En el archivo de configuración de servidores MCP de Antigravity (o en la sección de configuración de extensiones/herramientas), añade el siguiente bloque dentro de `mcpServers`:

#### Configuración para Windows:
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

> **Tip:** Si utilizas PostgreSQL, MySQL o SQL Server, solo cambia el valor de `"DATABASE_URL"` en la sección `"env"` o déjalo apuntar a tu archivo `.env`.

#### Configuración para Linux / macOS:
```json
{
  "mcpServers": {
    "universal-db": {
      "command": "/ruta/absoluta/a/mcp-accesoDB/venv/bin/python",
      "args": [
        "-m",
        "src.main"
      ],
      "cwd": "/ruta/absoluta/a/mcp-accesoDB",
      "env": {
        "DATABASE_URL": "postgresql+psycopg2://usuario:password@localhost:5432/mi_base_de_datos"
      }
    }
  }
}
```

---

## 3. Cómo Interactuar con el Servidor en Antigravity

Una vez configurado y reiniciado el entorno de Antigravity, el agente tendrá acceso a las herramientas del servidor. Puedes interactuar en lenguaje natural en el chat de Antigravity:

### A. Introspección y Exploración del Esquema

- **Listar tablas:**
  > *"¿Qué tablas y vistas existen en la base de datos conectada?"*
  > -> Antigravity invocará `list_tables()`.

- **Ver detalle de una tabla:**
  > *"Muéstrame la estructura de la tabla 'usuarios' con sus columnas, tipos y llaves."*
  > -> Antigravity invocará `describe_table(table_name="usuarios")`.

- **Mapeo relacional para consultas complejas:**
  > *"Explícame cómo se relacionan las tablas 'pedidos', 'clientes' y 'productos' para hacer un reporte de ventas."*
  > -> Antigravity invocará `get_database_schema(tables=["pedidos", "clientes", "productos"])` y usará el `join_map` devuelto para estructurar los `JOINs` correctos.

---

### B. Consultas de Lectura (`SELECT`)

- **Ejecutar consultas directas:**
  > *"Consulta los 5 usuarios más recientes registrados este mes."*
  > -> Antigravity validará sintácticamente la sentencia y ejecutará `read_query(sql="SELECT * FROM usuarios ORDER BY fecha_registro DESC", limit=5)`.

---

### C. Mutaciones Seguras con Doble Confirmación (Human-in-the-Loop)

Gracias a la arquitectura de seguridad, **Antigravity nunca modificará ni borrará datos directamente**:

1. **Preparación de la acción:**
   > *"Actualiza el estado a 'inactivo' para el usuario con id 42."*
   > -> Antigravity invocará `prepare_update(table_name="usuarios", values={"estado": "inactivo"}, where_clause="id = 42")`.

2. **Revisión del Agente:**
   > El agente te mostrará:
   > - Los datos actuales del usuario id 42 (previsualización vía `SELECT` previo).
   > - Los valores que van a cambiar.
   > - Un token temporal de confirmación (ej. `mcp_tx_8Fk2...`).
   > - Te pedirá confirmación explícita: *"¿Deseas confirmar esta modificación?"*.

3. **Confirmación y Ejecución:**
   > Cuando respondas *"Sí, confirmo la actualización"* o *"Procede"*:
   > -> Antigravity invocará `confirm_mutation(confirmation_token="mcp_tx_8Fk2...")` y aplicará el `COMMIT` en la base de datos.

4. **Cancelación:**
   > Si respondes *"No, cancela la operación"*:
   > -> Antigravity invocará `cancel_mutation(...)` purgando el token de memoria sin tocar la base de datos.
