# Plan 001 — MVP: calendario de turnos, kilómetros y reparto de gastos

**Spec:** `specs/001-calendario-km-mvp/spec.md` · **Constitución:** `docs/constitution.md` · **Fecha:** 2026-12-24

> Adaptación de la plantilla: este proyecto es una app web con API REST, no un CLI. Por eso el "contrato de la app" son endpoints HTTP con sus respuestas y códigos de estado (no comandos ni códigos de salida). Además, el algoritmo central no es una "racha", sino el **reparto de gastos** y la **detección de solapamientos**.

---

## 0. Requisitos previos (constitución, principios 1 y 2)

Antes de implementar, la spec debe declarar estas dependencias, que no forman parte del stack base:

| Dependencia | Para qué | RF |
|---|---|---|
| `Pillow` | Validar las fotos con `ImageField` | RF-5, RF-6, RF-7 |
| `pytest-django` | Ejecutar los tests de Django con `pytest -q` | Todos |
| `vue-router` | Navegación entre pantallas | RF-1…RF-11 |
| `vite-plugin-pwa` | Instalar la app en el móvil (PWA) | RNF-1 |
| `@vue/test-utils`, `jsdom` | Tests de componentes con Vitest | Todos (frontend) |

**Acción:** añadir una sección "Dependencias" a `spec.md` (requiere tu petición explícita, según `agents.md`).

---

## 1. Estructura de módulos

```
backend/
  config/                 # settings, urls, wsgi (TZ = Europe/Madrid, USE_TZ = True)
  accounts/               # login/logout/me                                   → RF-11
  shifts/
    models.py             # Shift, ShiftChangeRequest                          → RF-1…RF-6
    services/
      scheduling.py       # create/update/delete, overlap check                → RF-2, RF-3
      approvals.py        # propose/approve/reject/withdraw                    → RF-4
      odometer.py         # departure/return, km gap warning                  → RF-5, RF-6
    serializers.py, views.py, urls.py   # capa fina: validan formato y delegan en services
  fuel/
    models.py             # Refuel                                             → RF-7
    services.py
  settlements/
    models.py             # Settlement                                         → RF-10
    services/
      summary.py          # consumption + balance (cálculo puro)               → RF-8, RF-9
      closing.py          # settle_accounts()                                  → RF-10
  common/
    errors.py             # DomainError(code, message_es) → respuesta HTTP uniforme
    permissions.py        # IsCarMember                                        → RF-11
frontend/
  src/
    api/                  # cliente HTTP: una función por endpoint, sin lógica de negocio
    views/                # LoginView, CalendarView, DayView, ShiftView,
                          # RefuelView, SummaryView, HistoryView
    components/           # ShiftCard, ShiftForm, OdometerForm (km + cámara),
                          # RefuelForm, PendingRequestsBadge, ConfirmDialog
    composables/          # useAuth, usePendingRequests (estado compartido sin Pinia)
    utils/validation.js   # validación de formularios (solo formato, sin reglas de negocio)
docker-compose.yml        # db (postgres:16), backend, frontend; volumen media/
```

**Regla (constitución, principio 3):** todo cálculo (solapes, km recorridos, consumo, reparto) está en `services/` del backend. Vue solo valida el formato (campos obligatorios, números > 0, fin > inicio) para avisar antes, y el backend vuelve a validarlo todo.

---

## 2. Modelo de datos

Persistencia en PostgreSQL mediante Django ORM, con cada cambio en su migración (constitución, principio 5). Los importes se guardan en `Decimal`; el cálculo del reparto trabaja en céntimos enteros.

| Entidad | Campos | RF |
|---|---|---|
| **User** (Django) | id, username, first_name | RF-11 |
| **Shift** | id, owner→User, start, end (datetime), start_km?, start_photo?, end_km?, end_photo?, settlement→Settlement? , created_at | RF-1…RF-3, RF-5, RF-6, RF-10 |
| **ShiftChangeRequest** | id, action (`create`/`update`/`delete`), shift→Shift? , target_owner→User, requested_by→User, proposed_start?, proposed_end?, status (`pending`/`approved`/`rejected`/`withdrawn`/`auto_rejected`), reason?, created_at, resolved_at? | RF-4 |
| **Refuel** | id, date, amount (Decimal 8,2), liters (Decimal 6,2), paid_by→User, ticket_photo?, created_by→User, settlement→Settlement? | RF-7 |
| **Settlement** | id, closed_at, closed_by→User, period_start, period_end, total_amount, liters, km_by_user (JSON), paid_by_user (JSON), share_by_user (JSON), debtor→User?, creditor→User?, balance_amount | RF-10 |

**Restricciones:**
- `Shift`: `end > start` (CheckConstraint) → CA-2.2.
- `Shift`: `ExclusionConstraint` sobre `tstzrange(start, end, '[)')` con `&&`. Así ningún par de turnos confirmados puede solaparse, ni siquiera con peticiones simultáneas; el intervalo semiabierto permite turnos contiguos → CA-2.3, CA-2.4.
- `Shift`: `end_km >= start_km` (CheckConstraint) → CA-6.2.
- `settlement = NULL` ⇒ pertenece al periodo abierto → CA-9.3.
- Los turnos pendientes de crear **no** existen en `Shift`, solo en `ShiftChangeRequest` → CA-4.2 (y la suposición de la duda abierta 1).

**Ejemplo JSON (tal y como lo devuelve la API):**

```json
{
  "shift": {
    "id": 42,
    "owner": { "id": 1, "name": "Ana" },
    "start": "2027-01-10T08:00:00+01:00",
    "end": "2027-01-10T14:00:00+01:00",
    "status": "in_progress",
    "departure": { "km": 81230, "photo_url": "/media/odometer/42-start.jpg" },
    "return": null,
    "distance_km": null,
    "pending_request_id": null,
    "editable": false
  },
  "shift_change_request": {
    "id": 7,
    "action": "update",
    "shift_id": 43,
    "target_owner": { "id": 2, "name": "Luis" },
    "requested_by": { "id": 1, "name": "Ana" },
    "proposed_start": "2027-01-10T15:00:00+01:00",
    "proposed_end": "2027-01-10T19:00:00+01:00",
    "status": "pending",
    "created_at": "2027-01-09T21:12:03+01:00"
  },
  "refuel": {
    "id": 15,
    "date": "2027-01-10",
    "amount": "52.30",
    "liters": "34.10",
    "paid_by": { "id": 2, "name": "Luis" },
    "ticket_photo_url": null
  },
  "summary": {
    "period_start": "2027-01-01T00:00:00+01:00",
    "total_amount": "52.30",
    "total_liters": "34.10",
    "consumption_l_100km": "6.2",
    "km_by_user": { "1": 320, "2": 230 },
    "paid_by_user": { "1": "0.00", "2": "52.30" },
    "share_by_user": { "1": "30.43", "2": "21.87" },
    "balance": { "debtor": 1, "creditor": 2, "amount": "30.43", "text": "Ana debe 30,43 € a Luis" }
  }
}
```

`status` de un turno se deriva: `scheduled` (sin km), `in_progress` (salida sin vuelta) o `completed`.

---

## 3. Algoritmos (pseudocódigo)

### 3.1 Comprobar solapamientos → RF-2, RF-3, RF-4 (CA-2.3, CA-2.4, CA-4.3)

```
function check_overlap(start, end, exclude_shift_id = null):
    if end <= start: raise DomainError("INVALID_RANGE", "La hora de fin debe ser posterior a la de inicio")
    clash = Shift where start < :end AND end > :start AND id != exclude_shift_id
            (dentro de una transacción con select_for_update)
    if clash exists:
        raise DomainError("SHIFT_OVERLAP",
              "Se solapa con el turno de {clash.owner} de {clash.start:HH:mm} a {clash.end:HH:mm}")
    # además, la ExclusionConstraint de BD es la última barrera: IntegrityError → SHIFT_OVERLAP
```

### 3.2 Aviso de diferencia de km → RF-5 (CA-5.2)

```
function register_departure(shift, user, km, photo):
    require user == shift.owner                   else 403 NOT_SHIFT_OWNER
    require shift.settlement is null              else 409 PERIOD_CLOSED
    require km is int >= 0 and photo is image     else 400
    previous = last Shift with end_km not null and end <= shift.start, ordered by end desc
    warnings = []
    if previous and km != previous.end_km:
        warnings += KM_GAP("Los km de salida ({km}) no coinciden con la última vuelta ({previous.end_km}): diferencia de {km - previous.end_km} km")
    save start_km, start_photo
    return shift, warnings
```

### 3.3 Consumo y reparto del periodo abierto → RF-8, RF-9 (CA-8.1, CA-8.2, CA-9.1, CA-9.2)

```
function open_period_summary():
    shifts  = Shift where settlement is null and end_km not null      # los turnos en curso no cuentan
    refuels = Refuel where settlement is null
    km[u]   = Σ (end_km - start_km) for shifts of u, for u in {A, B}
    km_total = km[A] + km[B]
    total_c = Σ cents(refuel.amount)
    paid_c[u] = Σ cents(refuel.amount) for refuels paid_by u
    liters  = Σ refuel.liters

    consumption = km_total > 0 ? round(liters / km_total * 100, 1) : null   # null → "Sin datos suficientes"

    if km_total == 0:
        share_c[A] = total_c // 2                       # duda abierta 2: provisional 50 %
    else:
        share_c[A] = round_half_up(total_c * km[A] / km_total)
    share_c[B] = total_c - share_c[A]                   # cuadra exacto: nunca se pierde un céntimo

    net_c[A] = paid_c[A] - share_c[A]                   # > 0: a A le deben; < 0: A debe
    if net_c[A] > 0:   debtor, creditor, amount = B, A, net_c[A]
    elif net_c[A] < 0: debtor, creditor, amount = A, B, -net_c[A]
    else:              debtor = creditor = null, amount = 0
    return summary(km, paid_c, share_c, consumption, debtor, creditor, amount)
```

### 3.4 Saldar cuentas → RF-10 (CA-10.2, CA-10.3)

```
function settle_accounts(user):
    in one transaction:
        s = open_period_summary()
        settlement = Settlement.create(snapshot of s, closed_by = user, period_end = now)
        Shift  where settlement is null and end_km not null → settlement = settlement
        Refuel where settlement is null                     → settlement = settlement
        # los turnos programados o en curso se quedan en el periodo nuevo
    return settlement
```

---

## 4. Contrato de la API

Base `/api/v1/`, JSON (subida de fotos en `multipart/form-data`) y autenticación por sesión. Todas las rutas, salvo el login, exigen sesión y pertenecer al coche (`IsCarMember`).

**Formato de error común:**
```json
{ "code": "SHIFT_OVERLAP", "message": "Se solapa con el turno de Luis de 10:00 a 12:00", "fields": { "start": ["..."] } }
```
**Avisos que no bloquean:** `"warnings": [{ "code": "KM_GAP", "message": "..." }]` dentro de una respuesta 200.

| Método y ruta | Entrada | Éxito | Errores | RF |
|---|---|---|---|---|
| `POST /auth/login` | username, password | 200 `me` | 400 credenciales | RF-11 |
| `POST /auth/logout` | — | 204 | 401 | RF-11 |
| `GET /auth/me` | — | 200 | 401 | RF-11 |
| `GET /shifts?from=&to=` | rango de fechas | 200 lista de turnos (con `pending_request_id`) | 400 | RF-1 |
| `POST /shifts` | owner, start, end | **201** turno (si owner = yo) · **202** petición (si owner = otro) | 400 `INVALID_RANGE`, 409 `SHIFT_OVERLAP` | RF-2, RF-4 |
| `PATCH /shifts/{id}` | start?, end? | 200 (propio) · 202 petición (ajeno) | 400, 404, 409 `SHIFT_OVERLAP` / `SHIFT_HAS_KM` / `PERIOD_CLOSED` | RF-3, RF-4 |
| `DELETE /shifts/{id}` | — | 204 (propio) · 202 petición (ajeno) | 404, 409 `SHIFT_HAS_KM` / `PERIOD_CLOSED` | RF-3, RF-4 |
| `GET /shift-requests?status=pending&for=me` | — | 200 lista (alimenta el aviso dentro de la app) | — | RF-4 |
| `POST /shift-requests/{id}/approve` | — | 200 aplicada · 200 `auto_rejected` con motivo | 403 `NOT_REQUEST_TARGET`, 409 `REQUEST_NOT_PENDING` | RF-4 |
| `POST /shift-requests/{id}/reject` | — | 200 | 403, 409 | RF-4 |
| `POST /shift-requests/{id}/withdraw` | — | 200 | 403 `NOT_REQUEST_AUTHOR`, 409 | RF-4 |
| `POST /shifts/{id}/departure` | km, photo | 200 + `warnings` | 400, 403 `NOT_SHIFT_OWNER`, 409 `ALREADY_DEPARTED` / `PERIOD_CLOSED` | RF-5 |
| `POST /shifts/{id}/return` | km, photo | 200 con `distance_km` | 400 `KM_BELOW_START`, 403, 409 `NOT_DEPARTED` / `PERIOD_CLOSED` | RF-6 |
| `GET /refuels` | — | 200 (periodo abierto) | — | RF-7 |
| `POST /refuels` | date, amount, liters, paid_by, ticket_photo? | 201 | 400 por campo | RF-7 |
| `PATCH` / `DELETE /refuels/{id}` | — | 200 / 204 | 404, 409 `PERIOD_CLOSED` | RF-7, RF-10 |
| `GET /summary` | — | 200 `summary` | — | RF-8, RF-9 |
| `POST /settlements` | `expected_balance` (el que vio el usuario) | 201 | 409 `BALANCE_CHANGED` si los datos cambiaron desde que se mostró | RF-10 |
| `GET /settlements`, `GET /settlements/{id}` | — | 200 historial | 404 | RF-10 |

**Códigos HTTP:** 200 OK · 201 creado · 202 cambio pendiente de aprobación · 204 sin contenido · 400 validación · 401 sin sesión · 403 sin permiso sobre ese recurso · 404 no existe · 409 conflicto con el estado actual (solape, periodo cerrado, petición ya resuelta) · 413 foto demasiado grande.

**Flujo de pantallas:** Login → Calendario (mes, con aviso de peticiones pendientes) → Día → Turno (salida/vuelta con cámara) · Repostar · Resumen (consumo, saldo, botón "Saldar cuentas" con diálogo de confirmación, CA-10.1) · Historial.

---

## 5. Decisiones técnicas

| # | Decisión | Por qué | Alternativa descartada | RF |
|---|---|---|---|---|
| D1 | Lógica en `services/` de Django; vistas DRF finas | Cumple el principio 3 y permite probarla sin HTTP | Lógica en serializers o en Vue: difícil de probar y viola la constitución | Todos |
| D2 | `ExclusionConstraint` de PostgreSQL + comprobación previa en el servicio | La BD garantiza la ausencia de solapes incluso con peticiones simultáneas; el servicio da un mensaje claro | Solo comprobación en Python: condición de carrera con dos usuarios a la vez | RF-2, RF-4 |
| D3 | Los turnos pendientes de crear viven solo en `ShiftChangeRequest` | El calendario confirmado nunca contiene datos no aprobados; aprobar = aplicar con las mismas validaciones | Campo `status=pending` en `Shift`: complica la restricción de solapes y la duda abierta 1 | RF-4 |
| D4 | Periodo = `settlement IS NULL` (FK) | Bloqueo trivial de periodos cerrados y saldo reproducible | Filtrar por fecha del último cierre: ambiguo con turnos en curso y ediciones tardías | RF-9, RF-10 |
| D5 | Dinero en `Decimal`, reparto en céntimos enteros; el segundo usuario recibe el resto | Cuadra al céntimo (CA-9.2) | `float`: errores de redondeo | RF-9 |
| D6 | Autenticación por sesión de Django (mismo origen vía proxy de Vite / Nginx) | Viene incluida, sin dependencias nuevas | JWT (`djangorestframework-simplejwt`): dependencia extra sin beneficio para dos usuarios | RF-11 |
| D7 | Fotos en `ImageField` sobre un volumen `media/` de Docker; el navegador las reduce (≈1600 px) antes de subirlas | Sencillo, sin servicios externos; subidas rápidas desde el móvil | Almacenamiento S3: dependencia y coste innecesarios para el MVP | RF-5, RF-6, RF-7 |
| D8 | Aviso de peticiones pendientes consultando al abrir o enfocar la app | Basta para "notificar dentro de la app"; las notificaciones push están fuera de alcance | WebSockets/Channels: dependencia nueva | RF-4 |
| D9 | Estado del frontend con composables | Dos usuarios y pocas pantallas, sin dependencia extra | Pinia: dependencia innecesaria | — |
| D10 | Dos usuarios creados por `createsuperuser` o una migración de datos; no hay registro público | La app es para exactamente dos personas | Pantalla de registro: más superficie de ataque y fuera del objetivo | RF-11 |
| D11 | `POST /settlements` recibe el saldo que vio el usuario | Evita cerrar un saldo distinto del confirmado (CA-10.1) | Cerrar sin comprobar: la otra persona podría añadir un repostaje entre medias | RF-10 |

**Suposiciones provisionales sobre las dudas abiertas de la spec** (se cambian si la spec dice otra cosa):
- **Duda 1:** los turnos pendientes no bloquean el hueco.
- **Duda 2:** si no hay km en el periodo, el gasto se reparte al 50 %.
- **Duda 3:** los km huérfanos se ignoran.
- **Duda 4:** un turno puede cruzar la medianoche, porque los datetimes lo permiten.
- **Duda 5:** un turno con km registrados no se puede editar (409 `SHIFT_HAS_KM`).
- **Duda 6:** el consumo es aproximado (litros ÷ km).
- **Duda 7:** las fotos tienen un límite de 10 MB.

---

## 6. Estrategia de tests

**Backend (pytest + pytest-django, `pytest -q`):**
- **Servicios (unitarios con BD):** un test por criterio de aceptación, con el id en el nombre, por ejemplo `test_ca_2_3_overlap_is_rejected`, `test_ca_2_4_contiguous_shifts_allowed`, `test_ca_9_2_split_adds_up_to_total`.
  - **Reparto (3.3):** tabla de casos con 0 km, una sola persona conduce (100 %), importes impares de céntimos, saldo 0 y turno en curso excluido.
  - **Solapes:** un minuto de solape, turnos contiguos, cruce de medianoche y edición que se solapa consigo misma (excluida).
  - **Aprobaciones:** aprobar, rechazar, retirar, auto-rechazo por solape aparecido después y aprobación de algo ya resuelto.
- **Restricciones de BD:** insertar un solape saltándose el servicio debe dar `IntegrityError` (prueba la exclusión ante concurrencia).
- **API (DRF APIClient):** para cada endpoint, códigos de estado y `code` de error de la tabla de la sección 4; 401 sin sesión; 403 con el usuario equivocado; mensajes en español.
- **Fotos:** subir un archivo que no es imagen da 400; las fotos de prueba se generan en memoria con Pillow.

**Frontend (Vitest + @vue/test-utils, `npm run test`):**
- `utils/validation.js`: campos obligatorios, números > 0, fin > inicio.
- `ShiftForm`, `OdometerForm`, `RefuelForm`: muestran los errores de validación y los mensajes del backend (`message`), muestran `warnings` sin bloquear y no envían nada si falta la foto obligatoria.
- `ConfirmDialog` de "Saldar cuentas" muestra el saldo antes de confirmar.
- Cliente `api/` con `fetch` simulado: traduce 202 a "Pendiente de aprobación" y 409 al mensaje recibido.
- **No hay tests de cálculo en el frontend, porque no hay cálculos** (principio 3).

**Trazabilidad:** antes de cerrar el MVP, comprobar que cada CA-x.y tiene al menos un test con su id en el nombre (con `grep -r "ca_"`).

**Recorrido completo (criterio de finalización):** checklist manual en el móvil con `docker compose up`: reservar → proponer un cambio → aprobarlo con la otra cuenta → salida y vuelta con foto → repostar → resumen → saldar cuentas → historial. Se descartan Playwright y Cypress en el MVP porque son dependencias nuevas.

---

## 7. Cobertura de los RF

| RF | Modelo | Algoritmo | API | Tests |
|---|---|---|---|---|
| RF-1 Calendario | Shift, ShiftChangeRequest | — | `GET /shifts` | API |
| RF-2 Crear turno | Shift + restricciones | 3.1 | `POST /shifts` (201) | servicio, BD, API |
| RF-3 Editar o borrar turno propio | Shift | 3.1 | `PATCH` / `DELETE /shifts/{id}` | servicio, API |
| RF-4 Aprobaciones | ShiftChangeRequest | 3.1 | 202 + `/shift-requests/*` | servicio, API, componente |
| RF-5 Salida | Shift.start_* | 3.2 | `/departure` | servicio, API, componente |
| RF-6 Vuelta | Shift.end_* + check | — | `/return` | servicio, BD, API |
| RF-7 Repostajes | Refuel | — | `/refuels` | API, componente |
| RF-8 Consumo | — | 3.3 | `GET /summary` | servicio |
| RF-9 Saldo | — | 3.3 | `GET /summary` | servicio, API |
| RF-10 Saldar cuentas | Settlement + FK | 3.4 | `/settlements` | servicio, API, componente |
| RF-11 Acceso | User | — | `/auth/*` + `IsCarMember` | API |
