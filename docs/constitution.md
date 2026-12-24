# Constitución — compartir-combustible

1. **Stack cerrado.** Solo Django + DRF, Vue 3 + Vite, PostgreSQL y Docker Compose; toda dependencia nueva se añade primero a la spec activa.
2. **Spec antes que código.** Ningún cambio de código sin spec aprobada en `specs/`; si código y spec discrepan, se corrige el código o se actualiza la spec, nunca se ignora.
3. **Lógica en el backend.** Cálculos de consumo, kilómetros y reparto viven en Django; Vue solo presenta y valida formularios, y habla con el backend únicamente vía API REST.
4. **Sin tests verdes no se cierra tarea.** Toda regla de negocio tiene test en pytest y todo componente con lógica en Vitest; `pytest -q` y `npm run test` deben pasar.
5. **Persistencia solo por ORM.** PostgreSQL es la única fuente de verdad, accedida con Django ORM (sin SQL crudo); todo cambio de esquema va en una migración y en la spec.
6. **Código en inglés, usuario en español.** Identificadores y comentarios en inglés; textos de la interfaz y mensajes de error de la API en español.
