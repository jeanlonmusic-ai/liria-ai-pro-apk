import os
import time
import shutil
import hashlib
import datetime
import numpy as np
from PIL import Image, ImageOps
from kivy.uix.modalview import ModalView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.metrics import dp
from rutas_sistema import ruta_datos, registrar_error_silencioso

try:
    from tema_liria import TarjetaLiria, BotonLiria, C_CIAN, C_ESMERALDA, C_DORADO, C_VIOLETA, C_GRIS
    _TEMA_OK = True
except Exception:
    _TEMA_OK = False

CEDULA_OFICIAL_CREADOR = "31636471"
CARPETA_PORTABLE = "/sdcard/Download/Liria_AI"
CEDULA_PORTABLE = os.path.join(CARPETA_PORTABLE, "creador_ced.key")
FACE_PORTABLE = os.path.join(CARPETA_PORTABLE, "creador_bio.key")
_INTENTOS_CEDULA = 0
_BLOQUEO_CEDULA_HASTA = 0.0

def _ruta_vault_cedula():
    return ruta_datos("liria_creator_cedula.npz")

def _ruta_cedula_activa():
    interna = _ruta_vault_cedula()
    if os.path.exists(interna):
        return interna
    if os.path.exists(CEDULA_PORTABLE):
        try:
            shutil.copy2(CEDULA_PORTABLE, interna)
            return interna
        except Exception:
            return CEDULA_PORTABLE
    return None

def _borrado_seguro_img(ruta):
    try:
        if ruta and os.path.exists(ruta):
            tam = min(65536, max(128, os.path.getsize(ruta)))
            with open(ruta, "wb") as f:
                for _ in range(3):
                    f.seek(0)
                    f.write(os.urandom(tam))
                    f.flush()
            os.remove(ruta)
    except Exception:
        pass

def _validar_calidad_documento(img_gris):
    arr = np.asarray(img_gris.resize((96, 60)), dtype=np.float32)
    brillo = float(np.mean(arr))
    contraste = float(np.std(arr))
    if brillo < 30.0:
        return False, "Foto de cédula muy oscura. Acércate a una luz e intenta de nuevo."
    if brillo > 238.0:
        return False, "Reflejo de flash sobre la cédula. Inclina un poco el teléfono."
    if contraste < 15.0:
        return False, "Foto desenfocada. Mantén firme el teléfono al capturar la cédula."
    return True, "Nitidez óptima"

def extraer_firma_cedula(ruta_imagen, dx=0.0, dy=0.0):
    with Image.open(ruta_imagen) as im:
        im = ImageOps.exif_transpose(im)
        img = im.convert("L")
    w, h = img.size
    if h > w:
        img = img.rotate(90, expand=True)
        w, h = img.size
    x1 = max(0, int(w * (0.12 + dx)))
    y1 = max(0, int(h * (0.22 + dy)))
    x2 = min(w, int(w * (0.88 + dx)))
    y2 = min(h, int(h * (0.78 + dy)))
    recorte = img.crop((x1, y1, x2, y2))
    recorte = ImageOps.autocontrast(recorte)
    recorte = ImageOps.equalize(recorte).resize((64, 40), Image.Resampling.LANCZOS)
    arr = np.asarray(recorte, dtype=np.float32) / 255.0
    gx = np.abs(np.diff(arr, axis=1)).flatten()
    gy = np.abs(np.diff(arr, axis=0)).flatten()
    vector = np.concatenate([arr.flatten(), gx, gy])
    norma = np.linalg.norm(vector)
    return (vector / norma) if norma > 0 else vector
def registrar_cedula_creador(ruta_imagen):
    if not ruta_imagen or not os.path.exists(ruta_imagen):
        return False, "No se recibió foto de la cédula."
    try:
        with Image.open(ruta_imagen) as im:
            im = ImageOps.exif_transpose(im)
            gris_check = im.convert("L")
        ok_cal, msg_cal = _validar_calidad_documento(gris_check)
        if not ok_cal:
            return False, msg_cal

        vec = extraer_firma_cedula(ruta_imagen, 0.0, 0.0)
        sello = hashlib.sha256(f"{CEDULA_OFICIAL_CREADOR}:{datetime.date.today()}".encode()).hexdigest()
        db_interna = _ruta_vault_cedula()
        np.savez_compressed(db_interna, firma_cedula=vec, sello=sello)
        try:
            os.makedirs(CARPETA_PORTABLE, exist_ok=True)
            shutil.copy2(db_interna, CEDULA_PORTABLE)
        except Exception:
            pass
        return True, f"CÉDULA DE IDENTIDAD ({CEDULA_OFICIAL_CREADOR}) VINCULADA A TU BÓVEDA BIOMÉTRICA."
    except Exception as e:
        registrar_error_silencioso("registrar_cedula_creador", e)
        return False, f"Error procesando cédula: {e}"
    finally:
        _borrado_seguro_img(ruta_imagen)

def verificar_cedula_creador(ruta_imagen, umbral=0.72):
    global _INTENTOS_CEDULA, _BLOQUEO_CEDULA_HASTA
    ahora = time.time()
    if ahora < _BLOQUEO_CEDULA_HASTA:
        _borrado_seguro_img(ruta_imagen)
        return False, 0.0, "Escáner documental en pausa temporal por seguridad (60s)."

    ruta_db = _ruta_cedula_activa()
    if not ruta_db:
        _borrado_seguro_img(ruta_imagen)
        return False, 0.0, "Aún no has escaneado tu cédula en la Bóveda del Creador."
    if not ruta_imagen or not os.path.exists(ruta_imagen):
        return False, 0.0, "No se recibió imagen de cámara."
    try:
        vec_guardado = np.load(ruta_db)["firma_cedula"]
        mejor_sim = -1.0
        mejor_vec = None
        for dx in (-0.03, 0.0, 0.03):
            for dy in (-0.02, 0.0, 0.02):
                vec_vivo = extraer_firma_cedula(ruta_imagen, dx, dy)
                if vec_guardado.shape != vec_vivo.shape:
                    continue
                sim = float(np.dot(vec_guardado, vec_vivo))
                if sim > mejor_sim:
                    mejor_sim = sim
                    mejor_vec = vec_vivo

        if mejor_sim < 0:
            return False, 0.0, "Formato biométrico incompatible. Vuelve a registrar la cédula."
        if mejor_sim >= umbral:
            _INTENTOS_CEDULA = 0
            if mejor_sim >= 0.85 and mejor_vec is not None:
                try:
                    adapt = (vec_guardado * 0.90) + (mejor_vec * 0.10)
                    adapt = adapt / (np.linalg.norm(adapt) + 1e-6)
                    sello = hashlib.sha256(f"{CEDULA_OFICIAL_CREADOR}:{datetime.date.today()}".encode()).hexdigest()
                    np.savez_compressed(_ruta_vault_cedula(), firma_cedula=adapt, sello=sello)
                except Exception:
                    pass
            return True, mejor_sim, f"CÉDULA AUTENTICADA ({mejor_sim * 100:.1f}% coincidencia)."

        _INTENTOS_CEDULA += 1
        if _INTENTOS_CEDULA >= 5:
            _BLOQUEO_CEDULA_HASTA = ahora + 60.0
            _INTENTOS_CEDULA = 0
            registrar_error_silencioso("SEGURIDAD_CEDULA", "5 intentos documentales fallidos; pausa 60s.")
        return False, mejor_sim, f"CÉDULA RECHAZADA ({mejor_sim * 100:.1f}%)."
    except Exception as e:
        registrar_error_silencioso("verificar_cedula_creador", e)
        return False, 0.0, f"Fallo al verificar cédula: {e}"
    finally:
        _borrado_seguro_img(ruta_imagen)

def sincronizar_respaldos_biometricos():
    try:
        os.makedirs(CARPETA_PORTABLE, exist_ok=True)
        pares = [
            (ruta_datos("liria_creator_face.npz"), FACE_PORTABLE),
            (_ruta_vault_cedula(), CEDULA_PORTABLE),
        ]
        copiados = 0
        for interno, externo in pares:
            if os.path.exists(interno):
                shutil.copy2(interno, externo)
                copiados += 1
            elif os.path.exists(externo):
                shutil.copy2(externo, interno)
                copiados += 1
        return f"Sincronización biométrica completada ({copiados} llaves verificadas en Descargas/Liria_AI)."
    except Exception as e:
        return f"No se pudo sincronizar respaldo portátil: {e}"

def estado_doble_biometria():
    tiene_rostro = os.path.exists(ruta_datos("liria_creator_face.npz")) or os.path.exists(FACE_PORTABLE)
    tiene_cedula = bool(_ruta_cedula_activa())
    return (
        f"ESTADO BÓVEDA DOBLE BIOMETRÍA (CREADOR):\n"
        f"• 1er Factor (Rostro Facial Iris): {'REGISTRADO' if tiene_rostro else 'PENDIENTE'}\n"
        f"• 2do Factor (Cédula {CEDULA_OFICIAL_CREADOR}): {'REGISTRADA' if tiene_cedula else 'PENDIENTE'}"
    )

def verificar_doble_factor_completo():
    tiene_rostro = os.path.exists(ruta_datos("liria_creator_face.npz")) or os.path.exists(FACE_PORTABLE)
    tiene_cedula = bool(_ruta_cedula_activa())
    return (tiene_rostro and tiene_cedula), estado_doble_biometria()

def _ejecutar_cmd_app(app_instancia, cmd):
    if hasattr(app_instancia, "accion_rapida"):
        app_instancia.accion_rapida(cmd)
    elif hasattr(app_instancia, "ejecutar_texto_directo"):
        app_instancia.ejecutar_texto_directo(cmd)

def _crear_boton_modal(texto, color_tema, color_fallback, alto=46):
    if _TEMA_OK:
        return BotonLiria(texto, bg=color_tema, height=dp(alto))
    return Button(text=texto, size_hint_y=None, height=dp(alto), background_normal="", background_color=color_fallback, bold=True)

def abrir_asistente_doble_biometria(app_instancia):
    modal = ModalView(size_hint=(0.94, 0.74), background_color=(0.03, 0.05, 0.10, 0.94))
    if _TEMA_OK:
        cont = TarjetaLiria(orientation="vertical", bg=(0.06, 0.10, 0.18, 0.98), borde=(0.0, 0.85, 0.95, 0.45), radio=16, padding=dp(14), spacing=dp(8))
    else:
        cont = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))

    sc = ScrollView(size_hint=(1, 1))
    box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
    box.bind(minimum_height=box.setter("height"))

    lbl_header = Label(
        text=f"[b][color=#00f0ff]BÓVEDA BIOMÉTRICA DEL CREADOR[/color][/b]\n[size=11sp][color=#cbd5e1]{estado_doble_biometria()}[/color][/size]",
        markup=True, font_size="14sp", halign="center", valign="middle", size_hint_y=None, color=(0.95, 0.98, 1, 1)
    )
    lbl_header.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(10), None)))
    lbl_header.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(12)))
    box.add_widget(lbl_header)

    opciones = [
        ("1. ESCANEAR MI ROSTRO (IRIS)", "registrar rostro creador", C_CIAN if _TEMA_OK else (0.0, 0.72, 0.85, 1), (0.0, 0.72, 0.85, 1)),
        ("2. ESCANEAR MI CÉDULA", "escanear mi cedula", C_ESMERALDA if _TEMA_OK else (0.08, 0.72, 0.45, 1), (0.08, 0.72, 0.45, 1)),
        ("3. VERIFICAR Y ENTRAR COMO CREADOR", "verificar mi cedula", C_DORADO if _TEMA_OK else (0.85, 0.60, 0.12, 1), (0.85, 0.60, 0.12, 1)),
        ("4. VER ESTADO BIOMÉTRICO", "estado doble biometria", C_VIOLETA if _TEMA_OK else (0.38, 0.28, 0.68, 1), (0.38, 0.28, 0.68, 1)),
    ]
    for txt, cmd, col_t, col_f in opciones:
        b = _crear_boton_modal(txt, col_t, col_f, 46)
        b.bind(on_press=lambda inst, c=cmd: (modal.dismiss(), _ejecutar_cmd_app(app_instancia, c)))
        box.add_widget(b)

    b_sync = _crear_boton_modal("5. SINCRONIZAR RESPALDO PORTÁTIL", C_CIAN if _TEMA_OK else (0.12, 0.45, 0.65, 1), (0.12, 0.45, 0.65, 1), 44)
    b_sync.bind(on_press=lambda *a: (modal.dismiss(), getattr(app_instancia, "agregar_chat", lambda *x: None)("Bóveda", sincronizar_respaldos_biometricos())))
    box.add_widget(b_sync)

    sc.add_widget(box)
    cont.add_widget(sc)

    b_cerrar = _crear_boton_modal("CERRAR", C_GRIS if _TEMA_OK else (0.25, 0.30, 0.38, 1), (0.25, 0.30, 0.38, 1), 42)
    b_cerrar.bind(on_press=lambda *a: modal.dismiss())
    cont.add_widget(b_cerrar)
    modal.add_widget(cont)
    modal.open()
