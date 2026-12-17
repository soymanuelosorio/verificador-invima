// Clasificacion de categoria. Port de _categoria, _contiene, _texto_discrepancia
// y clasificar_categoria de verificar.py.
//
// Orden de autoridad: dato del registro > tipo declarado > registro candidato >
// palabras del nombre. Solo "dato" es concluyente.

import {
  AMBITO_INVIMA,
  BASE_LEGAL,
  CATEGORIA_LEGIBLE,
  CATEGORIAS,
  DIRECCION_A_CATEGORIA,
  GRUPO_A_CATEGORIA,
  MAPA_TIPO,
  PALABRAS_ANIMAL,
  PALABRAS_BUCAL,
  PALABRAS_NO_VIGILADAS,
  PALABRAS_PRODUCTO_ANIMAL,
  PALABRAS_SOBRE_MEDIDA,
} from "./constantes.js";
import { normalizar } from "./texto.js";

export function legible(nombre) {
  return CATEGORIA_LEGIBLE[nombre] || nombre;
}

function contiene(textoConEspacios, palabras) {
  return palabras.some((p) => textoConEspacios.includes(` ${normalizar(p)} `));
}

function categoriaInterna(nombre, senales, opciones = {}) {
  const {
    requiere = true,
    autoridad = "INVIMA",
    prohibido = false,
    origen = "palabras",
    clave = null,
    confirmada = null,
    discrepancia = null,
  } = opciones;
  const amb = AMBITO_INVIMA[clave || nombre] || null;
  const base = BASE_LEGAL[clave || nombre] || BASE_LEGAL.SIN_CITA;
  const esConfirmada = confirmada === null ? Boolean(prohibido && base.verificada) : confirmada;
  return {
    categoria: nombre,
    requiereRegistro: requiere,
    senales,
    autoridad,
    prohibidoPautar: prohibido,
    prohibicionConfirmada: Boolean(prohibido && esConfirmada),
    discrepancia,
    origen,
    ambito: amb,
    baseLegal: base,
  };
}

function textoDiscrepancia(forzada, sugerido) {
  return (
    `Declaraste «${forzada}», pero el nombre del producto sugiere ${sugerido}. Tu ` +
    "declaración manda para la exención, pero no limpia la prohibición: " +
    "mientras no se aclare, no lo pautes."
  );
}

function sinCita(origen, senales = []) {
  return {
    categoria: "DESCONOCIDA",
    requiereRegistro: null,
    senales,
    autoridad: "INVIMA",
    prohibidoPautar: false,
    prohibicionConfirmada: false,
    discrepancia: null,
    origen,
    ambito: null,
    baseLegal: BASE_LEGAL.SIN_CITA,
  };
}

export function clasificarCategoria(texto, opciones = {}) {
  const { forzada = null, grupo = null, direccion = null, esCodigo = false } = opciones;
  const t = ` ${normalizar(texto)} `;
  const sugeridoBucal = contiene(t, PALABRAS_BUCAL) && contiene(t, PALABRAS_SOBRE_MEDIDA);
  const sugeridoAnimal = contiene(t, PALABRAS_ANIMAL) && contiene(t, PALABRAS_PRODUCTO_ANIMAL);

  const bucal = (origen, confirmada, discrepancia = null, senales = null) =>
    categoriaInterna("ODONTOLOGICO SOBRE MEDIDA", senales || ["producto bucal sobre medida"], {
      requiere: false,
      prohibido: true,
      origen,
      confirmada,
      discrepancia,
    });

  const animal = (origen, discrepancia = null, senales = null) =>
    categoriaInterna("COSMETICO VETERINARIO", senales || ["producto de uso animal"], {
      requiere: null,
      autoridad: "ICA",
      origen,
      discrepancia,
    });

  const claveDe = () => {
    let clave = null;
    if (direccion) clave = DIRECCION_A_CATEGORIA[normalizar(direccion).toUpperCase()] || null;
    if (clave === null && grupo) clave = GRUPO_A_CATEGORIA[normalizar(grupo).toUpperCase()] || null;
    return clave;
  };
  const senalDe = () =>
    direccion ? `dirección del INVIMA: ${direccion}` : `grupo del registro: ${grupo}`;

  // 1. el dato del registro, cuando la consulta trae el codigo
  if (esCodigo && (direccion || grupo)) {
    const clave = claveDe();
    if (clave) {
      return categoriaInterna(clave, [senalDe()], { origen: "dato", clave });
    }
  }

  // 2. el tipo declarado por el usuario
  if (forzada) {
    const f = normalizar(forzada);
    if (!(f in MAPA_TIPO)) {
      return sinCita("tipo", [`valor de --tipo no reconocido: ${forzada}`]);
    }
    const declarado = MAPA_TIPO[f];
    if (sugeridoBucal && declarado !== "ODONTOLOGICO SOBRE MEDIDA") {
      return bucal("palabras", false, textoDiscrepancia(forzada, "un dispositivo bucal sobre medida"));
    }
    if (sugeridoAnimal && declarado !== "COSMETICO VETERINARIO") {
      return animal("palabras", textoDiscrepancia(forzada, "un producto de uso animal"));
    }
    if (declarado === null) {
      return categoriaInterna("NO REGULADO POR INVIMA", ["indicado por el usuario"], {
        requiere: false,
        origen: "tipo",
      });
    }
    if (declarado === "ODONTOLOGICO SOBRE MEDIDA") {
      const cat = bucal("tipo", true, null, ["indicado por el usuario"]);
      cat.tipoDeclarado = forzada;
      return cat;
    }
    if (declarado === "COSMETICO VETERINARIO") {
      return animal("tipo", null, ["indicado por el usuario"]);
    }
    return categoriaInterna(declarado, ["indicado por el usuario"], { origen: "tipo" });
  }

  // 3. sin tipo declarado: primero las dos reglas propias del nombre
  if (sugeridoBucal) return bucal("palabras", false);
  if (sugeridoAnimal) return animal("palabras");

  // 4. el registro candidato, sin estar verificado para este producto
  if (grupo || direccion) {
    const clave = claveDe();
    if (clave) {
      return categoriaInterna(clave, [senalDe()], { origen: "candidato", clave });
    }
  }

  // 5. palabras del nombre
  for (const [nombre, palabras] of CATEGORIAS) {
    for (const p of palabras) {
      if (t.includes(` ${normalizar(p)} `)) {
        return categoriaInterna(nombre, [p], { origen: "palabras", clave: nombre });
      }
    }
  }
  for (const [nombre, palabras] of PALABRAS_NO_VIGILADAS) {
    for (const p of palabras) {
      if (t.includes(` ${normalizar(p)} `)) {
        return categoriaInterna(nombre, [p], { requiere: false, origen: "palabras" });
      }
    }
  }
  return sinCita("palabras");
}
