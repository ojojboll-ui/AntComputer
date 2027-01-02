#!/bin/bash
# Åtta olika startformer per körning, 20 generationer var.
# ./queue_start.sh            tratt-start-s1 och s2
# ./queue_start.sh kub        kub-start-s1 och s2 (körs i molnet; bara om laptopen ska ta över dem)
# Varje jobb väntar tills motsvarande gamla jobb (kub-s1, tratt2-s1 osv.) är klart, så kön kan startas
# när som helst. Tål omstarter (--resume). Allt ligger i main() så att en git pull inte stör.
main() {
cd "$(dirname "$0")"
pgrep -f autopush.sh >/dev/null || setsid nohup ./autopush.sh >> runs_autopush.log 2>&1 &
jobb() {
  local typ=$1 s=$2 name=$1-start-s$2 before args
  if [ "$typ" = kub ]; then
    before=kub-s$s; args="--lifetime 3000 --kub"
  else
    before=tratt2-s$s; args="--lifetime 5000 --slices 24 --bits 20 --length 150 --r-max 75 --max-angle 30 --sub 3"
  fi
  while pgrep -f "horn_evolve.py --name ($before|$name) " >/dev/null; do sleep 60; done
  if [ ! -f runs/$name/evolution.md ]; then
    local resume=""; [ -f runs/$name/state.json ] && resume="--resume"
    nice -n 10 python3 horn_evolve.py --name $name --seed $s --starter 8 --generations 20 $args --workers 1 $resume >> runs_${name//-/_}.log 2>&1
  fi
  [ "$typ" = tratt ] && [ ! -f runs/$name/rapport.md ] && python3 horn_export.py --name $name >> runs_${name//-/_}.log 2>&1
}
export -f jobb
printf '%s\n' "${1:-tratt} 1" "${1:-tratt} 2" | xargs -P 2 -I{} bash -c 'jobb {}'
echo START_DONE >> runs_start.log
}
main "$@"
exit
