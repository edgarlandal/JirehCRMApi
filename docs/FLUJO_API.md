# Flujo y conexiones de Jireh CRM API

Diagramas basados en las rutas, servicios y modelos actuales del proyecto. Los bloques Mermaid se pueden visualizar en un visor Markdown compatible.

## 1. Recorrido de una petición al CRM

```mermaid
flowchart TD
    APP["Aplicación / Postman / Swagger"] -->|"Petición HTTP + token"| API["FastAPI: /api/v1"]
    API --> PRE["Rutas y dependencias<br/>Validar datos con schemas<br/>Comprobar token y usuario activo"]
    PRE --> SVC["modules/{customers,contacts,catalog,interactions,appointments,tickets,ticket_comments}/application/use_cases<br/>Reglas del negocio"]
    SVC --> REPO["modules/<modulo>/infrastructure/persistence<br/>Consultas y escrituras SQLAlchemy"]
    MODELS["infrastructure/persistence/models<br/>Tablas, campos y relaciones"] -.->|"Definen los registros"| REPO
    REPO <-->|"Sesión asíncrona / asyncpg"| DB[("PostgreSQL")]
    REPO -->|"Resultado"| SVC
    SVC --> OUT["Schema de respuesta<br/>JSON + código HTTP"]
    PRE -->|"Validación fallida"| ERR["Respuesta de error"]
    SVC -->|"Regla incumplida o recurso inaccesible"| ERR
    OUT --> APP
    ERR --> APP
```

Es un flujo conceptual: FastAPI resuelve las dependencias y la validación antes de ejecutar la función de la ruta. La autenticación también consulta el usuario en la base de datos mediante `UserRepository`. Los servicios consultan repositorios para comprobar permisos y relaciones antes de guardar.

Ejemplo: `POST /api/v1/tickets` recibe los datos, identifica al usuario, verifica su acceso al cliente y las asociaciones del ticket, guarda el registro y devuelve JSON con estado `201`.

`app/main.py` conecta las rutas. `presentation/http/dependencies.py` de cada módulo conecta cada ruta con su servicio, repositorio y sesión de base de datos. Los middleware añaden registros de peticiones, CORS y cabeceras de seguridad.

## 2. Inicio de sesión y uso del token

```mermaid
sequenceDiagram
    participant App as Aplicación
    participant Auth as /api/v1/auth/login
    participant S as LoginUseCase
    participant DB as PostgreSQL (vía repositorios)
    participant CRM as Ruta del CRM
    App->>Auth: Formulario: username (email) + password
    Auth->>S: Autenticar
    S->>DB: Buscar usuario
    DB-->>S: Usuario y hash de contraseña
    S->>S: Verificar contraseña y cuenta activa
    S->>DB: Actualizar último acceso y guardar hash del refresh token
    S-->>App: access_token + refresh_token (vía la ruta)
    App->>CRM: Petición con Authorization: Bearer access_token
    CRM->>CRM: Validar JWT mediante dependencias
    CRM->>DB: Consultar usuario y comprobar que esté activo
    CRM->>CRM: Ejecutar servicio: permisos y reglas
    CRM->>DB: Consultar o guardar mediante repositorios
    DB-->>CRM: Resultado
    CRM-->>App: Respuesta JSON
```

El diagrama muestra el caso exitoso. `/auth/refresh` permite renovar los tokens usando el refresh token y rota ese token. `/auth/logout` revoca el refresh token enviado; no invalida inmediatamente el access token ya emitido.

`POST /users/me/password` guarda la contraseña nueva, revoca todas las sesiones y crea otra en una sola transacción. Login, renovación y cambio de contraseña bloquean primero al usuario y después sus sesiones: así no se interbloquean ni sobrevive una sesión abierta con la contraseña anterior.

Cada access token lleva una huella de la contraseña vigente (`pwd`, un HMAC calculado con la clave del servidor). Al leer al usuario en cada petición se compara con la actual; si la contraseña cambió, responde 401.

## 3. Conexiones entre tablas

Cada cliente agrupa contactos, interacciones, citas y tickets. Los comentarios pertenecen a un ticket. Los usuarios son empleados que crean registros, reciben asignaciones y escriben comentarios.

```mermaid
erDiagram
    USERS ||--o{ CUSTOMERS : "crea"
    USERS o|--o{ CUSTOMERS : "responsable opcional"
    CUSTOMERS ||--o{ CONTACTS : "tiene"
    CUSTOMERS ||--o{ INTERACTIONS : "tiene"
    CUSTOMERS ||--o{ APPOINTMENTS : "tiene"
    CUSTOMERS ||--o{ TICKETS : "tiene"
    CONTACTS o|--o{ INTERACTIONS : "contacto opcional"
    CONTACTS o|--o{ APPOINTMENTS : "contacto opcional"
    CONTACTS o|--o{ TICKETS : "contacto opcional"
    SERVICES o|--o{ TICKETS : "servicio opcional"
    TICKETS ||--o{ TICKET_COMMENTS : "contiene"
    USERS ||--o{ INTERACTIONS : "crea"
    USERS ||--o{ APPOINTMENTS : "crea"
    USERS ||--o{ APPOINTMENTS : "responsable"
    USERS ||--o{ TICKETS : "crea"
    USERS o|--o{ TICKETS : "responsable opcional"
    USERS ||--o{ TICKET_COMMENTS : "autor"
    USERS ||--o{ REFRESH_TOKEN : "sesiones por email"
```

Lectura: `||` significa exactamente uno; `o|`, cero o uno; `o{`, cero o muchos. Por ejemplo, cada ticket pertenece a un cliente y un cliente puede tener muchos tickets. Las dos conexiones de usuarios con clientes, citas o tickets representan campos diferentes: creador y responsable.

- `ADMIN`: gestiona todos los clientes y sus recursos.
- `USER`: accede a los clientes que tiene asignados y a sus recursos. Asignarle solo un ticket o cita no le concede acceso al cliente.
- El catálogo de servicios es consultable por todos los usuarios activos; su administración requiere `ADMIN`.
- El contacto seleccionado para una interacción, cita o ticket debe pertenecer al mismo cliente.
- `CRMRecord` aporta `id`, `created_at` y `updated_at` a los siete modelos del CRM; es una clase compartida, no una tabla adicional.

## Archivos para seguir el ejemplo del ticket

| Responsabilidad | Archivo |
| --- | --- |
| Recibir la petición | [app/modules/tickets/presentation/http/routes/tickets.py](../app/modules/tickets/presentation/http/routes/tickets.py) |
| Validar entrada y definir respuesta | [app/modules/tickets/presentation/http/schemas/ticket.py](../app/modules/tickets/presentation/http/schemas/ticket.py) |
| Aplicar reglas | [app/modules/tickets/application/use_cases/create_ticket.py](../app/modules/tickets/application/use_cases/create_ticket.py) y [app/shared/crm/application/use_cases/crm_relations.py](../app/shared/crm/application/use_cases/crm_relations.py) |
| Consultar y guardar | [app/modules/tickets/infrastructure/persistence/repositories/sqlalchemy_ticket_repository.py](../app/modules/tickets/infrastructure/persistence/repositories/sqlalchemy_ticket_repository.py) y [app/shared/crm/infrastructure/persistence/repositories/crm_repository.py](../app/shared/crm/infrastructure/persistence/repositories/crm_repository.py) |
| Definir la tabla | [app/modules/tickets/infrastructure/persistence/models/ticket.py](../app/modules/tickets/infrastructure/persistence/models/ticket.py) |
| Abrir la sesión de base de datos | [app/core/database.py](../app/core/database.py) |
