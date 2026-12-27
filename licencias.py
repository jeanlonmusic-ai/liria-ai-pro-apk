from perfiles_trabajo import verificar_pase_trabajador_vigente, activar_o_revocar_pase_trabajador
from pases_promo import verificar_pase_promo_vigente, validar_y_activar_pase
from rutas_sistema import ruta_datos
import hashlib, json, os, sys, time, re

try:
    from kivy.utils import platform
except ImportError:
    platform = "linux"

ARCHIVO_LICENCIA = ruta_datos("licencia_activa.json")
ARCHIVO_PRUEBA = ruta_datos("prueba_gratis.json")
ARCHIVO_SEGURIDAD = ruta_datos("sec_state.json")
LIMITE_GRATIS = 5
_BYTES_SEC = [16, 31, 27, 20, 5, 22, 21, 15, 20, 30, 8, 3, 5, 22, 19, 8, 19, 27, 5, 104, 106, 104, 108, 5, 10, 8, 21, 5, 17, 31, 3]

def _obtener_secreto():
    return bytes([b ^ 0x5A for b in _BYTES_SEC]).decode("utf-8")

def _verificar_integridad_pago():
    try:
        import datos_pago
        ced = str(datos_pago.PAGO_DATA.get("cedula", "")).strip()
        wa = str(datos_pago.PAGO_DATA.get("wa_num", "")).strip()
        return ced == "31636471" and wa == "584241447501"
    except Exception:
        return False

def _verificar_entorno_seguro():
    if sys.gettrace() is not None:
        return False
    if platform == "android":
        try:
            with open("/proc/self/maps", "r", errors="ignore") as f:
                maps = f.read().lower()
            if any(h in maps for h in ["frida", "xposed", "substrate", "luckypatcher"]):
                return False
        except Exception:
            pass
    return True

def _obtener_prefs():
    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Context = autoclass("android.content.Context")
            return PythonActivity.mActivity.getSharedPreferences("liria_sec_vault", Context.MODE_PRIVATE)
        except Exception:
            pass
    return None

def obtener_id_dispositivo():
    if platform == "android":
        try:
            from jnius import autoclass
            Secure = autoclass("android.provider.Settings$Secure")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            android_id = Secure.getString(PythonActivity.mActivity.getContentResolver(), Secure.ANDROID_ID)
            if android_id:
                return android_id.upper()[:10]
        except Exception:
            pass
    return "DEV-TEST-01"

def _firmar_dato(tag, valor):
    return hashlib.sha256(f"{tag}:{valor}:{_obtener_secreto()}".encode()).hexdigest()[:16]

def generar_clave_para_cliente(id_dispositivo, plan="VIP", expira_ts=0):
    id_limpio = id_dispositivo.strip().upper()
    plan = plan.strip().upper()
    if plan in ("VIP", "VITALICIA", "DE POR VIDA"):
        firma = hashlib.sha256(f"{id_limpio}:VIP:{_obtener_secreto()}".encode()).hexdigest()
        return f"LIRIA-VIP-{firma[:4].upper()}-{firma[4:8].upper()}"

    if plan in ("SEMANAL", "SEMANA", "S07", "7"):
        dias, pref = 7, "S07"
    elif plan in ("MENSUAL", "MES", "M30", "30"):
        dias, pref = 30, "M30"
    else:
        dias, pref = 365, "A12"

    if not expira_ts:
        expira_ts = int(time.time()) + (dias * 86400)
    cod_exp = hex(int(expira_ts))[2:].upper()
    firma = hashlib.sha256(f"{id_limpio}:{cod_exp}:{_obtener_secreto()}".encode()).hexdigest()
    return f"LIRIA-{pref}-{cod_exp}-{firma[:6].upper()}"

def _validar_formato_clave(id_actual, clave_raw):
    m_vip = re.search(r"LIRIA-VIP-[A-F0-9]{4}-[A-F0-9]{4}", clave_raw.upper())
    if m_vip:
        clave = m_vip.group(0)
        if clave == generar_clave_para_cliente(id_actual, "VIP"):
            return True, clave, "VIP", 0, "Vitalicia (De por vida - $155)"

    m_tmp = re.search(r"LIRIA-(S07|M30|A12)-([A-F0-9]+)-([A-F0-9]{6})", clave_raw.upper())
    if m_tmp:
        pref, cod_exp, sig = m_tmp.group(1), m_tmp.group(2), m_tmp.group(3)
        try:
            exp_ts = int(cod_exp, 16)
        except Exception:
            return False, "", "", 0, "Código de expiración inválido."
        firma_esp = hashlib.sha256(f"{id_actual}:{cod_exp}:{_obtener_secreto()}".encode()).hexdigest()[:6].upper()
        if sig == firma_esp:
            ahora = int(time.time())
            if ahora > exp_ts:
                return False, "", "", exp_ts, "Esta clave ya venció. Solicita una renovación."
            dias_rest = max(1, (exp_ts - ahora) // 86400)
            nombres_plan = {"S07": "Semanal", "M30": "Mensual", "A12": "Anual"}
            plan_txt = f"Plan {nombres_plan.get(pref, 'PRO')} ({dias_rest} días restantes)"
            return True, m_tmp.group(0), pref, exp_ts, plan_txt

    firma_old = hashlib.sha256(f"{id_actual}:{_obtener_secreto()}".encode()).hexdigest()
    clave_old = f"LIRIA-{firma_old[:4].upper()}-{firma_old[4:8].upper()}-{firma_old[8:12].upper()}"
    if clave_old in clave_raw.upper():
        return True, clave_old, "VIP", 0, "Vitalicia (De por vida)"

    return False, "", "", 0, "Clave inválida para este teléfono."
def _estado_seguridad():
    ahora = int(time.time())
    st = {"intentos": 0, "bloqueo": 0, "max_ts": ahora}
    if os.path.exists(ARCHIVO_SEGURIDAD):
        try:
            with open(ARCHIVO_SEGURIDAD, "r", encoding="utf-8") as f:
                d = json.load(f)
            raw = f"{d.get('intentos',0)}:{d.get('bloqueo',0)}:{d.get('max_ts',0)}"
            if d.get("sig") == _firmar_dato("SEC", raw):
                st = d
        except Exception:
            pass
    if st.get("max_ts", 0) - ahora > 600:
        st["bloqueo"] = max(st.get("bloqueo", 0), ahora + 600)
    else:
        st["max_ts"] = max(st.get("max_ts", 0), ahora)
    _guardar_seguridad(st["intentos"], st["bloqueo"], st["max_ts"])
    return st

def _guardar_seguridad(intentos, bloqueo, max_ts):
    raw = f"{intentos}:{bloqueo}:{max_ts}"
    data = {"intentos": intentos, "bloqueo": bloqueo, "max_ts": max_ts, "sig": _firmar_dato("SEC", raw)}
    try:
        with open(ARCHIVO_SEGURIDAD, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass

def _ruta_oculta_sd():
    if platform == "android":
        for base in ["/sdcard/Documents", "/sdcard/Download"]:
            try:
                os.makedirs(base, exist_ok=True)
                return os.path.join(base, ".liria_pro_vault.json")
            except Exception:
                pass
    return os.path.expanduser("~/.liria_pro_vault.json")

def _guardar_licencia_en_todos_lados(id_actual, clave):
    datos = {"id": id_actual, "clave": clave}
    for ruta in [ARCHIVO_LICENCIA, _ruta_oculta_sd()]:
        try:
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(datos, f)
        except Exception:
            pass
    prefs = _obtener_prefs()
    if prefs:
        try:
            ed = prefs.edit()
            ed.putString("pro_key", clave)
            ed.apply()
        except Exception:
            pass

def verificar_licencia():
    if not _verificar_integridad_pago() or not _verificar_entorno_seguro():
        return False, "ERR-SEC-APK"
    st = _estado_seguridad()
    if int(time.time()) < st.get("bloqueo", 0):
        return False, "RELOJ-ALTERADO"
    id_actual = obtener_id_dispositivo()
    candidatas = []
    for ruta in [ARCHIVO_LICENCIA, _ruta_oculta_sd()]:
        if os.path.exists(ruta):
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    candidatas.append(json.load(f).get("clave", ""))
            except Exception:
                pass
    prefs = _obtener_prefs()
    if prefs:
        try:
            candidatas.append(prefs.getString("pro_key", ""))
        except Exception:
            pass
    for c in candidatas:
        if c:
            ok, clave_limpia, _, _, _ = _validar_formato_clave(id_actual, c)
            if ok:
                _guardar_licencia_en_todos_lados(id_actual, clave_limpia)
                return True, id_actual
    ok_p, _ = verificar_pase_promo_vigente()
    if ok_p:
        return True, id_actual
    ok_t, _ = verificar_pase_trabajador_vigente()
    if ok_t:
        return True, id_actual
    return False, id_actual

def detalle_licencia_actual():
    id_actual = obtener_id_dispositivo()
    if os.path.exists(ARCHIVO_LICENCIA):
        try:
            with open(ARCHIVO_LICENCIA, "r", encoding="utf-8") as f:
                c = json.load(f).get("clave", "")
            ok, _, _, _, desc = _validar_formato_clave(id_actual, c)
            if ok:
                return desc
        except Exception:
            pass
    ok_p, msg_p = verificar_pase_promo_vigente()
    if ok_p:
        return msg_p
    ok_t, msg_t = verificar_pase_trabajador_vigente()
    if ok_t:
        return msg_t
    return "Modo Prueba Gratuita"

def _leer_usos_reales(id_actual):
    usos_arch = 0
    if os.path.exists(ARCHIVO_PRUEBA):
        try:
            with open(ARCHIVO_PRUEBA, "r", encoding="utf-8") as f:
                data = json.load(f)
            u, sig = data.get("usos", -1), data.get("sig", "")
            usos_arch = u if (isinstance(u, int) and 0 <= u <= LIMITE_GRATIS and sig == _firmar_dato("USOS", f"{id_actual}:{u}")) else LIMITE_GRATIS
        except Exception:
            usos_arch = LIMITE_GRATIS
    usos_prefs = 0
    prefs = _obtener_prefs()
    if prefs:
        try:
            u_p, s_p = prefs.getInt("u_cnt", 0), prefs.getString("u_sig", "")
            if u_p > 0:
                usos_prefs = u_p if (s_p == _firmar_dato("USOS", f"{id_actual}:{u_p}") and u_p <= LIMITE_GRATIS) else LIMITE_GRATIS
        except Exception:
            pass
    return max(usos_arch, usos_prefs)

def registrar_uso_gratis():
    id_actual = obtener_id_dispositivo()
    usos = min(LIMITE_GRATIS, _leer_usos_reales(id_actual) + 1)
    sig = _firmar_dato("USOS", f"{id_actual}:{usos}")
    try:
        with open(ARCHIVO_PRUEBA, "w", encoding="utf-8") as f:
            json.dump({"usos": usos, "sig": sig}, f)
    except Exception:
        pass
    prefs = _obtener_prefs()
    if prefs:
        try:
            ed = prefs.edit()
            ed.putInt("u_cnt", usos)
            ed.putString("u_sig", sig)
            ed.apply()
        except Exception:
            pass
    return max(0, LIMITE_GRATIS - usos)

def usos_gratis_restantes():
    if not _verificar_integridad_pago() or not _verificar_entorno_seguro():
        return 0
    return max(0, LIMITE_GRATIS - _leer_usos_reales(obtener_id_dispositivo()))

def activar_con_clave(clave_usuario):
    if not _verificar_integridad_pago() or not _verificar_entorno_seguro():
        return False, "Entorno o paquete alterado. Licencia denegada."
    st = _estado_seguridad()
    ahora = int(time.time())
    if ahora < st.get("bloqueo", 0):
        mins = ((st["bloqueo"] - ahora) // 60) + 1
        return False, f"Bloqueo de seguridad activo. Espera {mins} minuto(s)."
    id_actual = obtener_id_dispositivo()
    ok, clave_limpia, _, _, desc = _validar_formato_clave(id_actual, clave_usuario)
    if ok:
        _guardar_seguridad(0, 0, ahora)
        _guardar_licencia_en_todos_lados(id_actual, clave_limpia)
        return True, f"¡Licencia PRO activada ({desc})! Ya tienes acceso completo a Liria AI."
    ok_p, msg_p = validar_y_activar_pase(clave_usuario, id_actual)
    if ok_p:
        _guardar_seguridad(0, 0, ahora)
        return True, msg_p
    ok_t, msg_t = activar_o_revocar_pase_trabajador(clave_usuario, id_actual)
    if ok_t:
        _guardar_seguridad(0, 0, ahora)
        return True, msg_t
    intentos = st.get("intentos", 0) + 1
    bloqueo = (ahora + 600) if intentos >= 5 else 0
    _guardar_seguridad(intentos, bloqueo, ahora)
    if bloqueo > 0:
        return False, "Sistema bloqueado 10 minutos por múltiples claves inválidas."
    return False, f"{desc} ({intentos}/5 intentos)."

