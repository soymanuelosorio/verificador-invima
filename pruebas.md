# Pruebas con datos reales

Salida tal cual de `python verificar.py`, corrida contra las APIs el **17 de diciembre de 2026**.
Sin colores (`--sin-color`) para que se lea igual en cualquier terminal y en GitHub.

Las pruebas de `tests/` son distintas: corren sin red y no dependen del estado de las fuentes.

## 1. Producto sin registro identificable

```bash
$ python3 verificar.py "rodillera con soporte metalico ref 3129" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  rodillera con soporte metalico ref 3129
 TIPO       nombre de producto
 BÚSQUEDA   código no consultado (el codigo normalizado tiene 34 caracteres y el mas largo del dataset mide 25) · nombre: rodillera soporte metalico
 RESULTADO  AMARILLO  ·  Candidatos parecidos, ninguno confirmado
 ESTADO     AVERIGUA
 CONFIRMA   solo el nombre, que no alcanza para verde
==============================================================================

POR QUÉ
  · Hay 7 registros parecidos en la categoría (ver candidatos), pero ninguno
    se puede confirmar como este producto: no coincide el nombre completo, ni
    la marca, ni la referencia.
  · La categoría DISPOSITIVO MÉDICO exige registro sanitario. Pide el número
    al proveedor: sin él no se puede cerrar la verificación.

CATEGORÍA   DISPOSITIVO MÉDICO · requiere registro sanitario · señal: dirección del INVIMA: DIRECCIÓN DE DISPOSITIVOS MÉDICOS · categoría según el registro candidato INVIMA 2017DM-0016695, no verificada para tu producto

BASE LEGAL
  Norma: Decreto 4725 de 2005: registro sanitario para dispositivos medicos,
  con clasificacion por nivel de riesgo
  Las gafas listas para leer son dispositivo medico Clase I, con registro
  automatico y sin formula medica: Concepto 2038222 de 2018 del INVIMA.
  https://normograma.invima.gov.co/compilacion/docs/concepto_invima_2038222_2018.htm

CANDIDATOS (5 de 7)
  1. INVIMA 2022DM-0026318   Vigente   vence 2032-12-29   MEDI VARIC PRODUCTS S.A.S
      DISPOSITIVOS MÉDICOS ORTOPÉDICOS LÍNEA BLANDA PARA MIEMBROS INFERIORES Y
      SUPERIORES: EN LAS REFRENCIAS 1.PANTORILLA, 2.MUSLERA,3. ANILLO
      SUBROTULIANO, 4. RODILLERA CERRADA, 5.RODILLERA ABIERTA, 6.TOBILLERA
      ABIERTA UNIVE
      MEDICO QUIRURGICOS · FABRICAR Y VENDER · parcial (2/3 términos)

  2. INVIMA 2017DM-0016695   Vigente   vence 2027-08-18   ZORAIDA JUDITH GRISALES BLANDON
      ORTESIS DE MIENBROS SUPERIORES E INFERIORES BLANDOS - SOPORTES
      ORTOPEDICOS DE LINEA BLANDA
      MEDICO QUIRURGICOS · clase de riesgo I · FABRICAR Y VENDER · parcial
      (2/3 términos)

  3. INVIMA 2015DM-0012731   Vencido   vence 2025-03-27   BSN MEDICAL LTDA
      ACTIMOVE GENUVITAL - OPEN PATELLA - SOPORTE ORTOPÉDICO RODILLERA CON
      RÓTULA ABIERTA - ACTIMOVE®
      MEDICO QUIRURGICOS · IMPORTAR Y VENDER · parcial (2/3 términos)

  4. INVIMA 2015DM-0012725   Vencido   vence 2025-03-27   BSN MEDICAL LTDA
      ACTIMOVE GENUMOTION - SOPORTE ORTOPÉDICO RODILLERA - ACTIMOVE®
      MEDICO QUIRURGICOS · clase de riesgo I · IMPORTAR Y VENDER · parcial
      (2/3 términos)

  5. INVIMA 2015DM-0012726   Vencido   vence 2025-03-27   BSN MEDICAL LTDA
      ACTIMOVE GENUFAST - SOPORTE ORTOPÉDICO RODILLERA ELÁSTICA - ACTIMOVE®
      MEDICO QUIRURGICOS · clase de riesgo I · IMPORTAR Y VENDER · parcial
      (2/3 términos)

AVISOS
  · La categoría DISPOSITIVO MÉDICO sale del registro candidato INVIMA
    2017DM-0016695, no de un dato verificado para tu producto.
  · Ningún candidato tiene coincidencia confirmada: el dataset no trae marca
    ni referencia comercial, así que un nombre de catálogo de dropshipping
    casi nunca coincide palabra por palabra.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: busqueda por nombre (texto completo (rodillera))
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 2. Nombre que no dice la categoria

```bash
$ python3 verificar.py "Lullabites" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  Lullabites
 TIPO       sin coincidencias
 BÚSQUEDA   código LULLABITES (sin coincidencias) · nombre: lullabites
 RESULTADO  AMARILLO  ·  Sin registro y sin categoría clara
 ESTADO     AVERIGUA
 CONFIRMA   solo el nombre, que no alcanza para verde
==============================================================================

POR QUÉ
  · No aparece ningún registro para «Lullabites» en el dataset del INVIMA: se
    buscó el código LULLABITES en la columna rsynso y el nombre con los
    términos [lullabites].
  · El nombre no dice qué tipo de producto es, así que no puedo saber si
    necesita registro. Si es suplemento, alimento, cosmético, medicamento o
    dispositivo médico, sí lo necesita: usa --tipo para forzar la categoría
    (por ejemplo --tipo suplemento).

CATEGORÍA   SIN CATEGORÍA CLARA · no se pudo determinar si requiere registro · estimada por palabras del nombre

BASE LEGAL
  No hay una norma verificada para esta categoria en esta version de la
  herramienta. No se cita ninguna para no inventarla.

SIN REGISTROS
  Ningún registro del dataset coincide: se buscó el código LULLABITES en la
  columna rsynso y el nombre con los términos [lullabites] (búsqueda: prefijo
  'lulla'). Se descartaron 10 registro(s) que solo compartían letras, por
  ejemplo: LAMPARA DE FOTOTERAPIA LULLABY.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'LULLABITES%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMALULLABITES%'); busqueda por nombre (prefijo 'lulla')
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 3. Categoria forzada por el usuario

```bash
$ python3 verificar.py "Lullabites" --tipo suplemento --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  Lullabites
 TIPO       sin coincidencias
 BÚSQUEDA   código LULLABITES (sin coincidencias) · nombre: lullabites
 RESULTADO  AMARILLO  ·  No aparece registro para este nombre
 ESTADO     NO_ENCONTRADO
==============================================================================

POR QUÉ
  · No aparece ningún registro para «Lullabites» en el dataset del INVIMA: se
    buscó el código LULLABITES en la columna rsynso y el nombre con los
    términos [lullabites].
  · La categoría SUPLEMENTO DIETARIO exige registro sanitario (señal
    detectada: 'indicado por el usuario'). Que no aparezca no prueba que no lo
    tenga: puede estar registrado con otro nombre comercial o a nombre del
    importador. Pide el número al proveedor; si no lo consigues, no lo pautes.

CATEGORÍA   SUPLEMENTO DIETARIO · requiere registro sanitario · señal: indicado por el usuario · categoría forzada por el usuario

BASE LEGAL
  Norma: Decreto 3249 de 2006: regimen de registro sanitario, fabricacion,
  envase, rotulado, control de calidad, comercializacion y publicidad de los
  suplementos dietarios
  https://normograma.invima.gov.co/compilacion/docs/decreto_3249_2006.htm

SIN REGISTROS
  Ningún registro del dataset coincide: se buscó el código LULLABITES en la
  columna rsynso y el nombre con los términos [lullabites] (búsqueda: prefijo
  'lulla'). Se descartaron 10 registro(s) que solo compartían letras, por
  ejemplo: LAMPARA DE FOTOTERAPIA LULLABY.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'LULLABITES%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMALULLABITES%'); busqueda por nombre (prefijo 'lulla')
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 4. Alerta sanitaria

```bash
$ python3 verificar.py "Echo Free" --sin-color
```

```
==============================================================================
CONSULTA  Echo Free
 TIPO       sin coincidencias
 BÚSQUEDA   código ECHOFREE (sin coincidencias) · nombre: echo free
 RESULTADO  AMARILLO  ·  Hay una alerta que coincide: confirma que sea tu producto
 ESTADO     ALERTA_POR_CONFIRMAR
==============================================================================

POR QUÉ
  · El INVIMA publicó la alerta 157-2026 (Alerta sanitaria) del 29-05-2026:
    Producto fraudulento. Se muestra aparte, no como veredicto.
  · La coincidencia es por el nombre del producto, y los nombres de catálogo
    son genéricos: puede tratarse de otra marca con el mismo nombre.
  · Pide el número de registro al proveedor y consúltalo: con el código
    verificado la alerta pasa a ser un veredicto. Mientras tanto, abre el PDF
    y compara marca, lote y titular antes de seguir con la campaña.

CATEGORÍA   SIN CATEGORÍA CLARA · no se pudo determinar si requiere registro · estimada por palabras del nombre

BASE LEGAL
  No hay una norma verificada para esta categoria en esta version de la
  herramienta. No se cita ninguna para no inventarla.

SIN REGISTROS
  Ningún registro del dataset coincide: se buscó el código ECHOFREE en la
  columna rsynso y el nombre con los términos [echo, free] (búsqueda: dos
  terminos). Se descartaron 2 registro(s) que solo compartían letras, por
  ejemplo: EMBUTIDOS DE PAVO VARIEDADES:PECHO DE PAVO PREMIUM 99% MENOS GRASA
  SIN PIELY SIN HUESO ( PREMIUM 99% FAT FREE.

ALERTAS SANITARIAS
  · 157-2026 ECHOFREE — 29-05-2026 · Producto fraudulento (Medicamentos y productos biológicos)
      coincide con el producto
      https://investigacionsanitaria.invima.gov.co/alertas-sanitarias/echofree

ALERTAS RELACIONADAS (sin coincidencia de nombre)
  ·  Informe de seguridad sobre sistema de corazón artificial total tempora — 31-01-2018 · 
  ·  Informe de seguridad sobre sistemas de elevación con unidades de grúa  — 18-05-2016 · 
  El buscador las devuelve por parecido de texto; no son este producto.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'ECHOFREE%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMAECHOFREE%'); busqueda por nombre (dos terminos)
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 5. Numero de registro vigente

```bash
$ python3 verificar.py "SD2017-0003989" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  SD2017-0003989
 TIPO       número de registro
 BÚSQUEDA   código SD20170003989 · nombre: sd2017
 RESULTADO  VERDE  ·  Registro verificado y vigente
 ESTADO     CUBIERTO
 CONFIRMA   número de registro
==============================================================================

POR QUÉ
  · El registro SD2017-0003989 está Vigente, vence el 2027-03-23 (96 días) y
    el titular es SOLARVIT COLOMBIA S.A.S.
  · Confirmado por número de registro: es la única vía que llega a verde.
    Queda un paso humano: que ese número sea el del producto que vas a vender
    y no el de una referencia parecida.

CATEGORÍA   MEDICAMENTO · requiere registro sanitario · señal: dirección del INVIMA: DIRECCIÓN DE MEDICAMENTOS Y PRODUCTOS BIOLÓGICOS · dato del registro

BASE LEGAL
  Norma: Decreto 677 de 1995: todo medicamento requiere registro sanitario
  para su produccion, importacion, procesamiento, envase, empaque, expendio y
  comercializacion
  Aplica tambien a fitoterapeuticos, homeopaticos y biologicos: el decreto
  cubre las preparaciones farmaceuticas con base en recursos naturales.
  https://normograma.invima.gov.co/compilacion/docs/decreto_0677_1995.htm

REGISTROS
  1. SD2017-0003989   Vigente   vence 2027-03-23   SOLARVIT COLOMBIA S.A.S.
      BIOTINA + ZINC
      SUPLEMENTO DIETARIO · IMPORTAR, EMPACAR Y VENDER · marca: NATURAL
      NUTRITION®

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') = 'SD20170003989' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') = 'INVIMASD20170003989'); busqueda por nombre (texto completo (sd2017)); marca en dataset de suplementos
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 6. Codigo con espacio interno, vencido

```bash
$ python3 verificar.py "L-003897 R1" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  L-003897 R1
 TIPO       número de registro
 BÚSQUEDA   código L003897R1 · nombre: sin términos útiles
 RESULTADO  ROJO  ·  Registro vencido
 ESTADO     NO_VIGENTE
 CONFIRMA   número de registro
==============================================================================

POR QUÉ
  · El registro L-003897 R1 está en estado 'Vencido' (vencimiento 2022-01-25,
    titular JAVE LICORES S.A.). Un registro no vigente no cubre el producto:
    no se puede pautar.

CATEGORÍA   ALIMENTO Y BEBIDA · requiere registro sanitario · señal: dirección del INVIMA: DIRECCION DE ALIMENTOS Y BEBIDAS · dato del registro

BASE LEGAL
  Norma: Decreto Ley 019 de 2012, articulo 126: los alimentos que se
  fabriquen, envasen o importen para comercializacion en el territorio
  nacional requieren notificacion sanitaria, permiso sanitario o registro
  sanitario
  Reglamentado por el Decreto 539 de 2014, que derogo el Decreto 3075 de 1997.
  Buenas practicas: Resolucion 2674 de 2013.
  https://normograma.invima.gov.co/compilacion/docs/decreto_3075_1997.htm

REGISTROS
  1. L-003897 R1   Vencido   vence 2022-01-25   JAVE LICORES S.A.
      RON "VIEJO CARIBE 1917".
      BEBIDAS ALCOHOLICAS · ELABORAR Y VENDER

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') = 'L003897R1' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') = 'INVIMAL003897R1' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') = 'L003897' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') = 'INVIMAL003897')
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 7. Nombre generico que coincide con el registro de otra empresa

```bash
$ python3 verificar.py "serum vitamina c" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  serum vitamina c
 TIPO       nombre de producto
 BÚSQUEDA   código SERUMVITAMINAC (sin coincidencias) · nombre: serum vitamina
 RESULTADO  AMARILLO  ·  Solo coincide el nombre: averigua más
 ESTADO     AVERIGUA
 CONFIRMA   solo el nombre, que no alcanza para verde
==============================================================================

POR QUÉ
  · El nombre de la consulta aparece en el registro NSOC00643-20CO (SERUM
    VITAMINA C), titular LUISA CHIMA S.A.S.
  · Estado del registro candidato: Vigente, vence 2027-07-30. Se muestra
    aparte a propósito: ese registro no está probado como el de tu producto,
    así que no convierte el resultado en rojo.
  · Una coincidencia de nombre no prueba que el registro cubra tu producto: el
    dataset no trae marca en casi ninguna categoría, así que los nombres
    genéricos coinciden con registros de terceros. Pide el número al proveedor
    y consúltalo.

CATEGORÍA   COSMÉTICO · requiere registro sanitario · señal: dirección del INVIMA: DIRECCIÓN DE COSMÉTICOS · categoría según el registro candidato NSOC00643-20CO, no verificada para tu producto

BASE LEGAL
  Norma: Decreto 219 de 1998, articulo 13 (registro sanitario obligatorio) y
  articulo 14 literal l (productos para el bronceado, proteccion solar y
  autobronceadores)
  Hoy se tramita como Notificacion Sanitaria Obligatoria (NSO): Decision 833
  de 2018 de la Comunidad Andina, articulo 6.
  Los protectores solares deben allegar el estudio de factor de proteccion:
  Resolucion 3132 de 1998.
  https://normograma.invima.gov.co/compilacion/docs/decreto_0219_1998.htm

CANDIDATOS (5 de 82)
  1. NSOC05381-21CO   Vigente   vence 2028-04-19   GRUPO ESTETICO CB S.A.S.
      SERUM VITAMINA C
      COSMETICOS · NO APLICA · confirmada

  2. NSOC00643-20CO   Vigente   vence 2027-07-30   LUISA CHIMA S.A.S
      SERUM VITAMINA C
      COSMETICOS · FABRICAR Y VENDER · confirmada

  3. NSOC32128-24CO   Vigente   vence 2031-07-17   LAM COSMÉTICOS S.A.S.
      SÉRUM VITAMINA C / VITAMIN C SERUM
      COSMETICOS · NO APLICA · confirmada

  4. NSOC06598-21CO   Vigente   vence 2028-06-09   OLFABRAND NATURAL WELLNESS SAS
      SERUM VITAMINA C & COMPLEJO ANTIOXIDANTE BOTÁNICO.
      COSMETICOS · NO APLICA · confirmada

  5. NSOC13190-22CO   Vigente   vence 2029-04-29   LABORATORIOS ROSS D'ELEN S.A.S
      LUXURY FACE SERUM VITAMINA C
      COSMETICOS · NO APLICA · confirmada

AVISOS
  · La categoría COSMÉTICO sale del registro candidato NSOC00643-20CO, no de
    un dato verificado para tu producto.
  · Nunca se afirma que el producto tiene registro cuando solo coincide el
    nombre. Con el número en la mano la respuesta es definitiva.
  · Ningún candidato tiene coincidencia confirmada: el dataset no trae marca
    ni referencia comercial, así que un nombre de catálogo de dropshipping
    casi nunca coincide palabra por palabra.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'SERUMVITAMINAC%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMASERUMVITAMINAC%'); busqueda por nombre (texto completo (vitamina serum))
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 8. Mismo caso con el titular declarado por el usuario

```bash
$ python3 verificar.py "serum vitamina c" --titular "LUISA CHIMA S.A.S." --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  serum vitamina c
 TIPO       nombre de producto
 BÚSQUEDA   código SERUMVITAMINAC (sin coincidencias) · nombre: serum vitamina
 RESULTADO  AMARILLO  ·  El registro parece de tu importador: confirma el número
 ESTADO     AVERIGUA
 CONFIRMA   titular declarado por el usuario (no alcanza para verde)
==============================================================================

POR QUÉ
  · El registro NSOC00643-20CO (SERUM VITAMINA C) está en estado Vigente y su
    titular coincide con el importador que declaraste: LUISA CHIMA S.A.S.
  · Pero el titular lo escribiste tú y nadie lo verificó: eso no prueba que
    ese registro cubra el producto que vas a vender. Pide el número de
    registro al proveedor y consúltalo. Solo el número llega a verde.

CATEGORÍA   COSMÉTICO · requiere registro sanitario · señal: dirección del INVIMA: DIRECCIÓN DE COSMÉTICOS · categoría según el registro candidato NSOC00643-20CO, no verificada para tu producto

BASE LEGAL
  Norma: Decreto 219 de 1998, articulo 13 (registro sanitario obligatorio) y
  articulo 14 literal l (productos para el bronceado, proteccion solar y
  autobronceadores)
  Hoy se tramita como Notificacion Sanitaria Obligatoria (NSO): Decision 833
  de 2018 de la Comunidad Andina, articulo 6.
  Los protectores solares deben allegar el estudio de factor de proteccion:
  Resolucion 3132 de 1998.
  https://normograma.invima.gov.co/compilacion/docs/decreto_0219_1998.htm

CANDIDATOS (5 de 82)
  1. NSOC05381-21CO   Vigente   vence 2028-04-19   GRUPO ESTETICO CB S.A.S.
      SERUM VITAMINA C
      COSMETICOS · NO APLICA · confirmada

  2. NSOC00643-20CO   Vigente   vence 2027-07-30   LUISA CHIMA S.A.S
      SERUM VITAMINA C
      COSMETICOS · FABRICAR Y VENDER · coincide con el titular declarado ·
      confirmada

  3. NSOC32128-24CO   Vigente   vence 2031-07-17   LAM COSMÉTICOS S.A.S.
      SÉRUM VITAMINA C / VITAMIN C SERUM
      COSMETICOS · NO APLICA · confirmada

  4. NSOC06598-21CO   Vigente   vence 2028-06-09   OLFABRAND NATURAL WELLNESS SAS
      SERUM VITAMINA C & COMPLEJO ANTIOXIDANTE BOTÁNICO.
      COSMETICOS · NO APLICA · confirmada

  5. NSOC13190-22CO   Vigente   vence 2029-04-29   LABORATORIOS ROSS D'ELEN S.A.S
      LUXURY FACE SERUM VITAMINA C
      COSMETICOS · NO APLICA · confirmada

AVISOS
  · La categoría COSMÉTICO sale del registro candidato NSOC00643-20CO, no de
    un dato verificado para tu producto.
  · Ningún candidato tiene coincidencia confirmada: el dataset no trae marca
    ni referencia comercial, así que un nombre de catálogo de dropshipping
    casi nunca coincide palabra por palabra.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'SERUMVITAMINAC%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMASERUMVITAMINAC%'); busqueda por nombre (texto completo (vitamina serum))
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 9. Gafas de aumento: dispositivo medico, sin registro propio

```bash
$ python3 verificar.py "gafas de aumento" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  gafas de aumento
 TIPO       nombre de producto
 BÚSQUEDA   código GAFASDEAUMENTO (sin coincidencias) · nombre: gafas aumento
 RESULTADO  AMARILLO  ·  Candidatos parecidos, ninguno confirmado
 ESTADO     AVERIGUA
 CONFIRMA   solo el nombre, que no alcanza para verde
==============================================================================

POR QUÉ
  · Hay 4 registros parecidos en la categoría (ver candidatos), pero ninguno
    se puede confirmar como este producto: no coincide el nombre completo, ni
    la marca, ni la referencia.
  · La categoría DISPOSITIVO MÉDICO exige registro sanitario. Pide el número
    al proveedor: sin él no se puede cerrar la verificación.

CATEGORÍA   DISPOSITIVO MÉDICO · requiere registro sanitario · señal: dirección del INVIMA: DIRECCIÓN DE DISPOSITIVOS MÉDICOS · categoría según el registro candidato INVIMA 2022DM-0025726, no verificada para tu producto

BASE LEGAL
  Norma: Decreto 4725 de 2005: registro sanitario para dispositivos medicos,
  con clasificacion por nivel de riesgo
  Las gafas listas para leer son dispositivo medico Clase I, con registro
  automatico y sin formula medica: Concepto 2038222 de 2018 del INVIMA.
  https://normograma.invima.gov.co/compilacion/docs/concepto_invima_2038222_2018.htm

CANDIDATOS (4 de 4)
  1. INVIMA 2022DM-0025726   Vigente   vence 2032-07-26   CRISTIAN JAMES GARCIA
      LENTES DE GAFAS
      MEDICO QUIRURGICOS · clase de riesgo I · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  2. INVIMA 2025DM-0031076   Vigente   vence 2035-09-05   IMPORTACIONES HENESYS S.A.S
      READING GLASSES GAFAS DE LECTURA
      MEDICO QUIRURGICOS · clase de riesgo I · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  3. INVIMA 2025DM-0030790   Vigente   vence 2035-07-10   QUALITY GLASSES SAS
      NOMBRE DEL PRODUCTO: READING GLASSES - NOMBRE GENÉRICO: GAFAS DE LECTURA
      MEDICO QUIRURGICOS · clase de riesgo I · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  4. INVIMA 2025DM-0031581   Vigente   vence 2035-11-06   EURO VISION S.A.S
      GAFAS DE LECTURA
      MEDICO QUIRURGICOS · clase de riesgo I · IMPORTAR Y VENDER · parcial
      (2/2 términos)

AVISOS
  · La categoría DISPOSITIVO MÉDICO sale del registro candidato INVIMA
    2022DM-0025726, no de un dato verificado para tu producto.
  · Ningún candidato tiene coincidencia confirmada: el dataset no trae marca
    ni referencia comercial, así que un nombre de catálogo de dropshipping
    casi nunca coincide palabra por palabra.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'GAFASDEAUMENTO%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMAGAFASDEAUMENTO%'); busqueda por nombre (texto completo (aumento gafas))
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 10. Carillas dentales: prohibicion por confirmar, no confirmada

```bash
$ python3 verificar.py "carillas dentales" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  carillas dentales
 TIPO       nombre de producto
 BÚSQUEDA   código CARILLASDENTALES (sin coincidencias) · nombre: carillas dentales
 RESULTADO  AMARILLO  ·  Puede ser un producto que no se puede pautar: confírmalo
 ESTADO     PROHIBICION_POR_CONFIRMAR
==============================================================================

POR QUÉ
  · El nombre del producto apunta a un dispositivo bucal sobre medida. La
    Resolución 214 de 2022 (artículo 31) prohíbe expresamente su publicidad y
    la Circular Externa 008 de 2025 lo confirma: no debe existir ningún tipo
    de publicidad dirigida al público general.
  · Pero esa clasificación sale del nombre, no de un dato del producto: por
    eso es una advertencia y no una prohibición confirmada. Si es un kit de
    carillas para el consumidor y no un dispositivo sobre medida, entonces es
    dispositivo médico y exige registro.

CATEGORÍA   ODONTOLÓGICO SOBRE MEDIDA · no requiere registro del INVIMA · señal: producto bucal sobre medida · estimada por palabras del nombre

BASE LEGAL
  Norma: Resolucion 214 de 2022 del Ministerio de Salud: requisitos sanitarios
  de los dispositivos medicos sobre medida bucal. No llevan registro
  sanitario, pero exigen prescripcion de odontologo
  Circular Externa 008 de 2025 del Ministerio de Salud, literal A: regula la
  publicidad de los dispositivos medicos sobre medida bucal y la restringe
  frente al publico general.
  Si el producto es un kit de carillas de resina para el consumidor y no un
  dispositivo sobre medida, entonces es dispositivo medico y si exige registro
  (Decreto 4725 de 2005). En los dos casos, pautarlo asi no es viable.
  https://normograma.invima.gov.co/compilacion/docs/resolucion_minsaludps_0214_2022.htm

CANDIDATOS (5 de 17)
  1. INVIMA 2021DM-0022823   Vigente   vence 2031-01-19   COLTENE/WHALEDENT AG
      BRILLIANT COMPONEER
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  2. INVIMA 2018DM-0018042   Vigente   vence 2028-05-22   ORBIDENTAL S.A.S.
      DENTAL DIAMOND BURS-FRESAS DENTALES DE DIAMANTE
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  3. INVIMA 2018DM-0018312   Vigente   vence 2028-07-19   KULZER MEXICO S.A. DE C.V.
      CHARISMA TOPAZ
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  4. INVIMA 2021DM-0024498   Vigente   vence 2031-10-28   KULZER MEXICO S.A DE C.V.
      CHARISMA CLASSIC /CHARISMA DIAMOND /CHARISMA FLOW / CHARISMA SMART /
      CHARISMA TOPAZ - LIGHT-CURING RADIOPAQUE MATERIAL FOR DENTAL
      RESTORATIONS/ MATERIAL RADIOPACO FOTOPOLIMERIZABLE PARA RESTAURACIONES
      ODONTOLOGICAS
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  5. INVIMA 2018DM-0018415   Vigente   vence 2028-08-09   LA MUELA S.A.S
      TEMPSMART- RESINA DE POLIMERACION DUAL PARA PUENTES Y CORONAS TEMPORALES
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

AVISOS
  · Confirma con el proveedor si es sobre medida (con prescripción) o un kit
    de venta libre (con registro). Mientras no lo sepas, no lo pautes.
  · Ningún candidato tiene coincidencia confirmada: el dataset no trae marca
    ni referencia comercial, así que un nombre de catálogo de dropshipping
    casi nunca coincide palabra por palabra.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'CARILLASDENTALES%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMACARILLASDENTALES%'); busqueda por nombre (texto completo (carillas dentales))
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 11. Mismas carillas con la categoria declarada

```bash
$ python3 verificar.py "carillas dentales" --tipo odontologico --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  carillas dentales
 TIPO       nombre de producto
 BÚSQUEDA   código CARILLASDENTALES (sin coincidencias) · nombre: carillas dentales
 RESULTADO  ROJO  ·  No se puede pautar según el tipo que declaraste
 ESTADO     PROHIBIDO_PAUTAR
==============================================================================

POR QUÉ
  · Según el tipo que declaraste, odontologico, la Resolución 214 de 2022
    (artículo 31) prohíbe la publicidad de estos dispositivos y la Circular
    Externa 008 de 2025 lo confirma: no debe existir ningún tipo de publicidad
    dirigida al público general. La premisa es tu declaración, no una
    verificación del producto.
  · Pautarlo no es un problema de registro: es un problema de publicidad. Si
    en realidad es un kit para el consumidor y no un dispositivo sobre medida,
    entonces es dispositivo médico y exige registro.

CATEGORÍA   ODONTOLÓGICO SOBRE MEDIDA · no requiere registro del INVIMA · señal: indicado por el usuario · categoría forzada por el usuario

BASE LEGAL
  Norma: Resolucion 214 de 2022 del Ministerio de Salud: requisitos sanitarios
  de los dispositivos medicos sobre medida bucal. No llevan registro
  sanitario, pero exigen prescripcion de odontologo
  Circular Externa 008 de 2025 del Ministerio de Salud, literal A: regula la
  publicidad de los dispositivos medicos sobre medida bucal y la restringe
  frente al publico general.
  Si el producto es un kit de carillas de resina para el consumidor y no un
  dispositivo sobre medida, entonces es dispositivo medico y si exige registro
  (Decreto 4725 de 2005). En los dos casos, pautarlo asi no es viable.
  https://normograma.invima.gov.co/compilacion/docs/resolucion_minsaludps_0214_2022.htm

CANDIDATOS (5 de 17)
  1. INVIMA 2021DM-0022823   Vigente   vence 2031-01-19   COLTENE/WHALEDENT AG
      BRILLIANT COMPONEER
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  2. INVIMA 2018DM-0018042   Vigente   vence 2028-05-22   ORBIDENTAL S.A.S.
      DENTAL DIAMOND BURS-FRESAS DENTALES DE DIAMANTE
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  3. INVIMA 2018DM-0018312   Vigente   vence 2028-07-19   KULZER MEXICO S.A. DE C.V.
      CHARISMA TOPAZ
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  4. INVIMA 2021DM-0024498   Vigente   vence 2031-10-28   KULZER MEXICO S.A DE C.V.
      CHARISMA CLASSIC /CHARISMA DIAMOND /CHARISMA FLOW / CHARISMA SMART /
      CHARISMA TOPAZ - LIGHT-CURING RADIOPAQUE MATERIAL FOR DENTAL
      RESTORATIONS/ MATERIAL RADIOPACO FOTOPOLIMERIZABLE PARA RESTAURACIONES
      ODONTOLOGICAS
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  5. INVIMA 2018DM-0018415   Vigente   vence 2028-08-09   LA MUELA S.A.S
      TEMPSMART- RESINA DE POLIMERACION DUAL PARA PUENTES Y CORONAS TEMPORALES
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

AVISOS
  · Ningún candidato tiene coincidencia confirmada: el dataset no trae marca
    ni referencia comercial, así que un nombre de catálogo de dropshipping
    casi nunca coincide palabra por palabra.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'CARILLASDENTALES%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMACARILLASDENTALES%'); busqueda por nombre (texto completo (carillas dentales))
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 12. Mismas carillas declarando otro tipo: discrepancia

```bash
$ python3 verificar.py "carillas dentales" --tipo otro --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  carillas dentales
 TIPO       nombre de producto
 BÚSQUEDA   código CARILLASDENTALES (sin coincidencias) · nombre: carillas dentales
 RESULTADO  AMARILLO  ·  Puede ser un producto que no se puede pautar: confírmalo
 ESTADO     PROHIBICION_POR_CONFIRMAR
==============================================================================

POR QUÉ
  · El nombre del producto apunta a un dispositivo bucal sobre medida. La
    Resolución 214 de 2022 (artículo 31) prohíbe expresamente su publicidad y
    la Circular Externa 008 de 2025 lo confirma: no debe existir ningún tipo
    de publicidad dirigida al público general.
  · Pero esa clasificación sale del nombre, no de un dato del producto: por
    eso es una advertencia y no una prohibición confirmada. Si es un kit de
    carillas para el consumidor y no un dispositivo sobre medida, entonces es
    dispositivo médico y exige registro.
  · Declaraste «otro», pero el nombre del producto sugiere un dispositivo
    bucal sobre medida. Tu declaración manda para la exención, pero no limpia
    la prohibición: mientras no se aclare, no lo pautes.

CATEGORÍA   ODONTOLÓGICO SOBRE MEDIDA · no requiere registro del INVIMA · señal: producto bucal sobre medida · estimada por palabras del nombre

BASE LEGAL
  Norma: Resolucion 214 de 2022 del Ministerio de Salud: requisitos sanitarios
  de los dispositivos medicos sobre medida bucal. No llevan registro
  sanitario, pero exigen prescripcion de odontologo
  Circular Externa 008 de 2025 del Ministerio de Salud, literal A: regula la
  publicidad de los dispositivos medicos sobre medida bucal y la restringe
  frente al publico general.
  Si el producto es un kit de carillas de resina para el consumidor y no un
  dispositivo sobre medida, entonces es dispositivo medico y si exige registro
  (Decreto 4725 de 2005). En los dos casos, pautarlo asi no es viable.
  https://normograma.invima.gov.co/compilacion/docs/resolucion_minsaludps_0214_2022.htm

CANDIDATOS (5 de 17)
  1. INVIMA 2021DM-0022823   Vigente   vence 2031-01-19   COLTENE/WHALEDENT AG
      BRILLIANT COMPONEER
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  2. INVIMA 2018DM-0018042   Vigente   vence 2028-05-22   ORBIDENTAL S.A.S.
      DENTAL DIAMOND BURS-FRESAS DENTALES DE DIAMANTE
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  3. INVIMA 2018DM-0018312   Vigente   vence 2028-07-19   KULZER MEXICO S.A. DE C.V.
      CHARISMA TOPAZ
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  4. INVIMA 2021DM-0024498   Vigente   vence 2031-10-28   KULZER MEXICO S.A DE C.V.
      CHARISMA CLASSIC /CHARISMA DIAMOND /CHARISMA FLOW / CHARISMA SMART /
      CHARISMA TOPAZ - LIGHT-CURING RADIOPAQUE MATERIAL FOR DENTAL
      RESTORATIONS/ MATERIAL RADIOPACO FOTOPOLIMERIZABLE PARA RESTAURACIONES
      ODONTOLOGICAS
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

  5. INVIMA 2018DM-0018415   Vigente   vence 2028-08-09   LA MUELA S.A.S
      TEMPSMART- RESINA DE POLIMERACION DUAL PARA PUENTES Y CORONAS TEMPORALES
      MEDICO QUIRURGICOS · clase de riesgo IIa · IMPORTAR Y VENDER · parcial
      (2/2 términos)

AVISOS
  · Confirma con el proveedor si es sobre medida (con prescripción) o un kit
    de venta libre (con registro). Mientras no lo sepas, no lo pautes.
  · Ningún candidato tiene coincidencia confirmada: el dataset no trae marca
    ni referencia comercial, así que un nombre de catálogo de dropshipping
    casi nunca coincide palabra por palabra.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'CARILLASDENTALES%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMACARILLASDENTALES%'); busqueda por nombre (texto completo (carillas dentales))
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 13. Champu para mascotas: lo vigila el ICA

```bash
$ python3 verificar.py "champu para mascotas" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  champu para mascotas
 TIPO       sin coincidencias
 BÚSQUEDA   código CHAMPUPARAMASCOTAS (sin coincidencias) · nombre: champu mascotas
 RESULTADO  AMARILLO  ·  Lo vigila el ICA, no el INVIMA
 ESTADO     OTRA_AUTORIDAD
==============================================================================

POR QUÉ
  · El producto es de uso animal: los cosméticos de uso veterinario se
    registran ante el ICA (Resolución 54 de 2020 y Resolución 1578 de 2022),
    no ante el INVIMA.
  · Que no aparezca en el dataset del INVIMA no dice nada sobre su legalidad:
    esa verificación hay que hacerla en el ICA.

CATEGORÍA   COSMÉTICO VETERINARIO · requiere registro ante el ICA, no ante el INVIMA · señal: producto de uso animal · estimada por palabras del nombre

BASE LEGAL
  Norma: Resolucion 54 de 2020 del ICA: requisitos y procedimiento para el
  registro de los cosmeticos de uso veterinario ante el ICA, no ante el INVIMA
  Resolucion 1578 de 2022 del ICA.
  https://www.ica.gov.co/areas/pecuaria/servicios/regulacion-y-control-de-medicamentos-veterinarios/registro-de-cosmeticos-de-uso-veterinario

SIN REGISTROS
  Ningún registro del dataset coincide: se buscó el código CHAMPUPARAMASCOTAS
  en la columna rsynso y el nombre con los términos [champu, mascotas]
  (búsqueda: texto completo (mascotas)). Se descartaron 38 registro(s) que
  solo compartían letras, por ejemplo: REMOVEDOR DE OLORES Y MANCHAS
  ENZIMATICO MASCOTAS ANTIBACTERIAL.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'CHAMPUPARAMASCOTAS%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMACHAMPUPARAMASCOTAS%'); busqueda por nombre (texto completo (mascotas))
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 14. Codigo que no existe

```bash
$ python3 verificar.py "C-1234" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  C-1234
 TIPO       sin coincidencias
 BÚSQUEDA   código C1234 (sin coincidencias) · nombre: sin términos útiles
 RESULTADO  AMARILLO  ·  El código C1234 no aparece en el dataset del INVIMA
 ESTADO     NO_ENCONTRADO
==============================================================================

POR QUÉ
  · No aparece ningún registro para «C-1234» en el dataset del INVIMA: se
    buscó el código C1234 en la columna rsynso y el nombre con los términos
    [ninguno].
  · Un código que no aparece puede estar mal copiado, ser de otro trámite o
    ser nuevo y no estar aún en el dataset. Pide el número completo al
    proveedor y confírmalo en el buscador del INVIMA antes de usarlo.

CATEGORÍA   SIN CATEGORÍA CLARA · no se pudo determinar si requiere registro · estimada por palabras del nombre

BASE LEGAL
  No hay una norma verificada para esta categoria en esta version de la
  herramienta. No se cita ninguna para no inventarla.

SIN REGISTROS
  Ningún registro del dataset coincide: se buscó el código C1234 en la columna
  rsynso y el nombre con los términos [ninguno] (búsqueda: sin tokens).

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'C1234%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMAC1234%')
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 15. Mueble de hogar: fuera del ambito del INVIMA

```bash
$ python3 verificar.py "organizador de cocina" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  organizador de cocina
 TIPO       sin coincidencias
 BÚSQUEDA   código ORGANIZADORDECOCINA (sin coincidencias) · nombre: organizador cocina
 RESULTADO  VERDE  ·  No requiere registro del INVIMA
 ESTADO     NO_REQUIERE
==============================================================================

POR QUÉ
  · No requiere registro: categoría MUEBLES Y HOGAR, identificada por el
    nombre del producto. Un mueble o un artículo de hogar no es un producto de
    uso o consumo humano con efecto sobre la salud, y no está en la lista de
    productos que requieren registro sanitario.
  · Fuera del ámbito del INVIMA según Ley 9 de 1979, artículo 457 (productos
    que requieren registro sanitario) y Decreto 1290 de 1994, artículo 4
    (funciones del INVIMA).
  · Si tu producto tiene un componente sanitario, verifícalo.

CATEGORÍA   MUEBLES Y HOGAR · no requiere registro del INVIMA · señal: organizador · estimada por palabras del nombre

BASE LEGAL
  Norma: Ley 9 de 1979, artículo 457 (productos que requieren registro
  sanitario) y Decreto 1290 de 1994, artículo 4 (funciones del INVIMA)
  Un mueble o un artículo de hogar no es un producto de uso o consumo humano
  con efecto sobre la salud, y no está en la lista de productos que requieren
  registro sanitario.
  https://www.invima.gov.co/productos-vigilados

SIN REGISTROS
  Ningún registro del dataset coincide: se buscó el código ORGANIZADORDECOCINA
  en la columna rsynso y el nombre con los términos [organizador, cocina]
  (búsqueda: prefijo 'organ'). Se descartaron 145 registro(s) que solo
  compartían letras, por ejemplo: ORGANO GOLD GOURMET CAFE MOCHA.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'ORGANIZADORDECOCINA%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMAORGANIZADORDECOCINA%'); busqueda por nombre (prefijo 'organ')
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 16. Zapatero: fuera del ambito del INVIMA

```bash
$ python3 verificar.py "zapatero de 10 niveles" --sin-color --sin-alertas
```

```
==============================================================================
CONSULTA  zapatero de 10 niveles
 TIPO       sin coincidencias
 BÚSQUEDA   código ZAPATERODE10NIVELES (sin coincidencias) · nombre: zapatero niveles
 RESULTADO  VERDE  ·  No requiere registro del INVIMA
 ESTADO     NO_REQUIERE
==============================================================================

POR QUÉ
  · No requiere registro: categoría MUEBLES Y HOGAR, identificada por el
    nombre del producto. Un mueble o un artículo de hogar no es un producto de
    uso o consumo humano con efecto sobre la salud, y no está en la lista de
    productos que requieren registro sanitario.
  · Fuera del ámbito del INVIMA según Ley 9 de 1979, artículo 457 (productos
    que requieren registro sanitario) y Decreto 1290 de 1994, artículo 4
    (funciones del INVIMA).
  · Si tu producto tiene un componente sanitario, verifícalo.

CATEGORÍA   MUEBLES Y HOGAR · no requiere registro del INVIMA · señal: zapatero · estimada por palabras del nombre

BASE LEGAL
  Norma: Ley 9 de 1979, artículo 457 (productos que requieren registro
  sanitario) y Decreto 1290 de 1994, artículo 4 (funciones del INVIMA)
  Un mueble o un artículo de hogar no es un producto de uso o consumo humano
  con efecto sobre la salud, y no está en la lista de productos que requieren
  registro sanitario.
  https://www.invima.gov.co/productos-vigilados

SIN REGISTROS
  Ningún registro del dataset coincide: se buscó el código ZAPATERODE10NIVELES
  en la columna rsynso y el nombre con los términos [zapatero, niveles]
  (búsqueda: texto completo (zapatero)). Se descartaron 2 registro(s) que solo
  compartían letras, por ejemplo: GVACUUM PECTUS EXCAVATUM POSTURE CORRECTION
  VACUUM BELL - CAMPANA DE VACÍO PARA CORRECCIÓN DE POSTURA GVACUUM .

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso (replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'ZAPATERODE10NIVELES%' or replace(replace(replace(replace(upper(rsynso),'-',''),' ',''),'.',''),'/','') like 'INVIMAZAPATERODE10NIVELES%'); busqueda por nombre (texto completo (zapatero))
  Datos consultados el 2026-12-17. El dataset es público y puede ir con retraso frente al estado real del registro.
```
