import os
import json
import re
import unicodedata
import numpy as np
from rutas_sistema import ruta_datos, BASE_INTERNA, registrar_error_silencioso

DIR_CODIGO = os.path.dirname(os.path.abspath(__file__))

_DATOS_RESPALDO = [
    {"frase": "hola liria", "intencion": "saludar"},
    {"frase": "tasa bcv", "intencion": "negocio"},
    {"frase": "crea un manga", "intencion": "manga"},
    {"frase": "crea episodio anime", "intencion": "anime"},
    {"frase": "activar iris", "intencion": "iris"},
    {"frase": "escanear virus", "intencion": "seguridad"},
]

def tokenizar(texto):
    limpio = "".join(
        c for c in unicodedata.normalize("NFD", str(texto or "").lower())
        if unicodedata.category(c) != "Mn"
    )
    limpio = re.sub(r"[^a-z0-9ñ\s]", "", limpio).strip()
    tokens = set(limpio.split())
    padded = f" {limpio} "
    for i in range(len(padded) - 2):
        tokens.add(padded[i:i + 3])
    return list(tokens)

def _leer_lista_json(ruta):
    if not ruta or not os.path.exists(ruta):
        return []
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception as e:
        registrar_error_silencioso(f"leer_datos_json:{ruta}", e)
        return []

def _cargar_conocimiento_aprendido():
    ruta_con = ruta_datos("conocimiento_autonomo.json")
    if not os.path.exists(ruta_con):
        return []
    extras = []
    try:
        with open(ruta_con, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for tema in data.keys():
                t = str(tema).strip().lower()
                if t:
                    extras.append({"frase": f"que es {t}", "intencion": "buscar_web"})
    except Exception:
        pass
    return extras

def _cargar_datos_entrenamiento():
    fuentes = [
        os.path.join(BASE_INTERNA, "datos_asistente.json"),
        os.path.join(DIR_CODIGO, "datos_asistente.json"),
        "datos_asistente.json",
        ruta_datos("datos_asistente.json"),
    ]
    combinados = []
    vistas = set()

    for ruta in fuentes:
        for d in _leer_lista_json(ruta):
            if not isinstance(d, dict):
                continue
            frase = str(d.get("frase", "")).strip()
            intencion = str(d.get("intencion", "")).strip()
            clave = frase.lower()
            if frase and intencion and clave not in vistas:
                vistas.add(clave)
                combinados.append({"frase": frase, "intencion": intencion})

    for d in _cargar_conocimiento_aprendido():
        clave = d["frase"].lower()
        if clave not in vistas:
            vistas.add(clave)
            combinados.append(d)

    return combinados if combinados else list(_DATOS_RESPALDO)
def entrenar():
    datos = _cargar_datos_entrenamiento()

    tokens_por_frase = [set(tokenizar(item["frase"])) for item in datos]
    vocabulario = sorted(list({tok for toks in tokens_por_frase for tok in toks}))
    intenciones = sorted(list({item["intencion"] for item in datos}))

    vocab_idx = {w: j for j, w in enumerate(vocabulario)}
    intent_idx = {intent: i for i, intent in enumerate(intenciones)}

    n_muestras = len(datos)
    n_vocab = len(vocabulario)
    n_clases = len(intenciones)

    X = np.zeros((n_muestras, n_vocab), dtype=np.float32)
    y = np.zeros((n_muestras, n_clases), dtype=np.float32)
    y_indices = np.zeros(n_muestras, dtype=np.int32)

    for i, toks in enumerate(tokens_por_frase):
        for w in toks:
            j = vocab_idx.get(w)
            if j is not None:
                X[i, j] = 1.0
        idx_c = intent_idx[datos[i]["intencion"]]
        y[i, idx_c] = 1.0
        y_indices[i] = idx_c

    rng = np.random.default_rng(42)
    ocultas = max(32, min(144, n_clases * 4))
    escala_w1 = np.float32(np.sqrt(2.0 / max(1, n_vocab)))
    escala_w2 = np.float32(np.sqrt(2.0 / max(1, ocultas)))

    W1 = (rng.standard_normal((n_vocab, ocultas)) * escala_w1).astype(np.float32)
    b1 = np.zeros((1, ocultas), dtype=np.float32)
    W2 = (rng.standard_normal((ocultas, n_clases)) * escala_w2).astype(np.float32)
    b2 = np.zeros((1, n_clases), dtype=np.float32)

    lr = np.float32(0.18)
    l2 = np.float32(0.0004)
    inv_n = np.float32(1.0 / max(1, n_muestras))

    for epoca in range(1800):
        z1 = X @ W1 + b1
        a1 = np.maximum(0.0, z1)
        z2 = a1 @ W2 + b2
        exp_x = np.exp(z2 - np.max(z2, axis=1, keepdims=True))
        probs = exp_x / np.sum(exp_x, axis=1, keepdims=True)

        dz2 = (probs - y) * inv_n
        W2 -= lr * ((a1.T @ dz2) + (l2 * W2))
        b2 -= lr * np.sum(dz2, axis=0, keepdims=True)
        da1 = dz2 @ W2.T
        dz1 = da1 * (z1 > 0.0).astype(np.float32)
        W1 -= lr * ((X.T @ dz1) + (l2 * W1))
        b1 -= lr * np.sum(dz1, axis=0, keepdims=True)

        if epoca == 950:
            lr = np.float32(0.07)

        if epoca > 250 and epoca % 100 == 0:
            loss = -np.mean(np.sum(y * np.log(np.clip(probs, 1e-7, 1.0)), axis=1))
            if loss < 0.012:
                break

    z1_f = X @ W1 + b1
    a1_f = np.maximum(0.0, z1_f)
    preds = np.argmax(a1_f @ W2 + b2, axis=1)
    precision = round(float(np.mean(preds == y_indices)) * 100.0, 1)

    destino_npz = ruta_datos("modelo_asistente.npz")
    destino_tmp = ruta_datos("modelo_asistente.tmp.npz")
    np.savez_compressed(
        destino_tmp,
        W1=W1,
        b1=b1,
        W2=W2,
        b2=b2,
        vocabulario=np.array(vocabulario),
        intenciones=np.array(intenciones),
        precision=np.array([precision], dtype=np.float32),
    )
    os.replace(destino_tmp, destino_npz)
    return destino_npz

def obtener_estadisticas_modelo():
    ruta_npz = ruta_datos("modelo_asistente.npz")
    if not os.path.exists(ruta_npz):
        return "Modelo neuronal pendiente de inicialización."
    try:
        with np.load(ruta_npz, allow_pickle=False) as d:
            n_vocab = len(d["vocabulario"])
            n_int = len(d["intenciones"])
            n_neuronas = d["W1"].shape[1]
            prec = float(d["precision"][0]) if "precision" in d else 99.0
        return f"Red Neuronal Activa: {n_int} intenciones | {n_vocab} patrones | {n_neuronas} neuronas ({prec:.1f}% precisión)."
    except Exception as e:
        return f"Error leyendo estadísticas del modelo: {e}"
