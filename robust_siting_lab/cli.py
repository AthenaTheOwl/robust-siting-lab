from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from robust_siting_lab.model import load_instance, solve_instance
from robust_siting_lab.scoring import compute_regret, weight_sensitivity


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INSTANCE = ROOT / "benchmarks" / "toy_public.json"
DEFAULT_RESULT = ROOT / "results" / "toy_public.json"
DEFAULT_REPORT = ROOT / "reports" / "toy_public.jsonl"


def _write_outputs(instance_path: Path, result_path: Path, report_path: Path) -> dict:
    instance = load_instance(instance_path)
    solution = solve_instance(instance)
    regret = compute_regret(solution)
    payload = {
        "solution": solution,
        "regret": regret,
        "weight_sensitivity": weight_sensitivity(instance),
    }
    result_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report_path.write_text(json.dumps(regret, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def _validate(_args: argparse.Namespace) -> int:
    required = [
        ROOT / "PRODUCT_BRIEF.md",
        ROOT / "SYSTEM_MAP.md",
        ROOT / "STATUS.md",
        ROOT / "README.md",
        ROOT / "pyproject.toml",
        ROOT / "benchmarks" / "schema.json",
        DEFAULT_INSTANCE,
    ]
    missing = [path.as_posix() for path in required if not path.exists()]
    if missing:
        raise SystemExit("missing required files: " + ", ".join(missing))
    payload = _write_outputs(DEFAULT_INSTANCE, DEFAULT_RESULT, DEFAULT_REPORT)
    if payload["regret"]["announced_regret"] < 0:
        raise SystemExit("announced_regret must be non-negative")
    for line in DEFAULT_REPORT.read_text(encoding="utf-8").splitlines():
        json.loads(line)
    print(
        "OK "
        f"instance={payload['solution']['instance_id']} "
        f"selected={payload['solution']['selected_site']} "
        f"announced_regret={payload['regret']['announced_regret']}"
    )
    return 0


def _solve(args: argparse.Namespace) -> int:
    instance = Path(args.instance)
    bundled = instance.resolve() == DEFAULT_INSTANCE.resolve()
    if args.out:
        result = Path(args.out)
    elif bundled:
        result = DEFAULT_RESULT
    else:
        result = instance.with_name(f"{instance.stem}.result.json")
    if bundled and result.resolve() == DEFAULT_RESULT.resolve():
        report = DEFAULT_REPORT
    else:
        report = result.with_name(f"{result.stem}.report.jsonl")
    if instance.resolve() in {result.resolve(), report.resolve()}:
        raise SystemExit("choose an output path distinct from the input instance")
    try:
        payload = _write_outputs(instance, result, report)
    except OSError as exc:
        # missing file, a directory in place of the file, permission denied
        raise SystemExit(f"cannot read instance {args.instance}: {exc}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"instance {args.instance} is not valid JSON: {exc}")
    except KeyError as exc:
        # solve_instance indexes required keys directly; name the missing one
        raise SystemExit(f"instance {args.instance} is missing required key: {exc.args[0]}")
    print(json.dumps(payload["solution"], indent=2, sort_keys=True))
    return 0


def _load_result(result_path: Path) -> dict:
    """Read the committed solution if present, else solve the default instance."""
    if result_path.is_file():
        return json.loads(result_path.read_text(encoding="utf-8"))
    instance = load_instance(DEFAULT_INSTANCE)
    solution = solve_instance(instance)
    return {
        "solution": solution,
        "regret": compute_regret(solution),
        "weight_sensitivity": weight_sensitivity(instance),
    }


def _show(_args: argparse.Namespace) -> int:
    """Print a readable, ranked siting result (no args needed)."""
    payload = _load_result(DEFAULT_RESULT)
    solution = payload["solution"]
    regret = payload["regret"]
    rows = solution["scored_sites"]  # already sorted lowest-cost first
    selected = solution["selected_site"]
    announced = solution["announced_site"]

    print(f"robust-siting-lab - joint grid/water/silicon siting risk, instance={solution['instance_id']}")
    if solution["instance_id"] == "toy_public":
        print("Illustrative sites and risk inputs. Arizona is the benchmark's assumed choice.")
    print(f"{len(rows)} candidate site(s), ranked by expected cost (lower is better)\n")
    header = f"{'rank':>4}  {'site':<14} {'expected cost':>14}   note"
    print(header)
    print("-" * len(header))
    for i, row in enumerate(rows, start=1):
        site = row["site_id"]
        marks = []
        if site == selected:
            marks.append("optimal")
        if site == announced:
            marks.append("announced")
        note = ", ".join(marks)
        print(f"{i:>4}  {site:<14} {row['expected_cost']:>14.3f}   {note}")

    print(
        f"\nlowest expected cost: {selected} at {solution['selected_expected_cost']:.3f}."
    )
    if announced == selected:
        print("the announced choice is the optimal site — zero regret.")
    else:
        print(
            f"announced choice {announced} costs {solution['announced_expected_cost']:.3f}, "
            f"carrying regret of {regret['announced_regret']:.3f} "
            f"({100 * regret['announced_regret'] / solution['selected_expected_cost']:.1f}% over optimal) "
            f"versus picking {selected}."
        )

    sensitivity = payload.get("weight_sensitivity")
    if sensitivity:
        print(
            "\nthat percentage depends on the hand-set weights. scaling the "
            f"{'/'.join(sensitivity['scaled_weights'])} weights together "
            f"({'/'.join(sensitivity['fixed_weights'])} held fixed):"
        )
        for row in sensitivity["grid"]:
            pct = row["announced_regret_pct"]
            pct_text = "n/a" if pct is None else f"{pct:.1f}%"
            print(
                f"  x{row['risk_weight_scale']:<5} best {row['selected_site']:<14} "
                f"announced regret {row['announced_regret']:.3f} "
                f"({pct_text})"
            )
        span = sensitivity["announced_optimal_scale_range"]
        if span is None:
            print(f"{announced} is not optimal at any risk-weight scale.")
        elif span[1] is None:
            print(f"{announced} is optimal at any risk-weight scale of x{span[0]:.3f} or more.")
        else:
            print(f"{announced} is optimal when the risk weights are scaled by x{span[0]:.3f} to x{span[1]:.3f}.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="robust_siting_lab")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="validate the bundled v0.1 artifact")
    validate.set_defaults(func=_validate)
    solve = sub.add_parser("solve", help="solve an instance")
    solve.add_argument("--instance", default=str(DEFAULT_INSTANCE))
    solve.add_argument("--out", help="result JSON (custom instances default to <input>.result.json)")
    solve.set_defaults(func=_solve)
    show = sub.add_parser("show", help="print a readable ranked siting result")
    show.set_defaults(func=_show)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
