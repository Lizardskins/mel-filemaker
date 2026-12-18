#!/usr/bin/python3
"""PreToolUse guard: live MEL2 is read-only for Claude. Reads go through ../live-read.py only.
Guards against mistakes; it is not a sandbox against deliberately disguised commands."""
import json, re, shlex, sys, urllib.request

HERE = "/Users/rileybarlow/Developer/FileMakerDevelopment/adk-project/.claude"
READER = HERE + "/live-read.py"
LIVE = re.compile(r"(coyotedev\.com(:\d+)?/MEL2(\.fmp12)?(?![-\w])|MEL2-Live|AIAgentLive)", re.I)
OK_FMNET = re.compile(r"^fmnet:/*((localhost|127\.0\.0\.1)(:\d+)?/[^/]+|fm\.coyotedev\.com(:5003)?/MEL2-Dev(\.fmp12)?)$", re.I)
FMCLI = re.compile(r"(fm-cli[\"']?\s+(--|help)|(^|[\s;&|(/])filemaker[\"']?\s+(--|help|repair))")
ADK = re.compile(r"(^|[\s;&|(/])adk[\"']?\s+(script|components|layout|app|deploy|preview|typegen|doctor|connect|init|mcp)\b")
RUNTIME_ADK = {"script", "layout", "app", "deploy", "preview", "typegen", "doctor", "components"}
RUNTIME_MCP = {"run_filemaker_script", "data_api_orchestrator", "execute_filemaker_sql", "troubleshoot_setup"}

def deny(why):
    print("Blocked by live_guard: " + why + " Live MEL2 is read-only: use " + READER + " <ops.ndjson>.", file=sys.stderr)
    sys.exit(2)

def stem(n):
    return re.sub(r"\.fmp12$", "", n.strip(), flags=re.I).lower()

def live_open_names():
    """Names of files FileMaker Pro has open from a server, other than the dev copy."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:19080/fmp/listfiles", timeout=5) as r:
            files = json.load(r).get("files", [])
    except Exception:
        return None
    out = set()
    for f in files:
        remote = (f.get("connection") or {}).get("host_type") == "server" or "coyotedev" in str(f.get("host", "")).lower()
        if remote and stem(f.get("filename", "")) != "mel2-dev":
            out.add(stem(f.get("filename", "")))
    return out

def check_runtime(target):
    names = live_open_names()
    if names is None:
        deny("could not check which files FileMaker Pro has open.")
    if names and (not target or stem(target) in names):
        deny("FileMaker Pro has a live file open (" + ", ".join(sorted(names)) + "), so this could run against it. Close it or turn Agent Access off.")

def option_values(tokens, names):
    for i, t in enumerate(tokens):
        for n in names:
            if t.startswith(n + "="):
                yield t[len(n) + 1:]
            elif t == n and i + 1 < len(tokens):
                yield tokens[i + 1]

def check_bash(cmd):
    if re.fullmatch(r"\s*(/usr/bin/python3\s+)?(" + re.escape(READER) + r"|\.claude/live-read\.py)\s+[\w./~-]+\s*", cmd):
        return
    if re.search(r"coyotedev\.com\S*/fmi/", cmd, re.I):
        deny("web API calls to the live server are not allowed.")
    cli, adk = FMCLI.search(cmd), ADK.search(cmd)
    if not (cli or adk):
        return
    if LIVE.search(cmd):
        deny("this FileMaker command names live MEL2 or its account.")
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>")
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        deny("could not parse this FileMaker command.")
    if cli:
        for v in option_values(tokens, ["--file"]):
            if "$" in v or "`" in v:
                deny("--file must be written out literally, not from a variable.")
            if v.lower().startswith("fmnet") and not OK_FMNET.match(v):
                deny("'" + v + "' is not a dev target (localhost or MEL2-Dev).")
    if adk:
        for m in ADK.finditer(cmd):
            if m.group(2) in RUNTIME_ADK:
                check_runtime(next(option_values(tokens, ["--file"]), None))

def main():
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
        tool, inp = data.get("tool_name", ""), data.get("tool_input") or {}
        if tool == "Bash":
            check_bash(inp.get("command", ""))
        elif "adk-mcp__" in tool:
            if LIVE.search(json.dumps(inp)):
                deny("this ADK tool call names live MEL2.")
            if tool.rsplit("__", 1)[-1] in RUNTIME_MCP:
                check_runtime(inp.get("connectedFileName"))
    except SystemExit:
        raise
    except Exception as e:
        if re.search(r"filemaker|fm-cli|adk", raw, re.I):
            deny("the guard hit an error (" + str(e) + ").")

main()
