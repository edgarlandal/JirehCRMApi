# Arquitectura del backend

La API esta organizada como un monolito modular. Cada capacidad de negocio tiene su propio modulo, sus capas y sus rutas; los modulos comparten un solo despliegue y una base de datos.

## Modulos

```text
app/
  core/                         # configuracion, DB, seguridad, middleware y errores
  api/dependencies/             # composition root: integra adaptadores y casos de uso
  shared/
    crm/                        # paginacion, politicas y persistencia CRM compartidas
  modules/
    users/                      # usuarios, autenticacion y administracion
    customers/                  # clientes
    contacts/                   # contactos
    catalog/                    # catalogo de servicios
    interactions/               # interacciones
    appointments/               # citas
    tickets/                    # tickets
    ticket_comments/            # comentarios de tickets
  main.py                       # registro de routers
```

Cada modulo de negocio organiza `domain/`, `application/`, `infrastructure/` y `presentation/http/`. Por ejemplo:

```text
modules/tickets/
  domain/                       # estados y reglas del ticket
  application/                  # DTO y casos de uso
  infrastructure/persistence/   # modelo y repositorio SQLAlchemy
  presentation/http/             # rutas y contratos HTTP
```

`ticket_comments` es un modulo separado y depende del modulo `tickets` para validar el ticket relacionado. `shared/crm` solo contiene piezas usadas por mas de un modulo: consultas paginadas, contratos de almacenamiento, politicas de acceso/relaciones y el repositorio base.

## Direccion de dependencias

```mermaid
flowchart TD
    HTTP["Presentacion HTTP por modulo"] --> APP["Aplicacion del modulo"]
    INFRA["Infraestructura del modulo"] -. "implementa puertos" .-> APP
    SHARED["Shared: politicas y contratos CRM"] --> APP
    COMPOSE["api/dependencies"] --> HTTP
    COMPOSE --> APP
    COMPOSE --> INFRA
    INFRA --> DB[("PostgreSQL")]
```

`app/api/dependencies/` construye adaptadores y casos de uso. `app/main.py` monta los routers de cada modulo bajo `/api/v1`. Los repositorios implementan el almacenamiento y administran la sesion SQLAlchemy.

## Registro ORM y compatibilidad

`migrations/env.py` importa `app.models` como registro de compatibilidad para cargar todos los modelos de los modulos en `Base.metadata`. `app/models/user.py` mantiene el export de usuario consumido por autenticacion y relaciones ORM. `app/api/routes/users.py` conserva el router anterior para compatibilidad interna; la aplicacion monta los routers del modulo `users`.

El CRM mantiene algunos acoplamientos existentes entre reglas, errores HTTP y modelos ORM para preservar los contratos actuales. La estructura permite extraerlos por modulo en una siguiente refactorizacion sin volver a agrupar los recursos en `crm`.
