# Flujo de pruebas manuales

Recorrido para comprobar el CRM desde el navegador con cuentas ficticias. Para el flujo interno de la aplicación, véase [FLUJO_API.md](FLUJO_API.md); para las reglas de negocio, [CRM.md](CRM.md).

Los resultados indicados son los esperados según el código. Marca cada casilla al comprobarla.

## Cuentas de prueba

Existen solo en la base local de Docker.

| Cuenta | Nombre | Rol | Para probar |
| --- | --- | --- | --- |
| `prueba.admin@example.com` | Prueba Administrador | `ADMIN` | Ve todo y reasigna clientes |
| `prueba.ana@example.com` | Ana Prueba | `USER` | Trabaja con sus propios clientes |
| `prueba.luis@example.com` | Luis Prueba | `USER` | No ve los clientes de Ana |

Las tres comparten contraseña. No se escribe aquí porque este archivo se versiona: guárdala en tu gestor de contraseñas.

### Crearlas en otra base local

1. Registra la cuenta de administrador en `http://localhost:3000/registro`. Todo registro nace como `USER`.
2. Asciéndela desde PowerShell, **solo en una base local**:

   ```powershell
   "update users set role='ADMIN' where email='prueba.admin@example.com'" | docker exec -i jireh_crm_api_postgres sh -c 'psql -U $POSTGRES_USER -d $POSTGRES_DB'
   ```

   Debe responder `UPDATE 1`.
3. Crea a Ana y a Luis con `POST /api/v1/admin` desde `/docs`, o en `/registro`. El registro admite 3 altas por hora.

## Preparación

| Servicio | Dirección |
| --- | --- |
| Front (`../JirehFrontend`, `npm run dev`) | `http://localhost:3000` |
| API | `http://localhost:8000/api/v1` |
| Documentación interactiva | `http://localhost:8000/docs` |

1. Actualiza la API al código actual. La reinicia y conserva los datos:

   ```powershell
   docker compose up -d --build api
   ```

2. Comprueba que `http://localhost:8000/api/v1/health/ready` responde 200.
3. Usa una ventana normal para Ana y otra de incógnito para Luis o el administrador: las pestañas de una misma ventana comparten sesión.
4. El límite es de 5 inicios de sesión por minuto **entre todas las cuentas**, porque el front llega a la API desde una sola IP. Si aparece «Demasiados intentos», espera un minuto.

## Recorrido

Sigue el orden: cada parte usa los datos de la anterior.

### 1. Ana: trabajo diario

- [ ] Inicia sesión. La lista de clientes está vacía.
- [ ] Crea el cliente «Empresa Demo» con estado Activo. Queda asignado a Ana.
- [ ] Registra una interacción.
- [ ] Crea una cita.
- [ ] Intenta crear una cita que termina antes de empezar. Se rechaza.
- [ ] Crea un ticket y ábrelo. Desde «Abierto» no se ofrece «Cerrado».
- [ ] Cámbialo a Resuelto, a Cerrado y de nuevo a Abierto.
- [ ] Añade un comentario.
- [ ] Copia la URL del ticket para la parte 2.

### 2. Luis: aislamiento

- [ ] Inicia sesión. No aparece «Empresa Demo», ni al buscarla.
- [ ] Abre la URL del ticket de Ana. Indica que no existe o que no tiene acceso (404).

### 3. Administrador: reasignación

- [ ] Inicia sesión. Ve «Empresa Demo» y los clientes de otras personas. Edita solo el de prueba.
- [ ] Cambia el responsable a Luis.
- [ ] Recarga la sesión de Luis. Ve el cliente con todo su historial.
- [ ] Recarga la sesión de Ana. Ya no lo ve.

### 4. Luis: archivado

- [ ] Cambia el cliente a Archivado. Conserva el historial y no permite registros nuevos.
- [ ] Comenta el ticket existente. Se guarda.
- [ ] Devuelve el cliente a Activo y crea otra interacción. Se guarda.

### 5. Cuenta desactivada, en `/docs`

- [ ] Autorízate como administrador: el correo va en `username`.
- [ ] Busca el `id` de Luis en `GET /api/v1/admin`.
- [ ] Envía `{"is_active": false}` a `PATCH /api/v1/admin/{user_id}`. Luis ya no puede entrar.
- [ ] Envía `{"is_active": true}`. Luis vuelve a entrar.

### 6. Sin pantalla todavía, en `/docs`

- [ ] **Permisos:** como Ana, `GET /api/v1/admin` responde 403.
- [ ] **Catálogo:** como Ana, `GET /api/v1/services` responde 200 y `POST /api/v1/services` responde 403.
- [ ] **Contactos:** como Luis, crea uno en «Empresa Demo» y desactívalo. Al usarlo en una interacción nueva, se rechaza.

## Si algo falla

| Síntoma | Causa probable |
| --- | --- |
| «Demasiados intentos» o 429 | Límite de peticiones: espera un minuto |
| Falta `/users/assignable` o los campos `*_name` | La imagen de la API es antigua: repite la preparación |
| «No pudimos conectar con el servidor» | La API está detenida o devolvió un error 500 |
| 404 en un registro que existe | La cuenta no es responsable del cliente |

Para un error 500, busca en `docker compose logs api` el valor de la cabecera `X-Request-ID`.

## Al terminar

Archiva «Empresa Demo» y desactiva las cuentas de prueba desde `/docs`. Una cuenta con historial no se puede borrar (409), y siempre debe quedar al menos un administrador activo.
