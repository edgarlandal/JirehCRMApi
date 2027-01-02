# Plan de trabajo: llevar el proyecto al estándar

Compara el código (31 de diciembre de 2026, commit `40af406`) con [AGENTS.md](../AGENTS.md) y ordena los cambios en commits pequeños. El detalle de cada defecto está en [ESTADO_ACTUAL.md](ESTADO_ACTUAL.md).

- **Corto plazo:** etapas 1 a 4. Pruebas en verde, defectos corregidos, base lista y datos para el front.
- **Largo plazo:** etapas 5 a 14. Migración módulo por módulo, producción y crecimiento.
- **Front:** puede empezar ya. La migración (etapas 5 a 12) conserva las rutas y respuestas actuales; véase [Trabajo del front](#trabajo-del-front).

## Comparación con el estándar

### Por módulo

| Módulo | Le falta | Imports indebidos en `application/` |
| --- | --- | --- |
| `auth`, `users`, `catalog`, `customers`, `contacts`, `interactions`, `appointments`, `tickets`, `ticket_comments` | Nada: son la plantilla para los demás | Ninguno |
| `shared/crm` | No es un módulo, pero todos los CRM dependen de él | Ninguno |

### Por tema

| Tema | Estado | Brecha principal |
| --- | --- | --- |
| Alcance por cliente | Cumple | Se aplica en SQL y responde 404 |
| Restricciones e historial | Cumple | `CHECK`, `RESTRICT` e índices presentes |
| Consultas acotadas | Cumple | Máximo 100 y orden estable |
| Errores | Cumple | Nacen como excepciones de dominio y se traducen en la capa HTTP |
| Sesiones | Cumple | Tokens únicos y rotación atómica |
| Límite de peticiones | Cumple | General y por ruta; solo confía en el proxy configurado |
| Validación de usuarios | Cumple | Longitudes limitadas; rechaza campos desconocidos |
| Atomicidad | Cumple | El login guarda el acceso y la sesión en una sola transacción |
| Concurrencia | Cumple | El estado de un ticket está siempre protegido; las demás ediciones, cuando el cliente envía `expected_updated_at` |
| Registro de operaciones sensibles | Cumple | Administración, archivado de clientes y reasignación de clientes, citas y tickets |
| Pruebas | Parcial | Suite en verde desde la etapa 1; integración verificada también en PostgreSQL |

## Forma de trabajo

**Una etapa es una rama; una tarea, de uno o varios pasos relacionados, es un commit.** Los commits y push los haces tú.

### Al empezar una etapa

1. La etapa anterior está integrada en `main`.
2. El agente crea la rama indicada desde `main` actualizado. La etapa 1 es la excepción.

### En cada tarea

1. El agente agrupa los pasos relacionados en una **tarea**, la implementa completa y marca sus casillas. Cada tarea es un commit.
2. Ejecuta la suite completa y Ruff, y compara `docs/openapi.json`.
3. Te entrega el resumen, los archivos, los resultados, los riesgos y el **mensaje de commit listo para copiar**.
4. Se detiene. Tú revisas, pides cambios o haces el commit y el push.
5. Cuando confirmes, comprueba que el commit existe y sigue con la tarea siguiente.

Los mensajes de este plan son la primera línea. El mensaje final añade un cuerpo que explica qué cambió y por qué:

```text
fix(auth): agregar identificador único a los tokens

Dos tokens emitidos en el mismo segundo eran idénticos, por lo que
la siguiente renovación se tomaba como reutilización y cerraba la sesión.
```

### Al terminar una etapa

1. El agente actualiza `ESTADO_ACTUAL.md` dentro del último paso.
2. El front realiza la prueba de cierre y la [comprobación general](#comprobación-por-módulo).
3. Si algo falla, se corrige en la misma rama con un commit nuevo.
4. Tú integras la rama en `main`.

## Resumen de etapas

| Etapa | Contenido | Pasos |
| --- | --- | --- |
| 1 | Punto de partida confiable | 6 |
| 2 | Defectos de seguridad e integridad | 9 |
| 3 | Base común | 6 |
| 4 | Datos que necesita el front | 3 |
| 5 | Catálogo de servicios | 5 |
| 6 | Clientes | 6 |
| 7 | Contactos | 5 |
| 8 | Interacciones | 5 |
| 9 | Citas | 5 |
| 10 | Tickets | 7 |
| 11 | Comentarios de tickets | 5 |
| 12 | Autenticación | 8 |
| 13 | Producción (**aplazada**) | 7 |
| 14 | Crecimiento | Según necesidad |

## Corto plazo

### Etapa 1. Punto de partida confiable

- **Objetivo:** tener las pruebas en verde y controles que avisen si algo se rompe.
- **Rama:** `etapa-01-punto-de-partida`
- **Antes de empezar:** rama creada desde `fix/change-architecture`, que tiene dos commits que `main` aún no incluye. El paso 1.4 requiere la decisión D.

- [x] **Paso 1.1.** Confirmar el orden de imports que ya está en `appointments.py`.
  - Commit: `style(appointments): ordenar imports`
  - Terminado cuando: la suite da el mismo resultado que antes.
- [x] **Paso 1.2.** Confirmar la documentación: README, estado, estándar y este plan.
  - Commit: `docs: documentar estado, estándar y plan de trabajo`
  - Terminado cuando: los enlaces funcionan.
- [x] **Paso 1.3.** Adaptar las pruebas de rutas a los casos de uso de usuarios.
  - Commit: `test(users): adaptar pruebas de rutas a los casos de uso`
  - Terminado cuando: las 253 pruebas pasan.
- [x] **Paso 1.4.** Declarar y configurar Ruff.
  - Commit: `chore: configurar Ruff`
  - Terminado cuando: Ruff está en `requirements-dev.txt` con sus reglas en el repositorio.
- [x] **Paso 1.5.** Corregir los avisos existentes de Ruff, sin cambiar comportamiento.
  - Commit: `style: corregir avisos de Ruff`
  - Terminado cuando: Ruff no muestra avisos y la suite sigue en verde.
- [x] **Paso 1.6.** Crear la prueba de límites entre capas, con las violaciones actuales en una lista de excepciones.
  - Commit: `test: verificar límites entre capas`
  - Terminado cuando: falla ante un import indebido nuevo; la lista solo puede reducirse.

**Prueba de cierre:** suite completa en verde en local.

### Etapa 2. Defectos de seguridad e integridad

- **Objetivo:** corregir los defectos conocidos. Cada paso incluye la prueba que reproduce el fallo.
- **Rama:** `etapa-02-seguridad-e-integridad`
- **Antes de empezar:** el paso 2.4 incluye una migración.

- [x] **Paso 2.1.** Responder con JSON ante errores inesperados y quitar `print` y trazas fuera del log.
  - Commit: `fix(core): responder JSON ante errores inesperados`
  - Terminado cuando: el cliente recibe un 500 con cuerpo genérico.
- [x] **Paso 2.2.** Añadir un identificador único a cada token.
  - Commit: `fix(auth): agregar identificador único a los tokens`
  - Terminado cuando: login y refresh en el mismo segundo funcionan.
- [x] **Paso 2.3.** Hacer atómica la rotación del refresh token.
  - Commit: `fix(auth): impedir la doble rotación del refresh token`
  - Terminado cuando: de dos renovaciones simultáneas solo una tiene éxito.
- [x] **Paso 2.4.** Permitir borrar usuarios con sesiones y rechazar a los que tienen historial.
  - Commit: `fix(users): corregir el borrado de usuarios`
  - Terminado cuando: devuelve 204 sin historial y 409 con historial.
- [x] **Paso 2.5.** Confiar solo en el proxy propio, en la aplicación y Uvicorn. En la etapa 13 falta dar valor a `FORWARDED_ALLOW_IPS`.
  - Commit: `fix(security): confiar solo en el proxy propio`
  - Terminado cuando: cambiar `X-Forwarded-For` no evade el límite de login.
- [x] **Paso 2.6.** Aplicar el límite general de peticiones.
  - Commit: `fix(security): aplicar el límite general de peticiones`
  - Terminado cuando: la petición 101 en un minuto recibe 429 y health queda excluido.
- [x] **Paso 2.7.** Normalizar el correo al iniciar sesión.
  - Commit: `fix(auth): normalizar el correo en el login`
  - Terminado cuando: se entra con mayúsculas o minúsculas.
- [x] **Paso 2.8.** Limitar longitudes y rechazar campos desconocidos en el alta de usuarios.
  - Commit: `fix(users): validar límites en los datos de usuario`
  - Terminado cuando: esos datos devuelven 422.
- [x] **Paso 2.9.** Proteger al último administrador activo.
  - Commit: `fix(users): proteger al último administrador`
  - Terminado cuando: no puede degradarse, desactivarse ni borrarse.

**Prueba de cierre:** el front repite login, renovación, perfil, borrado de cuenta y administración de usuarios.

### Etapa 3. Base común

- **Objetivo:** preparar `shared/crm` y dejar `users` como plantilla real.
- **Rama:** `etapa-03-base-comun`

- [x] **Paso 3.1.** Usar la entidad `User` en los servicios CRM, que en ejecución ya la reciben.
  - Commit: `refactor(crm): usar la entidad User en los servicios`
  - Terminado cuando: ningún servicio importa el modelo ORM de usuarios.
- [x] **Paso 3.2.** Crear excepciones propias en `shared/crm` y traducirlas en presentación.
  - Commit: `refactor(crm): reemplazar HTTPException por excepciones propias`
  - Terminado cuando: 403, 404, 409 y 422 conservan código y mensaje.
- [x] **Paso 3.3.** Traducir los errores de integridad en el repositorio.
  - Commit: `refactor(crm): traducir errores de integridad en persistencia`
  - Terminado cuando: `shared/crm/application/` no importa SQLAlchemy.
- [x] **Paso 3.4.** Definir contratos para las relaciones entre recursos.
  - Commit: `refactor(crm): desacoplar CRMRelations de los modelos ORM`
  - Terminado cuando: `CRMRelations` no importa modelos ORM.
- [x] **Paso 3.5.** Quitar la infraestructura de rutas y schemas de `users` y unificar `UserRole`.
  - Commit: `refactor(users): completar la separación por capas`
  - Terminado cuando: `UserRole` se define una sola vez y `users` cumple la tabla de capas.
- [x] **Paso 3.6.** Retirar el servicio y repositorio legacy y las fachadas sin uso.
  - Commit: `refactor(users): retirar código legacy`
  - Terminado cuando: pruebas y scripts usan el código nuevo.

**Prueba de cierre:** el front repite usuarios y un recorrido rápido por todos los módulos CRM. Revisamos `users` antes de repetir su patrón.

### Etapa 4. Datos que necesita el front

- **Objetivo:** cubrir las dos carencias que más limitan las pantallas.
- **Rama:** `etapa-04-datos-para-el-front`
- **Antes de empezar:** requiere la decisión C. Va después de la etapa 3 para construirlo ya sobre la base correcta.

- [x] **Paso 4.1.** Ofrecer la lista mínima de empleados activos: identificador y nombre.
  - Commit: `feat(users): listar empleados asignables`
  - Terminado cuando: un `USER` puede llenar el selector de responsable sin ver correos ni roles.
- [x] **Paso 4.2.** Incluir el nombre de cliente y responsable en los tickets.
  - Commit: `feat(tickets): incluir nombres relacionados`
  - Terminado cuando: un listado trae los nombres sin consultas por cada fila.
- [x] **Paso 4.3.** Hacer lo mismo en citas, interacciones y contactos.
  - Commit: `feat(crm): incluir nombres relacionados en los listados`
  - Terminado cuando: los campos son adicionales y los actuales no cambian.

**Prueba de cierre:** el front muestra listas con nombres y selectores de responsable.

## Largo plazo

Los módulos siguen el orden de sus dependencias, del más simple al más complejo. Las pruebas de `test_crm_routes.py` protegen el contrato y no deberían cambiar; `test_crm.py` usa los servicios directamente y se adapta en el tercer paso de cada módulo.

### Etapa 5. Catálogo de servicios

- **Objetivo:** `catalog` cumple el estándar completo sin cambiar su contrato.
- **Rama:** `etapa-05-catalogo`

- [x] **Paso 5.1.** Crear en `domain/` la entidad `Service`, sus excepciones y el contrato del repositorio. Aún sin conectar.
  - Commit: `refactor(catalog): agregar entidad, excepciones y contrato`
  - Terminado cuando: la suite sigue en verde y `domain/` solo importa la biblioteca estándar y su dominio.
- [x] **Paso 5.2.** Crear el mapper y adaptar el repositorio. Conserva la búsqueda por nombre y categoría.
  - Commit: `refactor(catalog): separar persistencia con mapper y repositorio`
  - Terminado cuando: el repositorio devuelve entidades y conserva el alcance y los filtros.
- [x] **Paso 5.3.** Crear un caso de uso por operación: crear, listar, consultar, editar y desactivar. Conectarlos en `dependencies.py` y en las rutas.
  - Commit: `refactor(catalog): dividir el servicio en casos de uso`
  - Terminado cuando: las rutas usan los casos nuevos, `application/` no importa FastAPI ni ORM y OpenAPI es idéntico.
- [x] **Paso 5.4.** Definir los schemas HTTP en `presentation/` y dejar los DTO en `application/`.
  - Commit: `refactor(catalog): separar schemas HTTP de los DTO`
  - Terminado cuando: cada capa usa sus propios tipos y OpenAPI es idéntico.
- [x] **Paso 5.5.** Eliminar el servicio anterior y lo que quede sin uso.
  - Commit: `refactor(catalog): retirar el servicio anterior`
  - Terminado cuando: el módulo sale de la lista de excepciones de la prueba de arquitectura.

**Prueba de cierre:** un `USER` consulta pero no edita; un `ADMIN` desactiva y reactiva.

### Etapa 6. Clientes

- **Objetivo:** `customers` cumple el estándar completo sin cambiar su contrato.
- **Rama:** `etapa-06-clientes`

- [x] **Paso 6.1.** Crear en `domain/` la entidad `Customer`, sus excepciones y el contrato del repositorio. Aún sin conectar.
  - Commit: `refactor(customers): agregar entidad, excepciones y contrato`
  - Terminado cuando: la suite sigue en verde y `domain/` solo importa la biblioteca estándar y su dominio.
- [x] **Paso 6.2.** Crear el mapper y adaptar el repositorio. El alcance por responsable se mantiene en SQL.
  - Commit: `refactor(customers): separar persistencia con mapper y repositorio`
  - Terminado cuando: el repositorio devuelve entidades y conserva el alcance y los filtros.
- [x] **Paso 6.3.** Crear un caso de uso por operación: crear, listar, consultar, editar y archivar. Conectarlos en `dependencies.py` y en las rutas.
  - Commit: `refactor(customers): dividir el servicio en casos de uso`
  - Terminado cuando: las rutas usan los casos nuevos, `application/` no importa FastAPI ni ORM y OpenAPI es idéntico.
- [x] **Paso 6.4.** Definir los schemas HTTP en `presentation/` y dejar los DTO en `application/`.
  - Commit: `refactor(customers): separar schemas HTTP de los DTO`
  - Terminado cuando: cada capa usa sus propios tipos y OpenAPI es idéntico.
- [x] **Paso 6.5.** Eliminar el servicio anterior y lo que quede sin uso.
  - Commit: `refactor(customers): retirar el servicio anterior`
  - Terminado cuando: el módulo sale de la lista de excepciones de la prueba de arquitectura.
- [x] **Paso 6.6.** Registrar quién reasigna o archiva y sobre qué registro.
  - Commit: `feat(customers): registrar operaciones sensibles`
  - Terminado cuando: el log contiene actor y registro, sin datos personales.

**Prueba de cierre:** archivar un cliente, comprobar que no admite recursos nuevos (409) y reactivarlo.

### Etapa 7. Contactos

- **Objetivo:** `contacts` cumple el estándar completo sin cambiar su contrato.
- **Rama:** `etapa-07-contactos`

- [x] **Paso 7.1.** Crear en `domain/` la entidad `Contact`, sus excepciones y el contrato del repositorio. Aún sin conectar.
  - Commit: `refactor(contacts): agregar entidad, excepciones y contrato`
  - Terminado cuando: la suite sigue en verde y `domain/` solo importa la biblioteca estándar y su dominio.
- [x] **Paso 7.2.** Crear el mapper y adaptar el repositorio. Conserva el alcance a través del cliente.
  - Commit: `refactor(contacts): separar persistencia con mapper y repositorio`
  - Terminado cuando: el repositorio devuelve entidades y conserva el alcance y los filtros.
- [x] **Paso 7.3.** Crear un caso de uso por operación: crear, listar, consultar, editar y desactivar. Conectarlos en `dependencies.py` y en las rutas.
  - Commit: `refactor(contacts): dividir el servicio en casos de uso`
  - Terminado cuando: las rutas usan los casos nuevos, `application/` no importa FastAPI ni ORM y OpenAPI es idéntico.
- [x] **Paso 7.4.** Definir los schemas HTTP en `presentation/` y dejar los DTO en `application/`.
  - Commit: `refactor(contacts): separar schemas HTTP de los DTO`
  - Terminado cuando: cada capa usa sus propios tipos y OpenAPI es idéntico.
- [x] **Paso 7.5.** Eliminar el servicio anterior y lo que quede sin uso.
  - Commit: `refactor(contacts): retirar el servicio anterior`
  - Terminado cuando: el módulo sale de la lista de excepciones de la prueba de arquitectura.

**Prueba de cierre:** desactivar un contacto y comprobar que no se puede elegir en un registro nuevo.

### Etapa 8. Interacciones

- **Objetivo:** `interactions` cumple el estándar completo sin cambiar su contrato.
- **Rama:** `etapa-08-interacciones`

- [x] **Paso 8.1.** Crear en `domain/` la entidad `Interaction`, sus excepciones y el contrato del repositorio. Aún sin conectar.
  - Commit: `refactor(interactions): agregar entidad, excepciones y contrato`
  - Terminado cuando: la suite sigue en verde y `domain/` solo importa la biblioteca estándar y su dominio.
- [x] **Paso 8.2.** Crear el mapper y adaptar el repositorio. Conserva los filtros por fecha.
  - Commit: `refactor(interactions): separar persistencia con mapper y repositorio`
  - Terminado cuando: el repositorio devuelve entidades y conserva el alcance y los filtros.
- [x] **Paso 8.3.** Crear un caso de uso por operación: crear, listar, consultar y editar. Conectarlos en `dependencies.py` y en las rutas.
  - Commit: `refactor(interactions): dividir el servicio en casos de uso`
  - Terminado cuando: las rutas usan los casos nuevos, `application/` no importa FastAPI ni ORM y OpenAPI es idéntico.
- [x] **Paso 8.4.** Definir los schemas HTTP en `presentation/` y dejar los DTO en `application/`.
  - Commit: `refactor(interactions): separar schemas HTTP de los DTO`
  - Terminado cuando: cada capa usa sus propios tipos y OpenAPI es idéntico.
- [x] **Paso 8.5.** Eliminar el servicio anterior y lo que quede sin uso.
  - Commit: `refactor(interactions): retirar el servicio anterior`
  - Terminado cuando: el módulo sale de la lista de excepciones de la prueba de arquitectura.

**Prueba de cierre:** el historial filtra por cliente y fecha, y rechaza un contacto de otro cliente.

### Etapa 9. Citas

- **Objetivo:** `appointments` cumple el estándar completo sin cambiar su contrato.
- **Rama:** `etapa-09-citas`

- [x] **Paso 9.1.** Crear en `domain/` la entidad `Appointment`, con la regla de que el final sea posterior al inicio, sus excepciones y el contrato del repositorio. Aún sin conectar.
  - Commit: `refactor(appointments): agregar entidad, excepciones y contrato`
  - Terminado cuando: la suite sigue en verde y `domain/` solo importa la biblioteca estándar y su dominio.
- [x] **Paso 9.2.** Crear el mapper y adaptar el repositorio. Conserva los filtros por fecha.
  - Commit: `refactor(appointments): separar persistencia con mapper y repositorio`
  - Terminado cuando: el repositorio devuelve entidades y conserva el alcance y los filtros.
- [x] **Paso 9.3.** Crear un caso de uso por operación: crear, listar, consultar y editar. Conectarlos en `dependencies.py` y en las rutas.
  - Commit: `refactor(appointments): dividir el servicio en casos de uso`
  - Terminado cuando: las rutas usan los casos nuevos, `application/` no importa FastAPI ni ORM y OpenAPI es idéntico.
- [x] **Paso 9.4.** Definir los schemas HTTP en `presentation/` y dejar los DTO en `application/`.
  - Commit: `refactor(appointments): separar schemas HTTP de los DTO`
  - Terminado cuando: cada capa usa sus propios tipos y OpenAPI es idéntico.
- [x] **Paso 9.5.** Eliminar el servicio anterior y lo que quede sin uso.
  - Commit: `refactor(appointments): retirar el servicio anterior`
  - Terminado cuando: el módulo sale de la lista de excepciones de la prueba de arquitectura.

**Prueba de cierre:** crear y mover una cita; rechaza un final anterior al inicio.

### Etapa 10. Tickets

- **Objetivo:** `tickets` cumple el estándar completo sin cambiar su contrato.
- **Rama:** `etapa-10-tickets`

- [x] **Paso 10.1.** Crear en `domain/` la entidad `Ticket` y la política de transiciones en `policies/`, sus excepciones y el contrato del repositorio. Aún sin conectar.
  - Commit: `refactor(tickets): agregar entidad, excepciones y contrato`
  - Terminado cuando: la suite sigue en verde y `domain/` solo importa la biblioteca estándar y su dominio.
- [x] **Paso 10.2.** Crear el mapper y adaptar el repositorio. Conserva la búsqueda y los filtros.
  - Commit: `refactor(tickets): separar persistencia con mapper y repositorio`
  - Terminado cuando: el repositorio devuelve entidades y conserva el alcance y los filtros.
- [x] **Paso 10.3.** Crear un caso de uso por operación: crear, listar, consultar y editar. Conectarlos en `dependencies.py` y en las rutas.
  - Commit: `refactor(tickets): dividir el servicio en casos de uso`
  - Terminado cuando: las rutas usan los casos nuevos, `application/` no importa FastAPI ni ORM y OpenAPI es idéntico.
- [x] **Paso 10.4.** Definir los schemas HTTP en `presentation/` y dejar los DTO en `application/`.
  - Commit: `refactor(tickets): separar schemas HTTP de los DTO`
  - Terminado cuando: cada capa usa sus propios tipos y OpenAPI es idéntico.
- [x] **Paso 10.5.** Eliminar el servicio anterior y lo que quede sin uso.
  - Commit: `refactor(tickets): retirar el servicio anterior`
  - Terminado cuando: el módulo sale de la lista de excepciones de la prueba de arquitectura.
- [x] **Paso 10.6.** Impedir que dos ediciones simultáneas se pisen.
  - Commit: `fix(tickets): proteger cambios de estado simultáneos`
  - Terminado cuando: un cambio basado en un estado ya modificado devuelve 409.
- [x] **Paso 10.7.** Registrar quién reasigna una cita o un ticket y sobre qué registro.
  - Commit: `feat(crm): registrar reasignaciones de citas y tickets`
  - Terminado cuando: el log contiene actor, registro y responsables, sin datos personales.

**Prueba de cierre:** recorrido abierto → resuelto → cerrado → reabierto; rechaza abierto → cerrado.

### Etapa 11. Comentarios de tickets

- **Objetivo:** `ticket_comments` cumple el estándar completo sin cambiar su contrato.
- **Rama:** `etapa-11-comentarios`
- **Antes de empezar:** etapa 10 terminada, porque depende de tickets.

- [x] **Paso 11.1.** Crear en `domain/` la entidad `TicketComment`, sus excepciones y el contrato del repositorio. Aún sin conectar.
  - Commit: `refactor(ticket_comments): agregar entidad, excepciones y contrato`
  - Terminado cuando: la suite sigue en verde y `domain/` solo importa la biblioteca estándar y su dominio.
- [x] **Paso 11.2.** Crear el mapper y adaptar el repositorio. La consulta que une ticket y cliente pasa a `queries/`.
  - Commit: `refactor(ticket_comments): separar persistencia con mapper y repositorio`
  - Terminado cuando: el repositorio devuelve entidades y conserva el alcance y los filtros.
- [x] **Paso 11.3.** Crear un caso de uso por operación: crear, listar, consultar y editar. Conectarlos en `dependencies.py` y en las rutas.
  - Commit: `refactor(ticket_comments): dividir el servicio en casos de uso`
  - Terminado cuando: las rutas usan los casos nuevos, `application/` no importa FastAPI ni ORM y OpenAPI es idéntico.
- [x] **Paso 11.4.** Definir los schemas HTTP en `presentation/` y dejar los DTO en `application/`.
  - Commit: `refactor(ticket_comments): separar schemas HTTP de los DTO`
  - Terminado cuando: cada capa usa sus propios tipos y OpenAPI es idéntico.
- [x] **Paso 11.5.** Eliminar el servicio anterior y lo que quede sin uso.
  - Commit: `refactor(ticket_comments): retirar el servicio anterior`
  - Terminado cuando: el módulo sale de la lista de excepciones de la prueba de arquitectura.

**Prueba de cierre:** comentar en un ticket propio y recibir 404 en uno ajeno.

### Etapa 12. Autenticación

- **Objetivo:** `auth` cumple el estándar. Va al final para aplicar un patrón ya probado en la parte más delicada.
- **Rama:** `etapa-12-autenticacion`

- [x] **Paso 12.1.** Crear entidad, excepciones y contrato del refresh token.
  - Commit: `refactor(auth): agregar entidad, excepciones y contrato`
  - Terminado cuando: la suite sigue en verde.
- [x] **Paso 12.2.** Crear el mapper y adaptar el repositorio.
  - Commit: `refactor(auth): separar la persistencia del refresh token`
  - Terminado cuando: el repositorio devuelve entidades.
- [x] **Paso 12.3.** Definir el puerto que emite y lee tokens.
  - Commit: `refactor(auth): desacoplar la emisión de tokens`
  - Terminado cuando: `application/` no importa JWT ni configuración.
- [x] **Paso 12.4.** Crear un caso de uso para login, refresh y logout.
  - Commit: `refactor(auth): dividir el servicio en casos de uso`
  - Terminado cuando: códigos, mensajes y OpenAPI no cambian.
- [x] **Paso 12.5.** Guardar el login en una sola transacción (refresh ya lo hace desde 2.3).
  - Commit: `fix(auth): guardar la sesión en una sola transacción`
  - Terminado cuando: un fallo intermedio no deja datos a medias.
- [x] **Paso 12.6.** Retirar `app/core/security.py` y lo que quede sin uso.
  - Commit: `refactor(auth): retirar la fachada de seguridad`
  - Terminado cuando: nadie importa `app/core/security.py`.

- [x] **Paso 12.7.** Igualar el trabajo del login cuando el correo no existe.
  - Commit: `fix(auth): no revelar por tiempo si un correo existe`
  - Terminado cuando: ambos casos verifican una contraseña.
- [x] **Paso 12.8.** Mover a la capa HTTP los schemas y filtros comunes de `shared/crm`.
  - Commit: `refactor(crm): separar los schemas comunes de la aplicación`
  - Terminado cuando: la lista de excepciones de arquitectura queda vacía.

**Prueba de cierre:** entrar, renovar y salir; desactivar una cuenta y confirmar que no entra.

### Etapa 13. Producción

- **Estado:** aplazada. No se trabaja en despliegue ni integración continua hasta que se decida retomarla; las demás etapas no dependen de ella.
- **Objetivo:** poder publicar de forma segura.
- **Rama:** `etapa-13-produccion`
- **Antes de empezar:** dominio, servidor y destino de las copias definidos.

- [ ] **Paso 13.1.** Configurar dominio y certificados en Nginx.
  - Commit: `chore(deploy): configurar dominio y certificados`
  - Terminado cuando: HTTPS funciona en un entorno previo.
- [ ] **Paso 13.2.** Ajustar las conexiones por worker al máximo de PostgreSQL.
  - Commit: `fix(db): ajustar el pool de conexiones`
  - Terminado cuando: el total posible queda por debajo del máximo.
- [ ] **Paso 13.3.** Dar efecto a `ENVIROMENT` y cerrar `/docs` en producción.
  - Commit: `fix(core): aplicar la configuración por entorno`
  - Terminado cuando: `/docs` responde 404 en producción.
- [ ] **Paso 13.4.** Fijar versiones y retirar dependencias sobrantes.
  - Commit: `chore(deps): fijar versiones y limpiar dependencias`
  - Terminado cuando: la imagen se construye con versiones exactas.
- [ ] **Paso 13.5.** Crear el primer administrador mediante un comando seguro.
  - Commit: `feat(users): crear el administrador inicial`
  - Terminado cuando: no requiere editar la base ni deja contraseñas en el log.
- [ ] **Paso 13.6.** Automatizar copias de seguridad.
  - Commit: `chore(deploy): agregar copias de seguridad`
  - Terminado cuando: una restauración se probó con éxito.
- [ ] **Paso 13.7.** Ejecutar pruebas, Ruff y migraciones sobre PostgreSQL en cada push.
  - Commit: `ci: verificar pruebas, estilo y migraciones`
  - Terminado cuando: un cambio que rompe una prueba queda marcado en rojo.

**Prueba de cierre:** recorrido completo del front en un entorno previo.

### Etapa 14. Crecimiento

Métricas, búsqueda con `pg_trgm` y las funciones que pida el front. Cada una tendrá su propia etapa y rama.

## Trabajo del front

### Qué se puede diseñar ya

Las rutas responden y su contrato está en `/docs` y en `docs/openapi.json`. Orden sugerido para pantallas:

| Orden | Pantalla | Rutas bajo `/api/v1` | Estado |
| --- | --- | --- | --- |
| 1 | Login y sesión | `/auth/login`, `/auth/refresh`, `/auth/logout` | Integrar |
| 2 | Registro y perfil | `/auth/register`, `/users/me`, `/users/me/password` | Integrar. Nombres hasta 255 caracteres y contraseña de 8 a 128; un campo desconocido devuelve 422. Eliminar cuenta: tratar el 409. Cambiar contraseña: guardar los tokens de la respuesta |
| 3 | Catálogo de servicios | `/services` | Integrar |
| 4 | Clientes: lista, ficha y formulario | `/customers` | Integrar |
| 5 | Contactos, dentro de la ficha | `/contacts?customer_id=` | Integrar |
| 6 | Historial del cliente | `/interactions?customer_id=` | Integrar |
| 7 | Agenda y citas | `/appointments?starts_from=&starts_until=` | Integrar. Selector de responsable: `/users/assignable` |
| 8 | Tickets: lista, detalle y estado | `/tickets` | Integrar. Selector de responsable: `/users/assignable` |
| 9 | Comentarios del ticket | `/ticket-comments?ticket_id=` | Integrar |
| 10 | Administración de usuarios | `/admin` | Integrar. Borrar: tratar el 409 y ofrecer desactivar. Borrar, desactivar o quitar el rol al último administrador activo también devuelve 409 |

«Integrar» significa que las pruebas de integración de esa parte pasan con SQLite. Falta comprobarlo desde un navegador y contra PostgreSQL.

### Reglas que el front debe conocer

- **Login:** se envía como formulario (`application/x-www-form-urlencoded`), con el correo en `username`. Credenciales incorrectas devuelven 400, no 401. El correo no distingue mayúsculas.
- **Tokens:** el de acceso dura 60 minutos y el de renovación 7 días, por defecto. Cada renovación entrega uno nuevo que reemplaza al anterior. Haz una sola renovación a la vez: reutilizar uno viejo cierra la sesión.
- **Orígenes permitidos por defecto:** `http://localhost:3000` y `http://localhost:5173`.
- **Listados:** `limit` (máximo 100) y `offset`; responden `items`, `total`, `limit` y `offset`. Las citas aceptan `order_by=starts_at` y `order=asc|desc`.
- **Nombres relacionados:** contactos, interacciones, citas y tickets incluyen campos `*_name` junto a cada identificador; los clientes, `assigned_to_name`, y los comentarios, `author_name`. Son solo de lectura: enviarlos en un alta o edición devuelve 422.
- **Fechas:** siempre con zona horaria, por ejemplo `2027-01-15T10:00:00Z`.
- **Edición parcial:** enviar solo lo que cambia. `null` borra un campo opcional y se rechaza en uno obligatorio.
- **Ediciones simultáneas:** reenviar en `expected_updated_at` el texto exacto de `updated_at`, sin convertirlo con `Date`. Un 409 `Record was modified` indica que hay que recargar el registro. Detalle en [CRM.md](CRM.md#ediciones-simultáneas).
- **Ticket:** mostrar solo los estados siguientes permitidos, según [CRM.md](CRM.md#estados-de-tickets).
- **Comentarios:** mostrar «Editar» solo al autor (`author_user_id`) o a un `ADMIN`; en otro caso la API responde 403.
- **404:** también significa «sin acceso».

Los errores tienen cuatro formas; conviene un único intérprete:

| Código | Cuerpo |
| --- | --- |
| 400, 401, 403, 404, 409 y algunos 422 | `{"detail": "texto"}` |
| 422 de validación | `{"error": "Validation Error", "details": [{"field", "message"}]}` |
| 429 | `{"error": "Rate limit exceeded: ..."}` |
| 500 | `{"error", "message"}`, con texto genérico. Para reportarlo, usar la cabecera `X-Request-ID` |

### Carencias que condicionan el diseño

La API todavía no ofrece lo siguiente, y no está programado:

1. **Recuperar una contraseña olvidada** y verificar el correo: requieren un servicio de envío. Cambiarla con la sesión iniciada ya es posible (`POST /users/me/password`).
2. **Indicadores para un panel** de inicio.
3. **Orden configurable** en los listados, salvo el de citas por `starts_at`, y búsqueda por texto en citas e interacciones.

### Comprobación por módulo

Repetir al terminar cada módulo:

- [ ] Crear, listar, abrir y editar.
- [ ] Filtros, búsqueda si existe, y cambio de página.
- [ ] Mensaje correcto al enviar un dato inválido.
- [ ] Un `USER` no ve registros de clientes ajenos; un `ADMIN` sí.
- [ ] La acción propia del módulo:

| Módulo | Acción |
| --- | --- |
| `users` y `auth` | Entrar, renovar, salir; desactivar una cuenta y confirmar que no entra |
| `catalog` | Un `USER` consulta pero no edita; desactivar y reactivar |
| `customers` | Archivar, comprobar que no admite recursos nuevos (409) y reactivar |
| `contacts` | Desactivar; no se puede elegir en un registro nuevo |
| `interactions` | Rechaza un contacto de otro cliente |
| `appointments` | Rechaza un final anterior al inicio |
| `tickets` | Recorrido abierto → resuelto → cerrado → reabierto; rechaza abierto → cerrado |
| `ticket_comments` | Comentar en un ticket propio; 404 en uno ajeno; 403 al editar un comentario de otra persona |

## Riesgos

| Riesgo | Cómo se reduce |
| --- | --- |
| Cambiar una respuesta sin notarlo | Comparar OpenAPI y conservar las pruebas HTTP en cada commit |
| Perder el alcance por cliente al cambiar un repositorio | Pruebas de acceso ajeno obligatorias en el segundo paso de cada módulo |
| Diferencias entre SQLite y PostgreSQL | Ejecutar `verify_crm_migration` en local al cerrar cada etapa que toque persistencia |
| Dos estructuras conviviendo mucho tiempo | Terminar un módulo antes de empezar otro; lista de excepciones decreciente |
| El front depende de una carencia | Decidir las prioridades de la decisión C antes de diseñar tickets y agenda |

## Decisiones pendientes

- **A. Borrado de usuarios.** Resuelta: se elimina la cuenta con sus sesiones; con historial CRM responde 409 y solo puede desactivarse.
- **B. Administradores.** Resuelta: siempre queda al menos un administrador activo; borrarlo, desactivarlo o quitarle el rol responde 409.
- **C. Carencias del front.** Resuelta: la etapa 4 añade la lista de empleados y los nombres relacionados.
- **D. Herramientas (bloquea 1.4).** Aprobar Ruff como dependencia de desarrollo. La integración continua se decidirá al retomar la etapa 13.
