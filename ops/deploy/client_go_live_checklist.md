# Lista final para puesta en marcha del cliente

El repositorio incluye API, frontend, migraciones, seguridad, pagos, correo, copias de seguridad y
agente de impresión. Los siguientes puntos necesitan cuentas, datos o hardware del cliente y no se
pueden completar únicamente desde el código.

## Infraestructura y dominio

- Crear proyectos separados de staging y producción en Railway.
- Añadir un PostgreSQL independiente a cada proyecto.
- Montar un volumen persistente en `/data` y configurar
  `PRODUCT_IMAGES_DIR=/data/product-images`.
- Configurar el dominio y Cloudflare con TLS estricto y HTTPS obligatorio.
- Cargar las variables de `.env.staging.example` y `.env.production.example`, con secretos
  diferentes en cada entorno.

## Cuentas externas

- Stripe: claves test/live, webhook `checkout.session.completed` y prueba real de pago y reembolso.
- SMTP: cuenta transaccional, remitente y validación SPF/DKIM/DMARC.
- Backups: activar copias automáticas de PostgreSQL en Railway y acordar retención.

## Configuración del restaurante

- Ejecutar `scripts/bootstrap_admin.py` una sola vez para crear al propietario.
- Cargar productos, precios, fotografías, disponibilidad y descripciones definitivas.
- Configurar tarifa y pedido mínimo, horario semanal, teléfono, WhatsApp y mensajes de cierre.
- Obtener del cliente los textos legales, política de privacidad, condiciones, política de
  cancelación/reembolso e información de alérgenos que deban publicarse.

## Ordenador Windows e impresora

- Mantener intacto el software actual de pedidos del local.
- Instalar Python 3.11 o superior y copiar el directorio `print_agent`.
- Crear preferentemente una cola lógica `Pizzeria Online` que apunte a la impresora física actual.
- Configurar la URL HTTPS, la misma `PRINT_AGENT_KEY`, el nombre de cola y el ancho del papel.
- Crear una tarea de Windows que arranque el agente al iniciar sesión y lo reinicie tras un fallo.
- Permitir únicamente conexión HTTPS saliente; no abrir puertos entrantes.
- Probar simultáneamente un ticket del software local y otro pedido online.
- Verificar tamaño, caracteres, corte, falta de papel, recuperación y reimpresión sin duplicados.

La guía operativa detallada está en `ops/print_agent_installation.md` y el despliegue completo en
`ops/deploy/production_runbook.md`.
