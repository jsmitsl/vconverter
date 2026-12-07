
import subprocess
import shutil
from pathlib import Path

# 
def obtener_duracion(archivo):
    """Obtiene la duración del video en segundos."""

    comando = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(archivo)
    ]

    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        check=True
    )

    return float(resultado.stdout.strip())


def convertir_video(
    archivo_entrada,
    archivo_salida,
    altura,
    callback_progreso=None
):
    """
    Convierte un video a la resolución indicada.

    Parámetros:
        archivo_entrada: Ruta del video original.
        archivo_salida: Ruta del video convertido.
        altura: Altura deseada (1080, 720, 480 o 360).
        callback_progreso: Función que recibe el porcentaje.
    """

    entrada = Path(archivo_entrada)
    salida = Path(archivo_salida)

    if not entrada.is_file():
        raise FileNotFoundError("No existe el video de entrada.")

    if shutil.which("ffmpeg") is None:
        raise RuntimeError("FFmpeg no está instalado.")

    if shutil.which("ffprobe") is None:
        raise RuntimeError("FFprobe no está instalado.")

    if altura not in (1080, 720, 480, 360):
        raise ValueError("Resolución no permitida.")

    if entrada.resolve() == salida.resolve():
        raise ValueError(
            "El archivo de salida debe ser diferente al original."
        )

    salida.parent.mkdir(parents=True, exist_ok=True)

    duracion = obtener_duracion(entrada)

    comando = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-nostats",
        "-progress", "pipe:1",
        "-i", str(entrada),
        "-vf", f"scale=-2:{altura}",
        "-c:v", "libx264",
        "-crf", "23",
        "-preset", "medium",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        "-y",
        str(salida)
    ]
    
    proceso = subprocess.Popen(
        comando,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    registro = []

    try:
        for linea in proceso.stdout:

            linea = linea.strip()

            if not linea:
                continue

            # Guardar mensajes de error o diagnóstico.
            if "=" not in linea:
                registro.append(linea)
                continue

            clave, valor = linea.split("=", 1)

            if clave == "out_time":
                try:
                    horas, minutos, segundos = valor.split(":")
                    tiempo = (
                        int(horas) * 3600
                        + int(minutos) * 60
                        + float(segundos)
                    )

                    porcentaje = min(
                        100,
                        (tiempo / duracion) * 100
                    )

                    if callback_progreso:
                        callback_progreso(porcentaje)

                except (ValueError, ZeroDivisionError):
                    pass

        codigo = proceso.wait()

        if codigo != 0:
            detalle = "\n".join(registro[-10:])
            raise RuntimeError(
                "FFmpeg no pudo convertir el video.\n" + detalle
            )

        if not salida.exists() or salida.stat().st_size == 0:
            raise RuntimeError("No se generó el archivo de salida.")

        if callback_progreso:
            callback_progreso(100)

        return str(salida)

    except Exception:
        if proceso.poll() is None:
            proceso.kill()
            proceso.wait()

        raise
