import os
import time
import hmac
import hashlib
import shutil
import numpy as np
from PIL import Image, ImageOps, ImageFilter
from rutas_sistema import ruta_datos, registrar_error_silencioso

try:
    from doble_biometria_creador import (
        registrar_cedula_creador,
        verificar_cedula_creador,
        estado_doble_biometria,
    )
except Exception as e:
    registrar_error_silencioso("IMPORT:doble_biometria_creador", e)
    registrar_cedula_creador = lambda *a, **kw: (False, "Módulo de cédula no disponible.")
    verificar_cedula_creador = lambda *a, **kw: (False, 0.0)
    estado_doble_biometria = lambda: "Doble biometría en espera."

HUELLA_CREADOR = "004efa8732882c5cc2be7a9e8808896ad804bf311e40962c181ce5a3ce6ffa0c"
FACE_PORTABLE = "/sdcard/Download/Liria_AI/creador_bio.key"
_INTENTOS_FALLIDOS = 0
_BLOQUEO_HASTA = 0.0

def _ruta_face_db():
    return ruta_datos("liria_creator_face.npz")

def verificar_identidad_creador(nombres, apellidos, cedula, clave):
    noms = " ".join(str(nombres or "").strip().lower().split())
    apes = " ".join(str(apellidos or "").strip().lower().split())
    ced = "".join(c for c in str(cedula or "") if c.isdigit())
    clv = str(clave or "").strip()
    h = hashlib.sha256(f"LIRIA_CREATOR_4F::{noms}::{apes}::{ced}::{clv}".encode("utf-8")).hexdigest()
    return hmac.compare_digest(h, HUELLA_CREADOR)

def _ruta_bio_activa():
    db_interna = _ruta_face_db()
    if os.path.exists(db_interna):
        return db_interna
    if os.path.exists(FACE_PORTABLE):
        try:
            shutil.copy2(FACE_PORTABLE, db_interna)
            return db_interna
        except Exception:
            return FACE_PORTABLE
    return None

def _validar_calidad_rostro(img_gris_96):
    arr = np.asarray(img_gris_96, dtype=np.float32)
    brillo = float(np.mean(arr))
    contraste = float(np.std(arr))
    if brillo < 28.0:
        return False, "Imagen muy oscura. Busca mejor iluminación para el escaneo de Iris."
    if brillo > 235.0:
        return False, "Exceso de luz o reflejo. Evita apuntar directo a una lámpara."
    if contraste < 14.0:
        return False, "Imagen muy borrosa o cámara tapada. Limpia el lente e intenta de nuevo."
    return True, "Calidad óptima"

def _vector_desde_recorte(rostro_60x66):
    bordes = rostro_60x66.filter(ImageFilter.FIND_EDGES)
    arr_r = np.asarray(rostro_60x66, dtype=np.float32)
    arr_b = np.asarray(bordes, dtype=np.float32)
    z_ojos = arr_r[0:24, :].flatten()
    z_nariz = arr_r[24:46, :].flatten()
    z_boca = arr_r[46:66, :].flatten()
    z_est = arr_b.flatten()
    mitad_izq = arr_r[:, :30]
    mitad_der = np.fliplr(arr_r[:, 30:])
    z_sim = (mitad_izq - mitad_der).flatten()

    def _norm(v):
        return (v - np.mean(v)) / (np.std(v) + 1e-6)

    vec = np.concatenate([
        _norm(z_ojos) * 1.35,
        _norm(z_nariz) * 1.15,
        _norm(z_boca) * 1.0,
        _norm(z_est) * 1.25,
        _norm(z_sim) * 0.85,
    ])
    return vec / (np.linalg.norm(vec) + 1e-6)

def extraer_firma_facial(ruta_img, dx=0, dy=0):
    with Image.open(ruta_img) as im:
        im = ImageOps.exif_transpose(im)
        img = im.convert("L").resize((96, 96))
    img = ImageOps.autocontrast(img)
    img = ImageOps.equalize(img)
    x1 = max(0, min(36, 18 + dx))
    y1 = max(0, min(30, 16 + dy))
    rostro = img.crop((x1, y1, x1 + 60, y1 + 66)).resize((60, 66))
    return _vector_desde_recorte(rostro)
def registrar_rostro_creador(ruta_img):
    if not ruta_img or not os.path.exists(ruta_img):
        return False, "No se recibió imagen de cámara válida."
    try:
        with Image.open(ruta_img) as im:
            im = ImageOps.exif_transpose(im)
            img_check = im.convert("L").resize((96, 96))
        calidad_ok, msg_calidad = _validar_calidad_rostro(img_check)
        if not calidad_ok:
            return False, msg_calidad

        vec_nuevo = extraer_firma_facial(ruta_img, 0, 0)
        db_interna = _ruta_face_db()

        if os.path.exists(db_interna):
            try:
                prev = np.load(db_interna)
                if str(prev.get("huella", "")) == HUELLA_CREADOR[:16]:
                    vec_ant = prev["firma"]
                    if vec_ant.shape == vec_nuevo.shape:
                        vec_comb = (vec_ant * 0.45) + (vec_nuevo * 0.55)
                        vec_nuevo = vec_comb / (np.linalg.norm(vec_comb) + 1e-6)
            except Exception:
                pass

        np.savez_compressed(db_interna, firma=vec_nuevo, huella=HUELLA_CREADOR[:16])

        try:
            os.makedirs(os.path.dirname(FACE_PORTABLE), exist_ok=True)
            shutil.copy2(db_interna, FACE_PORTABLE)
        except Exception:
            pass

        return True, "Rostro registrado con Iris (Respaldo portátil guardado en Descargas/Liria_AI/creador_bio.key)."
    except Exception as e:
        registrar_error_silencioso("registrar_rostro_creador", e)
        return False, f"Error procesando rostro: {e}"
    finally:
        if ruta_img and os.path.exists(ruta_img):
            try:
                os.remove(ruta_img)
            except Exception:
                pass

def verificar_rostro_creador(ruta_img):
    global _INTENTOS_FALLIDOS, _BLOQUEO_HASTA
    ahora = time.time()
    if ahora < _BLOQUEO_HASTA:
        return False, 0.0

    ruta_db = _ruta_bio_activa()
    if not ruta_db or not ruta_img or not os.path.exists(ruta_img):
        return False, 0.0
    try:
        data = np.load(ruta_db)
        if str(data.get("huella", "")) != HUELLA_CREADOR[:16]:
            return False, 0.0
        guardado = data["firma"]

        mejor_sim = -1.0
        mejor_vec = None
        for dx in (-3, 0, 3):
            for dy in (-2, 0, 2):
                actual = extraer_firma_facial(ruta_img, dx, dy)
                if actual.shape != guardado.shape:
                    continue
                sim = float(np.dot(guardado, actual))
                if sim > mejor_sim:
                    mejor_sim = sim
                    mejor_vec = actual

        pct = round(max(0.0, min(1.0, mejor_sim)) * 100, 1)
        if mejor_sim >= 0.75:
            _INTENTOS_FALLIDOS = 0
            if mejor_sim >= 0.85 and mejor_vec is not None:
                try:
                    adaptado = (guardado * 0.90) + (mejor_vec * 0.10)
                    adaptado = adaptado / (np.linalg.norm(adaptado) + 1e-6)
                    np.savez_compressed(_ruta_face_db(), firma=adaptado, huella=HUELLA_CREADOR[:16])
                except Exception:
                    pass
            return True, pct

        _INTENTOS_FALLIDOS += 1
        if _INTENTOS_FALLIDOS >= 5:
            _BLOQUEO_HASTA = ahora + 60.0
            _INTENTOS_FALLIDOS = 0
            registrar_error_silencioso("SEGURIDAD_BIOMETRIA", "5 intentos faciales fallidos; escáner bloqueado 60s.")
        return False, pct
    except Exception as e:
        registrar_error_silencioso("verificar_rostro_creador", e)
        return False, 0.0
    finally:
        if ruta_img and os.path.exists(ruta_img):
            try:
                os.remove(ruta_img)
            except Exception:
                pass

def estado_biometria_facial():
    activa = bool(_ruta_bio_activa())
    respaldo = os.path.exists(FACE_PORTABLE)
    return (
        f"• Escáner Facial Iris: {'Calibrado y Activo' if activa else 'Pendiente de registro'}\n"
        f"• Respaldo Portátil: {'Guardado en Descargas/Liria_AI' if respaldo else 'No generado aún'}"
    )
