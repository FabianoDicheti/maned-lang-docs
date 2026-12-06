#!/bin/sh
# check.sh - run every program of the tutorial and compare with expected/.
#
#   sh check.sh            check everything
#   sh check.sh --update   rewrite expected/ from the current run
#
# Finds maned-run in $MANED_BIN or on the PATH. The Python part runs only if
# python3 is installed.
set -u
cd "$(dirname "$0")"

if [ -n "${MANED_BIN:-}" ]; then RUN="$MANED_BIN/maned-run"
elif command -v maned-run >/dev/null 2>&1; then RUN=maned-run
else echo "maned-run not found: install Maned 0.4.3+ or set MANED_BIN" >&2; exit 2
fi

UPDATE=0; [ "${1:-}" = "--update" ] && UPDATE=1
ok=0; bad=0

# norm: the overflow trap names an internal value (`value v78 -> 'fact_step$47$...'`).
# That label comes from the compiler and shifts when the source does, so it is
# blanked on both sides; the op, the value and the int32 range are still compared.
norm() { sed "s/(value v[0-9]* -> '[^']*')/(value <internal>)/"; }

# compare <name> <command...>: run, then compare with expected/<name>.out
compare() {
  name=$1; shift
  out=$("$@" 2>&1 | tr -d '\r')
  if [ "$UPDATE" = 1 ]; then
    printf '%s\n' "$out" > "expected/$name.out"; echo "  wrote expected/$name.out"; return
  fi
  want=$(norm < "expected/$name.out")
  if [ "$(printf '%s\n' "$out" | norm)" = "$want" ]; then
    ok=$((ok + 1)); echo "  ok    $name"
  else
    bad=$((bad + 1)); echo "  FAIL  $name"
    tmp=$(mktemp); printf '%s\n' "$want" > "$tmp"
    printf '%s\n' "$out" | norm | diff -u "$tmp" - | head -20; rm -f "$tmp"
  fi
}

echo "programs"
for f in 0*.mnd; do compare "${f%.mnd}" "$RUN" "$f"; done
compare 06_numerals.x10        "$RUN" 06_numerals.mnd --in x=10
compare 08_fuel.factorial_7    "$RUN" 08_fuel.mnd --flow factorial --in n=7
compare 08_fuel.factorial_13   "$RUN" 08_fuel.mnd --flow factorial --in n=13
compare 08_fuel.factorial_13_trap "$RUN" 08_fuel.mnd --flow factorial --in n=13 --trap-overflow
compare 08_fuel.direct_12      "$RUN" 08_fuel.mnd --flow factorial_direct --in n=12
compare 08_fuel.fibonacci_31   "$RUN" 08_fuel.mnd --flow fibonacci --in k=31

if command -v python3 >/dev/null 2>&1; then
  compare 07_mockingbird python3 -I 07_mockingbird.py
else
  echo "  skip  07_mockingbird (no python3)"
fi

[ "$UPDATE" = 1 ] && exit 0

echo "refused (each one MUST be refused, with the message on its first line)"
for f in refused/*.mnd; do
  want=$(sed -n '1s/^# EXPECT: //p' "$f")
  if out=$("$RUN" "$f" 2>&1); then
    bad=$((bad + 1)); echo "  FAIL  $f ran, and it must not"
  elif printf '%s' "$out" | grep -qF -- "$want"; then
    ok=$((ok + 1)); echo "  ok    $f"
  else
    bad=$((bad + 1)); echo "  FAIL  $f refused with another message:"; echo "        $out"
  fi
done

echo "$ok ok, $bad failed"
[ "$bad" = 0 ]
