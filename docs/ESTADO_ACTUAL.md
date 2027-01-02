# Estado actual del proyecto

Actualizado el 2 de enero de 2027, tras la etapa 12 y el cambio de contraseña, fuera del [plan de trabajo](PLAN_DE_TRABAJO.md). Para el diseño consulte [ARQUITECTURA.md](ARQUITECTURA.md); para las reglas de negocio, [CRM.md](CRM.md).

## Resumen

- La API está completa para su alcance actual: autenticación, usuarios, administración y siete recursos CRM (29 rutas, 48 operaciones). `docs/openapi.json` coincide con el código.
- `auth`, `users`, `catalog`, `customers`, `contacts`, `interactions`, `appointments`, `tickets` y `ticket_comments` cumplen la arquitectura y sirven de plantilla.
- **La suite está en verde: 383 pruebas pasan.**
- **No está lista para producción.** Falta la etapa de despliegue; Nginx tiene un dominio de ejemplo.

## Estado por módulo

| Módulo | Funcionalidad | Arquitectura |
| --- | --- | --- |
| `auth` | Login, logout, refresh con rotación, registro y cambio de contraseña | Estándar completo: entidad, contrato, puerto de tokens y un caso de uso por operación |
| `users` | Perfil propio, empleados asignables y administración | Plantilla: entidad, puertos, casos de uso y mapper, sin imports indebidos |
| `catalog` | Alta, listado con filtros, consulta, edición y desactivación | Estándar completo: entidad, contrato, mapper y un caso de uso por operación |
| `customers` | Alta, listado con filtros, consulta, edición, archivado y registro de reasignaciones | Estándar completo |
| `contacts` | Alta, listado con filtros, consulta, edición y desactivación | Estándar completo |
| `interactions`, `appointments`, `tickets`, `ticket_comments` | Alta, listado con filtros, consulta y edición | Estándar completo |
| `shared/crm` | Alcance por responsable, relaciones, paginación, CRUD común | Excepciones, contratos y schemas comunes, cada uno en su capa |

Migraciones: tres revisiones, un único head (`e5b8d3f17a29`).

## Verificación

| Comprobación | Resultado |
| --- | --- |
| `test/integration` | 248 pasan y 20 se omiten: requieren PostgreSQL |
| `test/unit` y `test/test_logging.py` | 135 pasan |
| `scripts/verify_crm_migration.py`, en PostgreSQL 16 | Migraciones correctas y 268 pruebas de integración pasan tras el cambio de contraseña |
| `scripts/security_probes.py` | 7 pasan, 7 fallan (véase abajo) |
| Ruff | Sin avisos; configurado en `ruff.toml` |
| Límites entre capas | Sin imports indebidos; la lista de excepciones está vacía |
| OpenAPI generado frente a `docs/openapi.json` | Idénticos |

La suite usa SQLite en memoria; `verify_crm_migration.py` repite las pruebas de integración en una base PostgreSQL desechable. No se comprobó qué revisión tiene la base de la aplicación ni se probó la imagen Docker.

**Sobre las sondas de seguridad.** Cada sonda afirma que una vulnerabilidad *existe*: si falla, el comportamiento ya cambió. Las siete que fallan corresponden a evasión del límite de login, tokens sin `exp`, refresh tokens idénticos en el mismo segundo, contraseñas débiles al editar el perfil, lectura de perfiles ajenos, CORS para `PATCH` y UUID inválidos. Las que pasan incluyen problemas vigentes, recogidos en la sección siguiente.

## Problemas conocidos

### Prioridad alta

Ninguno reproducido pendiente.

### Prioridad media

1. **Posible agotamiento de conexiones.** Cuatro workers con hasta 30 conexiones cada uno suman 120; PostgreSQL admite 100 por defecto. *Por cálculo.*
2. **No hay forma prevista de crear el primer administrador.** El registro siempre crea `USER`; hay que editar la base a mano, con el correo en minúsculas para que pueda iniciar sesión.
3. **`ENVIROMENT`, `DEBUG`, `DB_ECHO` y `PORT` no tienen efecto.** En consecuencia, `/docs` queda público en producción y la aplicación no envía HSTS (Nginx sí).
4. **El registro revela si un correo tiene cuenta.** `POST /auth/register` es público y responde `Email is registerd` si ya existe. Lo frena su límite de 3 peticiones por hora y dirección. El login ya no lo revela (paso 12.7).
5. **Una sesión puede sobrevivir a la detección de un token reutilizado.** Si alguien renueva dos veces seguidas mientras `revoke_family` cierra la familia, el último token sigue vivo. El cambio de contraseña no tiene este hueco. *Reproducido en SQL con el mismo patrón, no a través de la API.*

### Despliegue

- Producción exige `FORWARDED_ALLOW_IPS` con la dirección o red de Nginx. Sin el valor correcto, todos los usuarios compartirían el mismo límite de peticiones.
- `nginx/nginx.conf` usa `tudominio.com`. El Compose de producción define volúmenes de Certbot, pero ningún servicio que emita certificados, y Nginx no arranca sin ellos.
- No hay integración continua en el repositorio, por lo que nada impide integrar cambios con pruebas en rojo.
- `/health` responde `"service": "auth-service"`, nombre heredado.
- `uvicorn`, `slowapi` y `redis` no tienen versión fija. `pip_audit` está en las dependencias de ejecución, y `argon2==0.1.10` figura junto a `argon2-cffi`, que es la que usa el código.

## Siguientes pasos sugeridos

El orden de trabajo está en [PLAN_DE_TRABAJO.md](PLAN_DE_TRABAJO.md). La etapa 12 está completa: todos los módulos cumplen la arquitectura. Solo queda la 13 (producción), aplazada. A petición del front, los siete PATCH aceptan `expected_updated_at`, solo el autor o un `ADMIN` edita un comentario y las citas se ordenan por inicio.
