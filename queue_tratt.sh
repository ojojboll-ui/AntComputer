#!/bin/bash
# Högtalartratten: fyra frön parallellt, 60 generationer var, och sedan export av varje frös
# bästa form (3D-modell, frekvenskurva och rapport). Tål omstarter: färdiga frön hoppas över
# och avbrutna fortsätter. Allt ligger i main() så att en git pull under körningen inte stör.
main() {
cd "$(dirname "$0")"
pgrep -f autopush.sh >/dev/null || setsid nohup ./autopush.sh >> runs_autopush.log 2>&1 &
tratt() {
  local s=$1 name=tratt-s$1
  while pgrep -f "horn_evolve.py --name $name " >/dev/null; do sleep 60; done
  if [ ! -f runs/$name/evolution.md ]; then
    local resume=""; [ -f runs/$name/state.json ] && resume="--resume"
    nice -n 10 python3 horn_evolve.py --name $name --seed $s --generations 60 --workers 1 $resume >> runs_${name//-/_}.log 2>&1
  fi
  [ -f runs/$name/rapport.md ] || python3 horn_export.py --name $name >> runs_${name//-/_}.log 2>&1
}
export -f tratt
printf '%s\n' 1 2 3 4 | xargs -P 4 -I{} bash -c 'tratt {}'
echo TRATT_DONE >> runs_tratt.log
}
main "$@"
exit
