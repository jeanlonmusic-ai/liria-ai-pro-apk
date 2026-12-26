import numpy as np, json, re, unicodedata

def tokenizar(texto):
    texto = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^a-z0-9ñ\s]", "", texto).strip()
    tokens = set(texto.split())
    padded = f" {texto} "
    for i in range(len(padded) - 2):
        tokens.add(padded[i:i+3])
    return list(tokens)

def entrenar():
    with open("datos_asistente.json", "r", encoding="utf-8") as f:
        datos = json.load(f)
    vocabulario = sorted(list({tok for item in datos for tok in tokenizar(item["frase"])}))
    intenciones = sorted(list({item["intencion"] for item in datos}))
    X = np.array([[1.0 if w in set(tokenizar(item["frase"])) else 0.0 for w in vocabulario] for item in datos])
    y = np.zeros((len(datos), len(intenciones)))
    for i, item in enumerate(datos):
        y[i, intenciones.index(item["intencion"])] = 1.0
    rng = np.random.default_rng(42)
    W1 = rng.normal(0, 0.3, (len(vocabulario), max(32, len(intenciones) * 3)))
    b1 = np.zeros((1, W1.shape[1]))
    W2 = rng.normal(0, 0.3, (W1.shape[1], len(intenciones)))
    b2 = np.zeros((1, len(intenciones)))
    for _ in range(3000):
        z1 = X @ W1 + b1
        a1 = np.maximum(0, z1)
        z2 = a1 @ W2 + b2
        exp_x = np.exp(z2 - np.max(z2, axis=1, keepdims=True))
        probs = exp_x / np.sum(exp_x, axis=1, keepdims=True)
        dz2 = (probs - y) / len(X)
        W2 -= 0.15 * (a1.T @ dz2)
        b2 -= 0.15 * np.sum(dz2, axis=0, keepdims=True)
        da1 = dz2 @ W2.T
        dz1 = da1 * (z1 > 0).astype(float)
        W1 -= 0.15 * (X.T @ dz1)
        b1 -= 0.15 * np.sum(dz1, axis=0, keepdims=True)
    np.savez("modelo_asistente.npz", W1=W1, b1=b1, W2=W2, b2=b2, vocabulario=np.array(vocabulario), intenciones=np.array(intenciones))
