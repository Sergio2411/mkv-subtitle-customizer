---
name: mkv-subtitle-customizer
description: >-
  Personaliza subtítulos en videos MKV: conserva únicamente la pista en español,
  amplía el tamaño de la tipografía, activa formato en negrita y reempaqueta
  los archivos con mkvmerge (softsub sin pérdida) o los incrusta en el video (hardsub)
  utilizando aceleración por hardware Intel VAAPI.
---

# MKV Subtitle Customizer

Esta habilidad automatiza y documenta el procedimiento para procesar videos en formato Matroska (`.mkv`) multilingües, aislando la pista de subtítulos en español (SSA/ASS o SRT), incrementando su tamaño y grosor (negrita), y ofreciendo dos modalidades de salida:
1. **Modo Softsub (rápido sin recodificación):** Reempaquetado sin pérdidas en ~5 segundos usando `mkvmerge`.
2. **Modo Hardsub (incrustado por GPU para Smart TVs):** Incrustado directo en los fotogramas de video usando aceleración por hardware **Intel VAAPI (Quick Sync)** a ~5.7x de velocidad (~138 FPS), resolviendo el problema de televisores Smart TV que ignoran el formato de subtítulos ASS y los muestran diminutos.

## Requisitos del sistema

- **mkvmerge** (del paquete `mkvtoolnix-cli` / `mkvtoolnix-gui`): Esencial para multiplexado rápido y etiquetado correcto de fuentes adjuntas.
- **ffmpeg** / **ffprobe**: Inspección de pistas, extracción y renderizado acelerado por hardware VAAPI.
- **Intel HD Graphics (VAAPI)**: Controlador `/dev/dri/renderD128` activado para codificación por hardware `h264_vaapi`. *(Nota: GPUs Nvidia GM108 como la GeForce 930MX carecen de chip NVENC, por lo que Intel Quick Sync es el acelerador óptimo).*
- **mpv**: Reproductor de referencia en Linux para vista previa y renderizado de subtítulos de alta fidelidad.

---

## Uso rápido mediante script automatizado

El proyecto incluye el script integrado en `.agents/skills/mkv-subtitle-customizer/scripts/customize_mkv.py`:

### Modo 1: Softsub (Sin recodificar video)
```bash
python3 .agents/skills/mkv-subtitle-customizer/scripts/customize_mkv.py ~/Descargas --size 30 --bold -1 --outline 2.5
```

### Modo 2: Hardsub (Incrustado para Smart TVs con Intel GPU)
```bash
python3 .agents/skills/mkv-subtitle-customizer/scripts/customize_mkv.py ~/Descargas --burn --qp 20
```

### Opciones disponibles en el script:
- `--burn`: Activa la incrustación permanente del subtítulo en el flujo de video mediante Intel VAAPI.
- `--qp`: Parámetro de cuantización/calidad para VAAPI (por defecto: `20`, visualmente idéntico al original).
- `--font`: Tipografía para diálogos (`Trebuchet MS`, `Verdana`, `Arial`). Por defecto: `Trebuchet MS`.
- `--size`: Tamaño de la fuente (por defecto: `30`).
- `--bold`: Activar negrita (`-1` = sí, `0` = no). Por defecto: `-1`.
- `--outline`: Grosor del contorno negro (por defecto: `2.5`).
- `--dialect`: Variante de español (`latin` para Latinoamérica, `spain` para Castellano). Por defecto: `latin`.

---

## Procedimiento manual de Hardsub con Intel VAAPI

Para incrustar los subtítulos directamente con FFmpeg usando la tarjeta integrada Intel:

```bash
ffmpeg -y \
  -init_hw_device vaapi=va:/dev/dri/renderD128 -filter_hw_device va \
  -i "video.mkv" \
  -vf "subtitles='video.mkv',format=nv12,hwupload" \
  -c:v h264_vaapi -qp 20 \
  -c:a copy \
  -map 0:v:0 -map 0:a:0 -map_chapters 0 \
  "video_incrustado.mkv"
```
*Detalle técnico:* 
- Al pasar el propio `video.mkv` al filtro `subtitles`, `libass` lee automáticamente todas las fuentes tipográficas adjuntas al contenedor MKV.
- Excluir `-map 0:s` evita que el reproductor de la TV superponga subtítulos de texto duplicados sobre el video renderizado.

---

## Procedimiento detallado (Paso a paso)

Si se desea realizar el proceso de forma manual o personalizada:

### 1. Inspeccionar las pistas del archivo MKV
Identificar la pista de subtítulos en español:
```bash
ffprobe -v error -show_entries stream=index,codec_name,codec_type:stream_tags=language,title -of json "video.mkv"
```

### 2. Extraer la pista de subtítulos SSA/ASS
Extraer únicamente la pista en español (suponiendo que es el stream `0:5`):
```bash
ffmpeg -y -i "video.mkv" -map 0:5 -c copy "subtitulos.ass"
```

### 3. Modificar la cabecera de estilos `[V4+ Styles]`
Abrir el archivo `.ass` y en la sección `[V4+ Styles]`, modificar las líneas correspondientes a los diálogos (`Gen_Main`, `Gen_Italics`, `Default`):
- Cambiar `Fontsize` de `24` a `30`.
- Cambiar `Bold` de `0` a `-1`.
- Cambiar `Outline` a `2.5`.
- **Importante:** Dejar intactos los estilos de letreros y carteles (`Cart_*`) para no alterar su alineación sobre objetos del video.

### 4. Multiplexar con `mkvmerge`
Reempaquetar el video original excluyendo los subtítulos viejos y añadiendo el subtítulo modificado:
```bash
mkvmerge -o "video_final.mkv" \
  --no-subtitles "video.mkv" \
  --language 0:spa \
  --track-name "0:Español (Latinoamérica)" \
  --default-track-flag 0:yes \
  --forced-display-flag 0:yes \
  "subtitulos.ass"
```
*Ventaja:* `mkvmerge` preserva el 100% de la calidad de video, audio, capítulos y todas las fuentes tipográficas adjuntas en tan solo 3 a 5 segundos.

---

## Puntos clave y resolución de problemas

1. **Subtítulos que no aparecen en los primeros segundos:**  
   Muchos episodios de anime tienen entre 15 y 50 segundos iniciales de música, planos de paisajes o créditos mudos donde ningún personaje habla. Verificar siempre adelantando el video al primer minuto (ej. `00:00:46`).
2. **Diferencias de reproductores:**  
   - Reproductores como **Parole** (basados en GStreamer `subparse`) no renderizan correctamente los estilos complejos de ASS ni las fuentes adjuntas, mostrando letras recortadas o fuentes genéricas de sistema.
   - Usar **MPV** o **VLC** para una visualización 100% fiel con antialiasing y tipografía original.
