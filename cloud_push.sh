#!/bin/bash
# Molnkörningarna av kuben: pusha läget var 20:e minut så länge de går, och en sista gång när de är klara.
cd "$(dirname "$0")"
while :; do
  sleep "${1:-1200}"
  pgrep -f "^python3 horn_evolve.py --name kub-start" >/dev/null; going=$?
  git add -f runs/kub-start-s*/*
  git diff --cached --quiet || git commit -qm "Körtillstånd (molnet)" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01G4H1wmXB3gdSaxLBgEryXx"
  b=claude/virtual-ant-colony-solver-uvekcq
  for i in 1 2 3; do git pull -q --no-rebase --no-edit origin $b && git push -q origin $b && echo "$(date) pushat" && break; sleep 20; done
  [ $going -eq 0 ] || exit 0
done
