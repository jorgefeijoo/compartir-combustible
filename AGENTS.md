# AGENTS.md — compartir-combustible

## Proyecto
Aplicación web progresiva (PWA) para gestionar los gastos y el consumo de un coche compartido entre dos personas.

Permite registrar repostajes, controlar kilómetros recorridos, calcular el consumo del vehículo y repartir los gastos entre los usuarios.

Frontend desarrollado con Vue y backend desarrollado con Django mediante una API REST.

## Tecnologías
- Python 3.12+ y Django.
- Django REST Framework para la API REST.
- Vue 3 y JavaScript para el frontend.
- Vite como herramienta de desarrollo.
- PostgreSQL como base de datos.
- Django ORM para la persistencia.
- PWA para la instalación y uso desde dispositivos móviles.
- Docker y Docker Compose para el entorno de desarrollo.
- Git y GitHub para el control de versiones.
- Pytest para los tests del backend.
- Vitest para los tests del frontend.

## Comandos
- Backend: `python manage.py runserver`
- Frontend: `npm run dev`
- Tests backend: `pytest -q`
- Tests frontend: `npm run test`
- Migraciones: `python manage.py makemigrations`
- Aplicar migraciones: `python manage.py migrate`
- Entorno completo: `docker compose up`

## Estilo
- Type hints en todas las funciones públicas de Python.
- JavaScript moderno (ES6+).
- Identificadores, variables, funciones y clases en inglés.
- Mensajes de usuario en español.
- Código modular, reutilizable y mantenible.
- Componentes Vue reutilizables.
- Diseño mobile-first y responsive.
- Interfaz moderna, minimalista y sin degradados de colores.

## Reglas
- Lee `docs/constitution.md` y la spec activa en `specs/` antes de tocar código.
- Sigue el flujo SDD: especificación, planificación, tareas e implementación.
- No añadas dependencias ni cambies el formato de los datos sin actualizar antes la spec.
- No modifiques archivos dentro de `specs/` salvo petición explícita.
- Mantén separadas las responsabilidades del frontend y el backend.
- El frontend debe comunicarse con Django mediante la API REST.
- La lógica de negocio y los cálculos deben centralizarse en el backend.
- Utiliza Django ORM para acceder a la base de datos.
- Valida los datos en frontend y backend.
- Respeta los permisos y la autenticación de los usuarios.

## Al terminar cualquier tarea
- Ejecuta `pytest -q` y los tests correspondientes del frontend.
- Comprueba que no se han roto funcionalidades existentes.
- Confirma que la implementación cumple la spec correspondiente.
- Resume los cambios realizados y los archivos modificados.
- Confirma en tu respuesta que los tests pasan.