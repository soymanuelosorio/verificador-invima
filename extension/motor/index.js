// Superficie publica del motor. El popup solo necesita esto.

export { crearMotor, almacenamientoMemoria, VERSION } from "./motor.js";
export { normalizarConsulta, partirCodigo, canonCrudo } from "./normalizar.js";
export {
  buscarPorCodigo,
  clasificarCodigo,
  dedupe,
  formasCodigo,
  whereCodigoExacto,
  whereCodigoPrefijo,
} from "./codigo.js";
export { clasificarCategoria, legible } from "./categoria.js";
export { filaARegistro } from "./registro.js";
export { CODIGOS, ErrorMotor, crearHttp } from "./http.js";
export { LICENCIA, TEXTO_ATRIBUCION } from "./atribucion.js";
