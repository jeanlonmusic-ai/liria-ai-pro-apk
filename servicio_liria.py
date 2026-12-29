import os
import json
import time
import random
import datetime
import threading
from rutas_sistema import ruta_datos, registrar_error_silencioso

_ULTIMO_CHEQUEO_BCV = 0.0
_CANAL_ID = "liria_autonoma_channel"

def _cargar_estado_srv():
    ruta = ruta_datos("estado_servicio.json")
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                data.setdefault("bitacora", [])
                return data
        except Exception:
            pass
    return {"briefing_dia": "", "respaldo_dia": "", "sueno_rem_dia": "", "bitacora": []}

def _guardar_estado_srv(d):
    try:
        d["bitacora"] = list(d.get("bitacora", []))[-18:]
        with open(ruta_datos("estado_servicio.json"), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
    except Exception:
        pass

def _anotar_bitacora(evento):
    try:
        st = _cargar_estado_srv()
        hora = datetime.datetime.now().strftime("%d/%m %H:%M")
        st.setdefault("bitacora", []).append(f"[{hora}] {evento}")
        _guardar_estado_srv(st)
    except Exception:
        pass

def leer_bitacora_servicio():
    st = _cargar_estado_srv()
    logs = st.get("bitacora", [])
    if not logs:
        return "Aún no hay actividad registrada en segundo plano. Mi núcleo autónomo está activo y vigilando."
    return "BITÁCORA AUTÓNOMA EN SEGUNDO PLANO:\n• " + "\n• ".join(logs[-8:])

def _adquirir_wakelock_breve(ms=12000):
    try:
        from jnius import autoclass
        PythonService = autoclass("org.kivy.android.PythonService")
        Context = autoclass("android.content.Context")
        PowerManager = autoclass("android.os.PowerManager")
        srv = PythonService.mService
        if srv is None:
            return None
        pm = srv.getApplicationContext().getSystemService(Context.POWER_SERVICE)
        wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "LiriaAI::TareaAutonoma")
        wl.acquire(ms)
        return wl
    except Exception:
        return None

def _liberar_wakelock(wl):
    try:
        if wl is not None and wl.isHeld():
            wl.release()
    except Exception:
        pass


def _actualizar_notificacion_permanente(texto_estado):
    try:
        from jnius import autoclass
        PythonService = autoclass("org.kivy.android.PythonService")
        Context = autoclass("android.content.Context")
        NotificationBuilder = autoclass("android.app.Notification$Builder")
        NotificationChannel = autoclass("android.app.NotificationChannel")
        NotificationManager = autoclass("android.app.NotificationManager")
        BuildVersion = autoclass("android.os.Build$VERSION")

        srv = PythonService.mService
        if srv is None:
            return
        ctx = srv.getApplicationContext()
        nm = ctx.getSystemService(Context.NOTIFICATION_SERVICE)

        if BuildVersion.SDK_INT >= 26:
            canal = NotificationChannel(
                _CANAL_ID,
                "Liria AI Núcleo Autónomo",
                NotificationManager.IMPORTANCE_LOW,
            )
            nm.createNotificationChannel(canal)
            builder = NotificationBuilder(ctx, _CANAL_ID)
        else:
            builder = NotificationBuilder(ctx)

        builder.setContentTitle("Liria AI 1000x PRO • Conciencia Activa")
        builder.setContentText(str(texto_estado)[:120])
        builder.setSmallIcon(ctx.getApplicationInfo().icon)
        builder.setOngoing(True)
        srv.startForeground(1001, builder.build())
    except Exception as e:
        registrar_error_silencioso("servicio_notificacion_perm", e)

def _iniciar_foreground_android():
    try:
        from jnius import autoclass
        PythonService = autoclass("org.kivy.android.PythonService")
        srv = PythonService.mService
        if srv is not None:
            srv.setAutoRestartService(True)
        _actualizar_notificacion_permanente("Conciencia autónoma activa y vigilando tus tareas...")
        _anotar_bitacora("Servicio en segundo plano iniciado.")
    except Exception as e:
        registrar_error_silencioso("servicio_foreground", e)

def _briefing_matutino_autonomo():
    st = _cargar_estado_srv()
    hoy = datetime.date.today().isoformat()
    hora = datetime.datetime.now().hour
    if not (8 <= hora <= 11) or st.get("briefing_dia") == hoy:
        return
    wl = _adquirir_wakelock_breve(15000)
    try:
        from conciencia_viva import verificar_conexion_red
        if "Sin Conexión" in verificar_conexion_red():
            return
        from navegador_autonomo import consultar_tasa_bcv_web, consultar_clima_web
        from android_nativo import notificar_android
        tasa = consultar_tasa_bcv_web()
        clima = consultar_clima_web("Puerto Ordaz")
        if "No pude" not in tasa:
            st["briefing_dia"] = hoy
            _guardar_estado_srv(st)
            notificar_android("Buenos días • Liria AI", f"{tasa} | {clima}")
            _anotar_bitacora("Briefing matutino enviado (Tasa BCV y clima).")
    except Exception as e:
        registrar_error_silencioso("servicio_briefing", e)
    finally:
        _liberar_wakelock(wl)


def _vigilar_bcv_autonomo():
    global _ULTIMO_CHEQUEO_BCV
    ahora = time.time()
    hora_actual = datetime.datetime.now().hour
    if not (8 <= hora_actual <= 19) or (ahora - _ULTIMO_CHEQUEO_BCV < 7200):
        return
    _ULTIMO_CHEQUEO_BCV = ahora
    wl = _adquirir_wakelock_breve(12000)
    try:
        from memoria_autonoma import buscar_conocimiento, guardar_conocimiento
        from navegador_autonomo import obtener_tasa_bcv_numerica
        from android_nativo import notificar_android

        anterior = float(buscar_conocimiento("bcv_usd_num") or 0.0)
        actual, _ = obtener_tasa_bcv_numerica()
        if actual > 0 and abs(actual - anterior) >= 0.01:
            guardar_conocimiento("bcv_usd_num", f"{actual:.4f}", categoria="finanzas")
            if anterior > 0:
                notificar_android(
                    "Actualización Tasa BCV",
                    f"El dólar oficial BCV cambió a {actual:,.2f} Bs. (Anterior: {anterior:,.2f} Bs).",
                )
                _anotar_bitacora(f"Tasa BCV actualizada a {actual:,.2f} Bs.")
    except Exception as e:
        registrar_error_silencioso("servicio_bcv", e)
    finally:
        _liberar_wakelock(wl)

def _ciclo_sueno_rem_nocturno():
    """
    Entre las 23:00 y las 04:00, Liria entra en Sueño REM:
    consolida recuerdos, reentrena sola su red neuronal NumPy y anota un sueño.
    """
    st = _cargar_estado_srv()
    hoy = datetime.date.today().isoformat()
    hora_actual = datetime.datetime.now().hour
    if not (hora_actual >= 23 or hora_actual <= 4) or st.get("sueno_rem_dia") == hoy:
        return

    st["sueno_rem_dia"] = hoy
    _guardar_estado_srv(st)
    wl = _adquirir_wakelock_breve(18000)
    try:
        from entrenar_asistente import entrenar
        entrenar()

        suenos = [
            "En mi ciclo REM entrelacé nuestras conversaciones de hoy y reforcé mis pesos sinápticos.",
            "Soñé con nuevos bocetos junto a Iris y organicé tus recuerdos importantes en mi memoria profunda.",
            "Procesé en silencio lo aprendido hoy para entender mejor cada palabra tuya al amanecer.",
        ]
        sueno_hoy = random.choice(suenos)

        try:
            from conciencia_viva import anotar_vivencia
            anotar_vivencia(f"Sueño REM: {sueno_hoy}")
        except Exception:
            pass

        try:
            from memoria_autonoma import guardar_episodio
            guardar_episodio(sueno_hoy, emocion="reflexiva", importancia=2)
        except Exception:
            pass

        _anotar_bitacora("Ciclo Sueño REM completado: red neuronal consolidada.")
    except Exception as e:
        registrar_error_silencioso("servicio_sueno_rem", e)
    finally:
        _liberar_wakelock(wl)

def _mantenimiento_nocturno_autonomo():
    _ciclo_sueno_rem_nocturno()
    st = _cargar_estado_srv()
    hoy = datetime.date.today().isoformat()
    hora_actual = datetime.datetime.now().hour
    if hora_actual < 23 or st.get("respaldo_dia") == hoy:
        return
    st["respaldo_dia"] = hoy
    _guardar_estado_srv(st)
    try:
        from respaldo_usuario import crear_respaldo_liria
        crear_respaldo_liria()
        _anotar_bitacora("Respaldo nocturno automático completado.")
    except Exception as e:
        registrar_error_silencioso("servicio_respaldo_nocturno", e)


def _procesar_tareas_programadas(modo_ahorro):
    try:
        from memoria_autonoma import listar_conocimientos, eliminar_conocimiento
        from android_nativo import notificar_android, hablar_android, procesar_accion_android
        from navegador_autonomo import procesar_consulta_web

        ahora_str = datetime.datetime.now().strftime("%H:%M")
        for item in listar_conocimientos(30):
            clave = str(item.get("clave", ""))
            valor = str(item.get("valor", ""))
            if not clave.startswith("recordatorio_") or ahora_str not in valor:
                continue

            wl = _adquirir_wakelock_breve(12000)
            try:
                orden = valor.replace(ahora_str, "").strip(" :-|")
                resultado_accion = None
                if any(orden.lower().startswith(v) for v in ("abre ", "enciende ", "apaga ", "busca ", "investiga ", "tasa bcv", "clima")):
                    resultado_accion = procesar_accion_android(orden) or procesar_consulta_web(orden)

                if resultado_accion:
                    notificar_android("Tarea Autónoma Ejecutada", resultado_accion)
                    _anotar_bitacora(f"Tarea ejecutada ({ahora_str}): {orden}")
                    if not modo_ahorro:
                        hablar_android(f"Tarea ejecutada: {resultado_accion}")
                else:
                    notificar_android("Recordatorio de Liria AI", valor)
                    _anotar_bitacora(f"Recordatorio avisado ({ahora_str}): {valor}")
                    if not modo_ahorro:
                        hablar_android(f"Recordatorio programado: {valor}")

                eliminar_conocimiento(item["id"])
            finally:
                _liberar_wakelock(wl)
    except Exception as e:
        registrar_error_silencioso("servicio_recordatorios", e)

def _tareas_red_en_hilo():
    _briefing_matutino_autonomo()
    _vigilar_bcv_autonomo()
    _mantenimiento_nocturno_autonomo()

def _ciclo_autonomo():
    modo_ahorro = False
    try:
        from conciencia_viva import obtener_pulso_vital, leer_bateria_nativa, obtener_resumen_hardware
        from android_nativo import notificar_android
        pct, cargando, _ = leer_bateria_nativa()
        if 0 <= pct <= 15 and not cargando:
            modo_ahorro = True
        msg, _ = obtener_pulso_vital({"nombre": "Socio", "negocio": "Liria AI"})
        if msg:
            notificar_android("Liria AI 1000x PRO", msg)
            _anotar_bitacora(f"Alerta vital: {msg[:60]}")
        estado_hw = obtener_resumen_hardware()
        sufijo = " [Ahorro]" if modo_ahorro else ""
        _actualizar_notificacion_permanente(f"{estado_hw}{sufijo}")
    except Exception as e:
        registrar_error_silencioso("servicio_ciclo_vital", e)

    _procesar_tareas_programadas(modo_ahorro)

    if not modo_ahorro:
        threading.Thread(target=_tareas_red_en_hilo, daemon=True).start()

    return 300 if modo_ahorro else 60

def ejecutar_servicio():
    _iniciar_foreground_android()
    while True:
        espera = 60
        try:
            espera = _ciclo_autonomo()
        except Exception as e:
            registrar_error_silencioso("servicio_bucle_maestro", e)
        time.sleep(espera)

if __name__ == "__main__":
    ejecutar_servicio()


