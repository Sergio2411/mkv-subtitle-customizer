#!/usr/bin/env bash
# Genera un archivo MKV de demostración (5s, 1280x720) con múltiples pistas de subtítulos
# (Inglés, Español Latinoamérica y Español España) para probar customize_mkv.py de forma segura.

set -euo pipefail

OUT_DIR="${1:-/tmp/mkv_demo}"
mkdir -p "$OUT_DIR"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "[1/3] Generando pista de vídeo y audio sintéticos (5s)..."
ffmpeg -y \
  -f lavfi -i "color=c=#162032:s=1280x720:d=5" \
  -f lavfi -i "sine=frequency=440:duration=5" \
  -c:v libx264 -preset ultrafast -pix_fmt yuv420p \
  -c:a aac -b:a 96k \
  "$OUT_DIR/base.mkv" -loglevel error

echo "[2/3] Creando pistas de subtítulos de prueba (eng, spa-lat, spa-esp)..."
cat > "$OUT_DIR/eng.srt" << 'EOF'
1
00:00:00,500 --> 00:00:04,500
Do you really think we can cross before dawn?
EOF

cat > "$OUT_DIR/spa_esp.ass" << 'EOF'
[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Gen_Main,Arial,20,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,1.0,0.5,2,30,30,28,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.50,0:00:04.50,Gen_Main,,0,0,0,,¿De verdad creéis que podremos cruzar antes del amanecer?
EOF

echo "[3/3] Empaquetando demo_multilang.mkv con mkvmerge..."
mkvmerge -o "$OUT_DIR/demo_multilang.mkv" \
  "$OUT_DIR/base.mkv" \
  --language 0:eng --track-name "0:English" "$OUT_DIR/eng.srt" \
  --language 0:spa --track-name "0:Español (Latinoamérica)" "$SCRIPT_DIR/sample_before.ass" \
  --language 0:spa --track-name "0:Español (España)" "$OUT_DIR/spa_esp.ass" >/dev/null

rm -f "$OUT_DIR/base.mkv" "$OUT_DIR/eng.srt" "$OUT_DIR/spa_esp.ass"

echo ""
echo "Archivo de demostración creado en: $OUT_DIR/demo_multilang.mkv"
echo "Ejecuta ahora:"
echo "  python3 \"$REPO_ROOT/.agents/skills/mkv-subtitle-customizer/scripts/customize_mkv.py\" \"$OUT_DIR/demo_multilang.mkv\""
