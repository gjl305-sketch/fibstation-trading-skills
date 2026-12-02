#!/usr/bin/env bash
# Verify every rendered episode of a talking-objects series in one pass.
# Usage: verify_renders.sh [renders_dir] [desktop_dir]
# Checks per episode: duration/size/dimensions/fps, audio stream present,
# build/<ep>/video.mp4 newer than its index.html, md5 match vs Desktop copy.
set -u
RENDERS="${1:-renders}"
DESKTOP_DIR="${2:-$HOME/Desktop/things-have-thoughts}"
shopt -s nullglob
files=("$RENDERS"/ep*.mp4)
if [ ${#files[@]} -eq 0 ]; then
  echo "FAIL: no ep*.mp4 under $RENDERS" >&2
  exit 1
fi
fail=0
for f in "${files[@]}"; do
  ep=$(basename "$f" .mp4)
  echo "== $ep"
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  size=$(stat -c '%s' "$f")
  v=$(ffprobe -v error -select_streams v:0 \
        -show_entries stream=codec_name,width,height,r_frame_rate \
        -of csv=p=0 "$f")
  a=$(ffprobe -v error -select_streams a:0 \
        -show_entries stream=codec_name,channels,sample_rate \
        -of csv=p=0 "$f")
  printf '  duration=%ss size=%sB video=%s audio=%s\n' "$dur" "$size" "$v" "${a:-MISSING}"
  [ -n "$a" ] || { echo "  FAIL: no audio stream"; fail=1; }
  case "$v" in *1080,1920*) ;; *) echo "  FAIL: not 1080x1920"; fail=1;; esac

  # Shorts compliance: vertical + under 60s is what makes YouTube auto-classify it
  awk -v d="$dur" 'BEGIN{ exit !(d+0 <= 60) }' || { echo "  FAIL: duration ${dur}s exceeds the 60s Shorts limit"; fail=1; }

  # video must be newer than the HTML it was rendered from
  b="build/$ep/video.mp4"; h="build/$ep/index.html"
  if [ -e "$b" ] && [ -e "$h" ] && [ "$b" -ot "$h" ]; then
    echo "  FAIL: $b older than $h (stale render)"; fail=1
  fi

  # delivered copy must be byte-identical to the render
  d=$(ls "$DESKTOP_DIR"/*"$(echo "$ep" | tr 'a-z' 'A-Z')"*.mp4 2>/dev/null | head -1)
  if [ -n "$d" ]; then
    if [ "$(md5sum "$f" | cut -d' ' -f1)" = "$(md5sum "$d" | cut -d' ' -f1)" ]; then
      echo "  desktop copy OK: $(basename "$d")"
    else
      echo "  FAIL: desktop copy differs from render"; fail=1
    fi
  else
    echo "  WARN: no Desktop copy found for $ep"
  fi
done
exit $fail
