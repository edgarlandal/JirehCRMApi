# Arquitectura actual — Jireh CRM API

La solución es un **monolito modular**: una API FastAPI expone autenticación, usuarios y operaciones CRM bajo `/api/v1`. Los módulos comparten proceso, configuración y base PostgreSQL; no son microservicios ni tienen despliegues separados.

## Diagrama de despliegue y componentes

```mermaid
flowchart LR
    CLIENT["Cliente web / consumidor HTTP"]
    subgraph PROD["Despliegue productivo — Docker Compose"]
        NGINX["Nginx<br/>TLS y proxy inverso"]
        subgraph API["Jireh CRM API — FastAPI / Uvicorn"]
            MW["CORS · proxy headers<br/>cabeceras de seguridad<br/>correlation ID · logging<br/>manejo de errores · rate limit"]
            ROUTES["Routers /api/v1<br/>health · auth · admin · users<br/>customers · contacts · services<br/>interactions · appointments<br/>tickets · ticket-comments"]
            AUTH["Autenticación y autorización<br/>OAuth2 password · JWT<br/>roles ADMIN / USER<br/>alcance por cliente"]
            APP["Aplicación<br/>casos de uso y servicios<br/>validación de reglas CRM"]
            REPOS["Adaptadores de persistencia<br/>repositorios SQLAlchemy async"]
            MW --> ROUTES --> AUTH --> APP --> REPOS
        end
        PG[("PostgreSQL 16<br/>users · refresh_token<br/>customers · contacts · services<br/>interactions · appointments<br/>tickets · ticket_comments")]
        REDIS[("Redis 7<br/>almacenamiento de límites")]
        MIGRATE["Alembic<br/>migraciones de esquema"]
        NGINX -->|HTTP interno :8000| MW
        REPOS -->|AsyncSession / asyncpg| PG
        AUTH -->|consulta y rotación de refresh tokens| PG
        ROUTES -. "SlowAPI si REDIS_URL está configurado" .-> REDIS
        MIGRATE -->|aplica migraciones| PG
    end
    CLIENT -->|HTTPS :443 / HTTP :80| NGINX
```

En desarrollo, `docker-compose.yml` publica la API en `:8000` y no incluye Nginx; PostgreSQL y Redis permanecen en la red interna, aunque PostgreSQL publica `:5433` para herramientas locales. En producción, `docker-compose.prod.yml` añade Nginx en `:80` y `:443`, con volúmenes para configuración y certificados. La API también se puede ejecutar directamente con Uvicorn. Sin `REDIS_URL`, SlowAPI usa almacenamiento en memoria.

## Diagrama de módulos y persistencia

```mermaid
flowchart TB
    subgraph HTTP["Presentación HTTP — app/main.py monta los routers"]
        AUTHROUTE["auth"]
        U["users / admin"]
        C["customers"]
        CO["contacts"]
        S["catalog / services"]
        I["interactions"]
        A["appointments"]
        T["tickets"]
        TC["ticket-comments"]
        H["health · health/ready"]
    end
    DEP["modules/*/presentation/http/dependencies.py<br/>ensambla servicios y repositorios<br/>comparte AsyncSession por request"]
    subgraph MODULES["Módulos de negocio — presentación / aplicación / infraestructura"]
        AUTHAPP["Auth<br/>registro, login, refresh,<br/>tokens e identidad"]
        USERAPP["Users<br/>accounts, profile, admin"]
        CRMAPP["CRM<br/>servicios de clientes, contactos,<br/>catálogo, interacciones, citas,<br/>tickets y comentarios"]
        SHARED["shared/crm<br/>paginación, consultas, contratos<br/>de almacenamiento y políticas<br/>de acceso / relaciones"]
    end
    subgraph ADAPTERS["Repositorios SQLAlchemy asíncronos"]
        UR["UserRepository"]
        AR["RefreshTokenRepository"]
        CR["Customer · Contact · Service<br/>Interaction · Appointment<br/>Ticket · TicketComment"]
    end
    DB[("PostgreSQL")]
    HTTP --> DEP
    DEP --> AUTHAPP
    DEP --> USERAPP
    DEP --> CRMAPP
    CRMAPP --> SHARED
    AUTHAPP --> UR
    AUTHAPP --> AR
    USERAPP --> UR
    CRMAPP --> CR
    UR --> DB
    AR --> DB
    CR --> DB
    H --> DB
```

Cada módulo tiene, según su implementación, esquemas y rutas HTTP, lógica de aplicación y adaptadores de persistencia. El archivo `presentation/http/dependencies.py` de cada módulo construye sus servicios y repositorios con dependencias FastAPI. La sesión se obtiene de `get_async_db`; los repositorios realizan las escrituras y gestionan commit/rollback. La autenticación valida el access token y el usuario activo; los endpoints protegidos aplican rol y reglas de acceso de CRM.

## Capacidades expuestas

Todas las rutas de negocio están bajo `/api/v1`. La documentación interactiva se sirve en `/docs`, `/redoc` y `/openapi.json`.

| Área | Capacidades actuales |
| --- | --- |
| Health | `GET /health` y `GET /health/ready` (este último comprueba conexión a la base de datos). |
| Auth | Login, logout, refresh de tokens y registro según las reglas configuradas. |
| Usuarios | Alta, consulta y edición del perfil propio; baja propia para rol USER. |
| Administración | Gestión de usuarios con autorización ADMIN. |
| Clientes | Crear, listar con filtros/paginación, consultar, actualizar y archivar/reactivar. |
| Contactos | Crear, listar, consultar, actualizar y desactivar/reactivar. |
| Catálogo | Consultar servicios; administración de servicios restringida a ADMIN; activar/desactivar. |
| Interacciones | Crear, listar, consultar y actualizar historial ligado al cliente. |
| Citas | Crear, listar, consultar y actualizar citas. |
| Tickets | Crear, listar, consultar y actualizar tickets y su estado. |
| Comentarios | Crear, listar, consultar y actualizar comentarios ligados a tickets. |

Los siete recursos CRM ofrecen `POST`, `GET` de colección, `GET /{id}` y `PATCH /{id}`; algunas áreas incluyen acciones adicionales de archivo/desactivación. Las operaciones CRM requieren un usuario activo. ADMIN puede gestionar todo el CRM; USER queda limitado a clientes asignados y su historial. El catálogo es visible para usuarios activos y solo ADMIN lo administra. Consulte [CRM.md](CRM.md) para rutas completas, filtros, permisos y reglas de negocio.

## Relaciones principales de datos

```mermaid
erDiagram
    USER ||--o{ CUSTOMER : "crea"
    USER o|--o{ CUSTOMER : "responsable"
    USER ||--o{ INTERACTION : "crea"
    USER ||--o{ APPOINTMENT : "crea"
    USER o|--o{ APPOINTMENT : "asignado"
    USER ||--o{ TICKET : "crea"
    USER o|--o{ TICKET : "asignado"
    USER ||--o{ TICKET_COMMENT : "autor"
    USER ||--o{ REFRESH_TOKEN : "por email"
    CUSTOMER ||--o{ CONTACT : "tiene"
    CUSTOMER ||--o{ INTERACTION : "registra"
    CUSTOMER ||--o{ APPOINTMENT : "tiene"
    CUSTOMER ||--o{ TICKET : "origina"
    CONTACT o|--o{ INTERACTION : "referencia"
    CONTACT o|--o{ APPOINTMENT : "referencia"
    CONTACT o|--o{ TICKET : "referencia"
    SERVICE o|--o{ TICKET : "clasifica"
    TICKET ||--o{ TICKET_COMMENT : "contiene"
```

La base se actualiza con Alembic: revisión inicial para `users` y `refresh_token`, seguida por la revisión CRM para sus siete tablas y enums. Las relaciones del CRM preservan historial; el borrado de registros referenciados está restringido y los recursos se archivan o desactivan cuando corresponde.

## Referencias de implementación

- Registro de aplicación y routers: `app/main.py`.
- Composición de servicios y repositorios: `app/modules/*/presentation/http/dependencies.py` y `app/shared/crm/presentation/http/dependencies.py`.
- Configuración de sesión y motor: `app/core/database.py` y `app/core/config.py`.
- Auth module: `app/modules/auth/`; account management: `app/modules/users/`.
- Dependencias de identidad y roles: `app/modules/auth/presentation/http/dependencies.py`.
- Modelos y repositorios por recurso: `app/modules/*/infrastructure/persistence/`.
- Servicios del CRM compartidos: `app/shared/crm/`.
- Despliegue: `docker-compose.yml`, `docker-compose.prod.yml` y `nginx/nginx.conf`.
- Cambios de esquema: `migrations/versions/`.

## Flujo de una petición

```mermaid
sequenceDiagram
    autonumber
    actor Client as Cliente HTTP
    participant Proxy as Nginx (producción)
    participant ASGI as FastAPI / middleware
    participant Route as Router y esquema Pydantic
    participant Auth as Dependencia de autenticación
    participant Service as Servicio / caso de uso
    participant Repo as Repositorio SQLAlchemy
    participant DB as PostgreSQL

    Client->>Proxy: HTTPS request
    Proxy->>ASGI: HTTP hacia :8000
    ASGI->>ASGI: correlation ID, logging, headers, CORS
    ASGI->>Route: despacho bajo /api/v1
    Route->>Route: valida path, query y body
    opt Endpoint protegido
        Route->>Auth: resuelve usuario/token
        Auth->>Repo: busca usuario activo
        Repo->>DB: SELECT users
        DB-->>Repo: usuario
        Repo-->>Auth: entidad User
        Auth-->>Route: actor autorizado
    end
    Route->>Service: invoca operación con datos y actor
    Service->>Service: reglas, rol, alcance y asociaciones
    Service->>Repo: consulta o mutación
    Repo->>DB: SELECT / INSERT / UPDATE + commit
    DB-->>Repo: fila persistida
    Repo-->>Service: modelo ORM
    Service-->>Route: resultado / DTO
    Route-->>Client: JSON + status + X-Request-ID
```

El diagrama muestra el flujo común; los endpoints públicos de health y registro no recorren la misma autenticación. La validación de entrada y la conversión de errores se resuelven en FastAPI/Pydantic y los handlers globales. El limitador SlowAPI aplica límites en login, refresh y registro; el límite general está configurado pero no se aplica porque falta `SlowAPIMiddleware`; el backend del limitador es Redis si la configuración lo indica.

## Límites actuales y observaciones

Esta sección describe el código que existe para orientar mejoras; no implica que cada punto sea un defecto operativo.

- `app/main.py` registra explícitamente los routers. Cada módulo compone sus repositorios y servicios en `presentation/http/dependencies.py`.
- Los módulos CRM tienen rutas, esquemas, servicios/casos de uso y repositorios. En varios recursos, las carpetas `domain/` contienen principalmente paquetes vacíos o enums; las reglas de negocio están sobre todo en servicios de aplicación y modelos SQLAlchemy.
- Parte de la capa de aplicación conoce detalles de transporte: varios servicios levantan `HTTPException`. Los servicios de usuarios y autenticación también importan modelos de persistencia `User`/`UserRole`.
- La lógica compartida en `shared/crm` evita duplicar alcance, relaciones, paginación y CRUD. `CRMRelations` valida enlaces entre recursos; por ejemplo, comentarios depende de `TicketService` para validar acceso al ticket.
- Los repositorios gestionan `commit`, `refresh` y `rollback` en cada mutación. Esto mantiene cada escritura como transacción local y no ofrece atomicidad entre varias escrituras independientes.
- El módulo `users` conserva un servicio y un repositorio legacy junto a los casos de uso nuevos; véase [ESTADO_ACTUAL.md](ESTADO_ACTUAL.md#deuda-de-la-migración).
- PostgreSQL es el almacenamiento de negocio y tokens de refresh. Redis se usa para rate limiting, no como caché CRM ni como fuente de datos. No se observa cola de tareas o bus de eventos.
- El despliegue actual es una sola aplicación API y una sola base PostgreSQL. Uvicorn arranca con cuatro workers en el entrypoint de contenedor. Nginx solo aparece en la composición de producción.

## Propuesta de mejora

> **Nota (31-12-2026):** esta propuesta se redactó antes de terminar parte de la migración. `app/api/dependencies/` y `app/api/routes/users.py` ya no existen: cada módulo tiene su `presentation/http/dependencies.py`. Las menciones a esos archivos son históricas. Estado vigente en [ESTADO_ACTUAL.md](ESTADO_ACTUAL.md).

La recomendación es conservar el monolito modular y fortalecer sus límites antes de considerar separar servicios. Así se mantienen transacciones y despliegue sencillos mientras crecen las reglas de CRM.

### Arquitectura objetivo

```mermaid
flowchart LR
    WEB["Cliente web / integraciones"] --> EDGE["Nginx / TLS"]
    EDGE --> API["FastAPI<br/>routers delgados · validación HTTP"]
    API --> DI["Composición por módulo<br/>dependencias y autorización"]
    DI --> UC["Aplicación<br/>casos de uso y DTO propios"]
    UC --> PORTS["Puertos de aplicación<br/>repositorios · unidad de trabajo"]
    PORTS -. "implementados por" .-> ADAPT["Adaptadores SQLAlchemy"]
    ADAPT --> DB[("PostgreSQL")]
    API --> LIMIT["Rate limiter"]
    LIMIT --> REDIS[("Redis")]
    UC -. "eventos internos solo si hay consumidores" .-> OUTBOX["Outbox transaccional (etapa futura)"]
    OUTBOX -. "publicación asíncrona futura" .-> WORKER["Worker (si aparece trabajo diferido)"]
```

La unidad de trabajo, el outbox y el worker son opciones de destino sujetas a necesidad; no forman parte del sistema actual. No se propone añadirlos antes de que exista una operación que requiera atomicidad entre escrituras o trabajo fuera del request.

### Plan por etapas

| Etapa | Cambio propuesto | Beneficio y criterio de cierre |
| --- | --- | --- |
| 1. Claridad del composition root | Mover los `get_*_service` y el cableado por recurso a módulos/dependencias cercanos a cada módulo; dejar en el root solo el registro de routers y servicios transversales. Retirar o marcar inequívocamente las rutas legacy no montadas. | El registro muestra una sola API de usuarios y añadir un recurso no obliga a editar un archivo central de servicios. |
| 2. Contratos entre capas | Hacer que la aplicación devuelva DTO/resultados y excepciones de aplicación propias; traducirlos a HTTP en presentation/handlers. Tipar puertos para usuarios y relaciones en lugar de importar modelos ORM en reglas. | La capa application puede probarse sin FastAPI ni SQLAlchemy y el contrato HTTP queda en presentation. |
| 3. Dominio de negocio explícito | Extraer a `domain/` las reglas que tengan invariantes estables (por ejemplo, transiciones de ticket, estados de cita y asignación/alcance). Mantener esquemas Pydantic para entrada/salida HTTP y modelos ORM para persistencia; mapearlos en bordes claros. | Las reglas críticas tienen pruebas unitarias independientes y no se duplican entre rutas y repositorios. No crear entidades de dominio ceremoniales para CRUD sin reglas. |
| 4. Transacciones explícitas | Definir política de transacción por caso de uso. Para operaciones compuestas, introducir una unidad de trabajo que agrupe repositorios sobre la misma sesión; preservar transacciones simples para operaciones de una sola escritura. | Casos que hacen varias escrituras pueden confirmar o revertir atómicamente; límites de transacción documentados. |
| 5. Operación y observabilidad | Unificar respuestas y logging de errores (evitar salida directa de detalles de SQL/traceback en producción), añadir métricas de latencia/error y seguimiento de salud de Redis. Mantener IDs de correlación sin registrar secretos ni tokens. | Logs estructurados y métricas permiten encontrar latencia, errores y saturación sin exponer credenciales o datos sensibles. |
| 6. Escala según carga | Medir consultas lentas, índices, pool y límites de workers; optimizar SQL/paginación a partir de métricas. Añadir worker/outbox solo si se incorporan notificaciones, importaciones u otros procesos diferidos. | Decisiones de infraestructura responden a métricas o requisitos de producto, no a complejidad anticipada. |

### Prioridad sugerida

Empezaría por las etapas 1 y 2: reducen el acoplamiento visible sin cambiar el esquema de datos ni el despliegue. Después extraería invariantes de dominio concretas (en particular, ciclo de vida de tickets) y definiría transacciones compuestas solo donde un caso de uso las necesite. Mantendría PostgreSQL como fuente única y la API como monolito hasta que métricas, aislamiento de carga o necesidades de despliegue demuestren una razón concreta para separar módulos.

La propuesta es una guía de evolución, no una afirmación de que estos cambios ya estén implementados. Cada etapa debe conservar los endpoints actuales y validar compatibilidad de contrato antes de desplegarse.

## Propuesta específica para `app/core/`

`core` debe contener capacidades técnicas transversales que pueden ser utilizadas por varios módulos, sin conocer reglas ni modelos de negocio. Hoy reúne configuración, persistencia, seguridad, manejo HTTP de errores, middleware, logging, rate limiting y utilidades; algunas piezas (`persistence_errors.py`, `datetime_utils.py` y parte de `security.py`) tienen consumidores o semántica más cercanos a módulos concretos.

### Estructura objetivo sugerida

```text
app/
  core/
    config.py                    # Settings y lectura de entorno
    database.py                  # Base, engine, session factory y dependencia
    observability/
      logging.py                 # configuración Loguru
      middleware.py              # correlation ID y logging de requests
    http/
      errors.py                  # handlers y traducción de errores a HTTP
      middleware.py              # CORS, security headers y proxy headers
    rate_limit.py                # limiter técnico SlowAPI/Redis
    clock.py                     # helpers de tiempo realmente compartidos
  modules/
    users/
      infrastructure/
        security/                 # hashing y codec de tokens
    ...
```

La estructura es intencionalmente pequeña: no conviene crear un paquete por archivo si no mejora la navegación. `app/main.py` puede seguir como factory/composition root en esta fase; si crece, una etapa posterior puede llevar creación/registro de la aplicación a `app/bootstrap/`.

### Mapeo de archivos existentes

| Archivo actual | Ubicación / responsabilidad propuesta | Motivo |
| --- | --- | --- |
| `config.py` | Se queda en `core/config.py`. | Configuración global compartida por aplicación y adaptadores. |
| `database.py` | Se queda en `core/database.py` a corto plazo. | Expone `Base`, engine, sesiones y dependencia de infraestructura. Evitar que los módulos creen engines propios. |
| `logging_config.py` | `core/observability/logging.py`. | Configura observabilidad; no contiene reglas del negocio. |
| `middleware.py` | Separar middleware de observabilidad (`correlation ID`, request logging) y middleware HTTP (`security headers`). CORS/proxy continúan configurados en `main.py` o bootstrap. | Son responsabilidades y ciclos de cambio distintos. |
| `error_handlers.py` | `core/http/errors.py` o `presentation/http/errors.py`. | Es el borde de conversión a respuestas HTTP, no la capa de dominio. |
| `exceptions.py` | Mantener solo errores técnicos compartidos en core. Errores de aplicación/dominio deben definirse junto al módulo que los origina. | Evita que un paquete global se convierta en catálogo de excepciones del negocio. |
| `rate_limit.py` | Se queda en core o pasa a `presentation/http/rate_limit.py`. | Es una política transversal HTTP con backend intercambiable, no lógica CRM. |
| `security.py` | JWT is implemented in `modules/auth/infrastructure/security/tokens.py`; Argon2 hashing is in `modules/users/infrastructure/services/`. `core/security.py` remains a compatibility facade. | Each owning module manages its identity security. |
| `persistence_errors.py` | `shared/persistence/errors.py` o adaptador/repositorio compartido. | Traduce errores del motor SQL; la capa de aplicación no debería depender de SQLAlchemy ni de códigos SQLSTATE. |
| `datetime_utils.py` | Mover a appointments si solo normaliza fechas de citas; conservar una utilidad neutral compartida si tiene varios consumidores. | El criterio es uso real y semántica, no el tipo técnico `datetime`. |

### Reglas de dependencia para `core`

```mermaid
flowchart LR
    BOOT["main / bootstrap"] --> CORE["core técnico"]
    BOOT --> MODULES["módulos de negocio"]
    MODULES --> CORE
    MODULES --> SHARED["shared técnico con consumidores múltiples"]
    SHARED --> CORE
    CORE -. "no debe importar" .-> MODULES
    CORE -. "no debe contener reglas de" .-> CRM["CRM / usuarios / tickets"]
```

- `core` puede depender de librerías y configuración, pero no de `modules/` ni `shared/crm/`.
- Un módulo puede usar configuración, sesión, logging y adaptadores técnicos de `core`; no debe usar `core` para esconder un servicio de negocio.
- Los contratos de negocio y sus errores permanecen en el módulo dueño. Una política solo pasa a `shared/` cuando hay consumidores reales múltiples.
- Mantener `database.py` como único punto de creación de engine/session evita pools divergentes. Los repositorios reciben `AsyncSession`; core no conoce repositorios de recursos.
- Los handlers HTTP convierten errores hacia afuera. El tratamiento técnico de errores de persistencia debe vivir junto al adaptador, y los servicios deberían expresar un error de aplicación estable.

### Secuencia segura de refactorización

1. Hacer inventario de importadores y fijar contratos actuales (status codes, mensajes públicos y formato de respuesta).
2. Mover logging/middleware y handler a subpaquetes mediante módulos puente o reexports temporales; actualizar imports sin modificar comportamiento.
3. Identity security is now split: JWT lives in `auth` and password hashing in `users`; remove the `core/security.py` facade after old imports are gone.
4. Desacoplar errores de persistencia: repositorios/adaptadores convierten errores SQLAlchemy a errores propios; presentación mapea errores de aplicación a HTTP.
5. Mover `datetime_utils.py` según uso y borrar utilidades duplicadas después de verificar todos los importadores.
6. Añadir una regla de revisión/lint de dependencias: `core` no importa `modules`, y `domain/application` no importan FastAPI ni SQLAlchemy.

El primer resultado esperado es una carpeta `core` más predecible, no una reescritura. Se recomienda hacer cada movimiento en cambios pequeños y conservar rutas, formato de error y comportamiento de autenticación. No es necesario introducir un framework de inyección, microservicios ni un paquete genérico `common`.

## Propuesta para `app/api/` y los schemas

> La nota de [Propuesta de mejora](#propuesta-de-mejora) también aplica aquí.

La organización actual está parcialmente modularizada: las rutas activas de negocio viven en `modules/*/presentation/http/routes/`, pero composición y dependencias comunes están centralizadas en `app/api/dependencies/`; health vive en `app/api/routes/healthy.py`; y existe `app/api/routes/users.py`, que no se monta desde `main.py`. Además, los archivos `presentation/http/schemas/` de CRM reexportan DTOs que actualmente se definen bajo `application/`. La paginación genérica vive en `app/schemas/pagination.py` y se importa desde rutas y desde aplicación.

### Cómo lo dejaría

```text
app/
  main.py                         # crea FastAPI; delega el registro
  bootstrap/
    api.py                        # construye router /api/v1
  shared/
    http/
      pagination.py               # parámetros y respuesta de paginación HTTP
  modules/
    auth/
      presentation/http/
        routes/                   # login, logout, refresh, registration
        schemas/                  # token and auth request/response contracts
        dependencies.py           # access token and role dependencies
    users/
      presentation/http/
        routes/                   # users, admin
        schemas/                  # requests y responses HTTP de usuarios
        dependencies.py           # dependencias HTTP del módulo
      application/
        commands/queries/         # entradas de casos de uso, sin Request/Response HTTP
        results/                  # resultados internos si hacen falta
    customers/
      presentation/http/
        routes/
        schemas/                  # CustomerCreateRequest, CustomerResponse, etc.
        dependencies.py
      application/
        commands/queries/
        results/
  api/
    routes/health.py              # health/readiness de la aplicación
    dependencies/authentication.py # actor actual/roles compartidos por HTTP
```

`bootstrap/api.py` solo compone routers. `app/api/` se conserva para health y entradas HTTP transversales de compatibilidad; el modulo `auth` es dueno de login, tokens y dependencias de identidad. Las dependencias especificas de un recurso, como construir `CustomerService`, quedan junto al modulo; la sesion compartida permanece en el composition root. Si mover dependencias crea imports circulares, se puede mantener temporalmente el composition root central hasta que cada modulo exponga un proveedor estable.

### Separación propuesta de modelos

| Tipo | Ubicación sugerida | Ejemplo / uso |
| --- | --- | --- |
| Request y response HTTP | `modules/<módulo>/presentation/http/schemas/` | `CustomerCreateRequest`, `CustomerPatchRequest`, `CustomerResponse`; definen validación, nombres y formato público de la API. |
| Query string HTTP | `presentation/http/schemas/` del módulo y tipos genéricos de HTTP compartidos | `CustomerFilters` parsea query params; `PaginationParams` define `limit` y `offset`. |
| Comando/consulta de aplicación | `modules/<módulo>/application/` | Datos explícitos que recibe un caso de uso. No dependen de FastAPI, `Request`, `Response` ni `Depends`. |
| Resultado de aplicación | `modules/<módulo>/application/` | Datos de salida internos; el router los transforma en response HTTP. Evitar retornar modelos ORM como contrato entre capas. |
| Entidad/valor de dominio | `modules/<módulo>/domain/` | Solo invariantes y tipos del negocio que realmente existan; no duplicar Pydantic HTTP ni crear modelos por ceremonia. |
| Modelo ORM | `modules/<módulo>/infrastructure/persistence/models/` | Persistencia SQLAlchemy; no se publica directamente en OpenAPI. |

En concreto, dejaría `CustomerCreateRequest` y `CustomerResponse` en `customers/presentation/http/schemas`, aunque hoy sus definiciones estén en `application/dto/customer.py` y el archivo de schema solo las reexporte. Movería gradualmente `CRMInput`, `CRMPatch`, `CRMResponse` y los modelos Pydantic por recurso desde `shared/crm/application/dto` a los schemas HTTP de cada módulo. `shared/crm` puede conservar políticas, contratos de repositorio y lógica común de CRM, pero no debería ser dueño del contrato HTTP público.

La paginación requiere una separación puntual: `limit`/`offset` son parámetros HTTP, mientras el resultado paginado del caso de uso puede ser un `PageResult(items, total, limit, offset)` interno. La capa HTTP lo convierte en `PaginatedResponse[ResourceResponse]`. Así `application/queries.py` deja de heredar de un modelo destinado a parsear query strings y `CRMService` deja de construir respuestas HTTP parametrizadas. Hay que conservar exactamente el JSON actual (`items`, `total`, `limit`, `offset`) durante la transición.

### Decisiones concretas sobre `app/api/`

- Mantendría el prefijo/versionado `/api/v1` en el router de bootstrap y los routers de recursos en su módulo.
- Mantendría health como endpoint de plataforma (`app/api/routes/health.py`); comprueba la disponibilidad del servicio y de dependencias, no es una entidad de negocio.
- Eliminaría la ambigüedad del router legacy de usuarios: confirmar que no está montado, retirar `app/api/routes/users.py` cuando no tenga consumidores, y dejar auth bajo `modules/auth/` y admin/perfil bajo `modules/users/presentation/http/routes/`.
- Reducir `app/api/dependencies/services.py` moviendo proveedores de servicios junto a su modulo. Auth mantiene sus dependencias de identidad en `modules/auth`; `get_async_db` permanece como infraestructura compartida.
- Usaría nombres consistentes `CreateRequest`, `UpdateRequest`/`PatchRequest`, `Response`, `Filters`; corregiría `UserReponse` al hacer una migración compatible, porque puede haber imports internos y referencias de tests.

### Orden de cambio recomendado

1. Consolidar el router legacy de usuarios y renombrar health sin cambiar rutas públicas.
2. Mover proveedores de servicios a dependencias por módulo; mantener reexports temporales en `app/api/dependencies` mientras se actualizan imports.
3. Convertir los schemas CRM reexportados en definiciones reales de `presentation/http/schemas`; separar nombres request/response sin cambiar OpenAPI.
4. Introducir `PageResult` de aplicación y `PaginatedResponse` HTTP, manteniendo el JSON y los filtros actuales.
5. Añadir una verificación de capas que impida importar schemas HTTP desde `application/` y modelos ORM desde `presentation/` salvo en mappers deliberados.

No trasladaría toda `app/api` a `core`: `api` representa el borde HTTP, mientras `core` representa soporte técnico transversal. Tampoco eliminaría schemas compartidos a la fuerza; compartiría paginación y convenciones HTTP, pero cada módulo sería dueño del contrato de sus recursos.
