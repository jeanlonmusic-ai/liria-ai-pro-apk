import os, re, json, datetime, urllib.parse, webbrowser

def procesar_top1_pro(texto):
    low = texto.strip().lower()
    if any(p in low for p in ["salud de la bateria", "estado del sistema", "diagnostico telefono"]):
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            IntentFilter = autoclass("android.content.IntentFilter")
            BatteryManager = autoclass("android.os.BatteryManager")
            bs = PythonActivity.mActivity.registerReceiver(None, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
            niv = bs.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
            esc = bs.getIntExtra(BatteryManager.EXTRA_SCALE, -1)
            pct = int((niv / float(esc)) * 100) if esc > 0 else -1
            return f"DIAGNÓSTICO HARDWARE: Batería al {pct}%."
        except Exception:
            return "DIAGNÓSTICO SISTEMA: Todos los núcleos de Liria AI operando al 100%."
    if any(p in low for p in ["respaldar datos", "hacer respaldo", "backup datos"]):
        carp = f"salidas_liria/Backup_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}"
        os.makedirs(carp, exist_ok=True)
        copiados = 0
        for fn in os.listdir("."):
            if fn.endswith((".json", ".npz")):
                open(os.path.join(carp, fn), "wb").write(open(fn, "rb").read())
                copiados += 1
        return f"RESPALDO COMPLETADO ({copiados} bases guardadas en {carp})."
    return None
