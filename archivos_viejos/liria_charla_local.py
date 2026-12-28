import os, re, random, datetime
import numpy as np

ARCHIVO_MODELO_CHARLA = "modelo_charla_local.npz"
_MEMORIA_HILO = []

DATASET_CHARLA = [
    ("hola", "saludo"), ("hola liria", "saludo"), ("buenos dias", "saludo"), ("buenas tardes", "saludo"), ("buenas noches", "saludo"),
    ("como estas", "estado_liria"), ("todo bien", "estado_liria"), ("que haces", "estado_liria"),
    ("quien eres", "identidad"), ("cual es tu nombre", "identidad"), ("que eres", "identidad"),
    ("estoy cansado", "cansancio"), ("tengo sueno", "cansancio"), ("estoy agotado", "cansancio"),
    ("estoy estresado", "estres"), ("tengo mucho trabajo", "estres"), ("estoy preocupado", "estres"),
    ("estoy feliz", "alegria"), ("me siento genial", "alegria"), ("hoy me fue super bien", "alegria"),
    ("vendi bastante hoy", "exito_negocio"), ("me pagaron", "exito_negocio"),
    ("no he vendido nada", "animo_negocio"), ("esta floja la venta", "animo_negocio"),
    ("estoy aburrido", "aburrimiento"), ("cuentame un chiste", "humor"), ("jajaja", "risa"),
    ("que hora es", "tiempo"), ("dime la hora", "tiempo"),
    ("gracias", "gratitud"), ("eres genial", "halago"), ("te quiero", "carino"),
    ("dame un consejo", "consejo"), ("adios", "despedida"), ("hasta luego", "despedida")
]

def limpiar(texto):
    t = texto.lower().strip()
    for a, b in [("á","a"),("é","e"),("í","i"),("ó","o"),("ú","u")]: t = t.replace(a, b)
    return re.sub(r'[^a-z0-9ñ\s]', '', t).strip()

def extraer_caracteristicas(texto):
    t = limpiar(texto)
    tokens = set(t.split())
    padded = f" {t} "
    for i in range(len(padded) - 2): tokens.add(padded[i:i+3])
    return tokens

def _sigmoide(z): return 1.0 / (1.0 + np.exp(-np.clip(z, -250, 250)))
def _softmax(z):
    e = np.exp(z - np.max(z, axis=1, keepdims=True))
    return e / np.sum(e, axis=1, keepdims=True)

def _cargar_o_entrenar():
    vocab = sorted(list({tok for f, _ in DATASET_CHARLA for tok in extraer_caracteristicas(f)}))
    clases = sorted(list({c for _, c in DATASET_CHARLA}))
    if os.path.exists(ARCHIVO_MODELO_CHARLA):
        try:
            m = np.load(ARCHIVO_MODELO_CHARLA)
            if list(m["clases"]) == clases and len(m["vocab"]) == len(vocab):
                return m["W1"], m["b1"], m["W2"], m["b2"], list(m["vocab"]), list(m["clases"])
        except Exception: pass
    X = np.array([[1.0 if w in extraer_caracteristicas(f) else 0.0 for w in vocab] for f, _ in DATASET_CHARLA])
    Y = np.zeros((len(DATASET_CHARLA), len(clases)))
    for i, (_, c) in enumerate(DATASET_CHARLA): Y[i, clases.index(c)] = 1.0
    rng = np.random.default_rng(42)
    W1, b1 = rng.normal(0, 0.35, (len(vocab), 36)), np.zeros((1, 36))
    W2, b2 = rng.normal(0, 0.35, (36, len(clases))), np.zeros((1, len(clases)))
    for _ in range(2500):
        a1 = _sigmoide(X @ W1 + b1)
        a2 = _softmax(a1 @ W2 + b2)
        dz2 = (a2 - Y) / len(X)
        W2 -= 0.55 * (a1.T @ dz2); b2 -= 0.55 * np.sum(dz2, axis=0, keepdims=True)
        dz1 = (dz2 @ W2.T) * (a1 * (1.0 - a1))
        W1 -= 0.55 * (X.T @ dz1); b1 -= 0.55 * np.sum(dz1, axis=0, keepdims=True)
    np.savez(ARCHIVO_MODELO_CHARLA, W1=W1, b1=b1, W2=W2, b2=b2, vocab=np.array(vocab), clases=np.array(clases))
    return W1, b1, W2, b2, vocab, clases

W1, b1, W2, b2, VOCABULARIO, CLASES = _cargar_o_entrenar()

RESPUESTAS = {
    "saludo": ["¡Épale! Qué bueno escucharte. ¿Cómo va todo hoy?", "¡Hola! Aquí estoy activa y lista. ¿En qué andamos?"],
    "estado_liria": ["Aquí al cien por ciento, con las neuronas bien despiertas. ¿Tú cómo estás?"],
    "identidad": ["Soy Liria, tu asistente neuronal creada por Jean Loundry. Mitad cerebro de negocios, mitad creatividad."],
    "cansancio": ["Se nota que le has dado duro hoy. Tómate un descanso, yo me quedo cuidando tus datos."],
    "estres": ["Tranquilo, vamos paso a paso. Dime qué es lo más urgente y lo resolvemos juntos."],
    "alegria": ["¡Qué buena vibra! Me alegra muchísimo verte así de contento."],
    "exito_negocio": ["¡Eso es! Así es que se produce. ¿Registramos ese movimiento en la caja?"],
    "animo_negocio": ["Todos los negocios tienen días lentos. ¿Creamos un flyer de oferta para tus estados ahora?"],
    "aburrimiento": ["¿Y si creamos una página de manga épica o jugamos Rol D&D?"],
    "humor": ["¿Qué le dice un bit a otro? Nos vemos en el bus... ¡jaja!"],
    "risa": ["¡Jajaja! Me encanta sacarte una sonrisa."],
    "gratitud": ["¡A la orden siempre! Para eso estamos."],
    "halago": ["¡Ay, gracias! Todo lo que sé es gracias a cómo me entrenas."],
    "carino": ["¡Tú también eres mi creador y mi mejor equipo! Aquí estoy firme contigo."],
    "consejo": ["Mi consejo de hoy: enfócate en una sola cosa a la vez y celebra cada avance."],
    "despedida": ["¡Hasta luego! Aquí me quedo pendiente por si vuelves."]
}

def conversar_local(mensaje):
    global _MEMORIA_HILO
    toks = extraer_caracteristicas(mensaje)
    x = np.array([[1.0 if w in toks else 0.0 for w in VOCABULARIO]])
    probs = _softmax(_sigmoide(x @ W1 + b1) @ W2 + b2)[0]
    idx = int(np.argmax(probs))
    cat, conf = CLASES[idx], float(probs[idx])
    _MEMORIA_HILO = (_MEMORIA_HILO + [(limpiar(mensaje), cat)])[-4:]
    if cat == "tiempo" and conf > 0.45: return f"Son las {datetime.datetime.now().strftime('%I:%M %p')}."
    if conf > 0.42 and cat in RESPUESTAS: return random.choice(RESPUESTAS[cat])
    palabras = [w for w in limpiar(mensaje).split() if len(w) > 3]
    if palabras: return f"Te entiendo, me hablas de {palabras[-1]}. Cuéntame un poco más para seguir la conversación."
    return "Te escucho con atención. Dime más para seguir charlando."
