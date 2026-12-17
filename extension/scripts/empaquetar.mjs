/**
 * Empaqueta la extensión para cargar en Chrome o subir a la tienda.
 *
 * Incluye solo archivos de runtime. Deja fuera test/, scripts/,
 * README.md, STORE_LISTING.md, el SVG fuente y package.json.
 *
 * Uso: node extension/scripts/empaquetar.mjs
 */
import { mkdir, readdir, readFile, stat, writeFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { crc32, deflateRawSync } from "node:zlib";

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), "..");
const SALIDA = join(RAIZ, "dist", "verificador-invima-extension.zip");

const FIJOS = [
  "manifest.json",
  "popup.html",
  "popup.css",
  "popup.js",
  "popup-model.js",
  "claves.js",
];

export async function listarArchivosRuntime() {
  const motor = (await readdir(join(RAIZ, "motor")))
    .filter((nombre) => nombre.endsWith(".js"))
    .sort()
    .map((nombre) => `motor/${nombre}`);
  const iconos = (await readdir(join(RAIZ, "icons")))
    .filter((nombre) => nombre.endsWith(".png"))
    .sort()
    .map((nombre) => `icons/${nombre}`);
  return [...FIJOS, ...iconos, ...motor];
}

const HOST_PERMITIDO = "https://www.datos.gov.co/*";
const HOST_PROHIBIDO = "investigacionsanitaria.invima.gov.co";

export function validarManifiesto(manifiesto) {
  const errores = [];
  if (manifiesto.manifest_version !== 3) errores.push("manifest_version tiene que ser 3");
  if (manifiesto.action?.default_popup !== "popup.html") {
    errores.push("action.default_popup tiene que ser popup.html");
  }
  const permisos = manifiesto.permissions || [];
  if (permisos.length !== 1 || permisos[0] !== "storage") {
    errores.push("permissions tiene que ser exactamente [storage]");
  }
  const hosts = manifiesto.host_permissions || [];
  if (hosts.length !== 1 || hosts[0] !== HOST_PERMITIDO) {
    errores.push(`host_permissions tiene que ser exactamente [${HOST_PERMITIDO}]`);
  }
  const texto = JSON.stringify(manifiesto);
  if (texto.includes(HOST_PROHIBIDO)) {
    errores.push(`el manifiesto no puede mencionar ${HOST_PROHIBIDO}`);
  }
  for (const tamano of [16, 32, 48, 128]) {
    const ruta = `icons/icon-${tamano}.png`;
    const declarado = manifiesto.icons?.[String(tamano)];
    const accion = manifiesto.action?.default_icon?.[String(tamano)];
    if (declarado !== ruta || accion !== ruta) {
      errores.push(`falta el ícono ${tamano} en icons y en action.default_icon`);
    }
  }
  if (!manifiesto.name || !manifiesto.description) {
    errores.push("name y description son obligatorios");
  }
  return errores;
}

function pngTamano(buf) {
  const firma = buf.subarray(0, 8).toString("hex");
  if (firma !== "89504e470d0a1a0a") return null;
  return { ancho: buf.readUInt32BE(16), alto: buf.readUInt32BE(20) };
}

export async function revisarRuntime() {
  const errores = [];
  const archivos = await listarArchivosRuntime();
  const crudo = await readFile(join(RAIZ, "manifest.json"), "utf8");
  const manifiesto = JSON.parse(crudo);
  errores.push(...validarManifiesto(manifiesto));
  for (const relativo of archivos) {
    const ruta = join(RAIZ, relativo);
    let buf;
    try {
      buf = await readFile(ruta);
    } catch {
      errores.push(`falta ${relativo}`);
      continue;
    }
    if (relativo.endsWith(".png")) {
      const tamano = Number(relativo.match(/icon-(\d+)\.png$/)[1]);
      const medido = pngTamano(buf);
      if (!medido || medido.ancho !== tamano || medido.alto !== tamano) {
        errores.push(`${relativo} no es un PNG de ${tamano}×${tamano}`);
      }
    }
  }
  const sobra = archivos.filter((ruta) =>
    /(^|\/)(test|paridad|scripts)\//.test(ruta) ||
    ruta.endsWith("README.md") ||
    ruta.endsWith("STORE_LISTING.md") ||
    ruta.endsWith("COMO-PROBAR.md") ||
    ruta.endsWith("package.json") ||
    ruta.endsWith(".svg"),
  );
  errores.push(...sobra.map((ruta) => `${ruta} no es de runtime`));
  return errores;
}

function zip(archivos) {
  const local = [];
  const central = [];
  let offset = 0;
  const time = 0;
  const date = ((2026 - 1980) << 9) | (1 << 5) | 1;
  for (const archivo of archivos) {
    const nombre = Buffer.from(archivo.nombre, "utf8");
    const datos = deflateRawSync(archivo.contenido);
    const crc = crc32(archivo.contenido) >>> 0;
    const cabecera = Buffer.alloc(30);
    cabecera.writeUInt32LE(0x04034b50, 0);
    cabecera.writeUInt16LE(20, 4);
    cabecera.writeUInt16LE(0, 6);
    cabecera.writeUInt16LE(8, 8);
    cabecera.writeUInt16LE(time, 10);
    cabecera.writeUInt16LE(date, 12);
    cabecera.writeUInt32LE(crc, 14);
    cabecera.writeUInt32LE(datos.length, 18);
    cabecera.writeUInt32LE(archivo.contenido.length, 22);
    cabecera.writeUInt16LE(nombre.length, 26);
    cabecera.writeUInt16LE(0, 28);
    const localFull = Buffer.concat([cabecera, nombre, datos]);
    local.push(localFull);
    const dir = Buffer.alloc(46);
    dir.writeUInt32LE(0x02014b50, 0);
    dir.writeUInt16LE(20, 4);
    dir.writeUInt16LE(20, 6);
    dir.writeUInt16LE(0, 8);
    dir.writeUInt16LE(8, 10);
    dir.writeUInt16LE(time, 12);
    dir.writeUInt16LE(date, 14);
    dir.writeUInt32LE(crc, 16);
    dir.writeUInt32LE(datos.length, 20);
    dir.writeUInt32LE(archivo.contenido.length, 24);
    dir.writeUInt16LE(nombre.length, 28);
    dir.writeUInt16LE(0, 30);
    dir.writeUInt16LE(0, 32);
    dir.writeUInt16LE(0, 34);
    dir.writeUInt16LE(0, 36);
    dir.writeUInt32LE(0, 38);
    dir.writeUInt32LE(offset, 42);
    central.push(Buffer.concat([dir, nombre]));
    offset += localFull.length;
  }
  const directorio = Buffer.concat(central);
  const fin = Buffer.alloc(22);
  fin.writeUInt32LE(0x06054b50, 0);
  fin.writeUInt16LE(archivos.length, 8);
  fin.writeUInt16LE(archivos.length, 10);
  fin.writeUInt32LE(directorio.length, 12);
  fin.writeUInt32LE(offset, 16);
  return Buffer.concat([...local, directorio, fin]);
}

export async function empaquetar() {
  const errores = await revisarRuntime();
  if (errores.length) {
    const error = new Error(errores.join("\n"));
    error.errores = errores;
    throw error;
  }
  const lista = await listarArchivosRuntime();
  const archivos = [];
  for (const relativo of lista) {
    archivos.push({
      nombre: relativo,
      contenido: await readFile(join(RAIZ, relativo)),
    });
  }
  const contenido = zip(archivos);
  await mkdir(dirname(SALIDA), { recursive: true });
  await writeFile(SALIDA, contenido);
  const info = await stat(SALIDA);
  return {
    ruta: SALIDA,
    bytes: info.size,
    archivos: archivos.map((archivo) => ({
      nombre: archivo.nombre,
      bytes: archivo.contenido.length,
    })),
  };
}

const esPrincipal =
  process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);

if (esPrincipal) {
  empaquetar()
    .then((informe) => {
      console.log(informe.ruta);
      console.log(`${informe.bytes} bytes`);
      for (const archivo of informe.archivos) {
        console.log(`${archivo.bytes}\t${archivo.nombre}`);
      }
    })
    .catch((error) => {
      console.error(error.message || error);
      process.exitCode = 1;
    });
}
