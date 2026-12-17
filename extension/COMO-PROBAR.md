# Cómo correr las pruebas

Todo lo que está aquí abajo, salvo lo marcado **necesita red**, corre sin
conexión. Los fixtures están en el repo, así que la paridad se puede correr en un
clon recién bajado, en un avión o en CI sin salida a internet.

## Requisitos

- **Node 20 o superior** para las pruebas del motor (las corrí con 22.24).
- **Python 3.8 o superior**: las pruebas del manifiesto listan el ZIP con
  `python3 -m zipfile`, y también hace falta para regenerar fixtures y constantes.

## Las pruebas del motor y de paridad

```bash
cd extension
node --test test/*.test.js
```

Son **118 pruebas**: 66 portadas del Python con dobles, 19 de paridad contra las
respuestas guardadas, y 33 del contrato (errores, caché, atribución, progreso).
Se espera `# pass 118` y `# fail 0`, en poco más de un segundo.

## Las pruebas de la interfaz y el empaquetado

```bash
cd extension
npm test
```

**147 pruebas** en total: las 118 del motor y la paridad, 27 del manifiesto y el
popup, y 2 de render en Chrome headless. Las de render cargan el popup real y
pulsan Consultar, así que **necesitan Chrome instalado**: se busca en las rutas
habituales (`/usr/bin/google-chrome`, `/usr/bin/chromium`, …) y en el `PATH`, y
se puede fijar con `CHROME_PATH`:

```bash
cd extension
CHROME_PATH=/ruta/a/google-chrome npm test
npm run test:render     # solo las de render
```

Un solo archivo:

```bash
cd extension
node --test test/nombre.test.js
node --test test/paridad.test.js
```

Un solo caso, por nombre:

```bash
cd extension
node --test --test-name-pattern="carillas" test/nombre.test.js
```

**No uses `node --test test/`** (con la barra y sin comodín): Node trata el
directorio como si fuera un archivo de prueba y falla con una sola prueba roja.

## Las pruebas del Python (el motor original)

Desde la raíz del repo:

```bash
python3 -m unittest
```

**134 pruebas, 5 saltadas**, sin red. Las 5 saltadas son las que van contra la API
real y solo corren si se les dice:

```bash
INVIMA_VIVO=1 python3 -m unittest
```

Esa sí **necesita red**: pega contra datos.gov.co y tarda entre 25 y 60 segundos.

## Regenerar los fixtures de paridad

**Necesita red.** Cada caso consulta la API real, guarda las respuestas que
recibió y el `Resultado` que produjo el Python, en `extension/test/fixtures/`.

```bash
# desde la raíz del repo
python3 extension/paridad/generar_fixtures.py                     # los 18 casos
python3 extension/paridad/generar_fixtures.py codigo_vencido      # uno solo
python3 extension/paridad/generar_fixtures.py nombre_carillas nombre_serum
```

Tarda: entre 25 y 45 segundos por lote de cinco o seis casos. Si se corta, los
casos ya escritos quedan; se vuelve a correr con los que faltan.

Los casos están en `CASOS`, al principio del archivo. Cada fixture guarda la
consulta, las opciones, las respuestas crudas y el `Resultado` esperado. El
metadata del dataset se guarda aparte, en `fixtures/metadata.json`.

## Regenerar las constantes

**Sin red.** Vuelca las tablas de conocimiento del Python (categorías, ámbito,
base legal, palabras, estados) a `extension/motor/constantes.js`. Hay que
correrlo cada vez que cambie alguna de esas tablas en `verificar.py`: son la
misma tabla, no dos copias libres.

```bash
# desde la raíz del repo
python3 extension/paridad/generar_constantes.py
```

## Qué cubre cada archivo

| Archivo | Pruebas | Red |
| --- | --- | --- |
| `test/normalizacion.test.js` | 14 | no |
| `test/busqueda_codigo.test.js` | 11 | no |
| `test/veredicto.test.js` | 23 | no |
| `test/nombre.test.js` | 18 | no |
| `test/motor.test.js` | 33 | no |
| `test/paridad.test.js` | 19 | no |
| `test/manifest-and-popup.test.mjs` | 27 | no |
| `test/popup-render.test.mjs` | 2 | no (necesita Chrome) |
| `paridad/generar_fixtures.py` | genera | **sí** |
| `paridad/generar_constantes.py` | genera | no |

## Si algo no cuadra

- Una prueba de paridad que falla dice qué campo y con qué valores: el mensaje
  trae `campo: valor del Python != valor del motor`.
- Si falla por `respuesta no guardada`, el motor pidió una consulta que el
  fixture no tiene: se regenera ese caso.
- Si el `Resultado` del Python y el del motor difieren en `motorVersion`,
  `origenResultado`, `cacheGuardadoEn`, `datosCrudosDe`, `atribucion`,
  `alertasConsultadas` o `errores`, no es una diferencia: son campos que el
  Python no tiene y están excluidos a propósito en `test/arnes.js`.
