# Estado actual del proyecto

Actualizado el 31 de diciembre de 2026, tras el paso 2.3 del [plan de trabajo](PLAN_DE_TRABAJO.md). Para el diseño consulte [ARQUITECTURA.md](ARQUITECTURA.md); para las reglas de negocio, [CRM.md](CRM.md).

## Resumen

- La API está completa para su alcance actual: autenticación, usuarios, administración y siete recursos CRM (27 rutas, 46 operaciones). `docs/openapi.json` coincide con el código.
- La migración a módulos está casi terminada. Queda código legacy de usuarios y la capa de aplicación del CRM sigue acoplada a FastAPI y SQLAlchemy.
- **La suite está en verde: 269 pruebas pasan.**
- **No está lista para producción.** Hay dos defectos graves reproducidos (borrado de usuarios y límite de login evadible), y Nginx tiene un dominio de ejemplo.

## Estado por módulo

| Módulo | Funcionalidad | Arquitectura |
| --- | --- | --- |
| `auth` | Login, logout, refresh con rotación, registro | Módulo propio; el caso de uso lanza `HTTPException` y usa el repositorio concreto |
| `users` | Perfil propio y administración | El más avanzado: entidad, puertos, casos de uso y mapper. Convive con servicio y repositorio legacy |
| `customers`, `contacts`, `catalog`, `interactions`, `appointments`, `tickets`, `ticket_comments` | Alta, listado con filtros, consulta y edición; archivar o desactivar en clientes, contactos y catálogo | Carpetas por capa, pero los servicios importan modelos ORM y, directamente o vía `shared/crm`, `HTTPException` |
| `shared/crm` | Alcance por responsable, relaciones, paginación, CRUD común | `CRMRelations` importa modelos ORM de seis recursos y de usuarios |

Migraciones: dos revisiones, un único head (`c7a1e4b92063`).

## Verificación

| Comprobación | Resultado |
| --- | --- |
| `test/integration` | 138 pasan y 1 se omite: requiere PostgreSQL |
| `test/unit` y `test/test_logging.py` | 131 pasan |
| `scripts/verify_crm_migration.py`, en PostgreSQL 16 | Migraciones correctas; 90 pruebas de autenticación y CRM pasan |
| `scripts/security_probes.py` | 8 pasan, 6 fallan (véase abajo) |
| Ruff | Sin avisos; configurado en `ruff.toml` |
| Límites entre capas | 59 imports pendientes de corregir, en `test/unit/architecture_exceptions.txt` |
| OpenAPI generado frente a `docs/openapi.json` | Idénticos |

La suite usa SQLite en memoria; `verify_crm_migration.py` repite autenticación y CRM en una base PostgreSQL desechable. No se comprobó qué revisión tiene la base de la aplicación ni se probó la imagen Docker.

**Sobre las sondas de seguridad.** Cada sonda afirma que una vulnerabilidad *existe*: si falla, el comportamiento ya cambió. Las seis que fallan corresponden a tokens sin `exp`, refresh tokens idénticos en el mismo segundo, contraseñas débiles al editar el perfil, lectura de perfiles ajenos, CORS para `PATCH` y UUID inválidos. Las que pasan incluyen problemas vigentes, recogidos en la sección siguiente.

## Problemas conocidos

### Prioridad alta

1. **No se puede borrar un usuario que haya iniciado sesión.** `DELETE /users/me` y `DELETE /admin/{id}` devuelven 500. El login guarda una fila en `refresh_token` cuya clave foránea a `users.email` impide el borrado, y `DeleteUserUseCase` no traduce el error. Con historial CRM también devuelve 500 en vez del 409 previsto, que solo conserva el `UserService` legacy. *Reproducido.*
2. **El límite de intentos de login se evade con `X-Forwarded-For`.** `main.py` y `entrypoint.sh` confían en cualquier proxy, y Nginx añade la IP real al valor que envía el cliente en vez de reemplazarlo. *Reproducido contra la aplicación; la parte de Nginx, por lectura.*

### Prioridad media

3. **El límite general de 100/minuto no se aplica.** Falta `SlowAPIMiddleware`; solo están limitados login, refresh y registro. *Reproducido.*
4. **El login distingue mayúsculas en el correo**, aunque el alta lo guarda en minúsculas. *Reproducido.*
5. **Posible agotamiento de conexiones.** Cuatro workers con hasta 30 conexiones cada uno suman 120; PostgreSQL admite 100 por defecto. *Por cálculo.*
6. **No hay forma prevista de crear el primer administrador.** El registro siempre crea `USER`; hay que editar la base a mano. Además, un administrador puede quitarse su propio rol. *Lo segundo, reproducido.*
7. **`ENVIROMENT`, `DEBUG`, `DB_ECHO` y `PORT` no tienen efecto.** En consecuencia, `/docs` queda público en producción y la aplicación no envía HSTS (Nginx sí).

### Despliegue

- `nginx/nginx.conf` usa `tudominio.com`. El Compose de producción define volúmenes de Certbot, pero ningún servicio que emita certificados, y Nginx no arranca sin ellos.
- No hay integración continua en el repositorio, por lo que nada impide integrar cambios con pruebas en rojo.
- `/health` responde `"service": "auth-service"`, nombre heredado.
- `uvicorn`, `slowapi` y `redis` no tienen versión fija. `pip_audit` está en las dependencias de ejecución, y `argon2==0.1.10` figura junto a `argon2-cffi`, que es la que usa el código.

## Deuda de la migración

- **Solo lo usan pruebas:** `legacy_user_service.py` y sus proveedores en `users/presentation/http/dependencies.py`.
- **Sigue en uso:** `sqlalchemy_legacy_user_repository.py`, mediante `shared/crm/presentation/http/dependencies.py`.
- **Fachadas sin importadores en el repositorio:** en `users`, `use_cases/authenticate.py`, `routes/auth.py`, `schemas/auth.py` y los dos archivos de refresh token.
- **Fachada usada por pruebas y scripts:** `app/core/security.py`.
- `UserRole` está definido dos veces, en la entidad y en el modelo ORM.

## Siguientes pasos sugeridos

El orden de trabajo está en [PLAN_DE_TRABAJO.md](PLAN_DE_TRABAJO.md). Sigue la etapa 2: defectos de seguridad e integridad.
