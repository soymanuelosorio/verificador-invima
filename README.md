# verificador-invima

Un verificador de registro sanitario INVIMA para productos de dropshipping en Colombia.
Le pasas el nombre de un producto o un número de registro y te dice si está **vigente**,
**vencido** o si **no tiene registro**, con el motivo y las fuentes.

```
$ python verificar.py "rodillera con soporte metalico ref 3129"

CONSULTA  rodillera con soporte metalico ref 3129
TIPO       nombre de producto
RESULTADO  ROJO  ·  Sin registro INVIMA identificable
```

## El problema

Vender un producto que exige registro sanitario sin tenerlo, o vender uno que tiene una
alerta sanitaria encima, es una forma rápida de perder la cuenta de anuncios y el dinero
de la pauta. En dropshipping el catálogo del proveedor no dice nada de esto: el producto
llega con un nombre comercial inventado, sin marca ni titular, y uno se entera del
problema cuando Meta rechaza el anuncio o cuando el INVIMA publica una alerta.

Los datos sí son públicos. El problema es que nadie los consulta antes de pautar, porque
el buscador del INVIMA es lento de usar a mano y el dataset abierto tiene 1,4 millones de
filas sin buscador de nombre comercial. Esta herramienta cierra ese paso.

## Qué devuelve

Un semáforo, un estado y el motivo. Tres colores, pero once estados: antes había tres
colores para cinco situaciones distintas y eso aplastaba casos que no son lo mismo.

| Estado | Color | Significa |
| --- | --- | --- |
| `CUBIERTO` | **VERDE** | Número de registro verificado y vigente. Es la única vía al verde por registro. |
| `NO_REQUIERE` | **VERDE** | La categoría está identificada y figura en la tabla de ámbito como no vigilada por el INVIMA, con su razón y su norma. |
| `POR_VENCER` | **AMARILLO** | El registro está vigente y vence en 90 días o menos. |
| `CONTRADICCION_FECHA` | **AMARILLO** | El dataset marca el registro como `Vigente`, pero la fecha de vencimiento ya pasó. Se señala como contradicción del dataset, no como prueba de vigencia. |
| `NO_ENCONTRADO` | **AMARILLO** | Se buscó y no aparece. No prueba que no lo tenga: puede estar con otro nombre o a nombre del importador. |
| `AVERIGUA` | **AMARILLO** | Solo coincide el nombre, hay candidatos parecidos, el número existe pero está a nombre de otro importador, o la categoría sale de palabras y no de un dato. |
| `OTRA_AUTORIDAD` | **AMARILLO** | Lo vigila el ICA u otra autoridad, no el INVIMA. |
| `NO_VIGENTE` | **ROJO** | El registro existe pero está vencido, cancelado, negado o suspendido. |
| `ALERTA_POR_CONFIRMAR` | **AMARILLO** | Una alerta coincide por el nombre o por el titular de un candidato, sin código verificado: se muestra aparte, no como veredicto. |
| `ALERTA` | **ROJO** | Alerta sanitaria sobre un producto identificado por su código verificado. |
| `PROHIBICION_POR_CONFIRMAR` | **AMARILLO** | El nombre apunta a un producto que no se puede anunciar, pero la categoría sale de palabras: advertencia, no prohibición confirmada. |
| `PROHIBIDO_PAUTAR` | **ROJO** | Se puede tener, no se puede anunciar al público general, y la categoría la declaraste tú con `--tipo` sobre una norma verificada. |

Además entrega: estado, fecha de vencimiento, titular y clase de riesgo de cada registro
encontrado; los candidatos cuando se busca por nombre; las alertas sanitarias que
coinciden y las que solo se parecen; la base legal de la categoría, con la norma citada;
y los avisos sobre datos contradictorios.

En JSON, `motivo_principal` dice cuál de las señales manda en el resultado, porque el
estado da el color pero no cuál pesó: `titular` (el titular que declaraste no coincide con
el del registro), `alerta`, `prohibicion`, `vencimiento`, `registro`, `categoria`,
`sin_registro`, `sin_evidencia` o `contradiccion_fecha`. Los campos que ya existían
conservan su nombre y su valor; este solo se agrega.

## La regla del verde

**Verde solo con el número de registro verificado.** Una sola vía.

El dataset no trae marca comercial en casi ninguna categoría. Eso significa que un nombre
genérico coincide literalmente con registros de terceros: "SERUM VITAMINA C", "SHAMPOO",
"EAU DE PARFUM" y "EYE SHADOW" son nombres registrados de miles de filas, de empresas que
no tienen nada que ver contigo. Una versión anterior daba **verde** en esos casos, atado
al registro de otra empresa. Era un falso verde, y un falso verde es peor que un rojo de
más: manda a vender algo que no está cubierto.

Nada autodeclarado llega a verde:

- **El nombre** no es evidencia. Es `AVERIGUA`, amarillo, con el registro que se encontró,
  su titular y la instrucción de pedir el número al proveedor.
- **`--titular`** tampoco. Cuando el importador que declaras coincide con el del registro,
  la herramienta lo dice y afina el candidato, pero sigue en amarillo: ese nombre lo
  escribiste tú y nadie lo verificó.
- **`--tipo`** tampoco da verde. Prevalece para la ruta de exención, así que la categoría
  que declaras manda y el color sale de la tabla de ámbito. Pero no limpia una prohibición:
  si el nombre del producto dispara una regla de categoría prohibida y lo que declaras no
  coincide, el resultado es amarillo con el motivo de la discrepancia, nunca rojo.

**Rojo solo con evidencia**: un registro vencido, una alerta sanitaria o una prohibición
de publicidad. Que algo no aparezca no es evidencia de nada, y por eso es amarillo. Un
registro vencido a nombre de otra empresa tampoco es rojo: prueba que ese registro existe y
está vencido, no que cubra el producto consultado. Si declaras el titular y no coincide, el
estado del registro se muestra y se pide confirmar el número.

El otro verde no viene del dataset sino de la norma: cuando la categoría del producto está
identificada y figura en la tabla de ámbito como no vigilada por el INVIMA, el resultado es
`NO_REQUIERE` verde con la razón y la norma a la vista. Ver "El ámbito del INVIMA", abajo.
Una categoría que no esté en esa tabla nunca produce ese verde.

## La fuente de datos

Todo sale de dos fuentes públicas, consultadas en vivo. No hay datos copiados ni
inventados.

**1. Registros sanitarios.** Dataset *INFORMACIÓN SOBRE RS Y NSO VIGENTES Y VENCIDAS*
(id `ui32-p9f2`) del portal datos.gov.co, publicado por el INVIMA.

- Endpoint: `https://www.datos.gov.co/resource/ui32-p9f2.json` (Socrata, se consulta con SoQL)
- 1.406.496 filas al 14 de diciembre de 2026
- Estados posibles en los datos: `Vigente` (745.496 filas) y `Vencido` (661.000)
- Grupos: COSMETICOS (586.651), MEDICO QUIRURGICOS (258.410), ALIMENTOS (202.495),
  REACTIVO DIAGNOSTICO (89.830), REACTIVOS IN VITRO (76.449), MEDICAMENTOS (74.145),
  ASEO Y LIMPIEZA (52.217), BEBIDAS ALCOHOLICAS (39.773), SUPLEMENTO DIETARIO (11.852),
  BIOLOGICOS (5.061), FITOTERAPEUTICO (3.289), ODONTOLOGICOS (2.877), HOMEOPATICOS (2.808),
  PLAGUICIDAS (617) y otros menores.
- Campos que usa la herramienta: `rsynso` (número de registro o notificación),
  `producto`, `titular`, `estadoregistro`, `fechaexpedicion`, `fechavencimiento`, `grupo`,
  `modalidad`, `usos`, `expediente`.

**2. Alertas sanitarias.** Buscador oficial del INVIMA:
`https://investigacionsanitaria.invima.gov.co/alertas-sanitarias?q=<término>`
Devuelve HTML con una tarjeta por alerta: número, título, dirección técnica, tipo,
fecha, motivo (producto fraudulento, producto defectuoso, etc.) y enlace.

**3. Complemento para suplementos.** Dataset *REGISTROS SANITARIOS DE SUPLEMENTOS
DIETARIOS* (id `uqkt-7tia`, `https://www.datos.gov.co/resource/uqkt-7tia.json`,
8.588 filas). El dataset principal no trae marca comercial, y este sí. Se consulta solo
cuando el registro encontrado es un suplemento dietario, para mostrar la marca.

> Nota sobre los identificadores: la descripción original del proyecto mezclaba el id
> `ui32-p9f2` (el dataset de RS y NSO, 1,4 millones de filas) con la URL `uqkt-7tia`
> (el dataset de suplementos dietarios, 8.588 filas). Son datasets distintos. La
> herramienta usa `ui32-p9f2` como fuente principal porque es el que cubre todas las
> categorías, y `uqkt-7tia` solo como complemento de marca.

## Uso

No tiene dependencias. Solo Python 3.8 o superior y conexión a internet.

```bash
# buscar por nombre de producto
python verificar.py "rodillera con soporte metalico ref 3129"

# buscar por número de registro
python verificar.py "SD2017-0003989"
python verificar.py "INVIMA 2022DM-0026318"

# el mismo código escrito de cualquier forma
python verificar.py "C 1234"
python verificar.py "L-003897 R1"

# decir de qué tipo es el producto cuando el nombre no lo dice
python verificar.py "Lullabites" --tipo suplemento

# salida JSON para automatizar
python verificar.py "Echo Free" --json

# más rápido, sin consultar alertas
python verificar.py "creatina monohidrato" --sin-alertas

# decir quién es tu importador cuando solo coincide el nombre
python verificar.py "serum vitamina c" --titular "LUISA CHIMA S.A.S."

# revisar un catálogo entero
python verificar.py --lote productos.txt
```

Opciones:

| Opción | Para qué |
| --- | --- |
| `--json` | Salida JSON completa (semaforo, estado, motivo_principal, motivos, registros, alertas, avisos, fuentes). Con `--lote`, un objeto JSON por línea, uno por producto, y el progreso por stderr. |
| `--tipo` | Declara la categoría: `suplemento`, `alimento`, `cosmetico`, `medicamento`, `dispositivo`, `aseo`, `plaguicida`, `odontologico`, `veterinario`, `otro`. Prevalece para la exención, pero no limpia una prohibición. |
| `--titular` | Importador o titular que declaras. Si coincide con el del registro encontrado, afina el candidato y lo dice, pero no llega a verde: es una autodeclaración. Si no coincide con el de un número de registro, el aviso no basta: ese número no llega a verde, porque puede ser de otra referencia o de otra empresa. Y la discrepancia pasa a ser el motivo principal, por encima de la fecha: no se recomienda renovar un registro que no está a nombre del importador. |
| `--lote` | Archivo con un producto por línea. Evalúa todos y resume al final, contando aparte los que no se pudieron consultar. |
| `--pausa` | Segundos de espera entre productos de un lote (0.5 por defecto). |
| `--sin-alertas` | No consulta el buscador de alertas. |
| `--limite N` | Cuántos registros mostrar (por defecto 5). |
| `--sin-color` | Sin colores ANSI. |

Códigos de salida: `0` si la consulta se resolvió (sea verde, amarillo o rojo), `2` si no
se pudo consultar una fuente. En un lote, `0` solo si ningún producto falló y `2` si alguno
falló: un producto que no se pudo consultar no es un amarillo, y contarlo como tal haría
creer que se verificó algo que nunca se consultó.

Si haces muchas consultas seguidas, datos.gov.co empieza a responder `403`. La herramienta
reintenta con espera y luego lo dice. Para uso intensivo, saca un token gratuito en
datos.gov.co y expórtalo como `SOCRATA_APP_TOKEN`; la herramienta lo envía solo.

## Cómo decide

### Cómo busca

La consulta se normaliza una sola vez y se busca por los dos lados: por código y por
nombre. No hay una decisión previa sobre "esto parece un número" o "esto parece un
nombre"; decide lo que aparece.

- **Código.** Se quitan tildes, el prefijo `INVIMA` inicial y todos los separadores
  (espacios, guiones, puntos, barras), y la revisión final (`R1`, `R-1`, `R2`) se compara
  aparte, como número. Así `C 1234`, `C-1234` y `c.1234` son la misma consulta, y
  `L-003897 R1` encuentra la fila `L-003897 R1`. La misma limpieza se aplica al valor
  guardado, porque el dataset mezcla formatos: `INVIMA C - 033768`, `C.042455`,
  `C.-042472`, `L- 000479`, `L- 000532 R2`. Si la igualdad no encuentra nada, se busca por
  prefijo para alcanzar una revisión que no se escribió (`L 000532` encuentra
  `L- 000532 R2`). Nada de lo que devuelve la API se da por bueno sin comparar la base
  completa: `NSOC12343-22CO` no es `C1234` aunque lo contenga.
- **Nombre.** El nombre comercial de un catálogo casi nunca coincide palabra por palabra
  con el registro, porque el registro usa el nombre técnico del fabricante. La búsqueda
  sigue siendo progresiva: índice de texto completo del portal, luego `LIKE` relajando
  términos (todos, dos, uno, prefijo de cinco letras), puntaje por cobertura y por frase
  literal, y confirmación solo cuando la consulta aparece literal en el nombre registrado
  o cuando la referencia (`ref 3129`) aparece en el registro.
- **Decisión.** Gana el código cuando aparece: el veredicto es el del registro, y si el
  nombre además confirma otro registro se muestra como aviso. Si el código no aparece,
  decide el nombre: coincidencia confirmada, candidatos parecidos, o nada. Cuando no
  aparece en ningún lado manda la categoría: **rojo** si la exige, **verde** si no la
  exige, **amarillo** si no se pudo determinar. Un nombre nunca da verde: aunque la
  coincidencia sea exacta, el registro puede ser de otro producto o de otra empresa, así
  que el resultado queda en **amarillo** con el número para que se confirme a mano.
- **El semáforo no cambia.** `Vigente`, sin contradicción y con vencimiento a más de 90
  días es **verde**; `Vigente` con contradicción o que vence en 90 días o menos es
  **amarillo**; cualquier otro estado (`Vencido`, `Cancelado`, `Negado`, `Suspendido`,
  `En trámite`...) es **rojo**.

Un código que no existe ya no se marca rojo automáticamente. Si la consulta no dice de qué
producto se trata, la respuesta es **amarilla**, con el mensaje de qué se buscó y qué no
apareció: `C 1234` da amarillo y no arrastra labiales de otra marca que solo comparten
letras. El rojo queda para cuando hay evidencia sobre el producto consultado: un registro
que existe y no está vigente, una alerta sanitaria, o una prohibición de publicidad con la
categoría declarada. `--tipo suplemento "SD2017-9999999"` sigue siendo amarillo: un código
ausente y una categoría declarada no son evidencia de nada.

Con `--json`, `tipo` toma tres valores (`registro`, `nombre`, `sin_resultado`) y `via` dice
por dónde se resolvió (`codigo`, `codigo_otra_revision`, `nombre_confirmada`,
`nombre_candidatos`, `ninguna`). Se agregan `normalizado` (la consulta partida en código y
términos), `busqueda` (qué se consultó por cada lado y qué devolvió) y
`candidatos_por_nombre` (los registros que confirmó el nombre cuando el veredicto lo dio el
código).

### Las alertas

Se consulta el buscador del INVIMA con la consulta completa, con la versión sin espacios
(`Echo Free` → `EchoFree`) y con el término más largo. Cada alerta que vuelve se clasifica:

- **producto**: el nombre del producto aparece en el título de la alerta.
- **titular**: aparece el nombre del titular del registro, no el producto.
- **relacionada**: el buscador la devolvió por parecido de texto, pero el título no
  coincide. Se muestra como pista, nunca como veredicto.

Y la coincidencia por producto o por titular no basta para pintar rojo. Una alerta dice
algo sobre el producto consultado solo cuando ese producto está identificado por su código
verificado:

- **Con el código verificado** → `ALERTA`, rojo. Pesa más que cualquier registro: no se
  pauta mientras no esté aclarado.
- **Solo por nombre, o por el titular de un registro candidato** → `ALERTA_POR_CONFIRMAR`,
  amarillo. La alerta se muestra aparte, con la instrucción de pedir el número al
  proveedor. Los nombres de catálogo son genéricos y el titular de un candidato puede
  señalar otro producto de esa misma empresa.

La alerta que coincide va arriba, en un bloque con encabezado propio
(`ALERTAS SANITARIAS`) que sale antes de los motivos, porque es el dato que cambia la
decisión y no debe quedar enterrado entre explicaciones. Los motivos ya no repiten el
detalle de la alerta: solo dicen por qué el semáforo quedó en amarillo y qué falta para
cerrarlo. Al final de la salida queda únicamente `ALERTAS RELACIONADAS`, las que el
buscador devolvió por parecido de texto y no son este producto.

Esta separación es la decisión más importante de la herramienta. El buscador del INVIMA
hace coincidencia laxa: buscar `MEDI VARIC` devuelve 14 documentos, y buscar `biotina`
devuelve alertas de productos fraudulentos que no tienen nada que ver con el registro
`SD2017-0003989` de BIOTINA + ZINC. Si se tomara cada resultado como coincidencia, la
herramienta daría rojo en casi todo y no serviría para decidir nada.

### La categoría

El dataset no dice si un producto "necesita" registro: solo dice qué registros existen.
Para saber si la ausencia de registro es un problema hay que clasificar el producto, y la
herramienta lo hace en este orden, de la fuente más fuerte a la más débil:

1. **La dirección misional del INVIMA** del registro encontrado (`nombredireccion`). Es la
   fuente autoritativa y no una estimación: si el registro lo vigila la Dirección de
   Dispositivos Médicos, el producto es dispositivo médico, diga lo que diga el nombre.
2. **El grupo del registro** (`grupo`), cuando la dirección no alcanza.
3. **El tipo declarado con `--tipo`**, que prevalece para la ruta de exención pero no limpia
   una prohibición.
4. **Reglas por palabras del nombre**, solo cuando no hay ningún registro. Aquí van primero
   las dos reglas especiales: dispositivo bucal sobre medida y producto de uso animal.
5. Si el nombre no dice nada, `AVERIGUA` y pide `--tipo` en vez de adivinar.

Cada categoría lleva su origen en la salida: `dato del registro`, `categoría forzada por el
usuario`, `categoría según el registro candidato X, no verificada para tu producto` o
`estimada por palabras del nombre`. Solo la primera es concluyente.

Las dos reglas especiales tienen dos niveles, y no es lo mismo:

- **Dispositivo bucal sobre medida.** Resolución 214 de 2022 (artículo 31) y Circular
  Externa 008 de 2025: no llevan registro, pero exigen prescripción de odontólogo y no se
  pueden anunciar al público general. Por palabras del nombre va **amarillo**
  (`PROHIBICION_POR_CONFIRMAR`): la norma está verificada, la clasificación del producto no.
  Con `--tipo odontologico` va **rojo** (`PROHIBIDO_PAUTAR`).
- **Producto de uso animal** → `OTRA_AUTORIDAD`. Cosmético veterinario: Resolución 54 de
  2020 y Resolución 1578 de 2022 del ICA.

Esto corrige tres errores que tenía la versión anterior: "gafas de aumento" y "bloqueador
solar" quedaban en categoría desconocida porque esas palabras no estaban en ninguna lista,
y "champú para mascotas" se clasificaba como cosmético del INVIMA cuando lo vigila el ICA.

### El ámbito del INVIMA

"No requiere registro" no se afirma por parecido. Se afirma porque la norma dice qué
vigila el INVIMA. La Ley 9 de 1979 (artículo 457) enumera los productos que requieren
registro sanitario, el Decreto 1290 de 1994 (artículo 4) fija las funciones del INVIMA, y
su lista de productos vigilados dice cuáles son. Lo que no está en esa lista queda fuera de
su competencia.

| Categoría | ¿Vigila el INVIMA? |
| --- | --- |
| Alimentos, bebidas y bebidas alcohólicas | Sí |
| Cosméticos | Sí |
| Medicamentos, fitoterapéuticos, homeopáticos, biológicos | Sí |
| Dispositivos médicos y reactivos de diagnóstico | Sí |
| Suplementos dietarios | Sí |
| Aseo, higiene y limpieza | Sí |
| Plaguicidas de uso doméstico | Sí |
| Dispositivos bucales sobre medida | No llevan registro, pero exigen prescripción y no se pueden pautar |
| Cosméticos de uso veterinario | No: los registra el ICA |
| Muebles y hogar | No |
| Textil y calzado | No |
| Ferretería y herramientas | No |
| Electrónica de consumo | No |
| Juguetes sin componente sanitario | No |
| Vehículos y accesorios | No |
| Accesorios de mascota | No |
| Papelería y oficina | No |

El verde solo sale si la categoría del producto está identificada y aparece en la columna
de "No". Si el nombre no alcanza para identificar la categoría, el resultado es `AVERIGUA`
amarillo, aunque el producto parezca un accesorio: la duda no se resuelve adivinando.

Y el verde dice sobre qué se apoya. El motivo nombra el origen de la categoría: "identificada
por el nombre del producto" o "identificada por un dato del registro", según el caso. Así
quien lee sabe si el veredicto se sostiene en un campo del dataset o en el nombre comercial
que él mismo escribió.

### La base legal

Cada veredicto sale con la norma que lo sostiene, citada. Todas las citas se verificaron
contra el normograma del INVIMA, el Ministerio de Salud o el ICA:

| Categoría | Norma |
| --- | --- |
| Cosmético | Decreto 219 de 1998, artículos 13 y 14 literal l; NSO por Decisión 833 de 2018; protectores solares, Resolución 3132 de 1998 |
| Aseo y limpieza | Decreto 1545 de 1998, artículo 13 |
| Dispositivo médico | Decreto 4725 de 2005; gafas de lectura, Concepto 2038222 de 2018 (Clase I, registro automático, sin fórmula) |
| Medicamento | Decreto 677 de 1995 |
| Alimento y bebida | Decreto Ley 019 de 2012, artículo 126; Decreto 539 de 2014; Resolución 2674 de 2013 |
| Suplemento dietario | Decreto 3249 de 2006 |
| Bebida alcohólica | Decreto 1686 de 2012, artículo 58 (modificado por el Decreto 162 de 2021) |
| Plaguicida | Decreto 1843 de 1991 |
| Bucal sobre medida | Resolución 214 de 2022; Circular Externa 008 de 2025 |
| Cosmético veterinario | Resolución 54 de 2020 y Resolución 1578 de 2022 del ICA |

Cuando una categoría no tiene cita verificada, la herramienta lo dice y no cita nada.
No inventa normas para llenar el campo.

Los enlaces de las fuentes se comprobaron uno por uno el 2026-12-16 y los once responden
200. Lo que la suite de pruebas **no** comprueba es la aplicabilidad ni la vigencia de esas
normas: eso hay que revisarlo a mano cuando se actualice la tabla, y la herramienta no lo
sustituye.

## Pruebas con datos reales

Dieciséis casos corridos contra la API el 17 de diciembre de 2026. La tabla resume los
trece más ilustrativos; la salida completa de los dieciséis está en
[`pruebas.md`](pruebas.md). Las pruebas de `tests/` son otra cosa: corren sin
red y no dependen del estado de las fuentes.

| Consulta | Resultado | Qué muestra |
| --- | --- | --- |
| `rodillera con soporte metalico ref 3129` | AMARILLO · candidatos, ninguno confirmado | Dispositivo médico. Hay registros de rodilleras de otras marcas (Medi Varic, BSN), ninguno es este producto: no aparece la referencia 3129. |
| `Lullabites` | AMARILLO · sin categoría clara | El nombre no dice qué es el producto. El prefijo `lulla` solo encuentra una lámpara de fototerapia LULLABY, que se descarta. |
| `Lullabites --tipo suplemento` | AMARILLO · no aparece registro | Con la categoría forzada: suplemento sin registro a la vista. Pide el número al proveedor. |
| `Echo Free` | AMARILLO · alerta por confirmar | Coincide con la alerta 157-2026 del 29-05-2026, producto fraudulento. La coincidencia es solo del nombre: se muestra aparte y se pide el número. |
| `SD2017-0003989` | VERDE · cubierto | BIOTINA + ZINC de SOLARVIT COLOMBIA S.A.S., vigente hasta 2027-03-23, marca NATURAL NUTRITION. |
| `serum vitamina c` | AMARILLO · solo coincide el nombre | Coincide con un registro de otra empresa. No es verde. |
| `serum vitamina c --titular "LUISA CHIMA S.A.S."` | AMARILLO · titular declarado | El titular coincide, pero lo declaró el usuario: sigue en amarillo. |
| `gafas de aumento` | AMARILLO · dispositivo médico | Los candidatos son `MEDICO QUIRURGICOS` con nivel de riesgo I: gafas de lectura. Falta el número del proveedor. |
| `carillas dentales` | AMARILLO · prohibición por confirmar | El nombre apunta a un dispositivo bucal sobre medida: Resolución 214 de 2022 y Circular 008 de 2025. Como la categoría sale del nombre, se advierte. |
| `carillas dentales --tipo odontologico` | ROJO · prohibido pautar | Con la categoría declarada y la norma verificada, la prohibición se afirma. |
| `champu para mascotas` | AMARILLO · lo vigila el ICA | Cosmético de uso veterinario: Resolución 54 de 2020 del ICA, no el INVIMA. |
| `C-1234` | AMARILLO · código no encontrado | Un código ausente no prueba nada. Amarillo, no rojo. |
| `organizador de cocina` | VERDE · no requiere | Categoría MUEBLES Y HOGAR, fuera del ámbito del INVIMA: Ley 9 de 1979 art. 457 y Decreto 1290 de 1994 art. 4. |

## Decisiones de diseño

- **El verde exige evidencia.** Solo el número de registro verificado llega a verde. Una
  coincidencia de nombre es `AVERIGUA` aunque sea literal, porque el dataset no trae marca
  y los nombres genéricos coinciden con registros de terceros. El titular que declara el
  usuario y la categoría que fuerza con `--tipo` tampoco: son autodeclaraciones.
- **Rojo solo con evidencia.** Vencido, cancelado, alerta sanitaria o prohibición de
  publicidad. Lo que no aparece es amarillo: la ausencia de un dato no prueba su ausencia.
  Una coincidencia de nombre con un registro vencido también es amarilla, y el estado del
  candidato se muestra aparte, para no afirmar que ese registro es del producto. Lo mismo
  con el número de registro: si el titular que declaraste no coincide con el del registro,
  ni el vigente llega a verde ni el vencido llega a rojo, y la discrepancia se lee
  primero, por encima del vencimiento. El titular que coincide sí: entonces el número es
  del producto consultado y su estado pesa.
- **"No requiere registro" se afirma con la norma, no con el nombre.** El verde de
  `NO_REQUIERE` exige que la categoría esté en la tabla de ámbito como no vigilada, con su
  razón y su norma. Sin categoría identificada, amarillo.
- **Una prohibición de pautar tampoco se afirma por el nombre.** Rojo solo cuando la
  categoría está declarada y la norma verificada; por palabras, advertencia amarilla. Y la
  salida dice la premisa: "según el tipo que declaraste, odontológico, ...".
- **Una alerta sanitaria tampoco se afirma por el nombre.** Rojo solo con el código
  verificado; por nombre o por titular de un candidato, amarillo con la alerta aparte.
- **La categoría dice de dónde sale**, y no es lo mismo un dato del registro que el nombre
  comercial o un registro candidato de otra empresa.
- **Sin dependencias.** Solo biblioteca estándar: `urllib`, `json`, `re`, `argparse`. Se
  puede correr en cualquier máquina con Python, sin instalar nada, que es lo que hace
  falta para una herramienta que se usa treinta segundos antes de decidir una campaña.
- **El estado y la fecha se revisan por separado.** Hay 27.132 filas marcadas `Vigente`
  cuya fecha de vencimiento ya pasó. La herramienta no elige una de las dos versiones:
  muestra el registro y avisa de la contradicción, porque el dataset público va por
  detrás del estado real y solo el buscador del INVIMA lo confirma.
- **No inventa el match.** Un nombre de catálogo casi nunca coincide con el registro. La
  herramienta prefiere decir "candidatos parecidos, ninguno confirmado" antes que afirmar
  que un producto tiene registro cuando no lo tiene. Un falso verde es peor que un rojo
  de más.
- **La ausencia de coincidencia no se disfraza.** Cuando no hay registro dice "no aparece
  ningún registro para este producto", no "el producto no tiene registro", y explica qué
  hacer según la categoría.
- **Las alertas se clasifican por título, no por resultado del buscador.** Ver arriba.
- **La referencia es la prueba fuerte.** Si el producto trae `ref 3129` y esa referencia
  aparece en el registro, la coincidencia se marca confirmada aunque el nombre comercial
  no coincida. Es la única forma de amarrar un producto de catálogo a un registro técnico.
- **Todo se consulta en vivo.** No hay caché ni copia local del dataset: una fila de hace
  un mes no sirve para decidir si hoy se puede pautar.

## Límites: qué no puede saber y por qué

Esto es lo que la herramienta **no** puede resolver, y conviene saberlo antes de confiar
en un verde.

1. **No sabe si el producto que vas a vender es exactamente el registrado.** El dataset
   registra el nombre técnico del fabricante y su titular. El catálogo de dropshipping
   trae un nombre comercial inventado y, muchas veces, ni marca ni importador. Si no hay
   referencia, marca o titular, la coincidencia por nombre es una pista, no una prueba.
2. **No conoce la marca en la mayoría de las categorías.** Solo el dataset de suplementos
   dietarios trae marca. Para dispositivos médicos, cosméticos o alimentos, el registro no
   dice la marca comercial, y ahí no hay forma de amarrar el nombre del catálogo.
3. **No puede ver el interior de los PDF de alertas.** El buscador indexa el texto de las
   alertas consolidadas, pero muchas alertas listan decenas de productos dentro de un PDF.
   Que un producto no aparezca en el buscador no prueba que no esté en una alerta.
4. **No ve el registro de otras autoridades.** Alimentos de origen animal y vegetal en
   estado natural, fertilizantes y algunos insumos son competencia del ICA, no del INVIMA.
   Un producto sin registro INVIMA puede estar legalmente en otra ventanilla.
5. **No reemplaza la consulta oficial.** El dataset público se actualiza con retraso y
   solo trae dos estados (`Vigente` y `Vencido`); el sistema real tiene más (en trámite,
   cancelado, suspendido). Para cerrar una compra o una campaña, confirma el número en el
   buscador de registros del INVIMA.
6. **No dice si el producto cumple las reglas de Meta.** Una alerta sanitaria o un registro
   vencido son un problema legal y de plataforma, pero las políticas de publicidad de cada
   red tienen además sus propias restricciones por categoría.
7. **La categoría se estima por palabras.** `--tipo` existe justamente porque el nombre no
   siempre lo dice. Si el producto es un suplemento y lo tratas como un accesorio, el
   resultado será un verde equivocado.

## Estructura

```
verificar.py            # todo el programa: consulta, puntaje, veredicto, salida
tests/                  # pruebas offline: python -m unittest
README.md               # este archivo
pruebas.md              # salida completa de los casos de prueba, con fecha
```

## Fuentes oficiales

- Dataset de registros: <https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2>
- Alertas sanitarias: <https://investigacionsanitaria.invima.gov.co/alertas-sanitarias>
- Consulta de registros del INVIMA: <https://www.invima.gov.co/consulta-registros>
