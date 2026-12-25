from doble_biometria_creador import registrar_cedula_creador, verificar_cedula_creador, estado_doble_biometria
import os, hashlib, shutil, numpy as np
from PIL import Image, ImageOps, ImageFilter

HUELLA_CREADOR = "004efa8732882c5cc2be7a9e8808896ad804bf311e40962c181ce5a3ce6ffa0c"
FACE_DB = "liria_creator_face.npz"
FACE_PORTABLE = "/sdcard/Download/Liria_AI/creador_bio.key"

def verificar_identidad_creador(nombres, apellidos, cedula, clave):
    noms = " ".join(str(nombres).strip().lower().split())
    apes = " ".join(str(apellidos).strip().lower().split())
    ced = "".join(c for c in str(cedula) if c.isdigit())
    clv = str(clave).strip()
    h = hashlib.sha256(f"LIRIA_CREATOR_4F::{noms}::{apes}::{ced}::{clv}".encode("utf-8")).hexdigest()
    return h == HUELLA_CREADOR

def _ruta_bio_activa():
    if os.path.exists(FACE_DB):
        return FACE_DB
    if os.path.exists(FACE_PORTABLE):
        try:
            shutil.copy2(FACE_PORTABLE, FACE_DB)
            return FACE_DB
        except Exception:
            return FACE_PORTABLE
    return None

def extraer_firma_facial(ruta_img):
    img = Image.open(ruta_img).convert("L").resize((96, 96))
    img = ImageOps.equalize(img)
    rostro = img.crop((18, 16, 78, 82)).resize((60, 66))
    bordes = rostro.filter(ImageFilter.FIND_EDGES)
    arr_r = np.asarray(rostro, dtype=np.float32)
    arr_b = np.asarray(bordes, dtype=np.float32)
    z_ojos = arr_r[0:24, :].flatten()
    z_nariz = arr_r[24:46, :].flatten()
    z_boca = arr_r[46:66, :].flatten()
    z_est = arr_b.flatten()

    def _norm(v):
        return (v - np.mean(v)) / (np.std(v) + 1e-6)

    vec = np.concatenate([_norm(z_ojos)*1.3, _norm(z_nariz)*1.1, _norm(z_boca)*1.0, _norm(z_est)*1.2])
    return vec / (np.linalg.norm(vec) + 1e-6)

def registrar_rostro_creador(ruta_img):
    try:
        vec = extraer_firma_facial(ruta_img)
        np.savez_compressed(FACE_DB, firma=vec, huella=HUELLA_CREADOR[:16])
        try:
            os.makedirs(os.path.dirname(FACE_PORTABLE), exist_ok=True)
            shutil.copy2(FACE_DB, FACE_PORTABLE)
        except Exception:
            pass
        if os.path.exists(ruta_img):
            os.remove(ruta_img)
        return True, "Rostro registrado (Respaldo portátil guardado en Descargas/Liria_AI/creador_bio.key)."
    except Exception as e:
        return False, f"Error procesando rostro: {e}"

def verificar_rostro_creador(ruta_img):
    ruta_db = _ruta_bio_activa()
    if not ruta_db:
        return False, 0.0
    try:
        data = np.load(ruta_db)
        if str(data.get("huella", "")) != HUELLA_CREADOR[:16]:
            return False, 0.0
        guardado = data["firma"]
        actual = extraer_firma_facial(ruta_img)
        if os.path.exists(ruta_img):
            os.remove(ruta_img)
        sim = float(np.dot(guardado, actual))
        pct = round(max(0.0, min(1.0, sim)) * 100, 1)
        return sim >= 0.76, pct
    except Exception:
        return False, 0.0
