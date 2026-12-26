import re

archivo_entrada = "registro_completo.log"
archivo_salida = "solo_errores.txt"

palabras_clave = re.compile(
    r"(ERROR|Traceback|Exception|fatal error|FAILED|Command failed|No module named|SyntaxError|ModuleNotFoundError|exit code 1)",
    re.IGNORECASE,
)

try:
    with open(archivo_entrada, "r", encoding="utf-8", errors="ignore") as f:
        lineas = f.readlines()

    errores = [
        f"Línea {i+1}: {linea.strip()}"
        for i, linea in enumerate(lineas)
        if palabras_clave.search(linea) and "[DEBUG]:   Compiling" not in linea
    ]

    ultimas_lineas = [f"Línea {len(lineas)-60+i+1}: {l.strip()}" for i, l in enumerate(lineas[-60:])]

    with open(archivo_salida, "w", encoding="utf-8") as out:
        out.write("=== RESUMEN DE ERRORES DETECTADOS ===\n\n")
        if errores:
            out.write("\n".join(errores[-50:]))  # Últimos 50 errores relevantes
        else:
            out.write("No se detectaron etiquetas de error explícitas.\n")

        out.write("\n\n=== ÚLTIMAS 60 LÍNEAS DEL PROCESO (DONDE SE DETUVO) ===\n\n")
        out.write("\n".join(ultimas_lineas))

    with open(archivo_salida, "r", encoding="utf-8") as out:
        print(out.read())

except FileNotFoundError:
    print("No se encontró el archivo registro_completo.log")
