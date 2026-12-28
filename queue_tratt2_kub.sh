#!/bin/bash
# Stor tratt med finare steg och sluttningsstraff (tratt2-s1, s2) och den fria 3D-kuben (kub-s1, s2).
# Fyra jobb parallellt, ett var, 30 respektive 20 generationer. Tål omstarter (--resume).
# Allt ligger i main() så att en git pull under körningen inte stör.
main() {
cd "$(dirname "$0")"
pgrep -f autopush.sh >/dev/null || setsid nohup ./autopush.sh >> runs_autopush.log 2>&1 &
jobb() {
  local typ=$1 s=$2
  if [ "$typ" = tratt2 ]; then
    name=tratt2-s$s; args="--generations 30 --lifetime 5000 --slices 24 --bits 20 --length 150 --r-max 75 --max-angle 30 --sub 3"
  else
    name=kub-s$s; args="--generations 20 --lifetime 3000 --kub"
  fi
  while pgrep -f "horn_evolve.py --name $name " >/dev/null; do sleep 60; done
  if [ ! -f runs/$name/evolution.md ]; then
    local resume=""; [ -f runs/$name/state.json ] && resume="--resume"
    nice -n 10 python3 horn_evolve.py --name $name --seed $s $args --workers 1 $resume >> runs_${name//-/_}.log 2>&1
  fi
  [ "$typ" = tratt2 ] && [ ! -f runs/$name/rapport.md ] && python3 horn_export.py --name $name >> runs_${name//-/_}.log 2>&1
}
export -f jobb
printf '%s\n' "tratt2 1" "tratt2 2" "kub 1" "kub 2" | xargs -P 4 -I{} bash -c 'jobb {}'
echo TRATT2_KUB_DONE >> runs_tratt2_kub.log
}
main "$@"
exit
