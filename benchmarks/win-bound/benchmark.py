"""Check a data-only game-bound submission, or reproduce the baseline audit."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
VERSION = "4.19.0"


def toolchain():
    pinned = (ROOT / "lean-toolchain").read_text().strip().replace("/", "--").replace(":", "---")
    installed = Path.home() / ".elan" / "toolchains" / pinned / "bin"
    if "LEAN4_BIN" in os.environ:
        directory = Path(os.environ["LEAN4_BIN"])
    elif (installed / "lean").is_file():
        directory = installed
    elif (binary := shutil.which("lean")):
        directory = Path(binary).parent
    else:
        raise SystemExit("Install the toolchain named in lean-toolchain, or set LEAN4_BIN.")
    result = subprocess.check_output([directory / "lean", "--version"], cwd=ROOT, text=True)
    if f"version {VERSION}," not in result:
        raise SystemExit(f"This referee requires Lean {VERSION}, found {result.strip()}")
    return directory.resolve()


def run(args, env):
    subprocess.run(args, cwd=ROOT, env=env, check=True)


def judge(lake, path, env, *, table_only=False):
    mode = ["v71-table"] if table_only else []
    return subprocess.run([lake, "env", "lean", "--run", "Judge.lean", *mode, path],
                          cwd=ROOT, env=env, capture_output=True, text=True)


def compare_records(left, right):
    left_value = left["numerator"] * right["denominator"]
    right_value = right["numerator"] * left["denominator"]
    if left_value == right_value:
        return "tie"
    return "first" if left_value < right_value else "second"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("verify", help="check rules, V71 component theorems, and controls")
    submit = commands.add_parser("submit", help="type-check a certificate against the actual game")
    submit.add_argument("file", type=Path)
    table = commands.add_parser("check-table", help="check a V71 table certificate without awarding a game bound")
    table.add_argument("file", type=Path)
    comparison = commands.add_parser("compare", help="judge two game proofs and report the tighter bound")
    comparison.add_argument("files", type=Path, nargs=2)
    args = parser.parse_args()
    directory = toolchain()
    lake = directory / "lake"
    env = {**os.environ, "PATH": str(directory) + os.pathsep + os.environ.get("PATH", "")}
    env.pop("LEAN_PATH", None)
    run([lake, "build", "Threes.Trusted", "Threes.Certificate"], env)
    if args.action == "compare":
        records = []
        for path in args.files:
            result = judge(lake, path.resolve(), env)
            if result.returncode:
                print(json.dumps({"status": "rejected", "file": str(path),
                                  "reason": (result.stderr or result.stdout).strip()}))
                return 1
            records.append(json.loads(result.stdout))
        print(json.dumps({"status": "compared", "winner": compare_records(*records), "results": records}))
        return 0
    if args.action in ("submit", "check-table"):
        if args.action == "check-table":
            run([lake, "build", "Threes.V71Numeric"], env)
        result = judge(lake, args.file.resolve(), env, table_only=args.action == "check-table")
        if result.returncode:
            print(json.dumps({"status": "rejected", "reason": (result.stderr or result.stdout).strip()}))
            return 1
        print(result.stdout.strip())
        return 0

    run([lake, "build", "Threes.Export", "Threes.V71Conditional"], env)
    run([lake, "env", "lean", "tests/Rules.lean"], env)
    run([lake, "env", "lean", "tests/Audit.lean"], env)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        sample = json.loads((ROOT / "submissions/unit.json").read_text())
        # The author runs Lean here. The judging path above reads JSON only.
        source = (ROOT / "submissions/Unit.lean").read_text().replace(
            '"submissions/unit.json"', json.dumps(str(scratch / "unit.json")))
        (scratch / "Unit.lean").write_text(source)
        run([lake, "env", "lean", scratch / "Unit.lean"], env)
        if json.loads((scratch / "unit.json").read_text()) != sample:
            raise RuntimeError("exported proof differs from the shipped control")
        accepted = judge(lake, scratch / "unit.json", env)
        accepted.check_returncode()
        accepted_data = json.loads(accepted.stdout)
        if (accepted_data["status"], accepted_data["numerator"], accepted_data["denominator"]) != ("accepted",1,1):
            raise RuntimeError("unexpected control verdict")
        print(accepted.stdout.strip())
        helper_source = scratch / "Helper.lean"
        helper_path = scratch / "helper.json"
        helper_source.write_text(
            "import Threes.Export\n"
            "theorem Candidate.helper : Threes.UpperBound 1 1 := Threes.unitBound\n"
            "theorem Candidate.throughHelper : Threes.UpperBound 1 1 := Candidate.helper\n"
            f'#export_bound Candidate.throughHelper as 1 / 1 to {json.dumps(str(helper_path))}\n')
        run([lake, "env", "lean", helper_source], env)
        if len(json.loads(helper_path.read_text())["helpers"]) != 1:
            raise RuntimeError("a required auxiliary theorem did not get exported")
        checked_helper = judge(lake, helper_path, env)
        checked_helper.check_returncode()
        if compare_records(accepted_data, json.loads(checked_helper.stdout)) != "tie":
            raise RuntimeError("two proofs of the same bound should tie")
        v71_source = (ROOT / "submissions/V71Table.lean").read_text().replace(
            '"submissions/v71-table.json"', json.dumps(str(scratch / "v71-table.json")))
        (scratch / "V71Table.lean").write_text(v71_source)
        run([lake, "env", "lean", scratch / "V71Table.lean"], env)
        v71_path = scratch / "v71-table.json"
        v71 = json.loads(v71_path.read_text())
        if v71 != json.loads((ROOT / "submissions/v71-table.json").read_text()):
            raise RuntimeError("exported V71 table certificate differs from the shipped certificate")
        component = judge(lake, v71_path, env, table_only=True)
        component.check_returncode()
        record = json.loads(component.stdout)
        if (record["status"], record["target"], record["numerator"], record["denominator"]) != (
                "component-verified", "Threes.V71.TableUpper", 998914632, 1000000000):
            raise RuntimeError("unexpected V71 table verdict")
        print(component.stdout.strip())
        tighter = scratch / "tighter.json"
        tighter.write_text(json.dumps({**v71, "numerator": 998914631}))
        if judge(lake, tighter, env, table_only=True).returncode == 0:
            raise RuntimeError("a tighter table claim was accepted with the original proof")
        print("rejected: V71 table upper bound tightened by one unit")
        # A numeral, the wrong theorem, or an admitted assertion cannot score.
        targets = [
            ("V71 table submitted as a game bound", v71),
            ("conditional V71 transfer without its hypotheses", {
                **v71, "proof": {"const": {"name": "Threes.V71.upper_of_refinement", "levels": []}}}),
            ("unit proof relabelled as V71", {**sample, "numerator": 998914632, "denominator": 1000000000}),
            ("missing proof", {k:v for k,v in sample.items() if k != "proof"}),
            ("zero denominator", {**sample, "denominator": 0}),
        ]
        admission = scratch / "Incomplete.lean"
        admission.write_text(
            "import Threes.Export\n"
            "theorem Candidate.unfinished : Threes.UpperBound 998914632 1000000000 := by sorry\n"
            f'#export_bound Candidate.unfinished as 998914632 / 1000000000 to {json.dumps(str(scratch / "admitted.json"))}\n')
        run([lake, "env", "lean", admission], env)
        targets.append(("admitted game theorem", json.loads((scratch / "admitted.json").read_text())))
        for label, data in targets:
            path = scratch / "negative.json"
            path.write_text(json.dumps(data))
            rejected = judge(lake, path, env)
            if rejected.returncode == 0:
                raise RuntimeError(f"unexpected acceptance: {label}")
            if label == "admitted game theorem" and "unapproved axiom: sorryAx" not in rejected.stderr:
                raise RuntimeError(f"unexpected rejection reason: {rejected.stderr}")
            print(f"rejected: {label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
