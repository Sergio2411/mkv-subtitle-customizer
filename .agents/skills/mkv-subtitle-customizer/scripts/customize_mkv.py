#!/usr/bin/env python3
"""
Script para personalizar subtítulos en archivos MKV:
- Extrae la pista de subtítulos en español (SSA/ASS).
- Modifica los estilos: fuente, tamaño (Fontsize=30), negrita (Bold=-1), contorno (Outline=2.5).
- Reempaqueta con mkvmerge sin recodificar video ni audio.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time


def get_streams(file_path):
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "stream=index,codec_name,codec_type:stream_tags=language,title",
        "-of", "json", file_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(res.stdout).get("streams", [])


def find_spanish_subtitle_stream(streams, dialect="latin"):
    candidates = []
    for s in streams:
        if s.get("codec_type") == "subtitle":
            lang = s.get("tags", {}).get("language", "").lower()
            title = s.get("tags", {}).get("title", "").lower()
            if lang in ["spa", "es", "spanish"]:
                candidates.append((s["index"], title))

    if not candidates:
        raise ValueError("No se encontró ninguna pista de subtítulos en español.")

    if dialect == "latin":
        for idx, title in candidates:
            if any(k in title for k in ["latin", "américa", "america", "la"]):
                return idx
    elif dialect == "spain":
        for idx, title in candidates:
            if any(k in title for k in ["european", "españa", "espana", "castellano"]):
                return idx

    # Default to the first candidate found
    return candidates[0][0]


def customize_ass_styles(input_ass, output_ass, font="Trebuchet MS", size="30", bold="-1", outline="2.5"):
    with open(input_ass, "r", encoding="utf-8-sig") as f:
        lines = f.readlines()

    format_fields = []
    new_lines = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("Format:"):
            format_fields = [f.strip() for f in stripped[7:].split(",")]
            new_lines.append(line)
        elif stripped.startswith("Style:"):
            parts = [p.strip() for p in stripped[6:].split(",")]
            if format_fields and len(parts) >= len(format_fields):
                name = parts[format_fields.index("Name")]
                # Modificar estilos de diálogos principales, ignorando carteles (Cart_*)
                if name.startswith("Gen_") or name in ["Default"]:
                    if "Fontname" in format_fields and font:
                        parts[format_fields.index("Fontname")] = font
                    if "Fontsize" in format_fields and size:
                        parts[format_fields.index("Fontsize")] = str(size)
                    if "Bold" in format_fields and bold:
                        parts[format_fields.index("Bold")] = str(bold)
                    if "Outline" in format_fields and outline:
                        parts[format_fields.index("Outline")] = str(outline)
                    line = "Style: " + ",".join(parts) + "\n"
            new_lines.append(line)
        else:
            new_lines.append(line)

    with open(output_ass, "w", encoding="utf-8") as f:
        f.writelines(new_lines)


def burn_mkv_subtitles(file_path, vaapi_device="/dev/dri/renderD128", qp="20"):
    """
    Incrusta permanentemente los subtítulos en los fotogramas del video usando aceleración Intel VAAPI.
    Ideal para Smart TVs que ignoran el formato de estilos ASS o muestran letras diminutas.
    """
    print(f"\n[INFO] Iniciando incrustación por hardware (VAAPI): {file_path}")
    start_time = time.time()
    dir_name = os.path.dirname(file_path)
    base_name = os.path.basename(file_path)
    out_temp = os.path.join(dir_name, f".burned_{base_name}")
    backup = os.path.join(dir_name, f"{base_name}.backup_softsub")

    cmd = [
        "ffmpeg", "-y",
        "-init_hw_device", f"vaapi=va:{vaapi_device}",
        "-filter_hw_device", "va",
        "-i", file_path,
        "-vf", f"subtitles='{file_path}',format=nv12,hwupload",
        "-c:v", "h264_vaapi",
        "-qp", str(qp),
        "-c:a", "copy",
        "-map", "0:v:0",
        "-map", "0:a:0",
        "-map_chapters", "0",
        out_temp
    ]

    ret = subprocess.run(cmd)
    if ret.returncode != 0:
        print(f"[ERROR] Falló la codificación de video con VAAPI para: {file_path}")
        if os.path.exists(out_temp):
            os.remove(out_temp)
        return False

    orig_size = os.path.getsize(file_path)
    new_size = os.path.getsize(out_temp)
    elapsed = time.time() - start_time
    print(f"[INFO] Codificación completada en {elapsed/60:.2f} minutos.")
    print(f"[INFO] Tamaño previo: {orig_size/(1024*1024):.1f} MB -> Nuevo tamaño: {new_size/(1024*1024):.1f} MB")

    if new_size > (orig_size * 0.15):
        if os.path.exists(backup):
            os.remove(backup)
        os.rename(file_path, backup)
        os.rename(out_temp, file_path)
        print(f"[ÉXITO] Video incrustado con éxito: {file_path} (Copia previa guardada en: {backup})")
        return True
    else:
        print(f"[ERROR] Archivo resultante inválido o demasiado pequeño: {new_size} bytes")
        if os.path.exists(out_temp):
            os.remove(out_temp)
        return False


def process_mkv(file_path, font="Trebuchet MS", size="30", bold="-1", outline="2.5", dialect="latin", burn=False, qp="20"):
    if not os.path.exists(file_path):
        print(f"[ERROR] El archivo no existe: {file_path}")
        return False

    print(f"\n[INFO] Procesando archivo: {file_path}")
    orig_size = os.path.getsize(file_path)
    streams = get_streams(file_path)
    try:
        sub_index = find_spanish_subtitle_stream(streams, dialect)
    except ValueError as e:
        print(f"[AVISO] Saltando archivo ({e}): {file_path}")
        return False
    print(f"[INFO] Pista en español encontrada: Stream {sub_index}")

    dir_name = os.path.dirname(file_path)
    base_name = os.path.basename(file_path)
    name_no_ext = os.path.splitext(base_name)[0]
    extracted_ass = os.path.join("/tmp", f"{base_name}.extracted.ass")
    custom_ass = os.path.join("/tmp", f"{base_name}.custom.ass")
    temp_mkv = os.path.join(dir_name, f".{base_name}.mkvmerge.tmp.mkv")

    # 1. Extraer subtítulo
    print("[INFO] Extrayendo pista de subtítulo...")
    subprocess.run([
        "ffmpeg", "-y", "-i", file_path,
        "-map", f"0:{sub_index}",
        "-c", "copy",
        extracted_ass
    ], check=True, capture_output=True)

    # 2. Modificar estilos
    print(f"[INFO] Aplicando estilos (Fuente={font}, Tamaño={size}, Negrita={bold}, Borde={outline})...")
    customize_ass_styles(extracted_ass, custom_ass, font, size, bold, outline)

    # Exportar subtítulos .ass y .srt en el directorio del video
    out_ass = os.path.join(dir_name, f"{name_no_ext}.ass")
    out_srt = os.path.join(dir_name, f"{name_no_ext}.srt")
    try:
        shutil.copyfile(custom_ass, out_ass)
        subprocess.run(["ffmpeg", "-y", "-i", custom_ass, out_srt], capture_output=True, check=True)
        with open(out_srt, "r", encoding="utf-8") as srt_f:
            srt_content = srt_f.read()
        srt_content = re.sub(r"\{\\[^}]+\}", "", srt_content)
        with open(out_srt, "w", encoding="utf-8") as srt_f:
            srt_f.write(srt_content)
        print(f"[INFO] Subtítulos externos generados: {out_ass} y {out_srt}")
    except Exception as e:
        print(f"[AVISO] No se pudieron generar subtítulos externos: {e}")

    # 3. Multiplexar con mkvmerge (conservando video, audio, adjuntos/fuentes y capítulos)
    print("[INFO] Multiplexando con mkvmerge...")
    mkvmerge_cmd = [
        "mkvmerge", "-o", temp_mkv,
        "--no-subtitles", file_path,
        "--language", "0:spa",
        "--track-name", "0:Español (Latinoamérica)",
        "--default-track-flag", "0:yes",
        "--forced-display-flag", "0:yes",
        custom_ass
    ]
    subprocess.run(mkvmerge_cmd, check=True, capture_output=True)

    # 4. Validar y reemplazar
    new_size = os.path.getsize(temp_mkv)
    if new_size > (orig_size * 0.85):
        os.replace(temp_mkv, file_path)
        print(f"[ÉXITO] Archivo actualizado correctamente con softsub: {file_path}")
        # Limpieza
        for p in [extracted_ass, custom_ass]:
            if os.path.exists(p):
                os.remove(p)

        if burn:
            return burn_mkv_subtitles(file_path, qp=qp)
        return True
    else:
        print("[ERROR] Falló la verificación de tamaño del archivo resultante.")
        if os.path.exists(temp_mkv):
            os.remove(temp_mkv)
        return False


def main():
    parser = argparse.ArgumentParser(description="Personalizador de subtítulos en archivos MKV")
    parser.add_argument("paths", nargs="+", help="Ruta de archivo(s) MKV o carpetas a procesar")
    parser.add_argument("--font", default="Trebuchet MS", help="Nombre de la fuente (ej. Trebuchet MS, Arial, Verdana)")
    parser.add_argument("--size", default="30", help="Tamaño de fuente para diálogos (default: 30)")
    parser.add_argument("--bold", default="-1", help="Activar negrita (-1 = sí, 0 = no)")
    parser.add_argument("--outline", default="2.5", help="Grosor de contorno negro (default: 2.5)")
    parser.add_argument("--dialect", default="latin", choices=["latin", "spain"], help="Variante de español a conservar")
    parser.add_argument("--burn", action="store_true", help="Incrustar subtítulos permanentemente en el video con Intel VAAPI (hardsub para Smart TVs)")
    parser.add_argument("--qp", default="20", help="Parámetro de cuantización de calidad para VAAPI (default: 20)")

    args = parser.parse_args()

    files_to_process = []
    for p in args.paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in files:
                    if f.lower().endswith(".mkv") and not f.endswith(".backup_softsub"):
                        files_to_process.append(os.path.join(root, f))
        elif os.path.isfile(p) and p.lower().endswith(".mkv") and not p.endswith(".backup_softsub"):
            files_to_process.append(p)

    if not files_to_process:
        print("[ERROR] No se encontraron archivos .mkv válidos.")
        sys.exit(1)

    print(f"[INFO] Se encontraron {len(files_to_process)} archivo(s) para procesar.")
    for f in files_to_process:
        process_mkv(f, font=args.font, size=args.size, bold=args.bold, outline=args.outline, dialect=args.dialect, burn=args.burn, qp=args.qp)


if __name__ == "__main__":
    main()
