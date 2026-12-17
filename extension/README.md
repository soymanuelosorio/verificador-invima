# Extensión de Chrome — Verificador INVIMA

Popup para consultar un número de registro o un nombre de producto contra el
dataset público de registros sanitarios, antes de pautar.

**Fuente: Portal de Datos Abiertos www.datos.gov.co.**
La fecha que muestra el popup es la última actualización del dataset
(`rowsUpdatedAt` en los metadatos de `ui32-p9f2`), guardada en este navegador.
No es la fecha de la consulta ni la fecha del build. Si todavía no carga,
dice «Fecha del dataset no disponible».

Esta versión **no consulta alertas sanitarias**. Cuando hay un resultado, el
popup lo dice con el texto «No se consultaron alertas sanitarias» y un enlace
al buscador oficial del INVIMA:
<https://investigacionsanitaria.invima.gov.co/alertas-sanitarias>.
La extensión no pide permiso para ese sitio y no le hace ninguna petición.

## Cargar la extensión descomprimida

1. `chrome://extensions`
2. Activar «Modo de desarrollador».
3. «Cargar extensión sin empaquetar» y elegir esta carpeta `extension/`.

Permisos: `storage`, y solo el origen `https://www.datos.gov.co/*`.

## Token opcional

En el popup, «Token de datos.gov.co». Es opcional. Se guarda solo en
`chrome.storage.local`, clave `config:socrataAppToken`, y el motor lo envía
como encabezado `X-App-Token` únicamente a `www.datos.gov.co` al lanzar una
consulta nueva. Un 429 ofrece el campo. Un 403 no: reintentar no lo arregla
y el popup no pide el token.

`extension/claves.js` exporta `cabecerasSocrata(url, token)`, que se niega a
poner el encabezado en cualquier otro host.

## Caché

Las consultas guardadas usan claves que empiezan por `cache:`. «Borrar caché
local» llama a `limpiarCache()` y no toca el portal. Si el resultado vino de
caché, el popup dice «Consultado hace …» y ofrece «Volver a consultar»
(`usarCache: false`).

## El motor

`extension/motor/index.js` es el único punto de integración. Hoy reexporta el
stub:

```js
// STUB TEMPORAL: reemplazar por el motor JS de Manuel
export * from "./stub.js";
```

El stub no calcula veredictos y no sale a la red. Para enchufar el motor real,
cambia solo esa línea. El módulo tiene que exportar `evaluar`,
`normalizarConsulta`, `consultarPorCodigo`, `consultarPorNombre`,
`buscarMarcaSuplemento`, `limpiarCache` y `VERSION`. No exportes `ES_STUB`
(o expórtalo en `false`).

En la v1, `evaluar` recibe `alertas: false` y el resultado lleva
`alertasConsultadas: false`. El token se lee de `config:socrataAppToken`.

Para la paridad con `verificar.py`, si `opciones.dobles` viene presente el
motor no debe salir a la red. La forma está en `extension/test/README.md`.

## Pruebas

Desde la raíz del repositorio, sin dependencias de npm:

```bash
python -m unittest
node --test extension/test/*.test.mjs
node extension/scripts/empaquetar.mjs
```

`pytest` también descubre las pruebas de `tests/` si está instalado.

## ZIP

`node extension/scripts/empaquetar.mjs` escribe
`extension/dist/verificador-invima-extension.zip`. Valida el manifiesto, los
cuatro PNG y los permisos, y mete solo los archivos de runtime. La carpeta
`dist/` está en `.gitignore`.

Los íconos salen de `extension/icons/icon.svg`. Para regenerar los PNG:

```bash
python3 extension/scripts/generar-iconos.py
```
