#!/bin/bash
# Kuben med stegad trattstart och gemensamma strålningskolvar: två frön, ett jobb var.
main() {
cd "$(dirname "$0")"
pgrep -f autopush.sh >/dev/null || setsid nohup ./autopush.sh >> runs_autopush.log 2>&1 &
jobb() {
  local s=$1 name=kub-s$1
  while pgrep -f "horn_evolve.py --name $name " >/dev/null; do sleep 60; done
  if [ ! -f runs/$name/evolution.md ]; then
    local resume=""; [ -f runs/$name/state.json ] && resume="--resume"
    nice -n 10 python3 horn_evolve.py --name $name --seed $s --generations 20 --lifetime 3000 --kub --workers 1 $resume >> runs_${name//-/_}.log 2>&1
  fi
}
export -f jobb
printf '%s\n' 1 2 | xargs -P 2 -I{} bash -c 'jobb {}'
echo KUB_DONE >> runs_kub.log
}
main "$@"
exit
