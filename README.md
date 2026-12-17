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

Un semáforo y el motivo:

| Color | Significa |
| --- | --- |
| **VERDE** | Hay un registro vigente, verificado por su número, que cubre el producto, o el producto no es de una categoría que el INVIMA vigile. Una coincidencia por nombre nunca da verde. |
| **AMARILLO** | Hay algo que revisar a mano: un registro vigente que vence pronto, un registro que figura vigente pero con fecha pasada, candidatos parecidos que no se pueden confirmar, o un producto sin registro cuya categoría no se pudo determinar. |
| **ROJO** | Alerta sanitaria sobre el producto o su titular, registro vencido o no vigente, o producto de categoría regulada sin registro identificable. |

Además entrega: estado, fecha de vencimiento y titular de cada registro encontrado; los
candidatos cuando se busca por nombre; las alertas sanitarias que coinciden y las que
solo se parecen; y los avisos sobre datos contradictorios.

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
```

Opciones:

| Opción | Para qué |
| --- | --- |
| `--json` | Salida JSON completa (semaforo, motivos, registros, alertas, avisos, fuentes). |
| `--tipo` | Fuerza la categoría: `suplemento`, `alimento`, `cosmetico`, `medicamento`, `dispositivo`, `aseo`, `plaguicida`, `otro`. |
| `--sin-alertas` | No consulta el buscador de alertas. |
| `--limite N` | Cuántos registros mostrar (por defecto 5). |
| `--sin-color` | Sin colores ANSI. |

Códigos de salida: `0` si la consulta se resolvió (sea verde, amarillo o rojo), `2` si no
se pudo consultar una fuente.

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
letras. El rojo queda para cuando hay evidencia: un registro que existe y no cubre el
producto, una alerta, o una categoría regulada. Si sabes que el producto es un suplemento,
`--tipo suplemento "SD2017-9999999"` da rojo.

Con `--json`, `tipo` toma tres valores (`registro`, `nombre`, `sin_resultado`) y `via` dice
por dónde se resolvió (`codigo`, `codigo_otra_revision`, `nombre_confirmada`,
`nombre_candidatos`, `ninguna`). Se agregan `normalizado` (la consulta partida en código y
términos), `busqueda` (qué se consultó por cada lado y qué devolvió) y
`candidatos_por_nombre` (los registros que confirmó el nombre cuando el veredicto lo dio el
código).

### Las alertas

Se consulta el buscador del INVIMA con la consulta completa, con la versión sin espacios
(`Echo Free` → `EchoFree`) y con el término más largo. Cada alerta que vuelve se clasifica:

- **producto**: el nombre del producto aparece en el título de la alerta. Pesa más que
  cualquier registro y pinta el semáforo de **rojo**.
- **titular**: aparece el nombre del titular del registro, no el producto. También es rojo,
  con el aviso de revisar el PDF para ver qué producto exacto señala.
- **relacionada**: el buscador la devolvió por parecido de texto, pero el título no
  coincide. Se muestra como pista, nunca como veredicto.

Esta separación es la decisión más importante de la herramienta. El buscador del INVIMA
hace coincidencia laxa: buscar `MEDI VARIC` devuelve 14 documentos, y buscar `biotina`
devuelve alertas de productos fraudulentos que no tienen nada que ver con el registro
`SD2017-0003989` de BIOTINA + ZINC. Si se tomara cada resultado como coincidencia, la
herramienta daría rojo en casi todo y no serviría para decidir nada.

### La categoría

El dataset no dice si un producto "necesita" registro: solo dice qué registros existen.
Para saber si la ausencia de registro es un problema, la herramienta clasifica el nombre
del producto por palabras clave en las categorías que el INVIMA vigila (suplemento
dietario, medicamento, alimento y bebida, cosmético, dispositivo médico, aseo, plaguicida)
y en las que no (organizador, utensilio, ropa, ferretería...).

Si el nombre no dice nada de la categoría, el resultado es **amarillo** y la herramienta
pide `--tipo` en vez de adivinar. Es el caso de las marcas: `Lullabites` no dice qué es.
Con `--tipo suplemento` pasa a rojo, que es lo correcto para una gomita para dormir.

## Pruebas con datos reales

Cuatro casos corridos contra la API el 14 de diciembre de 2026. La salida completa de cada
uno está en [`pruebas.md`](pruebas.md).

| Consulta | Resultado | Qué muestra |
| --- | --- | --- |
| `rodillera con soporte metalico ref 3129` | ROJO · sin registro identificable | La categoría es dispositivo médico y exige registro. Hay 6 registros de rodilleras de otras marcas (Medi Varic, BSN, Mueller), ninguno es este producto: no aparece la referencia 3129. |
| `Lullabites` | AMARILLO · sin registro y sin categoría clara | El nombre no dice qué es el producto. El prefijo `lulla` solo encuentra una lámpara de fototerapia LULLABY, que se descarta. |
| `Lullabites --tipo suplemento` | ROJO · sin registro identificable | Con la categoría forzada, la conclusión es clara: suplemento sin registro no se puede pautar. |
| `Echo Free` | ROJO · alerta sanitaria | Alerta 157-2026 del 29-05-2026, producto fraudulento, sin registro sanitario. |
| `SD2017-0003989` | VERDE · registro vigente | BIOTINA + ZINC de SOLARVIT COLOMBIA S.A.S., vigente hasta 2027-03-23, marca NATURAL NUTRITION. |

## Decisiones de diseño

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
verificar.py    # todo el programa: consulta, puntaje, alertas, salida
tests/          # pruebas offline: python -m unittest discover -s tests
README.md       # este archivo
pruebas.md      # salida completa de los casos de prueba, con fecha
```

## Fuentes oficiales

- Dataset de registros: <https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2>
- Alertas sanitarias: <https://investigacionsanitaria.invima.gov.co/alertas-sanitarias>
- Consulta de registros del INVIMA: <https://consultaregistro.invima.gov.co/Consultas/consultas/consreg_encabcum.jsp>
