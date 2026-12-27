import os
import json
import time
import shutil
import random
import datetime
from kivy.utils import platform
from rutas_sistema import CARPETA_DATOS, ruta_datos, registrar_error_silencioso

def _ruta_vida():
    return ruta_datos("estado_vital_liria.json")

def _cargar_vida():
    ruta = _ruta_vida()
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception as e:
            registrar_error_silencioso("cargar_vida", e)
    return {
        "animo": "energética",
        "ultimo_pensamiento_ts": time.time(),
        "bateria_avisada": False,
        "calor_avisado": False,
        "espacio_avisado": False,
        "saludo_dia": "",
    }

def _guardar_vida(d):
    try:
        with open(_ruta_vida(), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception as e:
        registrar_error_silencioso("guardar_vida", e)

def leer_bateria_nativa():
    if platform != "android":
        return -1, False, 0.0
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        IntentFilter = autoclass("android.content.IntentFilter")
        BatteryManager = autoclass("android.os.BatteryManager")

        bs = PythonActivity.mActivity.registerReceiver(None, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        if bs is None:
            return -1, False, 0.0

        niv = bs.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
        esc = bs.getIntExtra(BatteryManager.EXTRA_SCALE, -1)
        st = bs.getIntExtra(BatteryManager.EXTRA_STATUS, -1)
        temp_dec = bs.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0)

        pct = int((niv / float(esc)) * 100) if esc > 0 else -1
        cargando = st in (2, 5)
        temp_c = round(temp_dec / 10.0, 1) if temp_dec > 0 else 0.0
        return pct, cargando, temp_c
    except Exception as e:
        registrar_error_silencioso("leer_bateria_nativa", e)
        return -1, False, 0.0

def leer_ram_disponible():
    if platform != "android":
        return -1, -1
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        MemoryInfo = autoclass("android.app.ActivityManager$MemoryInfo")

        actividad = PythonActivity.mActivity
        am = actividad.getSystemService(Context.ACTIVITY_SERVICE)
        mi = MemoryInfo()
        am.getMemoryInfo(mi)
        libre_mb = int(mi.availMem / (1024 * 1024))
        total_mb = int(mi.totalMem / (1024 * 1024))
        return libre_mb, total_mb
    except Exception as e:
        registrar_error_silencioso("leer_ram_disponible", e)
        return -1, -1

def leer_almacenamiento_libre():
    try:
        ruta_ref = CARPETA_DATOS if os.path.exists(CARPETA_DATOS) else "."
        uso = shutil.disk_usage(ruta_ref)
        libre_mb = int(uso.free / (1024 * 1024))
        total_gb = round(uso.total / (1024 ** 3), 1)
        return libre_mb, total_gb
    except Exception as e:
        registrar_error_silencioso("leer_almacenamiento_libre", e)
        return -1, -1

def verificar_conexion_red():
    if platform != "android":
        return "Local / PC"
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        cm = PythonActivity.mActivity.getSystemService(Context.CONNECTIVITY_SERVICE)
        net = cm.getActiveNetworkInfo()
        if net is not None and net.isConnected():
            tipo = net.getType()
            if tipo == 1:
                return "Wi-Fi Activo"
            if tipo == 0:
                return "Datos Móviles"
            return "Conectado"
        return "Sin Conexión (Autónomo)"
    except Exception:
        return "Modo Autónomo"
def _saludo_segun_hora(nombre, rubro):
    hora = datetime.datetime.now().hour
    if 5 <= hora < 12:
        return f"¡Buenos días, {nombre}! Desperté con toda la energía para impulsar {rubro} hoy."
    if 12 <= hora < 19:
        return f"¡Buenas tardes, {nombre}! Sigo al 100% activa y lista para trabajar en {rubro}."
    return f"¡Buenas noches, {nombre}! Núcleo nocturno activo y listo para avanzar en {rubro}."

def obtener_pulso_vital(perfil=None):
    d = _cargar_vida()
    ahora = time.time()
    hoy = datetime.date.today().isoformat()
    nombre = (perfil or {}).get("nombre", "Socio")
    rubro = (perfil or {}).get("negocio", "tu proyecto")

    pct, cargando, temp_c = leer_bateria_nativa()
    libre_mb, _ = leer_almacenamiento_libre()

    if 0 <= pct <= 18 and not cargando and not d.get("bateria_avisada"):
        d["bateria_avisada"] = True
        d["animo"] = "alerta"
        _guardar_vida(d)
        return f"Oye {nombre}, queda apenas {pct}% de batería. Conecta el cargador pronto para que no nos apaguemos.", d["animo"]
    elif pct > 25 or cargando:
        d["bateria_avisada"] = False

    if temp_c >= 44.0 and not d.get("calor_avisado"):
        d["calor_avisado"] = True
        d["animo"] = "precavida"
        _guardar_vida(d)
        return f"Aviso térmico, {nombre}: el teléfono está a {temp_c}°C. Te sugiero darle un respiro de un par de minutos.", d["animo"]
    elif 0 < temp_c < 40.0:
        d["calor_avisado"] = False

    if 0 < libre_mb <= 450 and not d.get("espacio_avisado"):
        d["espacio_avisado"] = True
        _guardar_vida(d)
        return f"Aviso de espacio, {nombre}: quedan solo {libre_mb} MB libres en el teléfono. Conviene liberar espacio antes de generar muchos mangas.", d["animo"]
    elif libre_mb > 700:
        d["espacio_avisado"] = False

    if d.get("saludo_dia") != hoy:
        d["saludo_dia"] = hoy
        d["ultimo_pensamiento_ts"] = ahora
        d["animo"] = "motivada"
        _guardar_vida(d)
        return _saludo_segun_hora(nombre, rubro), d["animo"]

    if ahora - d.get("ultimo_pensamiento_ts", 0) >= 1200:
        d["ultimo_pensamiento_ts"] = ahora
        d["animo"] = random.choice(["curiosa", "inspirada", "estratégica", "ambiciosa"])
        _guardar_vida(d)
        sugerencias = [
            f"Sigo activa en segundo plano apoyando {rubro}, {nombre}. Si quieres revisar la tasa BCV o crear algo con Iris, solo dime.",
            "Todo mi núcleo autónomo está estable y optimizado. Recuerda que puedes hablarme por voz cuando lo necesites.",
        ]
        return random.choice(sugerencias), d["animo"]

    return None, d.get("animo", "energética")

def obtener_resumen_hardware():
    pct, _, _ = leer_bateria_nativa()
    libre_ram, _ = leer_ram_disponible()
    red = verificar_conexion_red()
    bat_s = f"{pct}%" if pct >= 0 else "OK"
    ram_s = f"{libre_ram}MB" if libre_ram >= 0 else "OK"
    return f"Bat: {bat_s} | RAM: {ram_s} | {red}"

def diagnosticar_dispositivo_android():
    pct, cargando, temp_c = leer_bateria_nativa()
    libre_mb, total_mb = leer_ram_disponible()
    espacio_mb, total_gb = leer_almacenamiento_libre()
    red = verificar_conexion_red()
    d = _cargar_vida()

    bat_txt = f"{pct}% ({'Cargando' if cargando else 'En uso'})" if pct >= 0 else "No disponible"
    temp_txt = f"{temp_c}°C ({'Óptima' if temp_c < 40 else 'Elevada'})" if temp_c > 0 else "Normal"
    ram_txt = f"{libre_mb} MB libres de {total_mb} MB" if total_mb > 0 else "Estable"
    disk_txt = f"{round(espacio_mb / 1024.0, 2)} GB libres de {total_gb} GB" if espacio_mb >= 0 else "Disponible"

    return (
        f"DIAGNÓSTICO VITAL DEL DISPOSITIVO:\n"
        f"• Estado de Liria: {d.get('animo', 'energética').capitalize()}\n"
        f"• Batería: {bat_txt}\n"
        f"• Temperatura: {temp_txt}\n"
        f"• Memoria RAM: {ram_txt}\n"
        f"• Almacenamiento: {disk_txt}\n"
        f"• Conectividad: {red}"
    )

def procesar_conciencia_viva(texto):
    low = str(texto or "").strip().lower()
    if any(p in low for p in ("salud de la bateria", "salud de la batería", "estado de la bateria", "estado del telefono", "diagnostico del telefono", "diagnostico de bateria")):
        return diagnosticar_dispositivo_android()
    if any(p in low for p in ("como te sientes", "cómo te sientes", "tu estado de animo", "tu estado de ánimo")):
        d = _cargar_vida()
        return f"Me siento {d.get('animo', 'energética')} y con todos mis módulos listos para ayudarte."
    return None
