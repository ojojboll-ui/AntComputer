#!/bin/bash
# Riktiga, blandade och planterade priser, fem frön var (30 körningar). Klara hoppas över.
# ./queue_metall.sh 4            guld och koppar per månad
# ./queue_metall.sh 4 olja gas   olja och naturgas per dag
main() {
[ $# -ge 2 ] || set -- "${1:-4}" guld koppar
cd "$(dirname "$0")"
for s in 1 2 3 4 5; do for m in "${@:2}"; do for k in riktig blandad planterad; do echo $m $k $s; done; done; done |
xargs -P "${1:-4}" -L 1 bash -c '[ -f runs/metall-$0-$1-s$2/state.json ] || nice -n 10 python3 metall_evolve.py --metall $0 --slag $1 --seed $2 --workers 1 >> runs_metall.log 2>&1'
echo METALL_DONE >> runs_metall.log
}
main "$@"
exit
