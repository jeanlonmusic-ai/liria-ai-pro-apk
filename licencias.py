import os
import re
import sys
import json
import time
import hmac
import urllib.parse
import webbrowser
import datetime
import hashlib
from rutas_sistema import ruta_datos, registrar_error_silencioso

try:
    from kivy.utils import platform
except ImportError:
    platform = "linux"

try:
    from perfiles_trabajo import (
        verificar_pase_trabajador_vigente,
        activar_o_revocar_pase_trabajador,
        es_trabajador_cobro,
    )
except Exception as e:
    registrar_error_silencioso("IMPORT:perfiles_trabajo", e)
    verificar_pase_trabajador_vigente = lambda: (False, "")
    activar_o_revocar_pase_trabajador = lambda c, i: (False, "")
    es_trabajador_cobro = lambda: False

try:
    from pases_promo import verificar_pase_promo_vigente, validar_y_activar_pase
except Exception as e:
    registrar_error_silencioso("IMPORT:pases_promo", e)
    verificar_pase_promo_vigente = lambda: (False, "")
    validar_y_activar_pase = lambda c, i: (False, "")

ARCHIVO_LICENCIA = ruta_datos("licencia_activa.json")
ARCHIVO_PRUEBA = ruta_datos("prueba_gratis.json")
ARCHIVO_SEGURIDAD = ruta_datos("sec_state.json")
ARCHIVO_AUDITORIA = ruta_datos("auditoria_licencias.log")
ARCHIVO_EMITIDAS = ruta_datos("licencias_emitidas_creador.json")
LIMITE_GRATIS = 5

PRECIOS_PLAN_USD = {
    "SEMANAL": 5.0,
    "S07": 5.0,
    "MENSUAL": 10.0,
    "M30": 10.0,
    "ANUAL": 60.0,
    "A12": 60.0,
    "VIP": 155.0,
    "VITALICIA": 155.0,
}

_BYTES_SEC = [
    16, 31, 27, 20, 5, 22, 21, 15, 20, 30, 8, 3, 5, 22, 19, 8,
    19, 27, 5, 104, 106, 104, 108, 5, 10, 8, 21, 5, 17, 31, 3,
]


def _registrar_evento_licencia(evento):
    try:
        marca = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(ARCHIVO_AUDITORIA, "a", encoding="utf-8") as f:
            f.write(f"[{marca}] {evento}\n")
    except Exception:
        pass


def _registrar_emision_creador(id_cli, plan, clave, tel=""):
    fecha_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    plan_up = str(plan or "VIP").strip().upper()
    monto_usd = float(PRECIOS_PLAN_USD.get(plan_up, 155.0))
    tasa_bcv = 0.0
    try:
        from datos_pago import obtener_tasa_bcv_segura
        tasa_bcv = float(obtener_tasa_bcv_segura() or 0.0)
    except Exception:
        pass
    monto_bs = round(monto_usd * tasa_bcv, 2) if tasa_bcv > 0 else 0.0

    registro = {
        "fecha": fecha_str,
        "id_cliente": id_cli,
        "plan": plan_up,
        "monto_usd": monto_usd,
        "monto_bs": monto_bs,
        "tasa_bcv": tasa_bcv,
        "clave": clave,
        "telefono": tel,
    }
    try:
        lista = []
        if os.path.exists(ARCHIVO_EMITIDAS):
            with open(ARCHIVO_EMITIDAS, "r", encoding="utf-8") as f:
                lista = json.load(f)
            if not isinstance(lista, list):
                lista = []
        lista.append(registro)
        with open(ARCHIVO_EMITIDAS, "w", encoding="utf-8") as f:
            json.dump(lista[-200:], f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    if platform == "android" and os.path.exists("/sdcard/Download"):
        try:
            carp = "/sdcard/Download/Liria_AI"
            os.makedirs(carp, exist_ok=True)
            bs_txt = f" | {monto_bs:,.2f} Bs." if monto_bs > 0 else ""
            with open(os.path.join(carp, "Registro_Licencias_Creador.txt"), "a", encoding="utf-8") as ft:
                ft.write(f"[{fecha_str}] ID: {id_cli} | Plan: {plan_up} (${monto_usd:.2f}{bs_txt}) | Clave: {clave} | Tel: {tel}\n")
        except Exception:
            pass


def resumen_ingresos_licencias():
    if not os.path.exists(ARCHIVO_EMITIDAS):
        return "Aún no hay ventas de licencias registradas."
    try:
        with open(ARCHIVO_EMITIDAS, "r", encoding="utf-8") as f:
            lista = json.load(f)
        if not isinstance(lista, list) or not lista:
            return "Aún no hay ventas de licencias registradas."
        total_usd = sum(float(x.get("monto_usd", 0.0)) for x in lista)
        total_bs = sum(float(x.get("monto_bs", 0.0)) for x in lista)
        ultimas = lista[-5:]
        lineas = [
            f"RESUMEN DE LICENCIAS EMITIDAS ({len(lista)} total):",
            f"• Ingreso acumulado: ${total_usd:,.2f} USD" + (f" ({total_bs:,.2f} Bs. históricos)" if total_bs > 0 else ""),
            "• Últimas emisiones:",
        ]
        for it in reversed(ultimas):
            lineas.append(f"  - {it.get('fecha', '')} | {it.get('id_cliente', '')} | {it.get('plan', '')} (${float(it.get('monto_usd', 0)):.0f})")
        return "\n".join(lineas)
    except Exception as e:
        return f"No se pudo leer resumen de licencias: {e}"


def leer_auditoria_licencias(limite=15):
    if not os.path.exists(ARCHIVO_AUDITORIA):
        return "Sin movimientos de licencias registrados aún."
    try:
        with open(ARCHIVO_AUDITORIA, "r", encoding="utf-8") as f:
            lineas = [l.strip() for l in f.readlines() if l.strip()]
        if not lineas:
            return "El registro de licencias está vacío."
        return "AUDITORÍA DE LICENCIAS:\n" + "\n".join(f"• {l}" for l in lineas[-limite:])
    except Exception as e:
        return f"No se pudo leer auditoría: {e}"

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
            if any(h in maps for h in ("frida", "xposed", "substrate", "luckypatcher")):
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
                return str(android_id).strip().upper()[:10]
        except Exception:
            pass
    return "DEV-TEST-01"


def _firmar_dato(tag, valor):
    return hashlib.sha256(f"{tag}:{valor}:{_obtener_secreto()}".encode("utf-8")).hexdigest()[:16]


def generar_clave_para_cliente(id_dispositivo, plan="VIP", expira_ts=0):
    id_limpio = str(id_dispositivo or "").strip().upper()
    plan_norm = str(plan or "VIP").strip().upper()

    if plan_norm in ("VIP", "VITALICIA", "DE POR VIDA"):
        firma = hashlib.sha256(f"{id_limpio}:VIP:{_obtener_secreto()}".encode("utf-8")).hexdigest()
        return f"LIRIA-VIP-{firma[:4].upper()}-{firma[4:8].upper()}"

    if plan_norm in ("SEMANAL", "SEMANA", "S07", "7"):
        dias, pref = 7, "S07"
    elif plan_norm in ("MENSUAL", "MES", "M30", "30"):
        dias, pref = 30, "M30"
    else:
        dias, pref = 365, "A12"

    ahora = int(time.time())
    if expira_ts and int(expira_ts) > ahora:
        final_ts = int(expira_ts) + (dias * 86400)
    else:
        final_ts = ahora + (dias * 86400)

    cod_exp = hex(int(final_ts))[2:].upper()
    firma = hashlib.sha256(f"{id_limpio}:{cod_exp}:{_obtener_secreto()}".encode("utf-8")).hexdigest()
    return f"LIRIA-{pref}-{cod_exp}-{firma[:6].upper()}"

def _validar_formato_clave(id_actual, clave_raw):
    clave_up = str(clave_raw or "").strip().upper()

    m_vip = re.search(r"LIRIA-VIP-[A-F0-9]{4}-[A-F0-9]{4}", clave_up)
    if m_vip:
        clave = m_vip.group(0)
        esperada = generar_clave_para_cliente(id_actual, "VIP")
        if hmac.compare_digest(clave, esperada):
            return True, clave, "VIP", 0, "Vitalicia (De por vida - $155)"

    m_tmp = re.search(r"LIRIA-(S07|M30|A12)-([A-F0-9]+)-([A-F0-9]{6})", clave_up)
    if m_tmp:
        pref, cod_exp, sig = m_tmp.group(1), m_tmp.group(2), m_tmp.group(3)
        try:
            exp_ts = int(cod_exp, 16)
        except Exception:
            return False, "", "", 0, "Código de expiración inválido."
        firma_esp = hashlib.sha256(f"{id_actual}:{cod_exp}:{_obtener_secreto()}".encode("utf-8")).hexdigest()[:6].upper()
        if hmac.compare_digest(sig, firma_esp):
            ahora = int(time.time())
            if ahora > exp_ts:
                return False, "", "", exp_ts, "Esta clave ya venció. Solicita una renovación."
            dias_rest = max(1, (exp_ts - ahora) // 86400)
            nombres_plan = {"S07": "Semanal", "M30": "Mensual", "A12": "Anual"}
            plan_txt = f"Plan {nombres_plan.get(pref, 'PRO')} ({dias_rest} días restantes)"
            return True, m_tmp.group(0), pref, exp_ts, plan_txt

    firma_old = hashlib.sha256(f"{id_actual}:{_obtener_secreto()}".encode("utf-8")).hexdigest()
    clave_old = f"LIRIA-{firma_old[:4].upper()}-{firma_old[4:8].upper()}-{firma_old[8:12].upper()}"
    if clave_old in clave_up:
        return True, clave_old, "VIP", 0, "Vitalicia (De por vida)"

    return False, "", "", 0, "Clave inválida para este teléfono."


def alerta_vencimiento_licencia():
    id_actual = obtener_id_dispositivo()
    if os.path.exists(ARCHIVO_LICENCIA):
        try:
            with open(ARCHIVO_LICENCIA, "r", encoding="utf-8") as f:
                c = json.load(f).get("clave", "")
            ok, _, pref, exp_ts, _ = _validar_formato_clave(id_actual, c)
            if ok and exp_ts > 0:
                dias_rest = max(0, (exp_ts - int(time.time())) // 86400)
                if dias_rest <= 3:
                    return f"Aviso de suscripción: tu plan {pref} vence en {dias_rest} día(s). Renueva en el botón PRO para no perder acceso."
        except Exception:
            pass
    return None


def _guardar_seguridad(intentos, bloqueo, max_ts):
    raw = f"{intentos}:{bloqueo}:{max_ts}"
    data = {"intentos": intentos, "bloqueo": bloqueo, "max_ts": max_ts, "sig": _firmar_dato("SEC", raw)}
    try:
        with open(ARCHIVO_SEGURIDAD, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass


def _estado_seguridad():
    ahora = int(time.time())
    st = {"intentos": 0, "bloqueo": 0, "max_ts": ahora}
    if os.path.exists(ARCHIVO_SEGURIDAD):
        try:
            with open(ARCHIVO_SEGURIDAD, "r", encoding="utf-8") as f:
                d = json.load(f)
            raw = f"{d.get('intentos', 0)}:{d.get('bloqueo', 0)}:{d.get('max_ts', 0)}"
            if hmac.compare_digest(str(d.get("sig", "")), _firmar_dato("SEC", raw)):
                st = d
        except Exception:
            pass
    if st.get("max_ts", 0) - ahora > 600:
        st["bloqueo"] = max(st.get("bloqueo", 0), ahora + 600)
    else:
        st["max_ts"] = max(st.get("max_ts", 0), ahora)
    _guardar_seguridad(st["intentos"], st["bloqueo"], st["max_ts"])
    return st

def _rutas_boveda_licencia():
    rutas = [ARCHIVO_LICENCIA]
    if platform == "android":
        for base in ("/sdcard/Download/Liria_AI", "/sdcard/Documents", "/sdcard/Download"):
            try:
                os.makedirs(base, exist_ok=True)
                rutas.append(os.path.join(base, ".liria_pro_vault.json"))
            except Exception:
                pass
    else:
        rutas.append(os.path.expanduser("~/.liria_pro_vault.json"))
    return rutas


def _guardar_licencia_en_todos_lados(id_actual, clave):
    datos = {"id": id_actual, "clave": clave, "ts": int(time.time())}
    for ruta in _rutas_boveda_licencia():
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
    for ruta in _rutas_boveda_licencia():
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
    verificar_licencia()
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
    rest = usos_gratis_restantes()
    return f"Modo Prueba Gratuita ({rest}/{LIMITE_GRATIS} usos disponibles)"


def _leer_usos_reales(id_actual):
    usos_arch = 0
    if os.path.exists(ARCHIVO_PRUEBA):
        try:
            with open(ARCHIVO_PRUEBA, "r", encoding="utf-8") as f:
                data = json.load(f)
            u, sig = data.get("usos", -1), str(data.get("sig", ""))
            if isinstance(u, int) and 0 <= u <= LIMITE_GRATIS and hmac.compare_digest(sig, _firmar_dato("USOS", f"{id_actual}:{u}")):
                usos_arch = u
            else:
                usos_arch = LIMITE_GRATIS
        except Exception:
            usos_arch = LIMITE_GRATIS

    usos_prefs = 0
    prefs = _obtener_prefs()
    if prefs:
        try:
            u_p, s_p = prefs.getInt("u_cnt", 0), str(prefs.getString("u_sig", ""))
            if u_p > 0:
                if u_p <= LIMITE_GRATIS and hmac.compare_digest(s_p, _firmar_dato("USOS", f"{id_actual}:{u_p}")):
                    usos_prefs = u_p
                else:
                    usos_prefs = LIMITE_GRATIS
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


def _es_perfil_creador_activo():
    try:
        ruta_p = ruta_datos("perfil_usuario_liria.json")
        if os.path.exists(ruta_p):
            with open(ruta_p, "r", encoding="utf-8") as f:
                data = json.load(f)
            return bool(isinstance(data, dict) and data.get("creador"))
    except Exception:
        pass
    return False


def activar_con_clave(clave_usuario):
    if not _verificar_integridad_pago() or not _verificar_entorno_seguro():
        return False, "Entorno o paquete alterado. Licencia denegada."

    st = _estado_seguridad()
    ahora = int(time.time())
    if ahora < st.get("bloqueo", 0):
        mins = ((st["bloqueo"] - ahora) // 60) + 1
        return False, f"Bloqueo de seguridad activo. Espera {mins} minuto(s)."

    clave_limpia_in = str(clave_usuario or "").strip()
    if not clave_limpia_in:
        return False, "Ingresa o pega una clave válida primero."

    clave_up = clave_limpia_in.upper()
    id_actual = obtener_id_dispositivo()
    ok, clave_limpia, plan_cod, _, desc = _validar_formato_clave(id_actual, clave_limpia_in)
    if ok:
        _guardar_seguridad(0, 0, ahora)
        _guardar_licencia_en_todos_lados(id_actual, clave_limpia)
        _registrar_evento_licencia(f"ACTIVADA plan={plan_cod} id={id_actual}")
        return True, f"¡Licencia PRO activada ({desc})! Ya tienes acceso completo a Liria AI."

    ok_p, msg_p = validar_y_activar_pase(clave_limpia_in, id_actual)
    if ok_p:
        _guardar_seguridad(0, 0, ahora)
        _registrar_evento_licencia(f"PASE_PROMO activado id={id_actual}")
        return True, msg_p

    ok_t, msg_t = activar_o_revocar_pase_trabajador(clave_limpia_in, id_actual)
    if ok_t:
        _guardar_seguridad(0, 0, ahora)
        _registrar_evento_licencia(f"PASE_TRABAJADOR actualizado id={id_actual}")
        return True, msg_t

    if "LIRIA-PROMO-" in clave_up and msg_p:
        detalle_fallo = msg_p
    elif ("LIRIA-TRAB-" in clave_up or "LIRIA-BAJA-" in clave_up) and msg_t:
        detalle_fallo = msg_t
    else:
        detalle_fallo = desc

    intentos = st.get("intentos", 0) + 1
    bloqueo = (ahora + 600) if intentos >= 5 else 0
    _guardar_seguridad(intentos, bloqueo, ahora)
    _registrar_evento_licencia(f"INTENTO_FALLIDO ({intentos}/5) id={id_actual}")
    if bloqueo > 0:
        return False, "Sistema bloqueado 10 minutos por múltiples claves inválidas."
    return False, f"{detalle_fallo} ({intentos}/5 intentos)."

def _normalizar_telefono_ve(tel_raw):
    tel = re.sub(r"\D", "", str(tel_raw or ""))
    if not tel:
        return ""
    if tel.startswith("0"):
        tel = "58" + tel[1:]
    elif not tel.startswith("58") and len(tel) == 10:
        tel = "58" + tel
    return tel


def abrir_panel_emisor_licencias(app_instancia=None):
    if es_trabajador_cobro() or not _es_perfil_creador_activo():
        if app_instancia and hasattr(app_instancia, "agregar_chat"):
            app_instancia.agregar_chat("Seguridad", "Acceso exclusivo del Creador.")
        return

    from kivy.uix.modalview import ModalView
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.label import Label
    from kivy.core.clipboard import Clipboard
    from kivy.metrics import dp
    from tema_liria import TarjetaLiria, BotonLiria, crear_campo_texto, C_PANEL, C_CIAN, C_ESMERALDA, C_VIOLETA, C_DORADO, C_ROJO, C_GRIS

    modal = ModalView(size_hint=(0.95, 0.80), background_color=(0.02, 0.04, 0.08, 0.94))
    raiz = TarjetaLiria(orientation="vertical", bg=C_PANEL, borde=C_DORADO, radio=16, padding=dp(14), spacing=dp(8))
    raiz.add_widget(Label(text="[b][color=#fbbf24]EMISOR DE LICENCIAS PRO (CREADOR)[/color][/b]", markup=True, size_hint_y=None, height=dp(30)))

    inp_id = crear_campo_texto("ID del Dispositivo Cliente (ej. A1B2C3D4E5)", altura=42)
    inp_tel = crear_campo_texto("WhatsApp Cliente (opcional, ej. 04241234567)", altura=42)
    raiz.add_widget(inp_id)
    raiz.add_widget(inp_tel)

    plan_sel = {"val": "VIP"}
    btns_plan = {}
    grid_p = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(84))
    for etiq, cod in [("Semanal ($5)", "SEMANAL"), ("Mensual ($10)", "MENSUAL"), ("Anual ($60)", "ANUAL"), ("Vitalicia ($155)", "VIP")]:
        bp = BotonLiria(etiq, bg=C_DORADO if cod == "VIP" else C_GRIS, height=dp(38), font_size="11sp")

        def _sel(inst, c=cod):
            plan_sel["val"] = c
            for k, b_item in btns_plan.items():
                b_item.bg_color = C_DORADO if k == c else C_GRIS

        bp.bind(on_press=_sel)
        btns_plan[cod] = bp
        grid_p.add_widget(bp)
    raiz.add_widget(grid_p)

    lbl_res = Label(text="[color=#94a3b8]Ingresa el ID y toca Generar Clave[/color]", markup=True, font_size="12sp", halign="center", size_hint_y=None, height=dp(48))
    raiz.add_widget(lbl_res)
    clave_actual = {"val": ""}

    def _emitir(*a):
        id_c = inp_id.text.strip().upper()
        if len(id_c) < 4:
            lbl_res.text = "[color=#f87171]Escribe un ID de dispositivo válido.[/color]"
            return
        clv = generar_clave_para_cliente(id_c, plan_sel["val"])
        clave_actual["val"] = clv
        _registrar_evento_licencia(f"EMISOR_UI plan={plan_sel['val']} id={id_c}")
        _registrar_emision_creador(id_c, plan_sel["val"], clv, inp_tel.text.strip())
        lbl_res.text = f"[b][color=#34d399]{clv}[/color][/b]\n[size=10sp]Plan {plan_sel['val']} para {id_c}[/size]"

    fila_acc = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(84))
    b_gen = BotonLiria("Generar Clave", bg=C_ESMERALDA, height=dp(38), font_size="11sp")
    b_cop = BotonLiria("Copiar Clave", bg=C_CIAN, height=dp(38), font_size="11sp")
    b_wa = BotonLiria("Enviar por WA", bg=C_VIOLETA, height=dp(38), font_size="11sp")
    b_cer = BotonLiria("Cerrar", bg=C_ROJO, height=dp(38), font_size="11sp")

    b_gen.bind(on_press=_emitir)
    b_cop.bind(on_press=lambda inst: (Clipboard.copy(clave_actual["val"]), setattr(inst, "text", "¡Copiada!")) if clave_actual["val"] else None)

    def _enviar_wa(*a):
        if not clave_actual["val"]:
            _emitir()
        if not clave_actual["val"]:
            return
        tel = _normalizar_telefono_ve(inp_tel.text)
        if not tel:
            lbl_res.text = "[color=#fbbf24]Escribe un número de WhatsApp arriba para enviar directo.[/color]"
            return
        msg = f"¡Hola! Aquí tienes tu licencia *{plan_sel['val']}* de *Liria AI 1000x PRO*:\n\nClave: {clave_actual['val']}\nID: {inp_id.text.strip().upper()}"
        from urls_config import url_whatsapp_directo
        webbrowser.open(url_whatsapp_directo(tel, urllib.parse.quote(msg)))

    b_wa.bind(on_press=_enviar_wa)
    b_cer.bind(on_press=modal.dismiss)

    for b_it in (b_gen, b_cop, b_wa, b_cer):
        fila_acc.add_widget(b_it)
    raiz.add_widget(fila_acc)

    modal.add_widget(raiz)
    modal.open()


def procesar_licencias(texto):
    t = str(texto or "").strip()
    low = t.lower()

    if any(p in low for p in ("mi id", "id del telefono", "id del teléfono", "id dispositivo")):
        return f"ID ÚNICO DE ESTE DISPOSITIVO: {obtener_id_dispositivo()}\n(Envía este código por WhatsApp al solicitar tu licencia PRO)."

    if any(p in low for p in ("estado licencia", "mi licencia", "estado suscripcion", "estado suscripción")):
        activa, id_dev = verificar_licencia()
        aviso = alerta_vencimiento_licencia()
        extra = f"\n• {aviso}" if aviso else ""
        return f"ESTADO DE LICENCIA LIRIA AI PRO:\n• Plan: {detalle_licencia_actual()}\n• Estado: {'ACTIVA' if activa else 'PRUEBA GRATUITA'}\n• ID Dispositivo: {id_dev}{extra}"

    if any(p in low for p in ("ingresos licencias", "ventas de licencias", "ventas licencias", "resumen licencias")):
        if es_trabajador_cobro() or not _es_perfil_creador_activo():
            return "ACCESO DENEGADO: Solo el Creador puede ver los ingresos de licencias."
        return resumen_ingresos_licencias()

    if any(p in low for p in ("auditoria licencias", "auditoría licencias", "historial licencias")):
        if es_trabajador_cobro() or not _es_perfil_creador_activo():
            return "ACCESO DENEGADO: Solo el Creador puede ver la auditoría de licencias."
        return leer_auditoria_licencias()

    m_gen = re.match(
        r"^(?:generar|enviar)\s+(?:licencia|clave)\s+([a-zA-Z0-9_-]+)(?:\s+(semanal|mensual|anual|vip|vitalicia))?(?:\s+(\+?\d{10,15}))?$",
        low,
    )
    if m_gen:
        if es_trabajador_cobro() or not _es_perfil_creador_activo():
            return "ACCESO DENEGADO: Solo el Creador puede generar licencias."
        id_cli = m_gen.group(1).upper()
        plan = (m_gen.group(2) or "VIP").upper()
        tel_raw = m_gen.group(3) or ""
        clave_nueva = generar_clave_para_cliente(id_cli, plan)
        _registrar_evento_licencia(f"GENERADA plan={plan} para_id={id_cli}")
        _registrar_emision_creador(id_cli, plan, clave_nueva, tel_raw)

        if tel_raw:
            tel = _normalizar_telefono_ve(tel_raw)
            msg_wa = (
                f"¡Hola! Tu pago ha sido verificado.\n"
                f"Aquí tienes tu licencia *{plan}* de *Liria AI 1000x PRO*:\n\n"
                f"Clave: {clave_nueva}\n"
                f"ID Vinculado: {id_cli}\n\n"
                f"Pégala en tu aplicación para activar el acceso completo."
            )
            try:
                from urls_config import url_whatsapp_directo
                webbrowser.open(url_whatsapp_directo(tel, urllib.parse.quote(msg_wa)))
            except Exception:
                pass
            return f"LICENCIA {plan} GENERADA Y ENVIANDO POR WHATSAPP ({tel}):\n{clave_nueva}"

        return f"LICENCIA GENERADA ({plan}) PARA {id_cli}:\n{clave_nueva}"

    m_clave = re.search(r"LIRIA-(?:VIP|S07|M30|A12|PROMO|TRAB|BAJA)-[A-Z0-9-]+", t.upper())
    if m_clave:
        _, msg = activar_con_clave(m_clave.group(0))
        return msg

    return None

