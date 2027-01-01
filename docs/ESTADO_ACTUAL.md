# Estado actual del proyecto

Fotografía del 31 de diciembre de 2026, rama `fix/change-architecture`, commit `40af406` más un cambio local sin confirmar (solo orden de imports en `appointments.py`). Para el diseño consulte [ARQUITECTURA.md](ARQUITECTURA.md); para las reglas de negocio, [CRM.md](CRM.md).

## Resumen

- La API está completa para su alcance actual: autenticación, usuarios, administración y siete recursos CRM (27 rutas, 46 operaciones). `docs/openapi.json` coincide con el código.
- La migración a módulos está casi terminada. Queda código legacy de usuarios y la capa de aplicación del CRM sigue acoplada a FastAPI y SQLAlchemy.
- **La suite no está en verde: 212 pruebas pasan y 41 fallan.** Las 41 son pruebas de rutas que aún simulan el servicio de usuarios antiguo.
- **No está lista para producción.** Hay cuatro defectos reproducidos (borrado de usuarios, renovación de sesión, errores inesperados y límite de login evadible), y Nginx tiene un dominio de ejemplo.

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
| `test/integration` | 135 pasan |
| `test/unit` (sin `routes`) y `test/test_logging.py` | 54 pasan |
| `test/unit/routes` | 23 pasan, **41 fallan** |
| `scripts/security_probes.py` | 9 pasan, 5 fallan (véase abajo) |
| Ruff | 87 avisos, 49 de orden de imports. Ruff no está en `requirements-dev.txt` ni configurado en el repositorio |
| OpenAPI generado frente a `docs/openapi.json` | Idénticos |

Las pruebas usan SQLite en memoria. En esta revisión no se ejecutaron PostgreSQL, Docker ni `scripts/verify_crm_migration.py`, ni se comprobó qué revisión tiene la base de la aplicación.

**Por qué fallan las 41.** `test/unit/routes/conftest.py` sustituye `get_legacy_user_service`, pero las rutas ya usan `get_user_repository` y los casos de uso nuevos. La petición llega a la base de datos, que la prueba prohíbe. El arreglo es sustituir `get_user_repository` en el fixture y adaptar las aserciones.

**Sobre las sondas de seguridad.** Cada sonda afirma que una vulnerabilidad *existe*: si falla, el comportamiento ya cambió. Las cinco que fallan corresponden a tokens sin `exp`, contraseñas débiles al editar el perfil, lectura de perfiles ajenos, CORS para `PATCH` y UUID inválidos. Las que pasan incluyen problemas vigentes, recogidos en la sección siguiente.

## Problemas conocidos

### Prioridad alta

1. **No se puede borrar un usuario que haya iniciado sesión.** `DELETE /users/me` y `DELETE /admin/{id}` devuelven 500. El login guarda una fila en `refresh_token` cuya clave foránea a `users.email` impide el borrado, y `DeleteUserUseCase` no traduce el error. Con historial CRM también devuelve 500 en vez del 409 previsto, que solo conserva el `UserService` legacy. *Reproducido.*
2. **Renovar la sesión en el mismo segundo del login la invalida.** Los refresh tokens no llevan identificador único (`jti`), así que dos emitidos en el mismo segundo para la misma sesión son idénticos. La siguiente renovación se interpreta como reutilización y revoca la sesión. *Reproducido fijando el reloj.* Ninguna prueba cubre una renovación correcta: con SQLite falla al comparar fechas sin zona horaria.
3. **El límite de intentos de login se evade con `X-Forwarded-For`.** `main.py` y `entrypoint.sh` confían en cualquier proxy, y Nginx añade la IP real al valor que envía el cliente en vez de reemplazarlo. *Reproducido contra la aplicación; la parte de Nginx, por lectura.*
4. **Los errores inesperados no producen la respuesta JSON prevista.** `unexpected_exception_handler` (`app/core/error_handlers.py`) no devuelve nada; provoca un segundo error y el cliente recibe un 500 sin el cuerpo JSON. *Reproducido.*

### Prioridad media

5. **El límite general de 100/minuto no se aplica.** Falta `SlowAPIMiddleware`; solo están limitados login, refresh y registro. *Reproducido.*
6. **El login distingue mayúsculas en el correo**, aunque el alta lo guarda en minúsculas. *Reproducido.*
7. **Posible agotamiento de conexiones.** Cuatro workers con hasta 30 conexiones cada uno suman 120; PostgreSQL admite 100 por defecto. *Por cálculo.*
8. **No hay forma prevista de crear el primer administrador.** El registro siempre crea `USER`; hay que editar la base a mano. Además, un administrador puede quitarse su propio rol. *Lo segundo, reproducido.*
9. **`ENVIROMENT`, `DEBUG`, `DB_ECHO` y `PORT` no tienen efecto.** En consecuencia, `/docs` queda público en producción y la aplicación no envía HSTS (Nginx sí).
10. **Trazas fuera del log estructurado.** `error_handlers.py` usa `print` y `traceback.print_exception`, sin pasar por la redacción de datos sensibles.
11. **Renovaciones simultáneas.** `mark_as_used` no comprueba que el token siga sin usar, por lo que dos peticiones concurrentes podrían rotarlo dos veces. *Por lectura.*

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

1. Corregir los problemas 1 a 4, cada uno con su prueba.
2. Actualizar el fixture de `test/unit/routes` y dejar la suite en verde.
3. Añadir CI con pruebas y `verify_crm_migration` sobre PostgreSQL.
4. Resolver los puntos 5 a 9 y el despliegue antes de publicar.
5. Retirar el código legacy y las fachadas.
6. Continuar el desacoplamiento descrito en [ARQUITECTURA.md](ARQUITECTURA.md).
