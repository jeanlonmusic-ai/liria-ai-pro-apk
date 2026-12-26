import os, hashlib, datetime
import numpy as np
from PIL import Image, ImageOps
from kivy.uix.modalview import ModalView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.metrics import dp

VAULT_CEDULA_FILE = "liria_creator_cedula.npz"
CEDULA_OFICIAL_CREADOR = "31636471"

def _borrado_seguro_img(ruta):
    try:
        if os.path.exists(ruta):
            tam = max(128, os.path.getsize(ruta))
            with open(ruta, "wb") as f:
                for _ in range(3):
                    f.seek(0)
                    f.write(os.urandom(tam))
                    f.flush()
            os.remove(ruta)
    except Exception:
        pass

def extraer_firma_cedula(ruta_imagen):
    img = Image.open(ruta_imagen).convert("L")
    w, h = img.size
    recorte = img.crop((int(w * 0.12), int(h * 0.22), int(w * 0.88), int(h * 0.78)))
    recorte = ImageOps.equalize(recorte).resize((64, 40), Image.Resampling.LANCZOS)
    arr = np.asarray(recorte, dtype=np.float32) / 255.0
    gx = np.abs(np.diff(arr, axis=1)).flatten()
    gy = np.abs(np.diff(arr, axis=0)).flatten()
    vector = np.concatenate([arr.flatten(), gx, gy])
    norma = np.linalg.norm(vector)
    return (vector / norma) if norma > 0 else vector

def registrar_cedula_creador(ruta_imagen):
    try:
        vec = extraer_firma_cedula(ruta_imagen)
        sello = hashlib.sha256(f"{CEDULA_OFICIAL_CREADOR}:{datetime.date.today()}".encode()).hexdigest()
        np.savez_compressed(VAULT_CEDULA_FILE, firma_cedula=vec, sello=sello)
        _borrado_seguro_img(ruta_imagen)
        return True, f"CÉDULA DE IDENTIDAD ({CEDULA_OFICIAL_CREADOR}) VINCULADA A TU BÓVEDA BIOMÉTRICA."
    except Exception as e:
        _borrado_seguro_img(ruta_imagen)
        return False, f"Error procesando cédula: {e}"

def verificar_cedula_creador(ruta_imagen, umbral=0.72):
    if not os.path.exists(VAULT_CEDULA_FILE):
        return False, 0.0, "Aún no has escaneado tu cédula en la Bóveda del Creador."
    try:
        vec_guardado = np.load(VAULT_CEDULA_FILE)["firma_cedula"]
        vec_vivo = extraer_firma_cedula(ruta_imagen)
        _borrado_seguro_img(ruta_imagen)
        similitud = float(np.dot(vec_guardado, vec_vivo))
        if similitud >= umbral:
            return True, similitud, f"CÉDULA AUTENTICADA ({similitud*100:.1f}% coincidencia)."
        return False, similitud, f"CÉDULA RECHAZADA ({similitud*100:.1f}%)."
    except Exception as e:
        _borrado_seguro_img(ruta_imagen)
        return False, 0.0, f"Fallo al verificar cédula: {e}"
b.bind(on_press=lambda inst, c=cmd: (modal.dismiss(), getattr(app_instancia, "accion_rapida", lambda x: None)(c)))
def estado_doble_biometria():
    tiene_rostro = os.path.exists("liria_creator_face.npz")
    tiene_cedula = os.path.exists(VAULT_CEDULA_FILE)
    return (
        f"ESTADO BÓVEDA DOBLE BIOMETRÍA (CREADOR):\n"
        f"• 1er Factor (Rostro Facial): {'REGISTRADO' if tiene_rostro else 'PENDIENTE'}\n"
        f"• 2do Factor (Cédula {CEDULA_OFICIAL_CREADOR}): {'REGISTRADA' if tiene_cedula else 'PENDIENTE'}"
    )

def abrir_asistente_doble_biometria(app_instancia):
    modal = ModalView(size_hint=(0.94, 0.62), background_color=(0, 0, 0, 0.86))
    box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
    box.add_widget(Label(text="BÓVEDA BIOMÉTRICA DEL CREADOR", font_size="14sp", halign="center", color=(0.95, 0.98, 1, 1)))
    for txt, cmd, col in [
        ("1. ESCANEAR MI ROSTRO AHORA", "registrar rostro creador", (0.0, 0.75, 0.85, 1)),
        ("2. ESCANEAR MI CÉDULA AHORA", "escanear mi cedula", (0.10, 0.75, 0.45, 1)),
        ("3. VERIFICAR Y ENTRAR COMO CREADOR", "verificar mi cedula", (0.85, 0.62, 0.12, 1))
    ]:
        b = Button(text=txt, size_hint_y=None, height=dp(48), background_color=col, bold=True)
        b.bind(on_press=lambda inst, c=cmd: (modal.dismiss(), getattr(app_instancia, "ejecutar_texto_directo", lambda x: None)(c)))
        box.add_widget(b)
    b_cerrar = Button(text="CERRAR", size_hint_y=None, height=dp(40), background_color=(0.3, 0.3, 0.35, 1))
    b_cerrar.bind(on_press=lambda *a: modal.dismiss())
    box.add_widget(b_cerrar)
    modal.add_widget(box)
    modal.open()
