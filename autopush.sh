#!/bin/bash
# Pushar körtillståndet till GitHub med jämna mellanrum, så att resultaten syns utan handpåläggning.
# Startas av queue_mem.sh. Kräver att git kan pusha utan lösenord (t.ex. efter `gh auth setup-git`).
# Allt ligger i main() så att bash har läst in hela skriptet innan det körs: en git pull som
# ändrar den här filen under körningen påverkar då inte den pågående loopen.
main() {
  cd "$(dirname "$0")"
  local every=${1:-10800}   # sekunder mellan varje push (standard 3 timmar)
  while true; do
    push_once
    pgrep -f queue_mem.sh >/dev/null || { push_once; exit 0; }   # kön klar: en sista push och sluta
    sleep "$every"
  done
}
push_once() {
  echo "=== $(date '+%F %T')"
  shopt -s nullglob   # mönster utan träffar försvinner i stället för att stoppa hela git add
  local files=(runs/evo-*mem4*/*.npy runs/evo-*mem4*/state.json runs/evo-*mem4*/*.md runs/evo-*mem4*/*.json)
  shopt -u nullglob
  [ ${#files[@]} -gt 0 ] && git add -f -- "${files[@]}"
  git commit -q -m "Körtillstånd (automatiskt)" || echo "inget nytt att committa"
  if ! git pull -q --no-rebase --no-edit; then
    echo "git pull misslyckades, avbryter sammanslagningen och försöker igen nästa gång"
    git merge --abort 2>/dev/null
    return
  fi
  git push -q && echo "pushat" || echo "git push misslyckades"
}
main "$@"
exit
