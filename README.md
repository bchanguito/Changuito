# Changuito

App para ahorrar en la compra del súper: armás tu carrito (o un plan de comidas), cargás tu dirección y te dice en qué tienda conviene comprar cada producto, con una lista por comercio, el subtotal de cada uno y el total general.

- **Precios:** base oficial SEPA / Precios Claros (Secretaría de Comercio), que se descarga y procesa todos los días.
- **Zona:** CABA y Gran Buenos Aires.
- **Direcciones:** búsqueda con OpenStreetMap (Nominatim).

## Cómo funciona

- `site/index.html`: la app (un solo archivo).
- `scripts/build.py`: descarga la base SEPA del día y genera `site/data/productos.json` y `site/data/sucursales.json`.
- `.github/workflows/actualizar.yml`: corre todos los días a las 14:30 (hora argentina), arma los datos y publica la app en GitHub Pages.

Para actualizar a mano: pestaña **Actions** > **Actualizar precios y publicar** > **Run workflow**.
