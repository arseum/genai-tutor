import json
import subprocess
import sys

RUNNER = """
import contextlib
import io
import json
import sys

payload = json.loads(sys.stdin.read())
namespace = {}
printed = io.StringIO()
results = []
error = None

with contextlib.redirect_stdout(printed):
    try:
        exec(payload["code"], namespace)
    except BaseException as exc:
        error = type(exc).__name__ + ": " + str(exc)
    if error is None and payload["function_name"] not in namespace:
        error = "La fonction " + payload["function_name"] + " n'est pas définie"
    if error is None:
        function = namespace[payload["function_name"]]
        for test in payload["tests"]:
            try:
                got = function(*test["args"])
                results.append({"args": test["args"], "expected": test["expected"], "got": got, "ok": got == test["expected"]})
            except BaseException as exc:
                results.append({"args": test["args"], "expected": test["expected"], "got": None, "ok": False, "error": type(exc).__name__ + ": " + str(exc)})

sys.stdout.write(json.dumps({"error": error, "results": results, "printed": printed.getvalue()}, default=repr))
"""


def run_tests(code, function_name, tests, timeout=5):
    payload = json.dumps({"code": code, "function_name": function_name, "tests": tests})
    try:
        completed = subprocess.run(
            [sys.executable, "-I", "-c", RUNNER],
            input=payload,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"passed": False, "error": f"Temps dépassé ({timeout}s)", "results": [], "printed": ""}
    try:
        outcome = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {"passed": False, "error": "Le programme a planté : " + completed.stderr[-300:], "results": [], "printed": ""}
    outcome["passed"] = outcome["error"] is None and len(outcome["results"]) > 0 and all(r["ok"] for r in outcome["results"])
    return outcome
