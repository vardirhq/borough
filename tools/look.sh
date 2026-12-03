#!/usr/bin/env bash
# Photographs the interface's main screens at the three sizes it is designed
# for, so a change to tools/ui.py or assets/ui/borough.weave can be looked at
# (and compared with the design) in one go.
#
#   tools/look.sh [out dir] [sindri]      # default: target/look
#
# Writes <size>-<screen>.png for the title menu, a building tray, the borough
# report and a council meeting, at 1280x720, 390x844 and 844x390.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:-$here/target/look}"
sindri="${2:-sindri}"
rm -rf "$out"
mkdir -p "$out"
run() {
  local name="$1" size="$2"; shift 2
  "$sindri" play run "$here" "$@" --size "$size" --shots "$out/$size-$name" --format json \
    >"$out/$size-$name.json" 2>&1 || echo "failed: $size $name (see $out/$size-$name.json)"
}
for size in 1280x720 390x844 844x390; do
  run title "$size" --scene menu.scene --steps "wait:0.3 shot:title" &
  run hud "$size" --scene classic.scene --steps "wait:0.3 click:browse-build click:menu-utilities wait:0.3 \
shot:tray click:menu-utilities click:tool-look click:civic wait:0.3 shot:report" &
  run meeting "$size" --scene classic.scene --steps "wait:0.2 click:settings-open click:planning-mode \
click:settings-close click:menu-plan \
wait:0.5 click:planning-meet wait:0.1 shot:meeting" &
done
wait
for dir in "$out"/*/; do
  size="$(basename "$dir")"; size="${size%%-*}"
  for picture in "$dir"*.png; do
    [[ -e "$picture" ]] && mv "$picture" "$out/$size-$(basename "$picture")"
  done
  rmdir "$dir"
done
ls "$out" | grep png
