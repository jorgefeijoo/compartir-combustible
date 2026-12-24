# Spec 001 — MVP: calendario de turnos, kilómetros y reparto de gastos

**Estado:** borrador · **Fecha:** 2026-12-24

## 1. Contexto y objetivo

Dos personas comparten un coche. Hoy coordinan de palabra quién lo usa y cuándo, y reparten el combustible "a ojo", lo que genera confusiones y discusiones.

**Objetivo:** que ambas personas puedan:
1. Reservar el coche por franjas horarias en un calendario común, sin solapamientos.
2. Registrar los kilómetros de salida y de vuelta de cada uso, con foto del cuentakilómetros como prueba.
3. Registrar los repostajes y conocer el consumo del coche.
4. Saber en todo momento cuánto debe cada uno, repartiendo el combustible en proporción a los km recorridos, y "saldar cuentas" cuando quieran.

## 2. Usuarios

- **Copropietario/a (×2):** las dos únicas personas que usan el coche. Tienen los mismos permisos; cada una es "la otra persona" respecto a la otra. Usan la app principalmente desde el móvil, a menudo justo al coger o dejar el coche.

## 3. Historias de usuario

- **HU-1** Como copropietario/a, quiero ver en un calendario qué franjas tiene reservadas cada uno, para saber cuándo está libre el coche.
- **HU-2** Como copropietario/a, quiero reservar el coche indicando hora de inicio y de fin, para asegurarme de que lo tendré.
- **HU-3** Como copropietario/a, quiero proponer cambios en las reservas de la otra persona y que ella los apruebe, para reorganizarnos sin imponer nada.
- **HU-4** Como copropietario/a, quiero anotar los km al salir y al volver con una foto del cuentakilómetros, para que el registro sea fiable.
- **HU-5** Como copropietario/a, quiero registrar un repostaje (importe, litros, quién pagó), para que cuente en el reparto.
- **HU-6** Como copropietario/a, quiero ver el consumo del coche y el saldo entre ambos, para saber quién debe a quién.
- **HU-7** Como copropietario/a, quiero pulsar "Saldar cuentas" para cerrar el periodo y empezar de cero.

## 4. Requisitos funcionales

### RF-1 Calendario de turnos
- **CA-1.1** El sistema deberá mostrar un calendario con todos los turnos de ambas personas, identificando visualmente a quién pertenece cada uno y su estado (confirmado o pendiente de aprobación).
- **CA-1.2** Cuando el usuario seleccione un día, el sistema deberá mostrar los turnos de ese día ordenados por hora de inicio.

### RF-2 Crear un turno propio
- **CA-2.1** Cuando un usuario cree un turno para sí mismo con fecha, hora de inicio y hora de fin, el sistema deberá guardarlo como confirmado.
- **CA-2.2** Si la hora de fin no es posterior a la hora de inicio, entonces el sistema deberá rechazar el turno y mostrar el mensaje "La hora de fin debe ser posterior a la de inicio".
- **CA-2.3** Si el turno se solapa, aunque sea un minuto, con otro turno confirmado, entonces el sistema deberá rechazarlo e indicar con qué turno se solapa.
- **CA-2.4** Un turno que termina exactamente a la hora en que empieza otro no se considerará solapado.

### RF-3 Modificar o eliminar un turno propio
- **CA-3.1** Cuando un usuario modifique o elimine un turno propio sin km registrados, el sistema deberá aplicar el cambio sin pedir aprobación.
- **CA-3.2** Al modificar un turno, el sistema deberá aplicar las mismas validaciones que en CA-2.2 y CA-2.3.

### RF-4 Crear, modificar o eliminar turnos de la otra persona (con aprobación)
- **CA-4.1** Cuando un usuario cree, modifique o elimine un turno de la otra persona, el sistema deberá guardar el cambio como **pendiente de aprobación** y notificarlo a la otra persona dentro de la app.
- **CA-4.2** Mientras un cambio esté pendiente, el sistema deberá mantener vigente el estado anterior del turno (o su inexistencia, si es una creación).
- **CA-4.3** Cuando la persona afectada apruebe el cambio, el sistema deberá aplicarlo, siempre que siga cumpliendo CA-2.2 y CA-2.3; si ya no los cumple, deberá rechazarlo automáticamente e informar a ambos.
- **CA-4.4** Cuando la persona afectada rechace el cambio, el sistema deberá descartarlo e informar a quien lo propuso.
- **CA-4.5** Mientras nadie responda, el cambio pendiente deberá permanecer pendiente indefinidamente; quien lo propuso podrá retirarlo en cualquier momento.

### RF-5 Registro de km de salida
- **CA-5.1** Cuando el titular de un turno registre la salida, el sistema deberá exigir los km del cuentakilómetros (entero ≥ 0) y una foto del cuentakilómetros; sin ambos no se guardará.
- **CA-5.2** Si los km de salida no coinciden con los km de vuelta del último uso registrado, entonces el sistema deberá mostrar un aviso con la diferencia y permitir guardar igualmente.
- **CA-5.3** Solo el titular del turno podrá registrar sus km.

### RF-6 Registro de km de vuelta
- **CA-6.1** Cuando el titular registre la vuelta, el sistema deberá exigir los km del cuentakilómetros y una foto; sin ambos no se guardará.
- **CA-6.2** Si los km de vuelta son menores que los km de salida del mismo turno, entonces el sistema deberá rechazar el registro con el mensaje "Los km de vuelta no pueden ser menores que los de salida".
- **CA-6.3** Cuando se guarde la vuelta, el sistema deberá calcular los km recorridos del turno (vuelta − salida).

### RF-7 Registro de repostajes
- **CA-7.1** Cuando un usuario registre un repostaje, el sistema deberá exigir fecha, importe (> 0 €), litros (> 0) y quién pagó; la foto del ticket será opcional.
- **CA-7.2** Si algún dato obligatorio falta o no es válido, entonces el sistema deberá indicar qué campo es incorrecto y no guardar.
- **CA-7.3** El sistema deberá permitir editar o eliminar un repostaje mientras pertenezca al periodo abierto.

### RF-8 Consumo del coche
- **CA-8.1** El sistema deberá mostrar el consumo medio del periodo abierto en L/100 km, calculado como litros repostados ÷ km recorridos × 100.
- **CA-8.2** Si en el periodo no hay km recorridos, entonces el sistema deberá mostrar "Sin datos suficientes" en lugar del consumo.

### RF-9 Saldo y reparto de gastos
- **CA-9.1** El sistema deberá mostrar, para el periodo abierto: el gasto total en combustible, los km recorridos por cada persona, lo que corresponde pagar a cada una (gasto total × km propios ÷ km totales), lo que ha pagado cada una y el saldo resultante ("X debe N € a Y").
- **CA-9.2** Los importes se mostrarán en euros con dos decimales; el redondeo no deberá generar diferencias de más de 0,01 € entre lo pagado y lo repartido.
- **CA-9.3** El periodo abierto comprende todo lo registrado desde el último "Saldar cuentas" (o desde el inicio, si nunca se ha saldado).

### RF-10 Saldar cuentas
- **CA-10.1** Cuando un usuario pulse "Saldar cuentas", el sistema deberá pedir confirmación mostrando el saldo que se va a cerrar.
- **CA-10.2** Cuando se confirme, el sistema deberá cerrar el periodo, guardar un resumen (fechas, gasto, km por persona, saldo) en un historial consultable por ambos y abrir un periodo nuevo con saldo 0.
- **CA-10.3** Mientras un periodo esté cerrado, el sistema no deberá permitir modificar sus turnos, km ni repostajes.

### RF-11 Acceso
- **CA-11.1** El sistema deberá exigir que el usuario se identifique antes de mostrar cualquier dato.
- **CA-11.2** El sistema deberá permitir únicamente a las dos personas del coche acceder a sus datos.

## 5. Requisitos no funcionales

- **RNF-1 Móvil primero:** todas las acciones se pueden hacer cómodamente desde el móvil; registrar la salida o la vuelta (km + foto) no debe requerir más de 3 pasos.
- **RNF-2 Idioma:** todos los textos y mensajes para el usuario en español.
- **RNF-3 Fotos:** se aceptan desde la cámara o la galería del móvil; la foto debe ser legible al consultarla después. Tamaño máximo por foto: 10 MB (ver duda 7).
- **RNF-4 Integridad:** los cálculos de km, consumo y saldo deben ser reproducibles a partir de los datos registrados; dos consultas sobre los mismos datos dan el mismo resultado.
- **RNF-5 Privacidad:** las fotos y los datos solo son visibles para las dos personas del coche.
- **RNF-6 Rendimiento:** el calendario y el saldo se muestran en menos de 2 s con un año de datos.

## 6. Casos límite

- Dos turnos contiguos (uno acaba a las 14:00 y el otro empieza a las 14:00): permitido (CA-2.4).
- Dos personas crean a la vez turnos que se solapan: se guarda el primero que llega; el segundo recibe el error de solapamiento.
- Un cambio pendiente deja de ser válido porque entretanto se ha creado un turno que lo solapa: se rechaza automáticamente al aprobarlo (CA-4.3).
- Km de salida distintos de los últimos km de vuelta (alguien usó el coche sin turno o se equivocó): aviso y se permite guardar (CA-5.2).
- Km de vuelta menores que los de salida: se rechaza (CA-6.2).
- Turno cuya vuelta no se llega a registrar: queda "en curso" y sus km no cuentan en el reparto hasta que se complete.
- Periodo con repostajes pero sin km recorridos: el gasto se reparte a partes iguales (ver duda 2).
- Periodo en el que solo una persona ha conducido: le corresponde el 100 % del gasto.
- Saldar cuentas con saldo 0 o sin datos: se permite y se registra igualmente en el historial.

## 7. Fuera de alcance (MVP)

- Gastos distintos del combustible (seguro, ITV, peajes, parking, mantenimiento).
- Más de dos personas o más de un coche.
- Pagos reales dentro de la app: "Saldar cuentas" solo registra el cierre; el dinero se transfiere fuera.
- Lectura automática (OCR) de los km a partir de la foto.
- Notificaciones fuera de la app (push, email) y turnos recurrentes.
- Exportar datos (CSV, PDF).

## 8. Criterios de finalización

- Todos los criterios de aceptación de RF-1 a RF-11 están cubiertos por tests automáticos que pasan.
- Un recorrido completo funciona de principio a fin desde el móvil: reservar → aprobar un cambio de la otra persona → registrar salida y vuelta con fotos → repostar → ver consumo y saldo → saldar cuentas → consultar el historial.
- Las dudas abiertas marcadas como [NECESITA ACLARACIÓN] están resueltas o descartadas explícitamente.
- La implementación cumple `docs/constitution.md`.

## 9. Dudas abiertas

Todas las dudas se han cerrado con la suposición propuesta en el plan (sección 5) para poder implementar el MVP. Cualquiera puede revisarse más adelante actualizando antes esta spec.

1. [SUPOSICIÓN ACEPTADA] Un turno **pendiente de aprobación** no bloquea el hueco: solo los turnos confirmados impiden solapamientos. Al aprobarlo se vuelve a comprobar (CA-4.3).
2. [SUPOSICIÓN ACEPTADA] Si en un periodo hay repostajes pero 0 km recorridos, el gasto se reparte a partes iguales; el céntimo impar, si lo hay, va a la segunda persona.
3. [SUPOSICIÓN ACEPTADA] Los km "huérfanos" (diferencia entre la vuelta de un turno y la salida del siguiente) se ignoran en el reparto: solo cuentan los km de turnos completados. La diferencia se avisa al registrar la salida (CA-5.2).
4. [SUPOSICIÓN ACEPTADA] Un turno puede cruzar la medianoche (por ejemplo, de 22:00 a 02:00).
5. [SUPOSICIÓN ACEPTADA] En el MVP, un turno con km registrados no se puede modificar ni eliminar, ni por su titular ni mediante aprobación.
6. [SUPOSICIÓN ACEPTADA] El consumo es una aproximación (litros repostados ÷ km recorridos × 100); no se registra si el depósito se llenó entero.
7. [SUPOSICIÓN ACEPTADA] Las fotos tienen un tamaño máximo de 10 MB y se conservan indefinidamente (sin borrado automático en el MVP).

## 10. Dependencias autorizadas

Exigido por la constitución (principio 1): solo se pueden usar estas dependencias, además del stack base. Cualquier otra se añade aquí antes de usarla.

| Dependencia | Para qué |
|---|---|
| Django 5.2 LTS, Django REST Framework | Stack base del backend y API REST |
| psycopg (binario) | Conexión de Django con PostgreSQL |
| Pillow | Validar que las fotos son imágenes (RF-5, RF-6, RF-7) |
| pytest, pytest-django | Tests del backend (`pytest -q`) |
| Vue 3, Vite, @vitejs/plugin-vue | Stack base del frontend |
| vue-router | Navegación entre pantallas |
| vite-plugin-pwa (con sus dependencias de Workbox) | Instalar la app en el móvil (RNF-1) |
| Vitest, @vue/test-utils, jsdom | Tests del frontend (`npm run test`) |
