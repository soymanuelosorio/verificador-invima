# Pruebas con datos reales

Salida tal cual de `python verificar.py`, corrida contra las APIs el **14 de diciembre de 2026**.
Sin colores (`--sin-color`) para que se lea igual en cualquier terminal y en GitHub.

> Nota: estas salidas son de la versión anterior del buscador, la que decidía por la forma
> del texto (`parece_registro()`). Con el buscador nuevo la salida cambia en dos detalles:
> `TIPO` puede decir `sin coincidencias` y hay una línea `BÚSQUEDA` con lo que se consultó
> por código y por nombre. No se regeneraron en ese cambio.

## 1. Producto sin registro conocido

```bash
$ python verificar.py "rodillera con soporte metalico ref 3129" --sin-color
```

```
==============================================================================
CONSULTA  rodillera con soporte metalico ref 3129
 TIPO       nombre de producto
 RESULTADO  ROJO  ·  Sin registro INVIMA identificable
==============================================================================

POR QUÉ
  · Hay 7 registros parecidos en la categoría (ver candidatos), pero ninguno
    se puede confirmar como este producto: no coincide el nombre completo, ni
    la marca, ni la referencia.
  · La categoría DISPOSITIVO MÉDICO exige registro sanitario. Sin un registro
    que cubra este producto no se puede vender ni pautar legalmente.

CATEGORÍA   DISPOSITIVO MÉDICO · requiere registro sanitario · señal: rodillera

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
      MEDICO QUIRURGICOS · FABRICAR Y VENDER · parcial (2/3 términos)

  3. INVIMA 2015DM-0012731   Vencido   vence 2025-03-27   BSN MEDICAL LTDA
      ACTIMOVE GENUVITAL - OPEN PATELLA - SOPORTE ORTOPÉDICO RODILLERA CON
      RÓTULA ABIERTA - ACTIMOVE®
      MEDICO QUIRURGICOS · IMPORTAR Y VENDER · parcial (2/3 términos)

  4. INVIMA 2015DM-0012725   Vencido   vence 2025-03-27   BSN MEDICAL LTDA
      ACTIMOVE GENUMOTION - SOPORTE ORTOPÉDICO RODILLERA - ACTIMOVE®
      MEDICO QUIRURGICOS · IMPORTAR Y VENDER · parcial (2/3 términos)

  5. INVIMA 2015DM-0012726   Vencido   vence 2025-03-27   BSN MEDICAL LTDA
      ACTIMOVE GENUFAST - SOPORTE ORTOPÉDICO RODILLERA ELÁSTICA - ACTIMOVE®
      MEDICO QUIRURGICOS · IMPORTAR Y VENDER · parcial (2/3 términos)

ALERTAS RELACIONADAS (sin coincidencia de nombre)
  · 037-2019 Órtesis Otto Bock — 12-03-2019 · Producto defectuoso
  El buscador las devuelve por parecido de texto; no son este producto.

AVISOS
  · Ningún candidato tiene coincidencia confirmada: el dataset no trae marca
    ni referencia comercial, así que un nombre de catálogo de dropshipping
    casi nunca coincide palabra por palabra.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: busqueda por nombre (texto completo (rodillera))
  Datos consultados el 2026-12-14. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 2. Marca de suplemento, nombre que no dice la categoría

```bash
$ python verificar.py "Lullabites" --sin-color
```

```
==============================================================================
CONSULTA  Lullabites
 TIPO       nombre de producto
 RESULTADO  AMARILLO  ·  Sin registro y sin categoría clara
==============================================================================

POR QUÉ
  · No aparece ningún registro para este producto en el dataset del INVIMA.
  · El nombre no dice qué tipo de producto es, así que no puedo saber si
    necesita registro. Si es suplemento, alimento, cosmético, medicamento o
    dispositivo médico, sí lo necesita: usa --tipo para forzar la categoría
    (por ejemplo --tipo suplemento).

CATEGORÍA   DESCONOCIDA · no se pudo determinar si requiere registro

SIN REGISTROS
  Ningún registro del dataset coincide con este nombre (búsqueda: prefijo
  'lulla'). Se descartaron 10 registro(s) que solo compartían letras, por
  ejemplo: LAMPARA DE FOTOTERAPIA LULLABY.

ALERTAS SANITARIAS
  Ninguna alerta menciona este producto ni su titular (se consultó:
  Lullabites).

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: busqueda por nombre (prefijo 'lulla')
  Datos consultados el 2026-12-14. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 3. La misma marca, con la categoría forzada

```bash
$ python verificar.py "Lullabites" --tipo suplemento --sin-color
```

```
==============================================================================
CONSULTA  Lullabites
 TIPO       nombre de producto
 RESULTADO  ROJO  ·  Sin registro INVIMA identificable
==============================================================================

POR QUÉ
  · No aparece ningún registro para este producto en el dataset del INVIMA.
  · La categoría SUPLEMENTO DIETARIO exige registro sanitario (señal
    detectada: 'indicado por el usuario'). Sin registro no se puede vender ni
    pautar legalmente en Colombia.

CATEGORÍA   SUPLEMENTO DIETARIO · requiere registro sanitario · señal: indicado por el usuario

SIN REGISTROS
  Ningún registro del dataset coincide con este nombre (búsqueda: prefijo
  'lulla'). Se descartaron 10 registro(s) que solo compartían letras, por
  ejemplo: LAMPARA DE FOTOTERAPIA LULLABY.

ALERTAS SANITARIAS
  Ninguna alerta menciona este producto ni su titular (se consultó:
  Lullabites).

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: busqueda por nombre (prefijo 'lulla')
  Datos consultados el 2026-12-14. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 4. Producto con alerta sanitaria

```bash
$ python verificar.py "Echo Free" --sin-color
```

```
==============================================================================
CONSULTA  Echo Free
 TIPO       nombre de producto
 RESULTADO  ROJO  ·  Alerta sanitaria del INVIMA sobre este producto o su titular
==============================================================================

POR QUÉ
  · El INVIMA publicó la alerta 157-2026 (Alerta sanitaria) del 29-05-2026:
    Producto fraudulento. Una alerta sanitaria pesa más que cualquier
    registro: no pautes ni vendas el producto mientras no esté aclarado.

CATEGORÍA   VIGILADO POR INVIMA · requiere registro sanitario · señal: la alerta la emite Medicamentos y productos biológicos

SIN REGISTROS
  Ningún registro del dataset coincide con este nombre (búsqueda: texto
  completo (echo)). Se descartaron 9 registro(s) que solo compartían letras,
  por ejemplo: PAQUETE BÁSICO - PAQUETE DE CUBIERTA PARA SONDA DE ULTRASONIDO
  - ECHO SET 2.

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
  Consultas: busqueda por nombre (texto completo (echo))
  Datos consultados el 2026-12-14. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## 5. Registro que sí existe y está vigente

```bash
$ python verificar.py "SD2017-0003989" --sin-color
```

```
==============================================================================
CONSULTA  SD2017-0003989
 TIPO       número de registro
 RESULTADO  VERDE  ·  Registro vigente
==============================================================================

POR QUÉ
  · El registro SD2017-0003989 está Vigente, vence el 2027-03-23 (99 días) y
    el titular es SOLARVIT COLOMBIA S.A.S.

CATEGORÍA   SUPLEMENTO DIETARIO · requiere registro sanitario · señal: suplemento

REGISTROS
  1. SD2017-0003989   Vigente   vence 2027-03-23   SOLARVIT COLOMBIA S.A.S.
      BIOTINA + ZINC
      SUPLEMENTO DIETARIO · IMPORTAR, EMPACAR Y VENDER · marca: NATURAL
      NUTRITION®

ALERTAS RELACIONADAS (sin coincidencia de nombre)
  ·  Biotina, Luffa, aceite de cannabis — 20-05-2024 · Producto fraudulento
  ·  Alerta sanitaria sobre: BIOCOMPLEX 12 PLUS — 14-06-2023 · Alerta sanitaria especial
  El buscador las devuelve por parecido de texto; no son este producto.

FUENTES
  Registros: https://www.datos.gov.co/Salud-y-Protecci-n-Social/INFORMACI-N-SOBRE-RS-Y-NSO-VIGENTES-Y-VENCIDAS/ui32-p9f2
  Alertas:   https://investigacionsanitaria.invima.gov.co/alertas-sanitarias
  Consultas: rsynso like SD2017-0003989; marca en dataset de suplementos
  Datos consultados el 2026-12-14. El dataset es público y puede ir con retraso frente al estado real del registro.
```

## Salida JSON

El mismo caso de la rodillera con `--json`, recortado a los primeros campos:

```json
{
  "consulta": "rodillera con soporte metalico ref 3129",
  "fecha_consulta": "2026-12-14",
  "tipo": "nombre",
  "semaforo": "rojo",
  "resumen": "Sin registro INVIMA identificable",
  "motivos": [
    "Hay 7 registros parecidos en la categoría (ver candidatos), pero ninguno se puede confirmar como este producto: no coincide el nombre completo, ni la marca, ni la referencia.",
    "La categoría DISPOSITIVO MÉDICO exige registro sanitario. Sin un registro que cubra este producto no se puede vender ni pautar legalmente."
  ],
  "categoria": {
    "categoria": "DISPOSITIVO MEDICO",
    "requiere_registro": true,
    "senales": [
      "rodillera"
    ]
  },
  "registros": [
    {
      "registro": "INVIMA 2022DM-0026318",
      "producto": "DISPOSITIVOS MÉDICOS ORTOPÉDICOS LÍNEA BLANDA PARA MIEMBROS INFERIORES Y SUPERIORES: EN LAS REFRENCIAS 1.PANTORILLA,  2.MUSLERA,3. ANILLO SUBROTULIANO, 4. RODILLERA CERRADA, 5.RODILLERA ABIERTA, 6.TOBILLERA ABIERTA UNIVERSAL, 7.TOBILLERA CERRADA  EN BANDAS DE ESPIRAL, 8.FASCITIS PLANTAR, 9. MUÑEQUERA UNIVERSAL,10. SOPORTE PARA CODO, 11. CABESTRILLO ADULTO (BRAZO), 12.CODERA ABIERTA.",
      "titular": "MEDI VARIC PRODUCTS S.A.S",
      "estado": "Vigente",
      "vigente": true,
      "fecha_expedicion": "sin fecha",
      "fecha_vencimiento": "2032-12-29",
      "dias_para_vencer": 2207,
      "grupo": "MEDICO QUIRURGICOS",
      "modalidad": "FABRICAR Y VENDER",
      "usos": "",
      "expediente": "20242102",
      "contradiccion": null,
      "cobertura": 0.67,
      "terminos_cubiertos": [
        "rodillera",
        "soporte"
      ],
      "frase_literal": false,
      "referencias": [],
      "identidad": "parcial"
    },
    {
      "registro": "INVIMA 2017DM-0016695",
      "producto": "ORTESIS DE MIENBROS SUPERIORES E INFERIORES BLANDOS - SOPORTES ORTOPEDICOS DE LINEA BLANDA",
      "titular": "ZORAIDA JUDITH GRISALES BLANDON",
      "estado": "Vigente",
      "vigente": true,
      "fecha_expedicion": "sin fecha",
      "fecha_vencimiento": "2027-08-18",
      "dias_para_vencer": 247,
      "grupo": "MEDICO QUIRURGICOS",
      "modalidad": "FABRICAR Y VENDER",
      "usos": "SOPORTES ORTOPEDICOS DE LINEA BLANDA FABRICADOS EN NEOPRENO, QUE MEDIANTE EL EPROVECHAMIENTO DE LA COMPRESION Y EL CALOR PERMITEN EL TRATAMIENTO DE DOLENCIAS, ADEMAS DE BRINDAR SOPORTE ADICIONAL A ARTICULACIONES DEBILES,SUS USOS SON: PARA EL TOBILLO TOBILLERA NEOPRENO ABIERTA,TOBILLERA NEOPRENO CERRADA,PARA LAS RODILLAS:RODILLERA ABIERTA,RODILLERA CERRADA,RODILLERA AJUSTABLE,RODILLERA SUBROTULIANA, PARA LA MUÑECA: MEÑEQUERA  DE NEOPRENO,PARA LOS CODOS:  CODO DE TENISTA,SOPORTE DE CODO CERRADO , SOPORTE DE CODO CON CODO DE TENISTA AJUSTABLE,  SOPORTE DE CODO  AJUSTABLE.",
      "expediente": "20131885",
      "contradiccion": null,
      "cobertura": 0.67,
      "terminos_cubiertos": [
        "rodillera",
        "soporte"
      ],
      "frase_literal": false,
      "referencias": [],
      "identidad": "parcial"
    }
  ],
  "alertas": [
    {
      "numero": "037-2019",
      "titulo": "Órtesis Otto Bock",
      "direccion": "Dispositivos médicos y otras tecnologías",
      "tipo": "Alerta sanitaria",
      "fecha": "12-03-2019",
      "motivo": "Producto defectuoso",
      "url": "https://investigacionsanitaria.invima.gov.co/alertas-sanitarias/ortesis-otto-bock",
      "termino_buscado": "rodillera",
      "coincidencia": "relacionada"
    }
  ],
  "avisos": [
    "Ningún candidato tiene coincidencia confirmada: el dataset no trae marca ni referencia comercial, así que un nombre de catálogo de dropshipping casi nunca coincide palabra por palabra."
  ]
}
```
