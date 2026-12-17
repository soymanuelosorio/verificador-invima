# Motor de la extensión

Port a JavaScript del motor de `verificar.py` para la extensión de Chrome.
Esta etapa entrega el **camino por número de registro** y el **camino por
nombre**, con las alertas sanitarias apagadas.

- Base: `extension/v1`, sobre el merge del PR #3 (`5ddf3f1`).
- Contrato: `contrato-motor-extension.md`.
- Sin DOM, sin `chrome.*`, sin dependencias. El almacenamiento y el `fetch`
  entran por parámetro, así que todo se prueba con `node --test`.

## Cómo se usa

```js
import { crearMotor } from "./motor/index.js";

const motor = crearMotor({
  almacenamiento,          // opcional: { get, set, remove, keys } (chrome.storage.local)
  token,                   // opcional: token de datos.gov.co, solo después de un E_429
  fetchImpl,               // opcional: para pruebas
  presupuestoMs: 40000,    // opcional: lo decide el popup
});

const res = await motor.evaluar("INVIMA 2022DM-0026318", {
  titular: null,           // campo avanzado
  tipo: null,              // campo avanzado: suplemento, alimento, ...
  onProgreso: (e) => {},   // { fase, paso, total, detalle }
});
```

`evaluar` resuelve con el `Resultado` del contrato y rechaza con `ErrorMotor`
cuando no hay veredicto posible.

### Tiempos

- **Presupuesto por consulta: 40 000 ms por defecto.** Lo decide el popup: el
  motor solo lo respeta (`presupuestoMs`). Si el popup pasa otro número, ese
  manda.
- Plazo por petición: 30 000 ms (`timeoutMs`), el mismo que usa el Python. Con
  dos reintentos, solo para fallo de red, tiempo de espera y 5xx.
- **Una consulta puede tardar más de 20 segundos cuando no encuentra nada**: la
  búsqueda por código intenta primero el código exacto y después un `LIKE` por
  prefijo sobre 1,4 millones de filas. Medido con la API el 2026-12-17: registro
  vigente 7,1 s, con titular 5,7 s, código inexistente 15,2 s, registro vencido
  21,4 s. Por eso el popup muestra progreso desde el primer segundo.

## Pruebas

```bash
cd extension
npm test                        # 147: motor, manifiesto, popup y render
node --test test/*.test.js      # solo el motor y la paridad, sin red (118)
```

Las de render cargan el popup en Chrome headless. Chrome se busca en las rutas
habituales y en el `PATH`; si está en otro sitio,
`CHROME_PATH=/ruta/a/google-chrome npm test`.

Los comandos exactos, qué necesita red y qué no, y cómo regenerar los fixtures
están en [`COMO-PROBAR.md`](COMO-PROBAR.md).

| Archivo | Qué cubre |
| --- | --- |
| `test/normalizacion.test.js` | 14, portadas de `tests/test_normalizacion.py`. |
| `test/busqueda_codigo.test.js` | 11, portadas de `tests/test_busqueda_codigo.py`. |
| `test/veredicto.test.js` | 23, portadas de los casos de código de `test_veredicto.py` y `test_decision.py`, más los invariantes de las tablas. |
| `test/nombre.test.js` | 18, portadas de los casos de nombre de `test_semaforo_nombre.py`, `test_decision.py` y `test_veredicto.py`. |
| `test/motor.test.js` | 33 del contrato: errores, reintentos, atribución, caché, progreso. |
| `test/paridad.test.js` | 19 contra las respuestas guardadas, comparando con el `Resultado` del Python. |
| `test/manifest-and-popup.test.mjs` | 27 del manifiesto, los permisos, el empaquetado y los textos del popup. |
| `test/popup-render.test.mjs` | 2 de render en Chrome headless: los tres casos, el panel del token y la salvedad visible. |

### Paridad

`test/fixtures/` guarda, por caso, las respuestas que recibió el Python y el
`Resultado` que produjo: nueve casos de código y nueve de nombre. El motor las
repite sin red y se comparan campo por campo, sin exclusiones salvo los campos
que el Python no tiene (`motorVersion`, `origenResultado`, `cacheGuardadoEn`,
`datosCrudosDe`, `atribucion`, `alertasConsultadas`, `errores`).

Se regeneran con:

```bash
python3 extension/paridad/generar_fixtures.py                 # todos los casos
python3 extension/paridad/generar_fixtures.py codigo_vencido  # uno solo
```

`generar_constantes.py` vuelca las tablas de conocimiento (categorías, ámbito,
base legal, palabras) desde el Python: son la memoria de la herramienta y no se
reescriben a mano.

## Caché: filas, no veredictos

La caché guarda **las filas crudas del dataset**, no el resultado. El veredicto
se recalcula siempre con la fecha del día en que se muestra.

La razón es concreta: si se guardara el veredicto 24 horas, un registro que
vence mañana seguiría diciendo "quedan 1 día" pasado mañana, y uno que entra en
la ventana de 90 días no avisaría. Recalcular es determinista a partir de las
filas y la fecha, así que no cuesta nada y elimina el problema.

- Claves: `cache:rs:<código canónico>` y `cache:nm:<tokens unidos por +>`.
- Valor: `{ filas, guardadoEn, ttlSegundos, motorVersion }` (y `nivel` o
  `estrategia` según el camino). **Nunca** un `semaforo`, un `estado` ni motivos.
- TTL: 24 horas para las filas. El metadata de atribución, otras 24 horas.
- El `Resultado` expone `datosCrudosDe: { codigo, nombre }` con la fecha de las
  filas que usó, para que el popup pueda decir "datos de hace X". Si alguna vino
  de caché, `origenResultado` es `"cache"` y `cacheGuardadoEn` trae la más
  antigua.
- Un fallo de fuente no se guarda nunca. `limpiarCache()` borra todo lo que
  empieza por `cache:`.

Hay dos pruebas que lo demuestran: la entrada a la ventana de 90 días se
recalcula con filas de la caché (verde a amarillo), y un registro vencido no se
sirve como vigente aunque las filas sean de antes.

## Las dos reglas que se agregaron al contrato

1. **Alertas apagadas, no opcionales.** El interruptor no se expone: pedir
   `alertas: true` devuelve `E_ETAPA`. El `Resultado` trae siempre
   `alertasConsultadas: false` y `alertas: []`, y el popup debe mostrarlo. La
   razón es de política: el INVIMA exige autorización previa para capturar su
   sitio y no la tenemos.
2. **Atribución obligatoria.** `atribucion` trae el texto
   `Fuente: Portal de Datos Abiertos www.datos.gov.co`, la licencia CC BY-SA 4.0,
   la fecha de última actualización del dataset y la de la consulta. La fecha no
   se inventa: sale de `rowsUpdatedAt` del metadata público del dataset
   (`https://www.datos.gov.co/api/views/ui32-p9f2.json`), que responde con CORS
   abierto. Si esa lectura falla, `actualizadoEn` queda en `null`, se registra en
   `errores` y el veredicto sigue igual. El Python **no** lee esa fecha: solo
   imprime la fecha de la consulta.

El nombre público es **Verificador de registro sanitario**. Es una herramienta
independiente sin afiliación al INVIMA. La fuente de los datos es el Portal
de Datos Abiertos www.datos.gov.co.

Esta herramienta orienta la verificación. No sustituye la consulta oficial del
INVIMA ni autoriza la venta o la pauta.

## Cargar la extensión en Chrome

1. Abrir `chrome://extensions`.
2. Activar el modo de desarrollador.
3. «Cargar extensión sin empaquetar» y elegir esta carpeta `extension/`.

Permisos: `storage`, y solo el origen `https://www.datos.gov.co/*`. No pide el
buscador de alertas.

El popup consulta con `presupuestoMs: 40000`. Cancelar devuelve `E_CANCELADO`
y la pantalla vuelve al estado listo sin mostrar ese código como error.

## Empaquetado ZIP

```bash
node extension/scripts/empaquetar.mjs
```

Escribe `extension/dist/verificador-invima-extension.zip` (esa carpeta está en
`.gitignore`). Incluye el manifiesto, el popup, los PNG y `motor/*.js`. Deja
fuera `test/`, `paridad/`, `scripts/`, `README.md`, `STORE_LISTING.md`,
`COMO-PROBAR.md` y `package.json`.

## Atribución y alertas

**Fuente: Portal de Datos Abiertos www.datos.gov.co.**
La fecha del pie es `atribucion.actualizadoEn`, leída de `rowsUpdatedAt` en
los metadatos del dataset. El motor la memoriza 24 horas en la misma instancia
para no repetir la petición. No es la fecha de la consulta ni la del build.
Si aún no carga, el popup dice «Fecha del dataset no disponible».

Esta versión **no consulta alertas sanitarias**. El resultado trae
`alertasConsultadas: false` y el popup muestra «No se consultaron alertas
sanitarias» con un enlace manual al buscador oficial del INVIMA. No hace
ninguna petición a ese sitio.

La caché guarda filas del dataset, no el veredicto. Si el origen es caché, la
hora que se muestra es la de la consulta que trajo esas filas
(`cacheGuardadoEn` / `datosCrudosDe`), no la del recálculo del día.

El token de datos.gov.co lo guarda el popup en `chrome.storage.local`, clave
`config:socrataAppToken`. El motor no tiene clave propia: lo recibe en
`evaluar(..., { token })` y lo manda como `X-App-Token` solo si la URL es de
datos.gov.co. Un 429 abre el campo. Un 403 no.

## Lo que queda para la etapa tres

- Las alertas sanitarias: la pieza del buscador del INVIMA, detrás de su
  interruptor y apagada.
- Con ellas encendidas se agregan `ALERTA` y `ALERTA_POR_CONFIRMAR` y los campos
  `terminosAlertas` y `alertasTotalesPorTermino`.
