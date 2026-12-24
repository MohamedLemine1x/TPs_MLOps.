#!/bin/zsh
# capturer.sh <nom-de-capture> <commande...>
# Rejoue la commande, affiche l'invite reelle et archive tout dans captures/<nom>.txt
nom=$1; shift
cd "$(dirname "$0")/.."
fichier="captures/${nom}.txt"
invite="$(whoami)@$(hostname -s) projet-medicaments %"
{
  echo "$invite $*"
  setopt pipefail
  eval "$@" 2>&1
  code=$?
  echo "$invite echo \$?"
  echo "$code"
} | tee "$fichier"
