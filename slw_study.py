"""Vorgerechnete Studie: erzeugt `slw_study.json` (alle Messzahlen der README und der App stammen aus dieser Datei oder sind exakt gerechnet).

Aufruf (aus dem Demo-Ordner, ein Rechenkern, Zufall aus SplitMix64 mit `slw_random.fast_log`):
    python slw_study.py --part ladder      # Informationsleiter und Wechseln (Reiter 1 und 2), mehrere Minuten
    python slw_study.py --part noise       # Schätzfehler der Restarbeit (Reiter 1)
    python slw_study.py --part express     # Express-Spur (Reiter 3), mit Abstimmung auf getrennten Zufalls-Seeds
    python slw_study.py --part selfcheck   # kleine Kontrollwerte (die Tests rechnen sie neu)
    python slw_study.py --check            # rechnet je einen Lauf dreier Zellen neu und vergleicht mit der Datei
Jeder Teil schreibt nur seinen Abschnitt in die Datei. Zähleinheit: Wartezeit in Sekunden (Ankunft bis Bedienbeginn); die ersten 10 % der Kunden
jedes Laufs werden verworfen; je Zelle R gepaarte Läufe (gleiche Ankünfte und Warenkörbe für alle Regeln), Zufalls-Seeds 1000 + Lauf (Messung),
500 bis 502 (Abstimmung der Express-Spur)."""

import argparse
import json
import sys
import time
from pathlib import Path

import slw_constants as C
import slw_exact as X
import slw_model as M
import slw_sim as S
import slw_stats as T
from slw_random import Stream

ROOT = Path(__file__).resolve().parent
STUDY_PATH = ROOT / C.STUDY_FILE

RUNS = 10
MEASURE_SEED0 = 1000
TUNE_SEEDS = (500, 501, 502)
LADDER_MODELS = ("exp", "ln10", "ln15")
LADDER_C = C.LINIE_C
LADDER_RHO = C.RHOS
JOCKEY_Q = (0.25, 0.5, 0.75, 1.0)
NOISE_CELLS = (("ln10", 4), ("ln10", 10), ("ln10", 50), ("ln15", 4), ("ln15", 10))
NOISE_RHO = 0.9
EXPRESS_CELLS = (("ln10", 4), ("ln10", 10), ("ln15", 4), ("ln15", 10))
EXPRESS_RHOS = (0.8, 0.9)
EXPRESS_K_GRID = (3, 5, 10, 15, 20, 30)
EXPRESS_STD_K, EXPRESS_STD_N = 10, 1
EXPRESS_N = 100_000
EXPRESS_TUNE_N = 60_000
LOAD_LIMIT = 0.97          # eine Spur mit Last ab hier gilt als nicht stabil (die Wartezeit wächst mit der Lauflänge)


def ladder_n(c: int) -> int:
    return 200_000 if c <= 10 else 300_000


def noise_n(c: int) -> int:
    return 150_000


def kept(x, n: int):
    return x[int(C.BURN_FRACTION * n):]


def mean_of(x, n: int) -> float:
    k = kept(x, n)
    return sum(k) / len(k)


def p95_of(x, n: int) -> float:
    return T.quantile(kept(x, n), 0.95)


def share_of(flags, n: int) -> float:
    k = kept(flags, n)
    return sum(1 for f in k if f) / len(k)


def load(path: Path = STUDY_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save(data: dict, path: Path = STUDY_PATH) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _key(model: str, c: int, rho: float) -> str:
    return f"{model}|{c}|{rho}"


def attentive_flags(uf, q: float):
    return [x < q for x in uf]


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Teil 1: Informationsleiter und Wechseln
# ---------------------------------------------------------------------------------------------------------------------------------------------
def measure_ladder_cell(model_name: str, c: int, rho: float, runs: int = RUNS, n: int | None = None, seed0: int = MEASURE_SEED0, jockey_qs: tuple | None = None) -> dict:
    """Eine Zelle (Modell, Kassenzahl, Last): R gepaarte Läufe der Regeln Köpfe, Artikel (nur Warenkorb), gemeinsame Schlange (= Restarbeit) und Wechseln
    mit den Anteilen `jockey_qs` (Standard: JOCKEY_Q bis 50 Kassen, sonst keine)."""
    model = M.get_model(model_name)
    n = n or ladder_n(c)
    qs = (JOCKEY_Q if c <= 50 else ()) if jockey_qs is None else tuple(jockey_qs)
    cell = {"model": model_name, "c": c, "rho": rho, "runs": runs, "n": n, "seeds": [seed0 + r for r in range(runs)],
            "heads": [], "pooled": [], "regret_heads": [], "p95_heads": [], "p95_pooled": []}
    if model.has_items:
        cell.update({"items": [], "regret_items": []})
    do_jockey = bool(qs)
    if do_jockey:
        cell["jockey"] = {str(q): {"wait": [], "p95": [], "moves": []} for q in qs}
    for r in range(runs):
        inp = M.make_inputs(model, rho, c, n, seed0 + r)
        w_h, rg_h = S.sim_lanes("heads", c, inp.arr, inp.items, inp.svc, inp.u)
        w_p = S.sim_pooled(c, inp.arr, inp.svc)
        cell["heads"].append(mean_of(w_h, n))
        cell["pooled"].append(mean_of(w_p, n))
        cell["regret_heads"].append(share_of(rg_h, n))
        cell["p95_heads"].append(p95_of(w_h, n))
        cell["p95_pooled"].append(p95_of(w_p, n))
        if model.has_items:
            w_i, rg_i = S.sim_lanes("items", c, inp.arr, inp.items, inp.svc, inp.u)
            cell["items"].append(mean_of(w_i, n))
            cell["regret_items"].append(share_of(rg_i, n))
        if do_jockey:
            for q in qs:
                w_j, moves = S.sim_jockey(c, inp.arr, inp.svc, inp.u, attentive_flags(inp.uf, q))
                d = cell["jockey"][str(q)]
                d["wait"].append(mean_of(w_j, n))
                d["p95"].append(p95_of(w_j, n))
                d["moves"].append(moves / n)
    return cell


def part_ladder(data: dict, only=None) -> None:
    data.setdefault("ladder", {})
    for model_name in LADDER_MODELS:
        for c in LADDER_C:
            if model_name == "ln15" and c == 200:
                continue          # schwerer Tail bei 200 Kassen: nicht gemessen (Rechenzeit, die Zellen wären kaum messbar)
            for rho in LADDER_RHO:
                key = _key(model_name, c, rho)
                if only and key not in only:
                    continue
                if key in data["ladder"]:
                    continue
                t0 = time.perf_counter()
                data["ladder"][key] = measure_ladder_cell(model_name, c, rho)
                save(data)
                print(f"ladder {key}: {time.perf_counter() - t0:.0f} s", flush=True)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Teil 2: Schätzfehler der Restarbeit
# ---------------------------------------------------------------------------------------------------------------------------------------------
def measure_noise_cell(model_name: str, c: int, rho: float = NOISE_RHO, runs: int = RUNS, n: int | None = None, seed0: int = MEASURE_SEED0,
                       sigmas: tuple = C.SIGMAS) -> dict:
    """Restarbeit mit Schätzfehler σ (Rechenregel in `slw_sim.sim_lanes`, Strom 7 000 000 + Zufalls-Seed) neben Köpfe, Artikel und gemeinsamer Schlange."""
    model = M.get_model(model_name)
    n = n or noise_n(c)
    cell = {"model": model_name, "c": c, "rho": rho, "runs": runs, "n": n, "seeds": [seed0 + r for r in range(runs)],
            "pooled": [], "heads": [], "items": [], "sigma": {str(s): [] for s in sigmas}}
    for r in range(runs):
        inp = M.make_inputs(model, rho, c, n, seed0 + r)
        cell["pooled"].append(mean_of(S.sim_pooled(c, inp.arr, inp.svc), n))
        cell["heads"].append(mean_of(S.sim_lanes("heads", c, inp.arr, inp.items, inp.svc, inp.u)[0], n))
        cell["items"].append(mean_of(S.sim_lanes("items", c, inp.arr, inp.items, inp.svc, inp.u)[0], n))
        for s in sigmas:
            noise = Stream(7_000_000 + seed0 + r)        # eigener Strom für die Schätzfehler, je Lauf gleich für alle σ
            w = S.sim_lanes("workload", c, inp.arr, inp.items, inp.svc, inp.u, noise=noise, sigma=s)[0]
            cell["sigma"][str(s)].append(mean_of(w, n))
    return cell


def part_noise(data: dict) -> None:
    data.setdefault("noise", {})
    for model_name, c in NOISE_CELLS:
        key = _key(model_name, c, NOISE_RHO)
        if key in data["noise"]:
            continue
        t0 = time.perf_counter()
        data["noise"][key] = measure_noise_cell(model_name, c)
        save(data)
        print(f"noise {key}: {time.perf_counter() - t0:.0f} s", flush=True)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Teil 3: Express-Spur
# ---------------------------------------------------------------------------------------------------------------------------------------------
def express_stable(model_name: str, rho: float, c: int, k: int, n_exp: int, mode: str) -> bool:
    """Notwendige Bedingung für Stabilität (exakte Lasten): normale Kassen mit der Last der großen Körbe unter LOAD_LIMIT; bei strikter Express-Spur auch die Express-Kassen."""
    if mode == "priority":
        return True
    ex, nl = X.express_loads(model_name, rho, c, k, n_exp, strict=(mode == "strict"))
    return nl < LOAD_LIMIT and (ex is None or ex < LOAD_LIMIT)


def run_express(mode: str, model: M.Model, c: int, inp: M.Inputs, k: int, n_exp: int, n: int) -> dict:
    """Ein Lauf einer Express-Konfiguration: Mittel der Wartezeit insgesamt, der Kleinen (Korb bis k Artikel), der Großen, p95."""
    if mode == "priority":
        small = [it <= k for it in inp.items]
        w = S.sim_pooled_priority(c, inp.arr, inp.svc, small)
    else:
        w = S.sim_lanes("express", c, inp.arr, inp.items, inp.svc, inp.u, k=k, n_exp=n_exp, strict=(mode == "strict"))[0]
    return split_waits(w, inp.items, k, n)


def split_waits(w, items, k: int, n: int) -> dict:
    b = int(C.BURN_FRACTION * n)
    ws, wi = w[b:], items[b:]
    small = [x for x, it in zip(ws, wi) if it <= k]
    big = [x for x, it in zip(ws, wi) if it > k]
    return {"wait": sum(ws) / len(ws), "small": sum(small) / len(small) if small else None, "large": sum(big) / len(big) if big else None,
            "p95": T.quantile(ws, 0.95), "share_small": len(small) / len(ws)}


def measure_express_config(model_name: str, c: int, rho: float, mode: str, k: int, n_exp: int, runs: int, n: int, seed0: int) -> dict:
    """Eine Express-Konfiguration auf `runs` gepaarten Läufen, mit der Wahl nach Köpfen ohne Express als Gegenstück auf denselben Ankünften (für die Live-Rechnung)."""
    model = M.get_model(model_name)
    out = {"model": model_name, "c": c, "rho": rho, "mode": mode, "k": k, "n_exp": n_exp, "runs": [], "baseline": []}
    for r in range(runs):
        inp = M.make_inputs(model, rho, c, n, seed0 + r)
        w_h = S.sim_lanes("heads", c, inp.arr, inp.items, inp.svc, inp.u)[0]
        base = split_waits(w_h, inp.items, k, n)
        res = run_express(mode, model, c, inp, k, n_exp, n)
        out["baseline"].append(base)
        out["runs"].append(res)
    return out


def express_grid(c: int):
    n_max = 2 if c <= 4 else C.EXPRESS_N_MAX
    return [(k, n_exp) for n_exp in range(1, n_max + 1) for k in EXPRESS_K_GRID]


def tune_express(model_name: str, c: int, rho: float, mode: str) -> tuple[int, int, float]:
    """Wählt (k, n_exp) mit der kleinsten mittleren Wartezeit auf den Abstimmungs-Seeds (500 bis 502, kürzere Läufe), nur unter stabilen Einstellungen."""
    model = M.get_model(model_name)
    inputs = [M.make_inputs(model, rho, c, EXPRESS_TUNE_N, s) for s in TUNE_SEEDS]
    best = None
    grid = [(k, 1) for k in EXPRESS_K_GRID] if mode == "priority" else express_grid(c)
    for k, n_exp in grid:
        if not express_stable(model_name, rho, c, k, n_exp, mode):
            continue
        val = sum(run_express(mode, model, c, inp, k, n_exp, EXPRESS_TUNE_N)["wait"] for inp in inputs) / len(inputs)
        if best is None or val < best[2]:
            best = (k, n_exp, val)
    return best


def measure_express_cell(model_name: str, c: int, rho: float, runs: int = RUNS, n: int = EXPRESS_N, seed0: int = MEASURE_SEED0) -> dict:
    model = M.get_model(model_name)
    cell = {"model": model_name, "c": c, "rho": rho, "runs": runs, "n": n, "seeds": [seed0 + r for r in range(runs)],
            "tune_seeds": list(TUNE_SEEDS), "tune_n": EXPRESS_TUNE_N, "k_grid": list(EXPRESS_K_GRID), "std": {"k": EXPRESS_STD_K, "n_exp": EXPRESS_STD_N}}
    configs = {}
    tune_wait = {}
    for mode in ("strict", "free", "priority"):
        configs[f"std_{mode}"] = (mode, EXPRESS_STD_K, EXPRESS_STD_N)
        t = tune_express(model_name, c, rho, mode)
        cell[f"tuned_{mode}"] = None
        if t:
            configs[f"tuned_{mode}"] = (mode, t[0], t[1])
            tune_wait[f"tuned_{mode}"] = t[2]
    results = {name: [] for name in configs}
    base = {"heads": [], "pooled": []}
    for r in range(runs):
        inp = M.make_inputs(model, rho, c, n, seed0 + r)
        w_h = S.sim_lanes("heads", c, inp.arr, inp.items, inp.svc, inp.u)[0]
        base["heads"].append(split_waits(w_h, inp.items, EXPRESS_STD_K, n))
        base["pooled"].append(split_waits(S.sim_pooled(c, inp.arr, inp.svc), inp.items, EXPRESS_STD_K, n))
        for name, (mode, k, n_exp) in configs.items():
            results[name].append(run_express(mode, model, c, inp, k, n_exp, n))
            results[name][-1]["heads_small"] = split_waits(w_h, inp.items, k, n)["small"]      # Köpfe ohne Express, gleiche Aufteilung nach k
            results[name][-1]["heads_large"] = split_waits(w_h, inp.items, k, n)["large"]
            results[name][-1]["heads_wait"] = base["heads"][-1]["wait"]
    cell["baseline"] = base
    for name, (mode, k, n_exp) in configs.items():
        ex, nl = X.express_loads(model_name, rho, c, k, n_exp, strict=(mode == "strict")) if mode != "priority" else (None, None)
        cell[name] = {"mode": mode, "k": k, "n_exp": n_exp, "stable": express_stable(model_name, rho, c, k, n_exp, mode),
                      "load_express": ex, "load_normal": nl, "tune_wait": tune_wait.get(name), "runs": results[name]}
    return cell


def part_express(data: dict) -> None:
    data.setdefault("express", {})
    for model_name, c in EXPRESS_CELLS:
        for rho in EXPRESS_RHOS:
            key = _key(model_name, c, rho)
            if key in data["express"]:
                continue
            t0 = time.perf_counter()
            data["express"][key] = measure_express_cell(model_name, c, rho)
            save(data)
            print(f"express {key}: {time.perf_counter() - t0:.0f} s", flush=True)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Kontrollwerte und Prüfung
# ---------------------------------------------------------------------------------------------------------------------------------------------
SELFCHECK_CELLS = (("ln10", 4, 0.9), ("ln15", 10, 0.95), ("exp", 6, 0.8))
SELFCHECK_N, SELFCHECK_SEED = 3000, 424242


def selfcheck_values() -> dict:
    """Kleine Kontrolle (3000 Kunden, ein Zufalls-Seed): die Tests rechnen sie neu und vergleichen mit der Datei (Band, nicht Bit für Bit)."""
    out = {}
    for model_name, c, rho in SELFCHECK_CELLS:
        model = M.get_model(model_name)
        inp = M.make_inputs(model, rho, c, SELFCHECK_N, SELFCHECK_SEED)
        n = SELFCHECK_N
        w_h = S.sim_lanes("heads", c, inp.arr, inp.items, inp.svc, inp.u)[0]
        w_p = S.sim_pooled(c, inp.arr, inp.svc)
        w_j, moves = S.sim_jockey(c, inp.arr, inp.svc, inp.u, attentive_flags(inp.uf, 1.0))
        out[_key(model_name, c, rho)] = {"heads": mean_of(w_h, n), "pooled": mean_of(w_p, n), "jockey": mean_of(w_j, n), "moves": moves,
                                         "arrival_last": inp.arr[-1], "items_sum": sum(inp.items)}
    return out


def part_selfcheck(data: dict) -> None:
    data["selfcheck"] = {"n": SELFCHECK_N, "seed": SELFCHECK_SEED, "cells": selfcheck_values()}
    save(data)


def check_full() -> int:
    """Rechnet den ersten Lauf dreier Zellen der Datei neu (volle Länge) und vergleicht (relative Toleranz 1e-9)."""
    data = load()
    bad = 0
    for key in ("ln10|4|0.9", "exp|10|0.9", "ln15|10|0.95"):
        cell = data["ladder"][key]
        new = measure_ladder_cell(cell["model"], cell["c"], cell["rho"], runs=1, n=cell["n"], jockey_qs=())
        for name in ("heads", "pooled"):
            a, b = cell[name][0], new[name][0]
            ok = abs(a - b) <= 1e-9 * max(1.0, abs(a))
            print(f"{key} {name}: Datei {a!r} neu {b!r} {'ok' if ok else 'ABWEICHUNG'}")
            bad += 0 if ok else 1
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", choices=("ladder", "noise", "express", "selfcheck"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--only", nargs="*", help="nur diese Zellenschlüssel (ladder), z. B. ln10|4|0.9")  # lint-ok: dezimalpunkt (Schlüssel der Datei)
    args = ap.parse_args(argv)
    if args.check:
        return 1 if check_full() else 0
    if not args.part:
        ap.error("--part oder --check angeben")
    data = load()
    data.setdefault("meta", {"runs": RUNS, "burn": C.BURN_FRACTION, "measure_seed0": MEASURE_SEED0, "tune_seeds": list(TUNE_SEEDS),
                             "jockey_q": list(JOCKEY_Q), "sigmas": list(C.SIGMAS), "unit": "Wartezeit in Sekunden (Ankunft bis Bedienbeginn)"})
    if args.part == "ladder":
        part_ladder(data, only=set(args.only) if args.only else None)
    elif args.part == "noise":
        part_noise(data)
    elif args.part == "express":
        part_express(data)
    else:
        part_selfcheck(data)
    save(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
