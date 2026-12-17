# Paridad Python ↔ JS

El arnés compara el `Resultado` de `verificar.py` con el de
`extension/motor/index.js`. Los dos lados corren con alertas apagadas:
`sin_alertas=True` en Python y `alertas: false` en JS.

```bash
node --test extension/test/*.test.mjs
```

Eso ejecuta `manifest-and-popup.test.mjs` y, a través de `paridad.test.mjs`,
`paridad.mjs`. El runner es `python_runner.py` (stdlib). No hace falta npm.

## Qué se compara

`mapa.mjs` pasa el JSON de Python de `snake_case` a `camelCase` (`fecha_consulta`
→ `fechaConsulta`, `dias_para_vencer` → `diasParaVencer`, `se_busca` →
`seBusca`, `se_busco` → `seBusco`, y el resto igual). Compara el `Resultado`
campo a campo.

Solo se excluyen:

- `motorVersion`
- `origenResultado`
- `cacheGuardadoEn`

`verificar.py` no manda `alertas_consultadas` ni `errores` cuando la consulta
resuelve. Con las alertas forzadas a apagadas, el arnés completa
`alertasConsultadas: false` y `errores: []` si faltan. No rellena ningún campo
del veredicto.

## Grupos

### Grupo A — 94 casos puros

Son las pruebas de `tests/test_*.py` que no son CLI, lote ni API real:

| Módulo | Qué cubre |
| --- | --- |
| `test_decision.py` | qué vía gana |
| `test_normalizacion.py` | código y tokens |
| `test_busqueda_codigo.py` | formas y clasificación de filas |
| `test_semaforo_nombre.py` | `TestNombreNoDaVerde` |
| `test_veredicto.py` | estados, categoría, base legal |

`python_runner.py` con `{"op":"grupo-a"}` las ejecuta. Donde la prueba llama
a `evaluar`, guarda las filas que devolvieron los dobles y vuelve a evaluar
con `sin_alertas=True`. Esa segunda salida es la referencia. La prueba
original sigue con el flag que ella pidió, así las que miran alertas no se
rompen; la comparación con JS no las usa.

Hoy `extension/motor/index.js` exporta el stub (`ES_STUB === true`). La
comparación campo a campo queda en skip, con el mensaje de enchufar el motor.
El resto del grupo A sí corre: las 94 pruebas de Python tienen que pasar, y
cada referencia sale con `alertas: []` y sin `terminos_alertas`.

Cuando Manuel entregue el motor:

1. En `extension/motor/index.js`, cambia la línea del stub por el módulo real.
   El comentario lo marca: `STUB TEMPORAL: reemplazar por el motor JS de Manuel`.
2. No exportes `ES_STUB`, o expórtalo `false`.
3. Si `opciones.dobles` viene, no salgas a la red. Úsalo en este orden:

   ```js
   dobles = {
     codigo: [{ filas, nivel, consulta }], // cola de buscar_por_codigo
     nombre: [{ filas, estrategia }],      // cola de buscar_por_nombre
     marca: [ { marca, presentacion, expediente } | null ],
   }
   ```

   `filas` son filas crudas de Socrata, como las de `verificar.py`.
4. `normalizarConsulta` tiene que devolver la misma forma que
   `normalizar_consulta` (ya en camelCase).
5. Vuelve a correr `node --test extension/test/*.test.mjs`. El skip
   desaparece y el campo a campo tiene que quedar en cero diferencias.

Las pruebas del grupo A que no llaman a `evaluar` ni a `normalizar_consulta`
(formas SoQL, color ANSI, invariantes de tablas) se ejecutan en Python para
confirmar que siguen verdes. No tienen un `Resultado` que diffear. Los 11
estados y las claves de `tipo` sí se comparan aparte, contra `COLOR_POR_ESTADO`
y las listas de `extension/claves.js`, y eso corre hoy.

### Grupo B — 35 casos, excluidos

18 de `tests/test_cli.py` y 17 de `tests/test_lote.py`.

Quedan fuera a propósito. Prueban argparse, el color ANSI, los códigos de
salida, el texto que se imprime y el archivo de lote. Nada de eso es el
`Resultado` que muestra el popup, y la extensión no tiene línea de comandos
ni modo lote. Correrlos contra el motor JS compararía presentación, no el
contrato. Siguen en `python -m unittest` / `pytest`.

### Grupo C — fixtures

`extension/test/fixtures/`:

- `ui32-p9f2.ejemplo.json`: arreglo de filas crudas del dataset de registros,
  con las columnas que lee `verificar.py` (`rsynso`, `producto`, `titular`,
  `estadoregistro`, `fechavencimiento`, `fechaexpedicion`, `grupo`,
  `modalidad`, `usos`, `expediente`, `nivelriesgo`, `nombredireccion`, y
  también `rol`, `nombrerol`, `vidautil`).
- `uqkt-7tia.ejemplo.json`: filas crudas del dataset de suplementos.
  `buscar_marca_suplemento` usa `registro_sanitario`, `marca`,
  `presentacioncomercial` y `expediente`.

Son ejemplos, no una copia del portal. Sirven para documentar la forma que
el motor va a recibir. No están en camelCase.

### Grupo D — API real, opt-in

Cinco consultas: las cuatro de `tests/test_vivo.py` y la de
`TestVivoNombre`. No corren solas.

Con el motor real ya enchufado:

```bash
INVIMA_VIVO=1 node --test extension/test/paridad.test.mjs
```

Con el stub, el test sigue en skip aunque la variable esté en 1: el stub no
consulta el portal y la comparación no tendría sentido.

## Operaciones del runner

JSON por stdin, JSON por stdout.

| `op` | Qué hace |
| --- | --- |
| `listar` | ids de los grupos A, B y D |
| `tipos` | claves de `MAPA_TIPO` y colores de `ESTADOS` |
| `normalizar` | `normalizar_consulta` |
| `evaluar` | `evaluar` con `sin_alertas=True`. Exige `dobles` o `en_vivo` |
| `grupo-a` | corre las 94 y devuelve las referencias con la consulta de alertas apagada |

`en_vivo: true` sin `INVIMA_VIVO=1` es un error. Sin `dobles` y sin
`en_vivo`, también: así una prueba no pega al portal por accidente.
