# Ficha de la tienda — Verificador de registro sanitario

## Nombre

Verificador de registro sanitario

## Descripción breve

Herramienta independiente sin afiliación al INVIMA. Consulta registros sanitarios en datos.gov.co.

## Descripción

Herramienta independiente sin afiliación al INVIMA. Consulta el dataset público de registros sanitarios y
notificaciones sanitarias obligatorias del INVIMA y resume si el número está
vigente, vence pronto, no aparece, o si el producto queda fuera del ámbito.

Esta herramienta orienta la verificación. No sustituye la consulta oficial del
INVIMA ni autoriza la venta o la pauta.

Se puede buscar por número de registro o por nombre. El nombre no alcanza
para un verde: el verde por registro sale del número verificado. Si el
resultado es verde y no declaraste titular, el popup pide confirmar el número
con el proveedor.

**Fuente: Portal de Datos Abiertos www.datos.gov.co**
<https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2>

La ficha y el popup muestran la fecha de última actualización de ese dataset
(`rowsUpdatedAt` en los metadatos oficiales). No es la fecha en que abriste
la extensión ni la fecha del build. La extensión no modifica esos metadatos.

**Esta versión no consulta alertas sanitarias.** El popup lo dice en un bloque
visible, con el texto «No se consultaron alertas sanitarias», y enlaza el
buscador oficial para que lo abras tú:
<https://investigacionsanitaria.invima.gov.co/alertas-sanitarias>

## Permisos

- `storage`: guardar en este navegador la caché de consultas, el token
  opcional y la fecha del dataset.
- `https://www.datos.gov.co/*`: leer el dataset `ui32-p9f2`, el complemento
  de marca `uqkt-7tia` y los metadatos del dataset.

No pide acceso a `investigacionsanitaria.invima.gov.co` ni a ningún otro
host de alertas sanitarias.

## Token

Opcional. Sirve si el portal responde 429. Se guarda solo en el navegador
(clave `config:socrataAppToken`) y viaja como `X-App-Token` solo hacia
`www.datos.gov.co`, en una consulta nueva. Un 403 no ofrece el token y no
se reintenta solo.

## Privacidad

La caché y el token no salen del navegador, salvo el token, que solo se
envía a `www.datos.gov.co`. Borrar la caché local no borra nada en el portal.
