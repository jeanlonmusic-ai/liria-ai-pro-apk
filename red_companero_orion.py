import os, re, random, string, shutil

def consultar_red_orion(texto):
    low = texto.lower().strip()
    if any(p in low for p in ["tu creador", "quien te creo", "su creador"]):
        return "[Orion]: Mi creador es Jean Loundry Terán Malavé, desde Puerto Ordaz, Venezuela."
    m_kg = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:kg|kilos)\s*(?:a|en)\s*(?:lb|libras)", low)
    if m_kg:
        v = float(m_kg.group(1).replace(",", "."))
        return f"[Núcleo Orion]: {v:g} kg equivalen a **{v * 2.20462:.2f} libras**."
    if any(p in low for p in ["genera contraseña", "clave segura", "password segura"]):
        chars = string.ascii_letters + string.digits + "!@#$%"
        pwd = "".join(random.choice(chars) for _ in range(14))
        return f"[Núcleo Orion • Seguridad]: **`{pwd}`**"
    if any(p in low for p in ["espacio libre", "almacenamiento", "estado tecnico"]):
        _, _, libre = shutil.disk_usage(".")
        return f"[Núcleo Orion]: **{libre / (1024**3):.2f} GB** libres y **{len(os.listdir('.'))} archivos** activos."
    return None
