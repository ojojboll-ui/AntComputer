#!/bin/bash
# Kontrollen som saknades: hjälper Cauchy-hoppen lika mycket utan minne?
#   1. Baldwin + Cauchy-mutationer, inget minne, frö 1-10
#   2. Baldwin + Cauchy-mutationer + 4 minnesceller, frö 6-10 (frö 1-5 finns redan), så att
#      båda grupperna får 10 frön och kan jämföras parvis.
# Ordningen gör att en första jämförelse (frö 1-5) finns så tidigt som möjligt.
# Tål omstarter på samma sätt som queue_mem.sh. Allt ligger i main() så att en git pull som
# ändrar filen medan kön går inte påverkar den pågående kön.
main() {
cd "$(dirname "$0")"
pgrep -f autopush.sh >/dev/null || setsid nohup ./autopush.sh >> runs_autopush.log 2>&1 &
evo() {  # namn minne frö [extra flaggor]
  local name=$1 mem=$2 seed=$3; shift 3
  while pgrep -f "evolve.py --name $name " >/dev/null; do sleep 60; done
  [ -f runs/$name/evolution.md ] && return
  local resume=""
  [ -f runs/$name/state.json ] && resume="--resume"
  nice -n 10 python3 evolve.py --name $name --mode baldwin --seed $seed --mem $mem --generations 50 \
    --workers 1 --jumps cauchy "$@" $resume >> runs_${name//-/_}.log 2>&1
}
export -f evo
run() { [ $2 = 1 ] && echo evo-$1 || echo evo-$1-s$2; }
{ for s in 1 2 3 4 5; do echo "evo $(run baldwin-cauchy $s) 0 $s"; done
  for s in 6 7 8 9 10; do echo "evo $(run baldwin-cauchy $s) 0 $s"; echo "evo $(run baldwin-mem4-cauchy $s) 4 $s"; done; } \
  | xargs -P 4 -L 1 bash -c '"$@"' _
{ echo "## Cauchy-hopp: med mot utan minne (10 frön)"; python3 seed_stats.py baldwin-mem4-cauchy baldwin-cauchy $(seq 1 10); echo
  echo "## Utan minne: Cauchy-hopp mot vanliga steg (10 frön)"; python3 seed_stats.py baldwin-cauchy baldwin $(seq 1 10); echo
  echo "## Med minne: Cauchy-hopp mot vanliga steg (10 frön)"; python3 seed_stats.py baldwin-mem4-cauchy baldwin-mem4 $(seq 1 10); echo
} > runs_cauchy_stats.log 2>&1
echo CAUCHY_DONE >> runs_cauchy_stats.log
}
main "$@"
exit
