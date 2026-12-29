import os
import json
import time
import numpy as np
from rutas_sistema import ruta_datos, registrar_error_silencioso

ARCHIVO_AURA = ruta_datos("aura_biometrica_creador.json")

_BUFFER_TOQUES = []
_BUFFER_TECLAS = []
_ULTIMO_TS_TECLA = 0.0

def registrar_toque_pantalla(touch):
    global _BUFFER_TOQUES
    try:
        sx = float(getattr(touch, "sx", 0.5))
        sy = float(getattr(touch, "sy", 0.5))
        presion = float(getattr(touch, "pressure", 0.5) or 0.5)
        area = 0.0
        if hasattr(touch, "shape") and touch.shape is not None:
            w = float(getattr(touch.shape, "width", 0.0) or 0.0)
            h = float(getattr(touch.shape, "height", 0.0) or 0.0)
            area = min(1.0, (w * h) / 2500.0)
        _BUFFER_TOQUES.append([sx, sy, min(1.0, presion), area])
        if len(_BUFFER_TOQUES) > 35:
            _BUFFER_TOQUES = _BUFFER_TOQUES[-35:]
    except Exception:
        pass

def registrar_pulsacion_tecla():
    global _BUFFER_TECLAS, _ULTIMO_TS_TECLA
    ahora = time.time()
    if _ULTIMO_TS_TECLA > 0:
        delta = ahora - _ULTIMO_TS_TECLA
        if 0.03 <= delta <= 2.5:
            _BUFFER_TECLAS.append(delta)
            if len(_BUFFER_TECLAS) > 45:
                _BUFFER_TECLAS = _BUFFER_TECLAS[-45:]
    _ULTIMO_TS_TECLA = ahora
def _vector_fisico_actual():
    vec = np.zeros(12, dtype=np.float32)

    if len(_BUFFER_TOQUES) >= 3:
        arr_t = np.array(_BUFFER_TOQUES[-20:], dtype=np.float32)
        vec[0:4] = np.mean(arr_t, axis=0)
        vec[4:8] = np.std(arr_t, axis=0)
    else:
        vec[0:4] = [0.5, 0.5, 0.5, 0.2]

    if len(_BUFFER_TECLAS) >= 3:
        arr_k = np.array(_BUFFER_TECLAS[-25:], dtype=np.float32)
        med = float(np.mean(arr_k))
        desv = float(np.std(arr_k))
        p25 = float(np.percentile(arr_k, 25))
        p75 = float(np.percentile(arr_k, 75))
        vec[8:12] = [min(1.0, med), min(1.0, desv), min(1.0, p25), min(1.0, p75)]
    else:
        vec[8:12] = [0.25, 0.12, 0.15, 0.35]

    norm = float(np.linalg.norm(vec))
    return (vec / norm) if norm > 1e-6 else vec

def _cargar_aura():
    if os.path.exists(ARCHIVO_AURA):
        try:
            with open(ARCHIVO_AURA, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {"firma_fisica": [], "muestras": 0}

def _guardar_aura(d):
    try:
        with open(ARCHIVO_AURA, "w", encoding="utf-8") as f:
            json.dump(d, f)
    except Exception as e:
        registrar_error_silencioso("guardar_aura", e)

def aprender_aura_creador():
    if len(_BUFFER_TOQUES) < 3 and len(_BUFFER_TECLAS) < 3:
        return
    d = _cargar_aura()
    v_act = _vector_fisico_actual()
    prev = d.get("firma_fisica", [])
    if isinstance(prev, list) and len(prev) == 12 and int(d.get("muestras", 0)) > 0:
        v_ant = np.array(prev, dtype=np.float32)
        v_comb = (v_ant * 0.85) + (v_act * 0.15)
        norm = float(np.linalg.norm(v_comb))
        if norm > 1e-6:
            v_comb = v_comb / norm
        d["firma_fisica"] = [round(float(x), 5) for x in v_comb]
    else:
        d["firma_fisica"] = [round(float(x), 5) for x in v_act]
    d["muestras"] = int(d.get("muestras", 0)) + 1
    _guardar_aura(d)
def evaluar_presencia_fisica():
    d = _cargar_aura()
    prev = d.get("firma_fisica", [])
    if not (isinstance(prev, list) and len(prev) == 12) or int(d.get("muestras", 0)) < 3:
        return 0.75

    if len(_BUFFER_TOQUES) < 2 and len(_BUFFER_TECLAS) < 2:
        return 0.72

    v_ant = np.array(prev, dtype=np.float32)
    v_act = _vector_fisico_actual()
    sim = float(np.dot(v_ant, v_act))
    return max(0.0, min(1.0, sim))

def diagnostico_aura_silenciosa():
    d = _cargar_aura()
    sim = evaluar_presencia_fisica()
    return (
        f"• Sensor Táctil y Ritmo de Mano: {round(sim * 100.0, 1)}% de afinidad "
        f"({int(d.get('muestras', 0))} ciclos aprendidos en silencio)"
    )
