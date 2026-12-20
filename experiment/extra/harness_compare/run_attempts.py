"""Run bounded non-interactive harness attempts; keep stdout/stderr as raw logs."""
from pathlib import Path
import datetime, json, os, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
PROMPT = (
    "Read data/input.json, experiment/route_reactions.json, and experiment/raw/aizynth_summary.json. "
    "In your response only, summarize the selected Gefitinib route in two forward steps, name the "
    "structure-based reaction type and bond changes for each step, and state whether the project has "
    "an applicable experimental yield prediction. Do not change or create any files. Distinguish model "
    "route output from researcher mechanism interpretation; do not call step 1 Buchwald-Hartwig."
)
COMMANDS = {
    "opencode": ["opencode", "run", "--format", "json", PROMPT],
    "pi": ["pi", "-p", PROMPT],
    "feynman": ["feynman", PROMPT],
}
results = []
for name, argv in COMMANDS.items():
    log = OUT / f"{name}_attempt.log"
    # PowerShell 5.1-compatible quoting: each argument is passed as one single-quoted token.
    quote = lambda x: "'" + x.replace("'", "''") + "'"
    ps = "& " + " ".join(quote(x) for x in argv) + "; exit $LASTEXITCODE"
    # Pass the script as UTF-16LE base64 to avoid command-line interpolation.
    ps_b64 = __import__("base64").b64encode(ps.encode("utf-16le")).decode("ascii")
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    status, exit_code, detail = "", None, ""
    with log.open("w", encoding="utf-8", newline="") as stream:
        stream.write(f"# harness={name}\n# started_utc={started}\n# command={argv[:-1]} + <shared prompt>\n# timeout_seconds=60\n\n")
        stream.flush()
        proc = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", ps_b64],
                                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=stream,
                                stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
        try:
            exit_code = proc.wait(timeout=60)
            status = "completed" if exit_code == 0 else "failed_exit"
            detail = f"exit_code={exit_code}"
        except subprocess.TimeoutExpired:
            status = "timeout_60s"
            detail = "Exceeded the 60-second non-interactive limit; process tree terminated."
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try: proc.wait(timeout=5)
            except subprocess.TimeoutExpired: pass
        stream.write(f"\n# status={status}; {detail}\n# finished_utc={datetime.datetime.now(datetime.timezone.utc).isoformat()}\n")
    results.append({"harness": name, "command": argv[:-1], "timeout_seconds": 60,
                    "status": status, "exit_code": exit_code, "log": log.name,
                    "started_utc": started, "detail": detail})
(OUT / "attempt_status.json").write_text(json.dumps({"shared_prompt": PROMPT, "results": results}, indent=2), encoding="utf-8")
print(json.dumps(results, indent=2))
