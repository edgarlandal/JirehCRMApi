# AGENTS.md — Jireh CRM API

API de un CRM interno: clientes, contactos, catálogo de servicios, interacciones, citas, tickets y comentarios, con usuarios y autenticación. Es un **monolito modular** mediano que va a crecer, por lo que cada cambio debe dejarlo igual de seguro y ordenado que antes.

Estas reglas son obligatorias para todo código nuevo o modificado. Si una petición obliga a incumplir alguna, dilo y acuérdalo antes de escribir el código.

## Prioridades

Cuando dos objetivos choquen, decide en este orden:

1. **Seguridad e integridad de los datos.**
2. **Comportamiento correcto.**
3. **Rendimiento.**
4. **Legibilidad y mantenimiento.**
5. **Brevedad.**

Escribir más código está justificado cuando protege la información o evita un problema real de rendimiento. Si una petición parece exigir menos seguridad, detente, explica el riesgo y propón una alternativa.

## Requiere mi autorización

Pregunta y espera una respuesta afirmativa antes de:

- Hacer merge, rebase, tags o pull requests. **Los commits y push los hago yo**: véase [Trabajo por etapas](#trabajo-por-etapas).
- Añadir o sustituir una dependencia o tecnología.
- Borrar o modificar datos en lote, o ejecutar migraciones fuera de una base local o desechable.
- Romper la compatibilidad de `/api/v1`: renombrar, eliminar o cambiar el tipo de un campo o ruta pública.
- Relajar un permiso, una validación, un límite de peticiones o una restricción de la base.

## Trabajo por etapas

El trabajo sigue [docs/PLAN_DE_TRABAJO.md](docs/PLAN_DE_TRABAJO.md): **una etapa es una rama; una tarea, de uno o varios pasos relacionados, es un commit**.

1. Al empezar una etapa, comprueba que el árbol de trabajo esté limpio y crea su rama desde `main` actualizado. Si hay cambios sin confirmar o la etapa anterior no está integrada, pregunta.
2. Implementa una tarea completa y verifícala.
3. Entrega el resumen, los archivos modificados, los resultados, los riesgos y el mensaje de commit listo para copiar. Después detente.
4. Yo reviso y hago el commit y el push. Empieza la tarea siguiente cuando lo confirme y el commit aparezca en `git log`.

El mensaje sigue Conventional Commits en español: `tipo(ámbito): descripción` y un cuerpo breve que explica qué cambió y por qué. Un trabajo fuera del plan también usa su propia rama.

## Consulta antes de trabajar

- Reglas de negocio, permisos, filtros o estados de tickets: [docs/CRM.md](docs/CRM.md).
- Un error, una prueba que ya fallaba o código legacy: [docs/ESTADO_ACTUAL.md](docs/ESTADO_ACTUAL.md).
- Migrar un módulo, elegir la siguiente tarea o coordinar con el front: [docs/PLAN_DE_TRABAJO.md](docs/PLAN_DE_TRABAJO.md).
- Despliegue, flujo de una petición o evolución del diseño: [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md). Si sus propuestas difieren de este archivo, prevalece este archivo.

## Tecnologías

Python 3.12 · FastAPI · Pydantic 2 · SQLAlchemy 2 asíncrono con `asyncpg` · PostgreSQL 16 · Alembic · Redis (solo límites de peticiones) · pytest.

- PostgreSQL es la única base de datos de la aplicación. SQLite solo existe en las pruebas.
- La lista está abierta a cambios cuando haya una necesidad real. Comprueba primero si basta la biblioteca estándar o algo ya instalado.
- Para proponer una dependencia, **pregunta siempre** e indica: qué problema resuelve, cómo se haría sin ella, su mantenimiento y licencia, y sus vulnerabilidades conocidas. Espera la respuesta antes de instalarla.
- Una vez aprobada, fija su versión en `requirements.txt`, o en `requirements-dev.txt` si es solo de desarrollo.

## Clean Architecture

Las dependencias apuntan siempre hacia adentro:

```text
presentation ──► application ──► domain ◄── infrastructure
```

`infrastructure` también puede importar los puertos y DTO de `application`, porque los implementa.

| Capa | Responsabilidad | Puede importar |
| --- | --- | --- |
| `domain/` | Entidades, enums, políticas, excepciones y contratos de repositorio | Biblioteca estándar, su propio dominio y el de `app/shared/` |
| `application/` | Casos de uso, DTO y puertos hacia servicios externos | `domain` y otros elementos de `application` |
| `infrastructure/` | Modelos ORM, repositorios, mappers, hashing, tokens, clientes externos | `application`, `domain`, `app/core` y librerías técnicas |
| `presentation/http/` | Rutas, schemas HTTP, autenticación y traducción de errores | `application` y `domain`; `infrastructure` solo en `dependencies.py` |

FastAPI, SQLAlchemy, Pydantic y los schemas HTTP quedan fuera de `domain/` y `application/`. Loguru es la única librería externa permitida en `application/`.

`test/unit/test_architecture.py` comprueba esta tabla. Las violaciones actuales figuran en `test/unit/architecture_exceptions.txt`: al corregir una se elimina su línea, y **no se añaden líneas nuevas**.

### Estructura estándar de un módulo

**Todos los módulos tienen la misma estructura, los mismos nombres de carpeta y el mismo reparto de responsabilidades.** Un módulo nuevo parte de este esquema:

```text
app/modules/<modulo>/
  domain/
    entities/            # entidades: dataclasses con sus invariantes
    repositories/        # Protocol que define la persistencia necesaria
    exceptions.py        # errores del negocio
    enums.py             # *
    constants.py         # *
    policies/            # * reglas de negocio reutilizables o entre entidades
  application/
    dto/                 # entrada y salida de los casos de uso
    use_cases/           # servicios de aplicación, una operación por archivo
    ports/               # * Protocol de servicios externos (hashing, correo…)
  infrastructure/
    persistence/
      models/            # solo tablas, columnas y relaciones SQLAlchemy
      mappers/           # ORM <-> entidad
      repositories/      # implementación de los contratos
      queries/           # * consultas específicas o complejas
    services/            # * implementación de los puertos
  presentation/http/
    routes/              # endpoints
    schemas/             # contrato público, en Pydantic
    dependencies.py      # composición con Depends
    validators.py        # * validadores de formato reutilizables
```

Lo que no lleva `*` es obligatorio. Lo marcado con `*` se crea cuando tiene contenido, siempre con ese nombre y en ese lugar. Si algo no encaja, propón cambiar el estándar para todos los módulos en vez de crear una variante en uno.

`app/modules/users/` es la plantilla, y `app/modules/customers/` muestra cómo se aplica a un recurso CRM con alcance por responsable: consúltalos antes de crear o migrar un módulo. En un recurso CRM, los filtros del listado son un `...Criteria` junto al contrato del repositorio, y la edición parcial usa un `TypedDict` con `total=False`, que distingue un campo omitido de uno en `null`. Su repositorio hereda de `MappedCRMRepository`. Donde difiera de este esquema, prevalece el esquema.

### Una responsabilidad por pieza

| Pieza | Hace | Delega |
| --- | --- | --- |
| **Endpoint** (`routes/`) | Recibe la petición, llama a un caso de uso y devuelve la respuesta con su código HTTP | Reglas, consultas y validación de campos |
| **Schema** (`schemas/`) | Define y valida la forma de entrada y salida HTTP | Reglas que requieren consultar datos |
| **Servicio** (`use_cases/`) | Autoriza, procesa la información y coordina una operación | SQL, HTTP y validación de formato |
| **Entidad y política** (`domain/`) | Protegen las reglas e invariantes del negocio | Persistencia y transporte |
| **Repositorio** (`repositories/`) | Ejecuta consultas, guarda, controla la transacción y traduce errores de la base | Decisiones de negocio |
| **Consulta** (`queries/`) | Construye una sentencia específica: reportes, agregados, joins complejos | Ejecución, que corresponde al repositorio |
| **Modelo ORM** (`models/`) | Describe la tabla | Consultas, reglas y serialización |

La conexión a la base se crea únicamente en `app/core/database.py`. Los repositorios reciben la `AsyncSession` ya abierta.

Una consulta simple por `id` o por un campo vive en el repositorio. Pasa a `queries/` cuando combina tablas, agrega datos, usa SQL específico de PostgreSQL o dificulta la lectura del repositorio. Usa SQL textual solo si SQLAlchemy no puede expresarla con claridad, y siempre con parámetros enlazados.

### Dónde va cada elemento auxiliar

Los archivos de lógica de negocio contienen solo lógica de negocio. Lo demás tiene su propio archivo:

| Elemento | Ubicación |
| --- | --- |
| Validación de formato: longitud, patrón, tipo, rango | El schema; si se reutiliza, `presentation/http/validators.py` |
| Validación de negocio: transiciones, pertenencia, estados | La entidad o `domain/policies/` |
| Enums | `domain/enums.py` |
| Constantes del negocio | `domain/constants.py` |
| Valores que cambian según el entorno | `Setting`, en `app/core/config.py` |
| Función auxiliar de una capa | `helpers.py` dentro de esa capa, con funciones puras y pequeñas |
| Función auxiliar usada por dos o más módulos | `app/shared/`, en un archivo con nombre según su propósito |

- Cada schema, DTO y entidad se define una sola vez, en su archivo, y cada capa usa los suyos.
- Extrae una función auxiliar cuando aclare el flujo principal o elimine una repetición.
- Las variables globales son constantes inmutables. El estado compartido se guarda en PostgreSQL o Redis, porque la API corre con varios workers.

### Recorrido de una operación

1. La **ruta** valida con Pydantic, obtiene el actor, llama a un caso de uso y devuelve el schema de respuesta. No contiene reglas de negocio ni consultas.
2. El **caso de uso** recibe un DTO y contratos por el constructor, autoriza, aplica las reglas del dominio y coordina.
3. El **repositorio** consulta o guarda, y convierte entre ORM y entidad. Los modelos ORM no salen de `infrastructure/`.
4. Los **errores** nacen como excepciones de dominio. El repositorio traduce `IntegrityError` a una de ellas y la ruta la convierte en código HTTP. En el CRM heredan de `app/shared/crm/domain/exceptions.py`, y `error_handlers.py` las traduce sin `try` en cada ruta.

Hoy cada mutación de un repositorio hace su propio `commit`, así que dos escrituras seguidas **no son atómicas**. Una operación que deba guardar varias cosas juntas necesita una sola transacción: propón el diseño antes de implementarla y evita dejar datos a medias.

### Límites entre módulos

- Un módulo usa a otro mediante un puerto propio o un caso de uso ajeno, nunca a través de sus modelos ORM o repositorios. La conexión se hace en `dependencies.py`.
- `app/shared/` contiene lo que usan de verdad dos o más módulos. `app/core/` contiene soporte técnico sin reglas de negocio y no importa módulos.
- El acceso de un `USER` se limita a sus clientes **dentro de la consulta SQL**. Reutiliza el alcance de `app/shared/crm/`; un registro ajeno responde 404, igual que uno inexistente.

### Código que aún no cumple

Salvo `catalog`, `customers`, `contacts`, `interactions` y `appointments`, los servicios CRM todavía importan en `application/` el modelo ORM de su recurso y Pydantic, y `auth` importa FastAPI y adaptadores concretos. Es deuda conocida, no un patrón que copiar:

- **Módulo o caso de uso nuevo:** cumple estas reglas por completo.
- **Cambio pequeño en un módulo existente:** respeta su estructura actual y no añadas violaciones nuevas.
- **Migrar un módulo:** es una tarea aparte, sin cambios de comportamiento mezclados.
- **Fachada `app/core/security.py`:** no recibe funciones ni consumidores nuevos.

## Diseño del código

- **Responsabilidad única:** si describir una clase o función exige una «y», divídela.
- **Inversión de dependencias:** los casos de uso dependen de `Protocol`; las clases concretas se eligen en `dependencies.py`.
- **Interfaces pequeñas:** un contrato incluye solo los métodos que usan sus consumidores.
- **Extensión:** representa variantes con datos o implementaciones nuevas, como el mapa `TICKET_TRANSITIONS`, en lugar de alargar cadenas de `if`.
- **DRY:** busca una función equivalente antes de escribir otra. Cada regla de negocio vive en un solo lugar. Extrae código común cuando representa la misma regla; dos fragmentos parecidos que cambian por motivos distintos permanecen separados.
- **Simplicidad:** implementa lo que pide la tarea, con toda la protección que necesite. Una abstracción necesita un uso real hoy, o ser uno de los límites entre capas descritos arriba.

### Legibilidad

- Código en inglés; documentación en español. Usa el vocabulario de `docs/CRM.md` para los conceptos del negocio.
- Nombres que expresen intención: `is_`, `has_` o `can_` para booleanos; verbos para funciones; `<Verbo><Entidad>UseCase` para casos de uso.
- Retornos tempranos en lugar de anidar. Como orientación, revisa si conviene dividir una función de más de 30 líneas, con más de tres niveles de anidamiento o más de cuatro parámetros.
- Constantes con nombre o enums en lugar de valores mágicos.
- Los comentarios explican **por qué**. Elimina el código comentado; Git conserva la historia.
- Los nombres públicos con erratas (`ENVIROMENT`, `UserReponse`) se conservan hasta una migración específica, porque otros archivos dependen de ellos.

### Python moderno

- Tipos en todos los parámetros y retornos, con `X | None`, `list[X]` y los tipos abstractos de `collections.abc`. `Any` solo en bordes sin tipo conocido.
- Sintaxis genérica de Python 3.12: `class Repository[T]:` y `type UserId = UUID`.
- DTO con `@dataclass(frozen=True, slots=True, kw_only=True)`; Pydantic en los bordes HTTP y en la configuración.
- `Annotated[..., Depends(...)]` para las dependencias de FastAPI.
- Fechas con zona horaria: `datetime.now(UTC)`.
- Estilo PEP 8 con formato e imports de Ruff y líneas de 88 caracteres. Imports absolutos desde `app`.
- Captura excepciones concretas y conserva la causa con `raise ... from exc`.

## Rendimiento

Considera desde el diseño cuántos datos recorrerá la operación cuando el sistema crezca. Las reglas de esta sección se aplican siempre, aunque cuesten algo más de código. Las microoptimizaciones que oscurecen el código necesitan además una medición que las justifique.

### Estructuras de datos

| Necesidad | Usa |
| --- | --- |
| Comprobar pertenencia repetidamente | `set` / `frozenset` |
| Buscar por clave, o cruzar dos colecciones | `dict` indexado una vez, en lugar de bucles anidados |
| Agrupar o contar | `defaultdict`, `Counter` |
| Cola por ambos extremos | `deque` |
| Obtener los N mayores o el siguiente por prioridad | `heapq` |
| Buscar en datos ya ordenados | `bisect` |
| Recorrer muchos datos una sola vez | Generador |

### Base de datos

- Filtra, ordena, agrega y pagina en SQL. Todo listado lleva límite (máximo 100) y un orden estable con `id` como desempate.
- Evita consultas dentro de bucles: usa `IN`, un `JOIN` o `selectinload`. Las relaciones usan `lazy="raise"` para que una carga olvidada falle de inmediato; mantenlo.
- Comprueba existencia con `EXISTS` y modifica lotes con una sola sentencia.
- Indexa las claves foráneas y las columnas que se filtran u ordenan con frecuencia. Justifica los índices compuestos con `EXPLAIN ANALYZE`, ya que cada índice encarece la escritura.
- Las búsquedas `ILIKE '%texto%'` no aprovechan un índice B-tree. Si una tabla crece y la búsqueda se vuelve lenta, evalúa `pg_trgm`.

### Asincronía

- Toda entrada o salida dentro de `async def` es asíncrona. Ejecuta con `asyncio.to_thread` el trabajo bloqueante inevitable.
- Una `AsyncSession` no admite operaciones concurrentes: no la compartas entre tareas de `asyncio.gather`.

## Seguridad

Ante la duda, **falla cerrado**: si no se puede confirmar un permiso o un dato, rechaza la operación.

### Acceso

- Toda ruta nueva exige `ActiveUser` o `require_role(...)`. Una ruta pública necesita una razón explícita.
- Comprueba en el servidor el rol **y** la pertenencia del registro en cada operación, incluidos los identificadores relacionados que llegan en el cuerpo.
- Concede el mínimo privilegio. El creador, autor o rol se toma del usuario autenticado o de una acción de administrador, nunca de un campo enviado libremente.
- Las rutas de autenticación, las costosas y las que puedan abusarse llevan límite de peticiones.

### Credenciales y sesiones

- Contraseñas con Argon2 mediante `PasswordHasher`. Los refresh tokens se guardan como hash.
- Todo token lleva expiración, tipo e identificador único, y se valida con un algoritmo fijado por configuración.
- Valores aleatorios de seguridad con `secrets`; comparación de secretos con `hmac.compare_digest`.
- Los secretos viven en `.env`, que no se versiona. Una variable nueva se añade a `Setting` y, con un valor ficticio, a `.env.example`.

### Entrada y salida

- Todo dato externo es no confiable: cuerpo, query, cabeceras, archivos y respuestas de otros servicios. Los schemas de entrada usan `extra="forbid"`, límites de longitud y rangos.
- Construye SQL con expresiones de SQLAlchemy o parámetros enlazados.
- Si el servidor solicita una URL recibida, valida esquema y destino para impedir el acceso a la red interna, y fija un tiempo máximo.
- Cada respuesta usa un `response_model` que expone solo los campos necesarios.
- Los errores al cliente son genéricos: el detalle de SQL, las trazas y las rutas internas quedan en el servidor.

### Información y registros

- Registra con Loguru eventos de seguridad e identificadores. Deja fuera contraseñas, tokens, cuerpos de peticiones y datos personales.
- Usa datos ficticios en pruebas, ejemplos y documentación.
- Las operaciones sensibles (roles, reasignaciones, desactivaciones) registran quién las hizo y sobre qué registro.

### Integridad de los datos

- Protege las invariantes en dos niveles: el dominio da un error claro y PostgreSQL las garantiza con `NOT NULL`, `UNIQUE`, `CHECK` y claves foráneas. Comprobar antes de insertar no basta frente a peticiones simultáneas.
- Si dos peticiones pueden modificar el mismo registro con un resultado incorrecto, usa un `UPDATE` condicionado al estado esperado o `SELECT ... FOR UPDATE`.
- Ante un fallo, revierte la transacción completa y propaga el error. Un error de escritura nunca se ignora.
- El historial se conserva: claves foráneas con `RESTRICT`, y archivar o desactivar en lugar de borrar.

## Base de datos y migraciones

- Todo cambio de esquema lleva una revisión nueva de Alembic con `upgrade` y `downgrade`, revisada a mano. Las revisiones ya integradas no se editan.
- Importa cada modelo nuevo en `migrations/env.py`; si falta, autogenerate no lo detecta.
- Una migración que pueda perder o transformar datos lo advierte en la entrega y explica cómo recuperarlos.

## Pruebas

Crea una prueba solo cuando proteja algo que importa. Antes de escribirla, identifica qué error real detectaría; si no hay uno claro, omítela.

**Merecen prueba:**

- El flujo principal de una operación, de la petición al resultado.
- La recepción de parámetros: válidos, ausentes, mal formados y fuera de límite.
- Permisos y acceso a registros ajenos.
- Reglas de negocio, transiciones e integridad de los datos.
- Un error corregido, con una prueba que lo reproduzca.

**No necesitan prueba propia:** getters, mapeos triviales, constantes, el comportamiento de FastAPI, Pydantic o SQLAlchemy, y los casos que otra prueba ya cubre.

- Comprueba resultados observables, no detalles internos. Agrupa las variantes de un mismo caso con `pytest.mark.parametrize`.
- **Unitarias** (`test/unit/`): dominio y casos de uso, con dobles de los contratos y sin base de datos ni HTTP.
- **Integración** (`test/integration/`): rutas, permisos y persistencia.
- SQLite pierde la zona horaria y difiere en tipos y restricciones. Si el cambio depende de PostgreSQL, verifícalo también allí.
- Si una prueba falla, corrige la causa. Cambia una aserción solo cuando cambie el comportamiento esperado, y explícalo.

```powershell
python -m pytest -q                          # suite completa
python -m pytest test/unit/test_x.py -q      # mientras desarrollas
python -m ruff check <archivos modificados>
python -m ruff format <archivos modificados>
python -m scripts.verify_crm_migration       # cambios de esquema; requiere PostgreSQL y CREATEDB
```

Ruff se configura en `ruff.toml`. Limita el formato a los archivos de la tarea.

## Cómo añadir un recurso o endpoint

1. Lee las reglas relacionadas y busca piezas reutilizables en el módulo, `app/shared/` y `app/core/`.
2. Crea la estructura estándar. Escribe dominio y contratos; después los casos de uso.
3. Implementa modelo, mapper, repositorio y migración.
4. Añade schemas, `dependencies.py` y rutas. Registra un router nuevo en `app/main.py`.
5. Añade las pruebas que cumplan el criterio de [Pruebas](#pruebas) y actualiza la lista de rutas y tablas de `test/unit/test_extracted_surface.py`.
6. Regenera el contrato y actualiza `docs/CRM.md` si cambió una regla:

   ```powershell
   python -c "import json, pathlib; from app.main import app; pathlib.Path('docs/openapi.json').write_text(json.dumps(app.openapi(), ensure_ascii=False, indent=2), encoding='utf-8')"
   ```

## Un cambio está terminado cuando

- [ ] Se revisaron permisos, validación de entradas, datos expuestos, atomicidad y concurrencia.
- [ ] Las consultas están acotadas y no se repiten dentro de bucles.
- [ ] El módulo sigue la estructura estándar, cada pieza cumple una responsabilidad y no hay imports indebidos nuevos.
- [ ] Ninguna regla quedó duplicada y no sobra código sin uso.
- [ ] Los flujos y riesgos relevantes tienen prueba, sin pruebas de relleno, y la suite no tiene fallos más allá de los registrados en `docs/ESTADO_ACTUAL.md`.
- [ ] Ruff no muestra avisos nuevos en los archivos modificados.
- [ ] Migración, `docs/openapi.json`, `.env.example` y documentación están al día si el cambio los afecta.
- [ ] El diff contiene solo lo que pide la tarea.
- [ ] El mensaje de commit está listo y los cambios siguen sin confirmar.
- [ ] La entrega indica qué se verificó, qué no y los riesgos pendientes.

Actualiza este archivo cuando cambie una convención, y elimina la regla que sustituya.
