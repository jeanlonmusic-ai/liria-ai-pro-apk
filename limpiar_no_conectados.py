import ast
import os
import shutil

# Archivos raíz desde donde empieza el rastreo y archivos críticos que nunca se deben mover
ARCHIVOS_INICIO = ["main.py", "asistente_ia.py", "entrenar_asistente.py", "servicio_liria.py"]
ARCHIVOS_PROTEGIDOS = {
    "main.py", "asistente_ia.py", "entrenar_asistente.py",
    "rutas_sistema.py", "tema_liria.py", "pantalla_acceso.py",
    "android_nativo.py", "permisos_android.py", "servicio_liria.py",
    "memoria_autonoma.py", "navegador_autonomo.py", "estado_vital_liria.py",
    "conciencia_viva.py", "licencias.py", "datos_pago.py", "urls_config.py",
    "pases_promo.py", "perfiles_trabajo.py", "identidad_creador.py",
    "doble_biometria_creador.py", "respaldo_usuario.py",
    "generar_identidad_visual.py", "arreglar_entorno.py",
    "limpiar_no_conectados.py", "buildozer.spec", "datos_asistente.json",
    "modelo_asistente.npz", "README.md", "LICENSE", ".gitignore"
}

def obtener_imports_locales(ruta_archivo, archivos_py_disponibles):
    conectados = set()
    if not os.path.exists(ruta_archivo):
        return conectados
    with open(ruta_archivo, "r", encoding="utf-8", errors="ignore") as f:
        try:
            arbol = ast.parse(f.read(), filename=ruta_archivo)
        except SyntaxError:
            return conectados

    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                mod = alias.name.split(".")[0] + ".py"
                if mod in archivos_py_disponibles:
                    conectados.add(mod)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            mod = nodo.module.split(".")[0] + ".py"
            if mod in archivos_py_disponibles:
                conectados.add(mod)
    return conectados

def main():
    todos_archivos = [f for f in os.listdir(".") if os.path.isfile(f)]
    archivos_py = {f for f in todos_archivos if f.endswith(".py")}

    # Rastreo recursivo de todos los módulos conectados
    usados = set(ARCHIVOS_PROTEGIDOS)
    cola = [f for f in ARCHIVOS_INICIO if f in archivos_py]

    while cola:
        actual = cola.pop(0)
        usados.add(actual)
        hijos = obtener_imports_locales(actual, archivos_py)
        for hijo in hijos:
            if hijo not in usados:
                usados.add(hijo)
                cola.append(hijo)

    os.makedirs("archivos_viejos", exist_ok=True)
    movidos = 0

    for archivo in todos_archivos:
        if archivo not in usados and archivo.endswith(".py"):
            shutil.move(archivo, os.path.join("archivos_viejos", archivo))
            print(f"Movido a archivos_viejos/: {archivo}")
            movidos += 1

    print(f"\nLimpieza completada. Archivos activos conservados: {len(usados)}. Movidos: {movidos}")

if __name__ == "__main__":
    main()

