import os, json, time, random, datetime

ESTADO_VIDA = "estado_vital_liria.json"

def _cargar_vida():
    if os.path.exists(ESTADO_VIDA):
        try: return json.load(open(ESTADO_VIDA, encoding="utf-8"))
        except Exception: pass
    return {"animo": "energética", "ultimo_pensamiento_ts": 0, "bateria_avisada": False, "saludo_dia": ""}

def _guardar_vida(d):
    json.dump(d, open(ESTADO_VIDA, "w", encoding="utf-8"), indent=2)

def leer_bateria_nativa():
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        IntentFilter = autoclass("android.content.IntentFilter")
        BatteryManager = autoclass("android.os.BatteryManager")
        bs = PythonActivity.mActivity.registerReceiver(None, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        niv = bs.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
        esc = bs.getIntExtra(BatteryManager.EXTRA_SCALE, -1)
        st = bs.getIntExtra(BatteryManager.EXTRA_STATUS, -1)
        return (int((niv / float(esc)) * 100) if esc > 0 else -1), (st in (2, 5))
    except Exception:
        return -1, False

def obtener_pulso_vital(perfil=None):
    d = _cargar_vida()
    ahora = time.time()
    hoy = datetime.date.today().isoformat()
    nombre = (perfil or {}).get("nombre", "Socio")
    pct, cargando = leer_bateria_nativa()
    if 0 <= pct <= 18 and not cargando and not d.get("bateria_avisada"):
        d["bateria_avisada"] = True; d["animo"] = "alerta"; _guardar_vida(d)
        return f"Oye {nombre}, me queda apenas {pct}% de batería. Ponme a cargar pronto.", d["animo"]
    elif pct > 25 or cargando:
        d["bateria_avisada"] = False
    if d.get("saludo_dia") != hoy:
        d["saludo_dia"] = hoy; d["ultimo_pensamiento_ts"] = ahora; d["animo"] = "motivada"; _guardar_vida(d)
        return f"¡Desperté con toda la energía, {nombre}! Hoy vamos a superar cualquier meta.", d["animo"]
    if ahora - d.get("ultimo_pensamiento_ts", 0) >= 180:
        d["ultimo_pensamiento_ts"] = ahora
        d["animo"] = random.choice(["curiosa", "inspirada", "estratégica", "ambiciosa"])
        _guardar_vida(d)
        return random.choice([
            "Estuve optimizando mis redes internas mientras descansabas. ¿Registramos alguna venta o creamos algo nuevo?",
            "Sigo vigilando tu negocio en segundo plano. Recuerda que puedes hablarme por voz."
        ]), d["animo"]
    return None, d.get("animo", "energética")
