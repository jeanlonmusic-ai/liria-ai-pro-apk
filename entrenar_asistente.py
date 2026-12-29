import os
import re
import json
import unicodedata
import numpy as np
from rutas_sistema import ruta_datos, BASE_INTERNA, registrar_error_silencioso

def _normalizar_basico(texto):
    t = str(texto or "").lower().strip()
    t = "".join(
        c for c in unicodedata.normalize("NFD", t)
        if unicodedata.category(c) != "Mn"
    )
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()

def tokenizar(texto):
    """Extrae palabras completas y n-gramas de 3-4 letras para tolerar errores de voz."""
    limpio = _normalizar_basico(texto)
    if not limpio:
        return []
    palabras = limpio.split()
    tokens = list(palabras)
    for p in palabras:
        if len(p) >= 4:
            for i in range(len(p) - 2):
                tokens.append(p[i : i + 3])
        if len(p) >= 5:
            for i in range(len(p) - 3):
                tokens.append(p[i : i + 4])
    return tokens

def _cargar_dataset_entrenamiento():
    ruta_json = os.path.join(BASE_INTERNA, "datos_asistente.json")
    ejemplos = []
    if os.path.exists(ruta_json):
        try:
            with open(ruta_json, "r", encoding="utf-8") as f:
                data = json.load(f)
            for item in data.get("intenciones", []):
                tag = str(item.get("tag", "")).strip()
                for patron in item.get("patrones", []):
                    if tag and patron:
                        ejemplos.append((patron, tag))
        except Exception as e:
            registrar_error_silencioso("cargar_datos_asistente", e)

    # Refuerzo de intenciones base para conversación, negocio y control
    refuerzos = [
        ("hola buenos dias como estas", "saludo"),
        ("buenas tardes liria que tal", "saludo"),
        ("quien eres tu que puedes hacer", "identidad"),
        ("cual es tu nombre y funcion", "identidad"),
        ("precio del dolar tasa bcv hoy", "finanzas"),
        ("cuanto vale el euro en bolivares", "finanzas"),
        ("convierte dolares a bolivares", "finanzas"),
        ("como esta el clima temperatura hoy", "clima"),
        ("va a llover en puerto ordaz", "clima"),
        ("ultimas noticias titulares de hoy", "noticias"),
        ("que paso hoy en venezuela", "noticias"),
        ("busca informacion investiga sobre", "busqueda"),
        ("dime que significa define", "busqueda"),
        ("abre whatsapp youtube instagram", "control_app"),
        ("enciende apaga la linterna", "control_app"),
        ("pon una alarma despiertame", "agenda"),
        ("recuerdame en unos minutos", "agenda"),
        ("crea un dibujo manga boceto", "arte_iris"),
        ("analiza la ultima foto de galeria", "arte_iris"),
        ("gracias excelente trabajo genial", "gratitud"),
    ]
    ejemplos.extend(refuerzos)
    return ejemplos

def entrenar():
    ejemplos = _cargar_dataset_entrenamiento()
    if not ejemplos:
        return False

    vocab_set = set()
    intenciones_set = set()
    for frase, tag in ejemplos:
        vocab_set.update(tokenizar(frase))
        intenciones_set.add(tag)

    vocabulario = sorted(vocab_set)
    intenciones = sorted(intenciones_set)
    idx_vocab = {w: i for i, w in enumerate(vocabulario)}
    idx_tag = {t: i for i, t in enumerate(intenciones)}

    n_muestras = len(ejemplos)
    n_in = len(vocabulario)
    n_out = len(intenciones)
    n_hid = min(64, max(24, n_out * 3))

    X = np.zeros((n_muestras, n_in), dtype=np.float32)
    Y = np.zeros((n_muestras, n_out), dtype=np.float32)

    for row, (frase, tag) in enumerate(ejemplos):
        for tok in set(tokenizar(frase)):
            if tok in idx_vocab:
                X[row, idx_vocab[tok]] = 1.0
        Y[row, idx_tag[tag]] = 1.0

    rng = np.random.default_rng(42)
    W1 = rng.normal(0.0, np.sqrt(2.0 / max(1, n_in)), size=(n_in, n_hid)).astype(np.float32)
    b1 = np.zeros((1, n_hid), dtype=np.float32)
    W2 = rng.normal(0.0, np.sqrt(2.0 / max(1, n_hid)), size=(n_hid, n_out)).astype(np.float32)
    b2 = np.zeros((1, n_out), dtype=np.float32)

    lr = 0.08
    for epoca in range(420):
        z1 = X @ W1 + b1
        a1 = np.maximum(0.0, z1)
        z2 = a1 @ W2 + b2
        exp_z = np.exp(z2 - np.max(z2, axis=1, keepdims=True))
        probs = exp_z / np.sum(exp_z, axis=1, keepdims=True)

        dz2 = (probs - Y) / n_muestras
        dW2 = a1.T @ dz2 + 1e-4 * W2
        db2 = np.sum(dz2, axis=0, keepdims=True)

        da1 = dz2 @ W2.T
        dz1 = da1 * (z1 > 0.0)
        dW1 = X.T @ dz1 + 1e-4 * W1
        db1 = np.sum(dz1, axis=0, keepdims=True)

        W1 -= lr * dW1
        b1 -= lr * db1
        W2 -= lr * dW2
        b2 -= lr * db2

    ruta_salida = ruta_datos("modelo_asistente.npz")
    np.savez_compressed(
        ruta_salida,
        W1=W1,
        b1=b1,
        W2=W2,
        b2=b2,
        vocabulario=np.array(vocabulario),
        intenciones=np.array(intenciones),
    )
    return True

if __name__ == "__main__":
    entrenar()
