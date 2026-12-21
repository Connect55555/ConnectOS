#!/bin/bash
# Generate the ConnectOS sound theme (freedesktop.org sound naming spec).
# Synthesised with sox from sine/triangle tones - original, CC BY-SA 4.0,
# and identical on every build.
#   generate-sounds.sh OUTDIR   -> OUTDIR/connectos/{index.theme,stereo/*.oga}
set -o errexit -o nounset -o pipefail
out="${1:?outdir}/connectos"
st="$out/stereo"
mkdir -p "$st"
command -v sox >/dev/null || { echo "sox is required" >&2; exit 1; }

# tone NAME "FREQ:START:DUR:GAIN ..." [reverb%]
# each note: sine at FREQ Hz starting at START s for DUR s, with a soft
# attack/decay envelope; notes are mixed, then a short room reverb is added.
tone() {
  local name="$1" notes="$2" rev="${3:-30}" tmp; tmp="$(mktemp -d)"
  local parts=() i=0 n f s d g
  for n in $notes; do
    IFS=: read -r f s d g <<<"$n"
    sox -n -r 48000 -c 2 "$tmp/$i.wav" synth "$d" sine "$f" sine "$(echo "$f*2" | bc)" \
        remix 1,2v0.18 1,2v0.18 fade q 0.006 "$d" "$(echo "$d*0.85" | bc)" gain "$g" pad "$s"
    parts+=("$tmp/$i.wav"); i=$((i+1))
  done
  if [ "${#parts[@]}" -gt 1 ]; then sox -m "${parts[@]}" "$tmp/mix.wav"; else cp "${parts[0]}" "$tmp/mix.wav"; fi
  sox "$tmp/mix.wav" -C 5 -t ogg "$st/$name.oga" reverb "$rev" 50 60 norm -3 fade 0 -0 0.05
  rm -rf "$tmp"
  echo "sound: $name.oga"
}

# Rising major-sixth "connect" motif: login / startup
tone desktop-login        "523.25:0:0.55:-6 659.25:0.12:0.6:-7 880.0:0.26:0.9:-8" 45
tone service-login        "523.25:0:0.4:-6 783.99:0.1:0.6:-8" 35
# Falling motif: logout / shutdown
tone desktop-logout       "880.0:0:0.45:-7 659.25:0.12:0.5:-7 523.25:0.26:0.8:-7" 45
tone service-logout       "783.99:0:0.4:-7 523.25:0.1:0.6:-8" 35
# Notifications
tone message-new-instant  "1046.5:0:0.18:-8 1318.5:0.07:0.35:-9" 25
tone message              "987.77:0:0.35:-8" 25
tone dialog-information   "783.99:0:0.3:-8 987.77:0.08:0.4:-9" 25
tone complete             "659.25:0:0.25:-8 987.77:0.09:0.45:-8" 30
# Attention / errors: low, short, never harsh
tone dialog-warning       "440.0:0:0.22:-6 440.0:0.26:0.3:-7" 20
tone dialog-error         "349.23:0:0.25:-5 293.66:0.16:0.4:-6" 20
tone bell                 "1174.7:0:0.2:-10" 15
# Interface feedback
tone audio-volume-change  "1567.98:0:0.06:-12" 5
tone device-added         "659.25:0:0.18:-8 1046.5:0.08:0.3:-9" 20
tone device-removed       "1046.5:0:0.18:-8 659.25:0.08:0.3:-9" 20
tone power-plug           "523.25:0:0.2:-9 783.99:0.07:0.3:-9" 20
tone power-unplug         "783.99:0:0.2:-9 523.25:0.07:0.3:-9" 20
tone trash-empty          "392.0:0:0.12:-9 261.63:0.05:0.25:-10" 30
tone screen-capture       "2093.0:0:0.05:-12 1567.98:0.05:0.08:-12" 10
tone camera-shutter       "2093.0:0:0.05:-12 1567.98:0.05:0.08:-12" 10

cat > "$out/index.theme" << "EOF"
[Sound Theme]
Name=ConnectOS
Comment=ConnectOS system sounds
Inherits=freedesktop
Directories=stereo

[stereo]
OutputProfile=stereo
EOF
