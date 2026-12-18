#!/usr/bin/env python3
"""Adds FM Updates: a header warning when someone's FileMaker Pro is older than the approved version,
a download window, an optional "required" prompt whose dismissals are logged, and an admin setup window.

  python3 fm_update.py <file> --username="Riley Barlow"            check, change nothing
  python3 fm_update.py <file> --username="Riley Barlow" --apply    make the changes

Live is for Riley to run, from a terminal, after a backup. Safe to run again: it only adds what is missing.
Nobody sees anything until an approved version is entered (Consultant Home > Admin > FM Updates).
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "audit"))
import audit_build as b
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")
TABLE, LOG, THEME = "FMUpdate", "FMUpdateLog", b.THEME
HOME = "Consultant Home"
ADMINS = 'Get ( AccountPrivilegeSetName ) = "[Full Access]" or Get ( AccountPrivilegeSetName ) = "Admin" or Get ( AccountPrivilegeSetName ) = "Admin Dan"'

# ---------- calculations ----------
MINE = 'Let ( ~w = Substitute ( Get ( ApplicationVersion ) ; " " ; ¶ ) ; GetValue ( ~w ; ValueCount ( ~w ) ) )'
def number(x): return f'Let ( ~p = Substitute ( {x} ; "." ; ¶ ) ; GetAsNumber ( GetValue ( ~p ; 1 ) ) * 1000000 + GetAsNumber ( GetValue ( ~p ; 2 ) ) * 1000 + GetAsNumber ( GetValue ( ~p ; 3 ) ) )'
def setting(f): return f'ExecuteSQL ( "SELECT {f} FROM FMUpdate FETCH FIRST 1 ROWS ONLY" ; "" ; "" )'


# ---------- scripts ----------
def head(purpose, param): return [b.c("PURPOSE: " + purpose), b.c("Start, End Context: Any, Any"), b.c("2026-12-13, RB, Created script."), b.c("Parameter: " + param), b.c(), *b.INIT]

def log(kind):
    fields = [("LogType", f'"{kind}"'), ("UserName", "Get ( AccountName )"), ("DeviceID", "Get ( PersistentID )"), ("UserVersion", "$mine"), ("ApprovedVersion", "$approved")]
    return [b.api("$saved", b.js([('"action"', '"create"', b.S), ('"layouts"', '"FMUpdate Log"', b.S), ('"fieldData"', b.js([(f'"{k}"', v, b.S) for k, v in fields]), b.O)]))]

READ = [b.sv("$mine", MINE), b.sv("$approved", setting("ApprovedVersion")), b.sv("$required", setting("IsRequired") + ' = "Yes"')]
CLOSE_WINDOW = {"stepID": 121, "step": "Close Window", "window": "current", "currentFileOnly": True}
REFRESH = {"stepID": 80, "step": "Refresh Window"}
SHOW_ALL = {"stepID": 23, "step": "Show All Records"}
def card(name, layout, w, h): return {"stepID": 122, "step": "New Window", "name": f'"{name}"', "layout": layout, "width": str(w), "height": str(h), "style": {"type": "card", "closeButton": False}}

CHECK = head("Work out whether this computer's FileMaker Pro is older than the approved version.", '"login" at startup, otherwise none') + [
    c for c in [b.c("Desktop FileMaker Pro only: not the server, WebDirect or FileMaker Go"),
                b.iff('Left ( Get ( ApplicationVersion ) ; 3 ) ≠ "Pro"'), b.ex('""'), b.END]] + READ + [
    b.sv("$behind", f'not IsEmpty ( $approved ) and $approved ≠ "?" and {number("$mine")} < {number("$approved")}'),
    b.sv("$$FM_UPDATE_BEHIND", 'If ( $behind ; 1 ; "" )'),
    b.iff('Get ( ScriptParameter ) = "login"'),
    b.c("One line per person and computer each time their version changes"),
    b.sv("$last", 'ExecuteSQL ( "SELECT UserVersion FROM FMUpdateLog WHERE UserName = ? AND DeviceID = ? AND LogType = \'Version\' ORDER BY CreationTimestamp DESC FETCH FIRST 1 ROWS ONLY" ; "" ; "" ; Get ( AccountName ) ; Get ( PersistentID ) )'),
    b.iff("$last ≠ $mine"), *log("Version"), b.END,
    b.iff("$behind and $required"), b.perform("FM Update Show"), b.END,
    b.END, REFRESH, b.ex('""')]

SHOW = head("Show the update window.", "none") + READ + [
    b.sv("$$FM_UPDATE_STEP", '""'), b.sv("$$FM_UPDATE_FILE", '""'),
    b.sv("$$FM_UPDATE_REQUIRED", 'If ( $required ; 1 ; "" )'),
    b.sv("$$FM_UPDATE_TEXT", '"You have FileMaker Pro " & $mine & "." & ¶ & "Version " & $approved & " is ready to install." & If ( $required ; ¶ & ¶ & "This update is required. Please install it soon." )'),
    b.sv("$$FM_UPDATE_NOTE", '"Save your work, then download and run the installer. It asks for your computer\'s administrator password."'),
    card("FileMaker Update", "FM Update", 520, 330),
    b.iff('Get ( LayoutName ) ≠ "FM Update"'), b.ex('""'), b.END,
    SHOW_ALL, REFRESH, b.ex('""')]

def export(field, open_it=False):
    return [b.sv("$path", f"$folder & GetContainerAttribute ( {field} ; \"filename\" )"),
            {"stepID": 132, "step": "Export Field Contents", "field": field, "path": ["$path"], "createFolders": False, "openAutomatically": open_it},
            b.sv("$error", "Get ( LastError )")]

# FileMaker has no Downloads function, so build it from the preferences folder, which is always under the user's own folder.
FOLDER = ('Let ( ~p = Get ( PreferencesPath ) ; If ( $win ; Left ( ~p ; Position ( ~p ; "AppData/" ; 1 ; 1 ) - 1 ) ; Left ( ~p ; Position ( ~p ; "/Library/" ; 1 ; 1 ) ) ) & "Downloads/" )')

DOWNLOAD = head("Save the license file and the approved installer to Downloads, then open the installer or the download link.", "none") + READ + [
    b.sv("$win", "Get ( SystemPlatform ) = -2"), b.sv("$folder", FOLDER), b.sv("$error", "-1"), b.sv("$licenseError", "0"),
    b.c("The license goes first, so it is beside the installer when that opens"),
    b.iff(f"not IsEmpty ( {TABLE}::LicenseFile )"), *export(f"{TABLE}::LicenseFile"), b.sv("$licenseError", "$error"), b.sv("$error", "-1"), b.END,
    b.iff(f"$win and not IsEmpty ( {TABLE}::WindowsInstaller )"), *export(f"{TABLE}::WindowsInstaller"), b.sv("$$FM_UPDATE_FILE", f'GetContainerAttribute ( {TABLE}::WindowsInstaller ; "filename" )'),
    {"stepID": 125, "step": "Else If", "condition": f"not $win and not IsEmpty ( {TABLE}::MacInstaller )"}, *export(f"{TABLE}::MacInstaller"), b.sv("$$FM_UPDATE_FILE", f'GetContainerAttribute ( {TABLE}::MacInstaller ; "filename" )'),
    b.ELSE,
    b.sv("$link", f"If ( $win ; {TABLE}::WindowsLink ; {TABLE}::MacLink )"),
    b.iff("not IsEmpty ( $link )"), {"stepID": 111, "step": "Open URL", "url": "$link", "withDialog": False}, b.sv("$error", "Get ( LastError )"), b.END,
    b.END,
    b.iff("$error = 0 and $licenseError = 0"), b.sv("$$FM_UPDATE_STEP", '"ask"'),
    b.sv("$$FM_UPDATE_TEXT", 'If ( IsEmpty ( $$FM_UPDATE_FILE ) ; "Your browser is saving the installer to your Downloads folder." ; "The update is in your Downloads folder." ) & ¶ & ¶ & "Install it now?"'),
    b.sv("$$FM_UPDATE_NOTE", '""'), *log("Downloaded"),
    b.ELSE, b.sv("$$FM_UPDATE_NOTE", 'Case ( $error = -1 ; "No installer has been added for your computer yet. Please tell Riley." ; "The download did not finish (error " & If ( $error ≠ 0 ; $error ; "license " & $licenseError ) & "). Please tell Riley." )'), b.END,
    REFRESH, b.ex('""')]

DISMISS = head("Close the update window. A required update that is put off is logged.", "none") + READ + [
    b.iff("$required"), *log("Dismissed"), b.END,
    CLOSE_WINDOW, b.ex('""')]

LOGTEXT = ('While ( [ ~rows = ExecuteSQL ( "SELECT CreationTimestamp, UserName, LogType, UserVersion, ApprovedVersion FROM FMUpdateLog ORDER BY CreationTimestamp DESC FETCH FIRST 200 ROWS ONLY" ; "  |  " ; "¶" ) ] ; '
           'False ; [ ~rows = ~rows ] ; If ( IsEmpty ( ~rows ) ; "Nothing logged yet." ; "When  |  Who  |  What  |  Their version  |  Approved" & ¶ & ~rows ) )')

SETUP = head("Admin window: approved version, installers, license, and who has put off the update.", "none") + [
    b.iff(f"not ( {ADMINS} )"), b.ex('""'), b.END,
    card("FM Updates", "FM Update Setup", 820, 700),
    b.iff('Get ( LayoutName ) ≠ "FM Update Setup"'), b.ex('""'), b.END,
    SHOW_ALL,
    b.iff("Get ( FoundCount ) = 0"), {"stepID": 7, "step": "New Record/Request"}, b.COMMIT, b.END,
    b.setf(f"{TABLE}::LogText", LOGTEXT), b.COMMIT, b.ex('""')]

DONE = head("Save the setup window, close it and refresh the header warning.", "none") + [
    b.COMMIT, CLOSE_WINDOW, b.perform("FM Update Check"), b.ex('""')]

def from_name(f):
    """Claris installers are named like fmp_26.1.1.54.dmg or fmp_20.3.1.31_x64.exe."""
    return (f'Let ( [ ~n = GetContainerAttribute ( {f} ; "filename" ) ; ~p = Substitute ( GetValue ( Substitute ( Middle ( ~n ; 5 ; 100 ) ; "_" ; ¶ ) ; 1 ) ; "." ; ¶ ) ] ; '
            'If ( Left ( ~n ; 4 ) = "fmp_" and ValueCount ( ~p ) ≥ 3 ; GetValue ( ~p ; 1 ) & "." & GetValue ( ~p ; 2 ) & "." & GetValue ( ~p ; 3 ) ) )')

READ_VERSION = head("Fill in the approved version from the installer file names. With both, the lower one wins, so nobody is asked for a version that is not there.", "none") + [
    b.sv("$mac", from_name(f"{TABLE}::MacInstaller")), b.sv("$win", from_name(f"{TABLE}::WindowsInstaller")),
    b.sv("$version", f'Case ( IsEmpty ( $mac ) ; $win ; IsEmpty ( $win ) ; $mac ; {number("$mac")} ≤ {number("$win")} ; $mac ; $win )'),
    b.iff("not IsEmpty ( $version )"), b.setf(f"{TABLE}::ApprovedVersion", "$version"), b.COMMIT, b.END, b.ex('""')]

def insert(field): return [{"stepID": 131, "step": "Insert File", "target": f"{TABLE}::{field}"}, b.sv("$error", "Get ( LastError )")]
CHOOSE = head("Pick a file for the setup window. Choosing an installer fills in the approved version.", "mac or win") + [
    b.iff('Get ( ScriptParameter ) = "win"'), *insert("WindowsInstaller"), b.ELSE, *insert("MacInstaller"), b.END,
    b.iff("$error = 0"), b.perform("FM Update Read Version"), b.END, b.ex('""')]

INSTALL = head("Tell the person how to run the installer from Downloads.", "none") + [
    b.sv("$$FM_UPDATE_STEP", '"quit"'),
    b.sv("$$FM_UPDATE_TEXT", 'If ( IsEmpty ( $$FM_UPDATE_FILE ) ; "When the download finishes, open your Downloads folder and double-click the installer." ; "Open your Downloads folder and double-click " & $$FM_UPDATE_FILE & "." )'),
    b.sv("$$FM_UPDATE_NOTE", '"Press Quit FileMaker first. The installer asks for your computer\'s administrator password."'),
    REFRESH, b.ex('""')]

QUIT = head("Close the update window and quit FileMaker so the installer can run.", "none") + [
    CLOSE_WINDOW, {"stepID": 44, "step": "Exit Application"}, b.ex('""')]

# name, body, full access (needed so every user can read the settings and add log lines)
SCRIPTS = (("FM Update Read Version", READ_VERSION, False), ("FM Update Choose", CHOOSE, False), ("FM Update Show", SHOW, True), ("FM Update Check", CHECK, True), ("FM Update Download", DOWNLOAD, True),
           ("FM Update Dismiss", DISMISS, True), ("FM Update Install", INSTALL, False), ("FM Update Quit", QUIT, False), ("FM Update Setup", SETUP, False), ("FM Update Done", DONE, False))


# ---------- schema ----------
AMBER = [{"part": "self", "state": state, "set": {"background-image": "none", "background-color": "rgba(100%,80%,30%,1)", "border-image-source": "none",
          "color": "rgba(15%,10%,0%,1)", "font-size": "10pt", "font-weight": "bold"}} for state in ("normal", "hover", "pressed", "focus")]

def run(name, p=None): return b.perform(name, p)

def schema():
    f = lambda t, n, ty="text", **k: b.f(t, n, ty, **k)
    key = lambda t: f(t, "PrimaryKey", options={"primaryKey": True, "autoEnter": {"type": "calc", "calculation": {"text": "Get ( UUID )", "context": t}, "prohibitModification": True}})
    box_ = {"container": {"external": True, "baseDirectory": "MEL/"}}
    ops = [{"op": "create:table", "name": TABLE}, key(TABLE), f(TABLE, "ApprovedVersion"), f(TABLE, "IsRequired"),
           f(TABLE, "MacInstaller", "container", options=box_), f(TABLE, "WindowsInstaller", "container", options=box_),
           f(TABLE, "MacLink"), f(TABLE, "WindowsLink"), f(TABLE, "LicenseFile", "container", options=box_), f(TABLE, "LicenseKey"),
           f(TABLE, "LogText", options={"global": True}),
           {"op": "create:table", "name": LOG}, key(LOG),
           f(LOG, "CreationTimestamp", "timestamp", options={"autoEnter": {"type": "variable", "variable": "creationTimestamp", "prohibitModification": True}}),
           *[f(LOG, x) for x in ("LogType", "UserName", "DeviceID", "UserVersion", "ApprovedVersion")],
           {"op": "create:valueList", "name": "FM Update Required", "type": "custom", "values": ["Yes"]}]

    def layout(name, to, parts, objects, **k):
        return {"op": "create:layout", "name": name, "tableOccurrence": to, "theme": THEME, "folder": "API", "hidden": True, "parts": parts, "objects": objects, **k}
    ops.append(layout("FMUpdate Log", LOG, [{"type": "body", "height": 200}],
                      [b.field(f"{LOG}::{x}", (200, 20 + 26 * i, 300, 22), "UI Kit - Edit Box", browseEntry="edit") for i, x in enumerate(["LogType", "UserName", "DeviceID", "UserVersion", "ApprovedVersion"])]))
    return ops

HINT = "Filled in from the installer's name. Empty turns warnings off."

LICENSE_NOTE = "The license file is saved to Downloads with the installer."

TITLE = [{"part": "self", "state": "normal", "set": {"color": "rgba(20%,20%,18%,1)"}}]

def card_layouts():
    """Separate from the tables so the buttons can point at scripts that exist."""
    def layout(name, parts_h, width, objects):
        return {"op": "create:layout", "name": name, "tableOccurrence": TABLE, "theme": THEME, "folder": "API", "hidden": True,
                "geometry": {"baseWidth": width}, "parts": [{"type": "body", "height": parts_h}], "objects": objects}
    offer, ask, quit_ = "not IsEmpty ( $$FM_UPDATE_STEP )", '$$FM_UPDATE_STEP ≠ "ask"', '$$FM_UPDATE_STEP ≠ "quit"'
    buttons = [
        b.button("Remind me later", (210, 270, 130, 32), "UI Kit - Button Secondary", run("FM Update Dismiss"), hideCondition=f"{offer} or IsEmpty ( $$FM_UPDATE_REQUIRED )"),
        b.button("Close", (210, 270, 130, 32), "UI Kit - Button Secondary", run("FM Update Dismiss"), hideCondition=f"{offer} or not IsEmpty ( $$FM_UPDATE_REQUIRED )"),
        b.button("Download update", (350, 270, 150, 32), "UI Kit - Button Primary", run("FM Update Download"), hideCondition=offer),
        b.button("Not now", (210, 270, 130, 32), "UI Kit - Button Secondary", run("FM Update Dismiss"), hideCondition=ask),
        b.button("Install now", (350, 270, 150, 32), "UI Kit - Button Primary", run("FM Update Install"), hideCondition=ask),
        b.button("Quit FileMaker", (350, 270, 150, 32), "UI Kit - Button Primary", run("FM Update Quit"), hideCondition=quit_)]
    user = layout("FM Update", 330, 520, [
        b.label("Update FileMaker", (24, 20, 470, 28), "• Header Text", localStyle=TITLE),
        b.label("<<$$FM_UPDATE_TEXT>>", (24, 62, 470, 110), "UI Kit - Section Heading"),
        b.label("<<$$FM_UPDATE_NOTE>>", (24, 186, 470, 60), "UI Kit - Field Label"),
        *buttons])

    def lab(t, y): return b.label(t, (24, y, 170, 20), "UI Kit - Field Label")
    read_on_drop = {"scriptTriggers": [{"event": "OnObjectModify", "script": "FM Update Read Version"}]}
    def fld(n, x, y, w, h=24, **k): return b.field(f"{TABLE}::{n}", (x, y, w, h), "Minimal Container" if n in ("MacInstaller", "WindowsInstaller", "LicenseFile") else "UI Kit - Edit Box", browseEntry="edit", **k)
    def choose(n, y):
        action = {"stepID": 131, "step": "Insert File", "target": f"{TABLE}::{n}"} if n == "LicenseFile" else run("FM Update Choose", '"win"' if n == "WindowsInstaller" else '"mac"')
        return b.button("Choose file", (700, y, 96, 26), "UI Kit - Button Secondary", action)
    setup = layout("FM Update Setup", 700, 820, [
        b.label("FileMaker updates", (24, 14, 400, 28), "• Header Text", localStyle=TITLE),
        lab("Approved version", 58), fld("ApprovedVersion", 200, 56, 160),
        b.label(HINT, (372, 58, 420, 20), "UI Kit - Field Label"),
        lab("Required update", 92), b.field(f"{TABLE}::IsRequired", (200, 90, 60, 22), "UI Kit - Checkbox Set", browseEntry="edit", control="checkboxSet", valueList="FM Update Required"),
        lab("Mac installer", 126), fld("MacInstaller", 200, 124, 490, 40, **read_on_drop), choose("MacInstaller", 130),
        lab("Windows installer", 174), fld("WindowsInstaller", 200, 172, 490, 40, **read_on_drop), choose("WindowsInstaller", 178),
        lab("Mac download link", 222), fld("MacLink", 200, 220, 596),
        lab("Windows download link", 254), fld("WindowsLink", 200, 252, 596),
        b.label("A link is only used when there is no file for that computer.", (200, 280, 500, 18), "UI Kit - Field Label"),
        lab("License file", 310), fld("LicenseFile", 200, 308, 490, 40), choose("LicenseFile", 314),
        lab("License key (admins only)", 358), b.label(LICENSE_NOTE, (200, 384, 500, 16), "UI Kit - Field Label"), fld("LicenseKey", 200, 356, 596),
        b.label("Versions, downloads and put-offs", (24, 396, 400, 20), "UI Kit - Section Heading"),
        b.field(f"{TABLE}::LogText", (24, 420, 772, 220), "UI Kit - Note Box", showVerticalScrollBar=True),
        b.button("Done", (702, 652, 94, 32), "UI Kit - Button Primary", run("FM Update Done"))])
    return [user, setup]

def access():
    none = lambda names: [{"name": n, "access": "noAccess"} for n in names]
    ops = []
    for p in b.CUSTOM_SETS:
        admin = p.startswith("Admin")
        fields = {"access": "all"} if admin else {"fields": [{"name": "LicenseFile", "access": "noAccess"}, {"name": "LicenseKey", "access": "noAccess"}]}
        ops.append({"op": "update:privilegeSet", "name": p,
                    "records": {"tables": [{"name": TABLE, "view": "yes", "edit": "yes" if admin else "no", "create": "yes" if admin else "no", "delete": "no", "fields": fields},
                                           {"name": LOG, "view": "no", "edit": "no", "create": "no", "delete": "no", "fields": {"access": "none"}}]},
                    "layouts": {"layouts": [{"name": "FM Update", "access": "viewOnly"}, {"name": "FM Update Setup", "access": "modifiable" if admin else "noAccess"}] + none(["FMUpdate Log"])}})
    return ops


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file"); p.add_argument("--username", required=True); p.add_argument("--credentials-from")
    p.add_argument("--no-prompt", action="store_true"); p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    hosted = a.file.lower().startswith("fmnet") and "localhost" not in a.file.lower()
    if hosted and not a.file.lower().endswith("/mel2-dev"):
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            sys.exit("Stopped. A live file can only be changed or checked by Riley, from a terminal.")
        if a.apply and input(f"This changes {a.file}. Make a backup first. Type LIVE to go on: ").strip() != "LIVE":
            sys.exit("Stopped. Nothing was changed.")

    def fm(ops, dry=False):
        with tempfile.NamedTemporaryFile("w", suffix=".ndjson", delete=False, encoding="utf-8") as f:
            f.write("\n".join(json.dumps(o, ensure_ascii=False) for o in ops) + "\n")
        cmd = [CLI, "--file=" + a.file, "--username=" + a.username, "--keychain", "--no-prompt" if a.no_prompt else "--prompt"]
        if a.credentials_from: cmd.append("--credentials-from=" + a.credentials_from)
        if dry: cmd.append("--dry-run")
        try:
            r = subprocess.run(cmd + [f.name], capture_output=True, text=True)
        finally:
            os.unlink(f.name)
        rows = []
        for line in (r.stdout + "\n" + r.stderr).splitlines():
            try: rows.append(json.loads(line))
            except ValueError: pass
        bad = [x for x in rows if x.get("status") == "error" or x.get("type") == "fatal"]
        done = next((x for x in rows if x.get("type") == "summary"), None)
        if bad or not done or (done.get("rolledBack") and not dry):
            for x in bad: print("  ERROR:", x.get("op", "open"), "-", json.dumps(x.get("error"))[:700])
            if not bad: print("  ERROR: no clean finish.", r.stderr[-500:])
            sys.exit("Stopped. " + ("Nothing was changed in this step." if dry or (done and done.get("rolledBack")) else "Check the file before running again."))
        for x in rows:
            w = x.get("warnings") or (x.get("result") or {}).get("warnings") if isinstance(x.get("result"), dict) else x.get("warnings")
            if w: print("  warning:", x.get("op"), json.dumps(w, ensure_ascii=False)[:500])
        return [x["result"] for x in rows if x.get("op")]

    def step(what, ops):
        if ops:
            fm(ops, dry=True); fm(ops); print("  done:", what)

    def read():
        t, s, l, v = fm([{"op": "read:table"}, {"op": "read:script", "flatten": True}, {"op": "read:layout"}, {"op": "read:privilegeSet"}], dry=True)
        ids = {}
        def walk(items):
            for i in items:
                if i["type"] == "folder": walk(i.get("items", []))
                elif i["type"] == "layout": ids[i["name"]] = i["id"]
        walk(l["items"])
        return {x["name"] for x in t["items"]}, {x["name"] for x in s["items"]}, ids, {x["name"] for x in v["items"] if not x.get("builtIn")}

    tables, scripts, layouts, sets = read()
    print("Opened", a.file)
    if "Open File" not in scripts or HOME not in layouts: sys.exit(f"Stopped. This file has no Open File script or {HOME} layout.")
    if not set(b.CUSTOM_SETS) <= sets: sys.exit("Stopped. Missing privilege set: " + ", ".join(set(b.CUSTOM_SETS) - sets))

    # tables and the log layout, then scripts, then the windows that call them
    base = [] if TABLE in tables else schema()
    new_scripts = [{"op": "create:script", "name": n, "folder": "FM Updates", "runWithFullAccess": full, "body": body} for n, body, full in SCRIPTS if n not in scripts]
    # The scripts name the windows and the windows' buttons name the scripts: empty windows first, objects last.
    cards = [{**x, "objects": []} for x in card_layouts() if x["name"] not in layouts]

    def card_objects():
        ops = []
        for x in card_layouts():
            have = fm([{"op": "read:layout", "id": layouts[x["name"]], "detail": True}], dry=True)[0]["contents"]["objects"]
            if not have: ops.append({"op": "update:layout", "name": x["name"], "addObjects": x["objects"]})
        return ops

    def home_ops():
        home = fm([{"op": "read:layout", "id": layouts[HOME], "detail": True}], dry=True)[0]
        tops = home["contents"]["objects"]
        ops = []
        if not any(o["type"] == "button" and o.get("text") == "Update FM" for o in tops):
            ops.append({"op": "update:layout", "name": HOME, "addObjects": [{"type": "button", "text": "Update FM", "bounds": b.box(386, 3, 88, 19), "anchors": b.TL,
                        "action": run("FM Update Show"), "showHandCursor": True, "localStyle": AMBER,
                        "hideCondition": "IsEmpty ( $$FM_UPDATE_BEHIND )", "tooltip": '"A newer FileMaker Pro is ready. Click to get it."'}]})
        for o in tops:
            if o["type"] != "popoverButton" or o.get("text") != "Admin": continue
            pop = o["popover"]
            if any(x.get("text") == "FM Updates" for x in pop["objects"]): continue
            low = max(x["bounds"]["top"] + x["bounds"]["height"] for x in pop["objects"])
            ops.append({"op": "update:layout", "name": HOME, "updateObjects": [{"id": pop["id"], "height": low + 3 + 43 + 28}]})
            ops.append({"op": "update:layout", "name": HOME, "addObjects": [{"type": "button", "text": "FM Updates", "style": "Navigation Button", "parent": pop["id"],
                        "bounds": b.box(18, low + 3, 176, 43), "action": run("FM Update Setup"), "showHandCursor": True}]})
        return ops

    def wire_ops():
        """A setup window made by an earlier run: point the installer buttons and fields at the version scripts."""
        if "FM Update Setup" not in layouts: return []
        have = fm([{"op": "read:layout", "id": layouts["FM Update Setup"], "detail": True}], dry=True)[0]["contents"]["objects"]
        edits = []
        for o in have:
            action, name = o.get("action") or {}, json.dumps(o.get("field") or o.get("action") or {})
            if o["type"] == "button" and action.get("stepID") == 131 and "Installer" in name:
                edits.append({"id": o["id"], "action": run("FM Update Choose", '"win"' if "WindowsInstaller" in name else '"mac"')})
            elif o["type"] == "field" and "Installer" in name and not o.get("scriptTriggers"):
                edits.append({"id": o["id"], "setScriptTriggers": [{"event": "OnObjectModify", "script": "FM Update Read Version"}]})
            elif o["type"] == "label" and o.get("text") == "License file (admins only)":
                edits.append({"id": o["id"], "text": "License file"})
            elif o["type"] == "label" and str(o.get("text", "")).startswith("e.g. 22.0.4"):
                edits.append({"id": o["id"], "text": HINT})
        ops = [{"op": "update:layout", "name": "FM Update Setup", "updateObjects": edits}] if edits else []
        if have and not any(o.get("text") == LICENSE_NOTE for o in have):
            ops.append({"op": "update:layout", "name": "FM Update Setup", "addObjects": [b.label(LICENSE_NOTE, (200, 384, 500, 16), "UI Kit - Field Label")]})
        return ops

    def flow_ops():
        """Scripts and the update window made by an earlier run, before the download, install and quit steps."""
        ops = []
        for name, body in (("FM Update Show", SHOW), ("FM Update Download", DOWNLOAD)):
            if name not in scripts: continue
            r = fm([{"op": "read:script", "name": name}], dry=True)[0]
            if "FM_UPDATE_STEP" not in json.dumps(r["body"]): ops.append({"op": "update:script", "name": name, "body": body, "token": r["token"]})
        if "FM Update" in layouts:
            have = fm([{"op": "read:layout", "id": layouts["FM Update"], "detail": True}], dry=True)[0]["contents"]["objects"]
            if have and not any(o.get("text") == "Install now" for o in have):
                ops.append({"op": "update:layout", "name": "FM Update", "removeObjects": [{"id": o["id"]} for o in have],
                            "addObjects": card_layouts()[0]["objects"]})
        return ops

    def title_ops():
        """Windows made by an earlier run had white titles."""
        ops = []
        for name, title in (("FM Update", "Update FileMaker"), ("FM Update Setup", "FileMaker updates")):
            if name not in layouts: continue
            have = fm([{"op": "read:layout", "id": layouts[name], "detail": True}], dry=True)[0]["contents"]["objects"]
            edits = [{"id": o["id"], "localStyle": TITLE} for o in have if o.get("text") == title and "rgba(20%" not in json.dumps(o.get("localStyle") or "")]
            if edits: ops.append({"op": "update:layout", "name": name, "updateObjects": edits})
        return ops

    def startup_ops():
        r = fm([{"op": "read:script", "name": "Open File"}], dry=True)[0]
        if any(s.get("stepID") == 1 and s.get("script") == "FM Update Check" for s in r["body"]): return []
        at = max((i for i, s in enumerate(r["body"]) if s.get("stepID") == 103), default=len(r["body"]))
        return [{"op": "update:script", "name": "Open File", "token": r["token"], "edits": [{"op": "insert", "path": f"/{at}", "value": run("FM Update Check", '"login"')}]}]

    empty = [n for n in ("FM Update", "FM Update Setup") if n in layouts and not fm([{"op": "read:layout", "id": layouts[n], "detail": True}], dry=True)[0]["contents"]["objects"]]
    todo = (["the FMUpdate and FMUpdateLog tables"] if base else []) + ([f"{len(new_scripts)} scripts"] if new_scripts else []) + ([f"{len(cards)} windows"] if cards else []) + (["window contents"] if empty else [])
    if base or new_scripts or cards or empty:
        print("\nTo do: " + "; ".join(todo) + "; access rights; the header button, the Admin menu button and the startup check.")
    else:
        h, s = home_ops(), startup_ops()
        if not h and not s and not wire_ops() and not flow_ops() and not title_ops(): print("\nFM Updates is already in this file. Nothing to do."); return
        print("\nTo do: header button, Admin menu button, startup check, installer version reading, the download steps or the window titles.")
    if not a.apply:
        fm(base or [{"op": "read:table"}], dry=True)
        print("Check passed. Nothing was changed. Add --apply to make the changes."); return
    step("tables and log layout", base)
    step("empty update and setup windows", cards)
    # "FM Update Check" runs "FM Update Show", so scripts are made one at a time in that order
    if new_scripts and "FM Updates" not in scripts: step("script folder", [{"op": "create:script", "name": "FM Updates", "type": "folder"}])
    for op in new_scripts: step("script " + op["name"], [op])
    layouts = read()[2]
    step("window contents", card_objects())
    step("download, install and quit steps", flow_ops())
    step("setup window changes", wire_ops())
    step("window titles", title_ops())
    step("access rights", access())
    step("header button and Admin menu", home_ops())
    step("startup check", startup_ops())
    print(f"\nFinished. Open {HOME} > Admin > FM Updates to enter the approved version.")


if __name__ == "__main__":
    main()
