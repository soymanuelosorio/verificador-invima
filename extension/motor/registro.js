// Fila cruda del dataset -> Registro del contrato.
// Port de _fila_a_registro de verificar.py.

import { diasEntre, fechaIso, fmtFecha } from "./texto.js";

export function filaARegistro(fila, hoy) {
  let venc = fechaIso(fila.fechavencimiento);
  let exp = fechaIso(fila.fechaexpedicion);
  const estado = (fila.estadoregistro || "").trim() || "sin estado";
  const dias = venc ? diasEntre(venc, hoy) : null;
  const esVigente = estado.toLowerCase() === "vigente";
  let contradiccion = null;
  if (venc !== null) {
    if (esVigente && dias < 0) {
      contradiccion = "el estado dice 'Vigente' pero la fecha de vencimiento ya paso";
    } else if (!esVigente && dias >= 0) {
      contradiccion = `el estado dice '${estado}' pero la fecha de vencimiento esta en el futuro`;
    }
  }
  if (exp && exp.y === 1900) exp = null;
  return {
    registro: (fila.rsynso || "").trim(),
    producto: (fila.producto || "").trim(),
    titular: (fila.titular || "").trim(),
    estado,
    vigente: esVigente,
    fechaExpedicion: fmtFecha(exp),
    fechaVencimiento: fmtFecha(venc),
    diasParaVencer: dias,
    grupo: (fila.grupo || "").trim(),
    modalidad: (fila.modalidad || "").trim(),
    usos: (fila.usos || "").trim(),
    expediente: (fila.expediente || "").trim(),
    direccion: (fila.nombredireccion || "").trim(),
    clase: (fila.nivelriesgo || "").trim(),
    rol: (fila.nombrerol || "").trim(),
    contradiccion,
  };
}
