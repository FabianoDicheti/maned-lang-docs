#!/bin/sh
# check.sh - roda todos os programas do tutorial e compara com esperado/.
#
#   sh check.sh            confere tudo
#   sh check.sh --update   regrava esperado/ a partir desta execucao
#
# Acha o maned-run em $MANED_BIN ou no PATH. A parte em Python so roda se
# houver python3.
set -u
cd "$(dirname "$0")"

if [ -n "${MANED_BIN:-}" ]; then RUN="$MANED_BIN/maned-run"
elif command -v maned-run >/dev/null 2>&1; then RUN=maned-run
else echo "maned-run nao encontrado: instale o Maned 0.4.3+ ou defina MANED_BIN" >&2; exit 2
fi

UPDATE=0; [ "${1:-}" = "--update" ] && UPDATE=1
ok=0; bad=0

# norm: a trava de overflow cita um valor interno (`value v78 -> 'fat_passo$57$...'`).
# Esse rotulo vem do compilador e muda quando o fonte muda, entao e apagado dos
# dois lados; a op, o valor e a faixa int32 continuam sendo comparados.
norm() { sed "s/(value v[0-9]* -> '[^']*')/(value <internal>)/"; }

# compara <nome> <comando...>: roda e compara com esperado/<nome>.out
compara() {
  name=$1; shift
  out=$("$@" 2>&1 | tr -d '\r')
  if [ "$UPDATE" = 1 ]; then
    printf '%s\n' "$out" > "esperado/$name.out"; echo "  gravou esperado/$name.out"; return
  fi
  want=$(norm < "esperado/$name.out")
  if [ "$(printf '%s\n' "$out" | norm)" = "$want" ]; then
    ok=$((ok + 1)); echo "  ok    $name"
  else
    bad=$((bad + 1)); echo "  FALHA $name"
    tmp=$(mktemp); printf '%s\n' "$want" > "$tmp"
    printf '%s\n' "$out" | norm | diff -u "$tmp" - | head -20; rm -f "$tmp"
  fi
}

echo "programas"
for f in 0*.mnd; do compara "${f%.mnd}" "$RUN" "$f"; done
compara 06_numerais.x10        "$RUN" 06_numerais.mnd --in x=10
compara 08_combustivel.fatorial_7    "$RUN" 08_combustivel.mnd --flow fatorial --in n=7
compara 08_combustivel.fatorial_13   "$RUN" 08_combustivel.mnd --flow fatorial --in n=13
compara 08_combustivel.fatorial_13_trap "$RUN" 08_combustivel.mnd --flow fatorial --in n=13 --trap-overflow
compara 08_combustivel.direto_12      "$RUN" 08_combustivel.mnd --flow fatorial_direto --in n=12
compara 08_combustivel.fibonacci_31   "$RUN" 08_combustivel.mnd --flow fibonacci --in k=31

if command -v python3 >/dev/null 2>&1; then
  compara 07_mockingbird python3 -I 07_mockingbird.py
else
  echo "  pulou 07_mockingbird (sem python3)"
fi

[ "$UPDATE" = 1 ] && exit 0

echo "recusados (cada um TEM que ser recusado, com a mensagem da primeira linha)"
for f in recusados/*.mnd; do
  want=$(sed -n '1s/^# ESPERA: //p' "$f")
  if out=$("$RUN" "$f" 2>&1); then
    bad=$((bad + 1)); echo "  FALHA $f rodou, e nao podia"
  elif printf '%s' "$out" | grep -qF -- "$want"; then
    ok=$((ok + 1)); echo "  ok    $f"
  else
    bad=$((bad + 1)); echo "  FALHA $f recusou com outra mensagem:"; echo "        $out"
  fi
done

echo "$ok ok, $bad falha(s)"
[ "$bad" = 0 ]
