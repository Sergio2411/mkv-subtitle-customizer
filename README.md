# MKV Subtitle Customizer

[![Python 3](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-VAAPI%20%7C%20libass-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MKVToolNix](https://img.shields.io/badge/MKVToolNix-mkvmerge-orange)](https://mkvtoolnix.download/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Herramienta en Python y *Agent Skill* para automatizar la personalización de subtítulos en archivos Matroska (`.mkv`) multilingües: aísla únicamente la pista de subtítulos en español, aumenta el tamaño de la tipografía, activa la negrita, refuerza el contorno negro y permite reempaquetar sin pérdida (**Softsub**) o incrustar los subtítulos por GPU (**Hardsub** con Intel VAAPI) para Smart TVs.

---

## Captura comparativa (Antes vs. Después)

![Comparación de subtítulos antes y después de personalizar](docs/images/comparison.png)

> **Nota:** Los estilos de diálogos (`Gen_Main`, `Gen_Italics`, `Default`) se amplían y resaltan para mejorar la legibilidad, mientras que los estilos de carteles y letreros (`Cart_*`) permanecen intactos para conservar su posición y diseño original en pantalla.

<details>
<summary>Ver capturas individuales en resolución completa (1280×720)</summary>

| Estado | Vista previa |
| :--- | :--- |
| **Antes** (20 px, sin negrita, contorno 1.0) | ![Subtítulo original](docs/images/before_subtitle.png) |
| **Después** (30 px, negrita, contorno 2.5) | ![Subtítulo personalizado](docs/images/after_subtitle.png) |

</details>

---

## Características principales

- **Detección inteligente de idioma y dialecto:** Localiza automáticamente la pista en español (`spa`, `es`, `spanish`) priorizando Latinoamérica (`--dialect latin`) o España (`--dialect spain`).
- **Dos modalidades de salida:**
  - **Modo Softsub (por defecto):** Reempaqueta el `.mkv` con `mkvmerge` en ~3–5 segundos sin recodificar vídeo ni audio, conservando capítulos y fuentes adjuntas.
  - **Modo Hardsub (`--burn`):** Incrusta los subtítulos directamente en el vídeo usando aceleración por hardware **Intel VAAPI** (`h264_vaapi`), ideal para televisores Smart TV que ignoran los estilos ASS y muestran letras diminutas. Crea una copia de seguridad `.backup_softsub` tras verificar la integridad del archivo.
- **Exportación automática de subtítulos externos:** Genera copias `.ass` y `.srt` limpias (sin etiquetas de estilo `{...}`) junto al archivo de vídeo.
- **Procesamiento por lotes:** Acepta archivos individuales o carpetas completas de forma recursiva.

---

## Requisitos del sistema

- **Python 3.8+** (sin dependencias externas de pip; usa únicamente la biblioteca estándar).
- **MKVToolNix** (`mkvmerge`):
  ```bash
  # Arch / Manjaro
  sudo pacman -S mkvtoolnix-cli

  # Ubuntu / Debian
  sudo apt install mkvtoolnix
  ```
- **FFmpeg / FFprobe** (`ffmpeg`, `ffprobe`):
  ```bash
  # Arch / Manjaro
  sudo pacman -S ffmpeg

  # Ubuntu / Debian
  sudo apt install ffmpeg
  ```
- **Intel HD Graphics (opcional, solo para `--burn`):** Dispositivo VAAPI en `/dev/dri/renderD128` habilitado para codificación `h264_vaapi`.
- **Reproductor recomendado en Linux:** `mpv` o `vlc` (reproductores basados en GStreamer `subparse` como Parole pueden ignorar estilos ASS y fuentes adjuntas).

---

## Uso rápido

### 1. Modo Softsub (sin recodificar vídeo)

Procesa todos los `.mkv` de una carpeta conservando el subtítulo en español con tamaño `30`, negrita y contorno `2.5`:

```bash
python3 .agents/skills/mkv-subtitle-customizer/scripts/customize_mkv.py ~/Descargas --size 30 --bold -1 --outline 2.5
```

### 2. Modo Hardsub (incrustado por GPU con Intel VAAPI para Smart TVs)

```bash
python3 .agents/skills/mkv-subtitle-customizer/scripts/customize_mkv.py ~/Descargas --burn --qp 20
```

### 3. Opciones disponibles

| Opción | Por defecto | Descripción |
| :--- | :--- | :--- |
| `paths` | *(obligatorio)* | Uno o más archivos `.mkv` o carpetas a procesar recursivamente. |
| `--font` | `Trebuchet MS` | Tipografía para los diálogos (ej. `DejaVu Sans`, `Arial`, `Verdana`). |
| `--size` | `30` | Tamaño de fuente (`Fontsize`) para estilos de diálogo. |
| `--bold` | `-1` | Activar negrita (`-1` = sí, `0` = no). |
| `--outline` | `2.5` | Grosor del contorno negro (`Outline`). |
| `--dialect` | `latin` | Variante de español a conservar: `latin` o `spain`. |
| `--burn` | `false` | Incrusta los subtítulos permanentemente mediante Intel VAAPI (`h264_vaapi`). |
| `--qp` | `20` | Factor de cuantización/calidad para VAAPI (menor = mayor calidad). |

---

## Muestras y pruebas incluidas

En la carpeta [`samples/`](samples/) encontrarás ejemplos reales de entrada/salida y un script para probar el flujo completo sin arriesgar tus archivos personales:

- [`samples/sample_before.ass`](samples/sample_before.ass): Pista ASS original con estilos `Gen_Main`, `Gen_Italics` y `Cart_Sign`.
- [`samples/sample_after.ass`](samples/sample_after.ass): Resultado generado tras aplicar `customize_ass_styles`.
- [`samples/sample_output.srt`](samples/sample_output.srt): Subtítulo `.srt` limpio generado automáticamente.
- [`samples/create_demo_mkv.sh`](samples/create_demo_mkv.sh): Script que crea un archivo `.mkv` sintético de 5 segundos con 3 pistas de subtítulos (`eng`, `spa` Latinoamérica, `spa` España) en `/tmp/mkv_demo`.

### Probar con el archivo de demostración

```bash
./samples/create_demo_mkv.sh /tmp/mkv_demo
python3 .agents/skills/mkv-subtitle-customizer/scripts/customize_mkv.py /tmp/mkv_demo/demo_multilang.mkv --font "DejaVu Sans"
```

Salida esperada en terminal:

```text
[INFO] Se encontraron 1 archivo(s) para procesar.

[INFO] Procesando archivo: /tmp/mkv_demo/demo_multilang.mkv
[INFO] Pista en español encontrada: Stream 3
[INFO] Extrayendo pista de subtítulo...
[INFO] Aplicando estilos (Fuente=DejaVu Sans, Tamaño=30, Negrita=-1, Borde=2.5)...
[INFO] Subtítulos externos generados: /tmp/mkv_demo/demo_multilang.ass y /tmp/mkv_demo/demo_multilang.srt
[INFO] Multiplexando con mkvmerge...
[ÉXITO] Archivo actualizado correctamente con softsub: /tmp/mkv_demo/demo_multilang.mkv
```

---

## Estructura del proyecto

```text
.
├── .agents/
│   └── skills/
│       └── mkv-subtitle-customizer/
│           ├── SKILL.md                  # Documentación técnica y guía de la skill
│           └── scripts/
│               └── customize_mkv.py      # Script principal de automatización
├── docs/
│   └── images/
│       ├── before_subtitle.png           # Captura antes (original)
│       ├── after_subtitle.png            # Captura después (personalizado)
│       └── comparison.png                # Comparativa lado a lado
├── samples/
│   ├── create_demo_mkv.sh                # Generador de MKV multilingüe de prueba
│   ├── sample_before.ass                 # Muestra ASS antes
│   ├── sample_after.ass                  # Muestra ASS después
│   └── sample_output.srt                 # Muestra SRT exportado
├── .gitignore
├── LICENSE
└── README.md
```

---

## Licencia

Distribuido bajo la licencia MIT. Consulta el archivo [`LICENSE`](LICENSE) para más información.
