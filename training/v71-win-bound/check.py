"""Reproduce the numerical bounds and independently verify the spatial witnesses."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(*args):
    return subprocess.check_output([str(arg) for arg in args], cwd=HERE, text=True).strip()


def main():
    expected = json.loads((HERE / "results.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        program = Path(tmp) / "bound"
        run("c++", "-std=c++17", "-O3", "-Wall", "-Wextra", "-Werror", "bound.cpp", "-o", program)
        for name, row in expected.items():
            actual = json.loads(run(program, row["mode"], row["rounding"], row["threshold"]))
            if actual != row:
                raise RuntimeError(f"{name} differs from results.json: {actual}")
            print(name, actual["minEntry"], actual["maxEntry"])
        # The layout search proposes boards. Verification below checks the
        # saved boards directly, independently of its random search order.
        run("c++", "-std=c++17", "-O3", "-Wall", "-Wextra", "-Werror", "layouts.cpp", "-o", Path(tmp) / "layouts")
    print(run(sys.executable, "contact.py"))
    print(run("node", "verify.mjs", "edge"))
    print(run("node", "verify.mjs", "gate15"))
    print(run("node", "verify-layouts.mjs"))


if __name__ == "__main__":
    main()
