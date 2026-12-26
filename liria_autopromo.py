import os, re, json, random, datetime, urllib.parse, webbrowser

def generar_anuncio_liria(estilo="ventas"):
    tasa_txt = ""
    try:
        from datos_pago import obtener_tasa_bcv_segura
        t = obtener_tasa_bcv_segura()
        if t > 0: tasa_txt = f" (Equivalente a {5*t:,.2f} Bs. a tasa BCV {t:,.2f})"
    except Exception: pass
    return (
        f"¿Cansado de perder cuentas en tu negocio o quedarte sin IA cuando falla el internet?\n"
        f"Conoce LIRIA AI 1000x PRO:\n"
        f"• Caja, Inventario, Fiados y Precios en USD y Bolívares BCV\n"
        f"• Creador de Manga, Portadas y Música\n"
        f"• Licencia Vitalicia por solo $5 USD{tasa_txt}."
    )

def procesar_autopromo(texto):
    low = texto.strip().lower()
    if any(p in low for p in ["promocionate", "promociónate", "hazte publicidad", "vende la app", "anuncio de liria", "post para vender liria"]):
        return "AUTO-PROMOCIÓN LIRIA AI PRO:\n\n" + generar_anuncio_liria()
    return None
