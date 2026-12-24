# Tareas 001 — MVP: calendario de turnos, kilómetros y reparto de gastos

**Spec:** `spec.md` · **Plan:** `plan.md` · **Constitución:** `docs/constitution.md`

Reglas:
- Cada tarea dura como máximo 20–30 min y se hace en el orden indicado: cada una depende solo de las anteriores.
- Cada tarea de lógica incluye sus tests: se escriben primero y se terminan en verde (constitución, principio 4).
- Al cerrar cada tarea, `pytest -q` (y `npm run test` desde la fase F) deben pasar.
- Los tests llevan el id del criterio en el nombre (`test_ca_X_Y_...`).

---

## Fase 0 — Requisitos previos

- [x] **T00** Añadir a `spec.md` la sección "Dependencias" (Pillow, pytest-django, vue-router, vite-plugin-pwa, @vue/test-utils, jsdom) y resolver o aceptar las suposiciones de las dudas abiertas 1–7 (plan, sección 5). *Requiere tu petición explícita para tocar `spec.md`.*
  - RF: todos
  - Hecho cuando: `spec.md` tiene la sección "Dependencias" y cada duda abierta está resuelta o marcada como "suposición aceptada".

## Fase A — Esqueleto del proyecto

- [x] **T01** Crear `docker-compose.yml` con el servicio `db` (postgres:16), el volumen de datos y las variables de entorno en `.env.example`.
  - RF: —
  - Hecho cuando: `docker compose up db` arranca y `pg_isready` responde OK.
- [x] **T02** Crear el proyecto Django `backend/config` con DRF, conexión a PostgreSQL, `TIME_ZONE=Europe/Madrid`, `USE_TZ=True`, `LANGUAGE_CODE=es` y `MEDIA_ROOT`.
  - RF: —
  - Hecho cuando: `python manage.py migrate` termina sin errores contra la BD del contenedor.
- [x] **T03** Configurar `pytest` + `pytest-django` con un test de humo.
  - RF: —
  - Hecho cuando: `pytest -q` muestra `1 passed`.
- [x] **T04** Añadir los servicios `backend` y `frontend` a `docker-compose.yml`, con el volumen `media/`.
  - RF: —
  - Hecho cuando: `docker compose up` levanta los 3 servicios y `GET /api/v1/` responde (404 o 200, no un error de conexión).
- [x] **T05** Crear `common/errors.py` (`DomainError(code, message)`) y un manejador de excepciones de DRF con el formato de error común `{code, message, fields}`.
  - RF: todos
  - Hecho cuando: un test comprueba que lanzar `DomainError("X", "Mensaje")` en una vista devuelve el JSON con ese `code` y ese `message`.

## Fase B — Acceso (RF-11)

- [x] **T06** Crear la app `accounts` con `POST /auth/login`, `POST /auth/logout` y `GET /auth/me`, usando autenticación por sesión.
  - RF: RF-11
  - Hecho cuando: los tests `test_ca_11_1_*` pasan: el login es correcto, las credenciales erróneas dan 400 con mensaje en español y `me` sin sesión da 401.
- [x] **T07** Crear el permiso `IsCarMember` y aplicarlo por defecto a toda la API; crear los 2 usuarios con un comando de gestión `create_car_members`.
  - RF: RF-11
  - Hecho cuando: el test `test_ca_11_2_*` pasa (un tercer usuario recibe 403) y el comando crea exactamente 2 usuarios.

## Fase C — Turnos: modelo y reglas (RF-1…RF-3)

- [x] **T08** Crear el modelo `Shift` (owner, start, end, campos de km y de foto, FK `settlement` nula hasta crear `Settlement`), con su migración y el `CheckConstraint end > start`.
  - RF: RF-2, RF-5, RF-6
  - Hecho cuando: la migración se aplica y el test `test_ca_2_2_db_rejects_end_before_start` pasa.
- [x] **T09** Añadir la `ExclusionConstraint` (`tstzrange [)` con `&&`) a `Shift`.
  - RF: RF-2
  - Hecho cuando: insertar directamente por ORM dos turnos solapados da `IntegrityError` y dos turnos contiguos se guardan (tests `test_ca_2_3_db_*` y `test_ca_2_4_db_*`).
- [x] **T10** Crear `scheduling.check_overlap()` y `create_own_shift()`.
  - RF: RF-2
  - Hecho cuando: pasan los tests de CA-2.1 a CA-2.4: un minuto de solape se rechaza con un mensaje que nombra el turno en conflicto, los contiguos se permiten y el cruce de medianoche se permite.
- [x] **T11** Crear `scheduling.update_own_shift()` y `delete_own_shift()`, que dan `SHIFT_HAS_KM` si el turno ya tiene km.
  - RF: RF-3
  - Hecho cuando: pasan los tests `test_ca_3_1_*` y `test_ca_3_2_*` (incluido editar sin que el turno cuente como solape consigo mismo).
- [x] **T12** Crear el serializer y las vistas `GET /shifts?from&to`, `POST /shifts` (owner = yo), `PATCH /shifts/{id}` y `DELETE /shifts/{id}` (solo turnos propios).
  - RF: RF-1, RF-2, RF-3
  - Hecho cuando: los tests de API devuelven 201, 200, 204, 400 `INVALID_RANGE` y 409 `SHIFT_OVERLAP` según la tabla del plan, y `GET` devuelve el `status` derivado.

## Fase D — Aprobaciones (RF-4)

- [x] **T13** Crear el modelo `ShiftChangeRequest` con su migración.
  - RF: RF-4
  - Hecho cuando: la migración se aplica y existe una factory o fixture de prueba para crear peticiones.
- [x] **T14** Crear `approvals.propose()` para crear, modificar o borrar un turno ajeno; deja el turno original intacto.
  - RF: RF-4
  - Hecho cuando: pasan los tests `test_ca_4_1_*` y `test_ca_4_2_*`: la petición queda `pending` y el `Shift` no cambia.
- [x] **T15** Crear `approvals.approve()` (aplica el cambio con las validaciones de T10 o lo marca `auto_rejected` con motivo) y `reject()`.
  - RF: RF-4
  - Hecho cuando: pasan los tests `test_ca_4_3_*` (incluido el auto-rechazo por un solape aparecido después) y `test_ca_4_4_*`; aprobar una petición ya resuelta da `REQUEST_NOT_PENDING`.
- [x] **T16** Crear `approvals.withdraw()`, que solo puede usar quien hizo la propuesta.
  - RF: RF-4
  - Hecho cuando: pasa el test `test_ca_4_5_*` y que lo intente otro usuario da `NOT_REQUEST_AUTHOR`.
- [x] **T17** Conectar en la API: `POST/PATCH/DELETE /shifts` sobre un turno ajeno devuelve 202 con la petición; añadir `GET /shift-requests` y `POST /shift-requests/{id}/approve|reject|withdraw`.
  - RF: RF-1, RF-4
  - Hecho cuando: los tests de API cubren 202, 200, 403 y 409 de la tabla del plan, y `GET /shifts` incluye `pending_request_id`.

## Fase E — Kilómetros (RF-5, RF-6)

- [x] **T18** Añadir Pillow y validar `ImageField` (solo imágenes, máximo 10 MB, 413 si se pasa).
  - RF: RF-5, RF-6, RF-7
  - Hecho cuando: subir un `.txt` da 400 y una imagen de más de 10 MB da 413 (tests con imágenes generadas en memoria).
- [x] **T19** Crear `odometer.register_departure()` con el aviso `KM_GAP`.
  - RF: RF-5
  - Hecho cuando: pasan los tests de CA-5.1 a CA-5.3: sin foto o sin km da 400, una diferencia de km guarda el turno y devuelve el aviso, y otro usuario recibe `NOT_SHIFT_OWNER`.
- [x] **T20** Crear `odometer.register_return()` con el cálculo de `distance_km`.
  - RF: RF-6
  - Hecho cuando: pasan los tests de CA-6.1 a CA-6.3 (`KM_BELOW_START`, `NOT_DEPARTED`) y la BD rechaza `end_km < start_km`.
- [x] **T21** Crear las vistas `POST /shifts/{id}/departure` y `POST /shifts/{id}/return` (multipart).
  - RF: RF-5, RF-6
  - Hecho cuando: los tests de API devuelven 200 con `warnings`, 400, 403 y 409 según la tabla del plan.

## Fase F — Repostajes (RF-7)

- [x] **T22** Crear el modelo `Refuel` con su migración, el servicio de alta, edición y borrado, y la validación de importe y litros > 0.
  - RF: RF-7
  - Hecho cuando: pasan los tests `test_ca_7_1_*` (foto del ticket opcional) y `test_ca_7_2_*` (error por campo).
- [x] **T23** Crear las vistas `GET/POST /refuels` y `PATCH/DELETE /refuels/{id}`.
  - RF: RF-7
  - Hecho cuando: los tests de API pasan para 201, 200, 204, 400 por campo y 404.

## Fase G — Consumo, saldo y cierre (RF-8…RF-10)

- [x] **T24** Crear `summary.open_period_summary()`, que calcula los km por persona (solo turnos completos) y el consumo.
  - RF: RF-8
  - Hecho cuando: pasan los tests `test_ca_8_1_*` y `test_ca_8_2_*` (sin km, el consumo es `null`) y el turno en curso queda excluido.
- [x] **T25** Añadir el reparto en céntimos y el saldo deudor/acreedor a `open_period_summary()`.
  - RF: RF-9
  - Hecho cuando: pasa la tabla de tests de CA-9.1 y CA-9.2: con 0 km se reparte al 50 %, si solo conduce una persona paga el 100 %, con céntimos impares lo repartido suma exactamente el total, y saldo 0 no tiene deudor.
- [x] **T26** Crear la vista `GET /summary` con el texto del saldo en español ("Ana debe 30,43 € a Luis").
  - RF: RF-8, RF-9
  - Hecho cuando: el test de API comprueba la estructura de `summary` del plan y el formato con coma decimal.
- [x] **T27** Crear el modelo `Settlement`, con su migración, y conectar las FK `settlement` de `Shift` y `Refuel`.
  - RF: RF-10
  - Hecho cuando: la migración se aplica y `settlement` es nulo por defecto en ambos modelos.
- [x] **T28** Crear `closing.settle_accounts(expected_balance)`, que es transaccional y da `BALANCE_CHANGED` si el saldo no coincide.
  - RF: RF-9, RF-10
  - Hecho cuando: pasan los tests `test_ca_10_2_*` (se guarda la foto fija del saldo, los turnos en curso quedan en el periodo nuevo y el saldo nuevo es 0) y saldar sin datos está permitido.
- [x] **T29** Bloquear la edición de periodos cerrados con `PERIOD_CLOSED` en los servicios de turnos, km y repostajes.
  - RF: RF-10
  - Hecho cuando: pasan los tests `test_ca_10_3_*`: editar o borrar un turno, km o repostaje ya saldado da 409.
- [x] **T30** Crear las vistas `POST /settlements`, `GET /settlements` y `GET /settlements/{id}`.
  - RF: RF-10
  - Hecho cuando: los tests de API devuelven 201, 409 `BALANCE_CHANGED`, la lista del historial y 404.

## Fase H — Frontend: base

- [x] **T31** Crear `frontend/` con Vite + Vue 3, vue-router, Vitest, @vue/test-utils y jsdom, y el proxy `/api` hacia Django.
  - RF: —
  - Hecho cuando: `npm run dev` sirve la app y `npm run test` pasa con un test de humo.
- [x] **T32** Crear el cliente `api/`: una función por endpoint, que traduce el error común `{code, message}` y el 202 a "Pendiente de aprobación".
  - RF: todos
  - Hecho cuando: los tests de Vitest con `fetch` simulado pasan para 200, 202, 400 y 409.
- [x] **T33** Crear `utils/validation.js` (campos obligatorios, números > 0, entero ≥ 0, fin > inicio).
  - RF: RF-2, RF-5, RF-6, RF-7
  - Hecho cuando: los tests de Vitest cubren cada regla con casos válidos e inválidos.
- [x] **T34** Crear `useAuth`, `LoginView` y una protección de rutas que redirige al login sin sesión.
  - RF: RF-11
  - Hecho cuando: un test comprueba la redirección sin sesión y el login muestra en pantalla el mensaje de error del backend.

## Fase I — Frontend: pantallas

- [x] **T35** Crear `CalendarView` (mes) y `DayView` (turnos ordenados, color por persona, marca de pendiente).
  - RF: RF-1
  - Hecho cuando: el test del componente renderiza los turnos simulados ordenados por hora y distingue los confirmados de los pendientes.
- [x] **T36** Crear `ShiftForm` (crear y editar, propio o ajeno) con un aviso de "Pendiente de aprobación" si la respuesta es 202.
  - RF: RF-2, RF-3, RF-4
  - Hecho cuando: el test muestra el error de validación sin llamar a la API, muestra el `message` en un 409 y el aviso en un 202.
- [x] **T37** Crear `PendingRequestsBadge` y la lista de peticiones con los botones Aprobar, Rechazar y Retirar; consultar al abrir o enfocar la app.
  - RF: RF-4
  - Hecho cuando: el test muestra el número de pendientes y cada botón llama al endpoint correcto.
- [x] **T38** Crear `OdometerForm` (km + cámara o galería, reducción de la foto a unos 1600 px) para la salida y la vuelta.
  - RF: RF-5, RF-6
  - Hecho cuando: el test comprueba que sin foto no se envía, que el `warning` de KM_GAP se muestra sin bloquear y que el error `KM_BELOW_START` se muestra.
- [x] **T39** Crear `RefuelForm` y la lista de repostajes del periodo.
  - RF: RF-7
  - Hecho cuando: el test comprueba que la foto del ticket es opcional y que se muestran los errores por campo.
- [x] **T40** Crear `SummaryView` (consumo o "Sin datos suficientes", km, pagado, corresponde, saldo) y `ConfirmDialog` para "Saldar cuentas".
  - RF: RF-8, RF-9, RF-10
  - Hecho cuando: el test comprueba que el diálogo muestra el saldo antes de confirmar y envía `expected_balance`, y que en un 409 `BALANCE_CHANGED` recarga el resumen.
- [x] **T41** Crear `HistoryView` con la lista y el detalle de los periodos saldados.
  - RF: RF-10
  - Hecho cuando: el test renderiza el historial simulado con fechas, gasto, km por persona y saldo.

## Fase J — PWA y cierre

- [x] **T42** Configurar `vite-plugin-pwa` (manifest, iconos, instalable) y aplicar el ajuste mobile-first.
  - RF: RNF-1
  - Hecho cuando: Lighthouse marca la app como instalable y todas las pantallas se usan a 360 px de ancho sin scroll horizontal.
- [x] **T43** Revisar la trazabilidad: que cada CA-x.y tenga al menos un test.
  - RF: todos
  - Hecho cuando: `grep -r "ca_"` encuentra todos los ids de CA-1.1 a CA-11.2 y `pytest -q` y `npm run test` pasan.
- [ ] **T44** Hacer en el móvil, con `docker compose up`, el recorrido completo: reservar → proponer cambio → aprobar con la otra cuenta → salida y vuelta con foto → repostar → resumen → saldar → historial.
  - RF: todos
  - Hecho cuando: todos los pasos funcionan sin errores y los textos están en español (criterios de finalización de la spec).
