"""Prepare inputs and run either the teaching model or the original."""

import argparse
import csv
import json
from pathlib import Path
import re
import subprocess

from render_map import render


REPO = Path(__file__).resolve().parents[3]
WORK_ROOT = Path(__file__).resolve().parents[1] / "work"
SIZE = 21
CHECKS = ("drenagem_ok", "linhas_ok", "lkp_ok", "P_ok", "P_estocastica", "massa_ok")


def run_maned(source, work, log_name, *arguments):
    log_path = work / log_name
    with log_path.open("w", encoding="utf-8") as log:
        result = subprocess.run(
            ["maned-run", str(REPO / source), *arguments],
            cwd=work, stdout=log, stderr=subprocess.STDOUT,
        )
    if result.returncode:
        raise SystemExit(f"{source}: exit {result.returncode} ({log_path})")
    return log_path.read_text(encoding="utf-8")


def prepare(work, lkp):
    point = json.loads(lkp.read_text(encoding="utf-8"))
    row, column = point["row"], point["column"]
    if any(type(index) is not int or not 0 <= index < SIZE for index in (row, column)):
        raise SystemExit("LKP: row/column must be integers in 0..20")
    (work / "dados").mkdir(parents=True, exist_ok=True)
    run_maned("sintetico.mnd", work, "prepare.log")
    with (work / "dados/lkp.csv").open("w", newline="", encoding="ascii") as file:
        writer = csv.writer(file, lineterminator="\n")
        for i in range(SIZE):
            writer.writerow("1.0000" if (i, j) == (row, column) else "0.0000"
                            for j in range(SIZE))
    print(work / "dados")


def model_output_dir(work):
    if not (work / "dados/lkp.csv").is_file():
        raise SystemExit("Run prepare first.")
    (work / "saida").mkdir(exist_ok=True)


def check_outputs(log, names, log_path):
    for name in names:
        match = re.search(rf"^{name} : \[1\] = \[1\]$", log, re.MULTILINE)
        if not match:
            raise SystemExit(f"{name}: FAIL ({log_path})")
        print(match.group())


def run(work, mobility, terrain, language):
    if not 0 <= mobility <= 800 or not 0 <= terrain <= 10000:
        raise SystemExit("mobility-q: 0..800; terrain-q: 0..10000")
    model_output_dir(work)
    log = run_maned("resgate.mnd", work, "run.log", "--verify",
                    "--in", f"mobilidade={mobility}", "--in", f"terreno={terrain}")
    check_outputs(log, CHECKS, work / "run.log")
    if "verify: PASS" not in log:
        raise SystemExit(f"verify: FAIL ({work / 'run.log'})")
    print("verify: PASS")
    render(work, language, [("mobility", mobility / 10000), ("terrain", terrain / 10000)])
    print(work / "map.html")


def build(work, source, move, river_bonus, language):
    if not 0 <= move <= 10000 or not 0 <= river_bonus <= 20000:
        raise SystemExit("move-q: 0..10000; river-bonus-q: 0..20000")
    model_output_dir(work)
    log = run_maned(source.resolve(), work, "build.log",
                    "--in", f"move_q={move}", "--in", f"river_bonus_q={river_bonus}")
    check_outputs(log, ("lkp_ok", "rows_ok", "mass_ok"), work / "build.log")
    render(work, language, [("move_q", move / 10000), ("river_bonus", river_bonus / 10000)])
    print(work / "map.html")


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_args = commands.add_parser("prepare")
    prepare_args.add_argument("work", type=Path)
    prepare_args.add_argument("--lkp", type=Path, required=True)
    build_args = commands.add_parser("build")
    build_args.add_argument("work", type=Path)
    build_args.add_argument("--source", type=Path, default=Path(__file__).with_name("search.mnd"))
    build_args.add_argument("--move-q", type=int, default=6250)
    build_args.add_argument("--river-bonus-q", type=int, default=20000)
    build_args.add_argument("--lang", choices=("en", "pt-BR"), required=True)
    run_args = commands.add_parser("run")
    run_args.add_argument("work", type=Path)
    run_args.add_argument("--mobility-q", type=int, default=500)
    run_args.add_argument("--terrain-q", type=int, default=10000)
    run_args.add_argument("--lang", choices=("en", "pt-BR"), required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    if WORK_ROOT not in work.parents:
        parser.error(f"Choose a scenario directory under {WORK_ROOT}.")
    if args.command == "prepare":
        prepare(work, args.lkp)
    elif args.command == "build":
        build(work, args.source, args.move_q, args.river_bonus_q, args.lang)
    else:
        run(work, args.mobility_q, args.terrain_q, args.lang)


if __name__ == "__main__":
    main()
