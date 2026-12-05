"""Convert the Maned map exports to a local, offline HTML map and a summary CSV."""

import csv
from decimal import Decimal
import json
from pathlib import Path


LABELS = {
    "en": {
        "title": "Search priorities from an LKP", "day": "Day", "layer": "Layer",
        "probability": "Cell probability", "elevation": "Mean elevation",
        "north": "North ↑", "east": "East →", "area": "Synthetic grid · 100 m per cell",
        "lkp": "Last known position", "river": "River", "trail": "Trail",
        "priority": "Cells enclosing at least 50% of modeled probability",
        "mobility": "Mobility", "terrain": "Terrain weight", "row": "Row", "col": "Column",
        "move_q": "Move per step", "river_bonus": "River attraction bonus",
        "peak": "Highest probability", "cells": "Priority cells", "mass": "Priority mass",
    },
    "pt-BR": {
        "title": "Áreas prioritárias a partir do LKP", "day": "Dia", "layer": "Camada",
        "probability": "Probabilidade por célula", "elevation": "Altitude média",
        "north": "Norte ↑", "east": "Leste →", "area": "Grade sintética · 100 m por célula",
        "lkp": "Última posição conhecida", "river": "Rio", "trail": "Trilha",
        "priority": "Células que somam pelo menos 50% da probabilidade modelada",
        "mobility": "Mobilidade", "terrain": "Peso do terreno", "row": "Linha", "col": "Coluna",
        "move_q": "Movimento por passo", "river_bonus": "Bônus de atração do rio",
        "peak": "Maior probabilidade", "cells": "Células prioritárias", "mass": "Massa prioritária",
    },
}


def read_grid(path, size):
    with path.open(newline="", encoding="ascii") as file:
        rows = [[Decimal(value) for value in row] for row in csv.reader(file)]
    if len(rows) != size or any(len(row) != size for row in rows):
        raise ValueError(f"Expected {size} × {size}: {path}")
    return rows


def flatten(grid):
    return [value for row in grid for value in row]


def summarize(grid):
    # Maned prints internal p / 10^4 in the CSV. Divide again by 10^4 for p.
    mass = [value / 10000 for value in flatten(grid)]
    if min(mass) < 0 or not Decimal("0.99975304") <= sum(mass) <= 1:
        raise ValueError("Invalid probability grid")
    ranked = sorted(range(441), key=lambda idx: (-mass[idx], idx))
    priority = []
    cumulative = Decimal(0)
    for idx in ranked:
        priority.append(idx)
        cumulative += mass[idx]
        if cumulative >= Decimal("0.5"):
            break
    peak_row, peak_col = divmod(ranked[0], 21)
    stats = (str(sum(mass)), peak_row, peak_col, str(mass[ranked[0]]),
             len(priority), str(cumulative))
    return stats, {"probability": list(map(float, mass)), "priority": priority}


def render(work, language, parameters):
    data = work / "dados"
    output = work / "saida"
    fine = read_grid(data / "altitude_fina.csv", 63)
    # Display-only mean of the nine altitude samples for each model cell.
    elevation = [
        float(sum(fine[i + di][j + dj] for di in range(3) for dj in range(3)) / 9)
        for i in range(0, 63, 3) for j in range(0, 63, 3)
    ]
    layers = {
        name: list(map(bool, flatten(read_grid(data / f"{name}.csv", 21))))
        for name in ("lkp", "rio", "trilha")
    }
    days = []
    with (output / "summary.csv").open("w", newline="", encoding="ascii") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("day", "total_mass", "peak_row", "peak_col", "peak_probability",
                         "priority_cells", "priority_mass"))
        for day in range(1, 8):
            stats, values = summarize(read_grid(output / f"mapa_d{day}.csv", 21))
            writer.writerow((day, *stats))
            values["stats"] = stats
            days.append(values)

    payload = {"days": days, "layers": layers, "elevation": elevation, "labels": LABELS[language],
               "parameters": parameters}
    template = Path(__file__).with_name("map.html").read_text(encoding="utf-8")
    page = (template.replace("__LANG__", language)
            .replace("__TITLE__", LABELS[language]["title"])
            .replace("__DATA__", json.dumps(payload, separators=(",", ":"))))
    (work / "map.html").write_text(page, encoding="utf-8")
