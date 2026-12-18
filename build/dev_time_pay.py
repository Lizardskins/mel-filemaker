#!/usr/bin/env python3
"""Paid and unpaid tracking for dev time: review step, ready to pay, paid, and a Pay button.

  python3 dev_time_pay.py <file> --username="Riley Barlow"            check, change nothing
  python3 dev_time_pay.py <file> --username="Riley Barlow" --apply    make the changes

Run dev_time_ui_migrate.py first. Live is for Riley to run, from a terminal. Safe to run again.
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dev_time_ui as ui
from dev_time_scripts import c, sv, iff, ELSE, END, ex
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")
RILEY_ONLY = ui.RILEY                                   # 'Get ( AccountName ) <> "Riley Barlow"'
STATUS = '''Case (
IsEmpty ( EndTS ) ; "In progress" ;
not IsEmpty ( PaidDate ) ; "Paid" ;
not IsEmpty ( PaymentStartedDate ) ; "Processing" ;
Billable ≠ "Yes" ; "No charge" ;
not IsEmpty ( ReadyDate ) ; "Due" ;
"In review"
)'''
COLORS = {"Processing": "rgba(20%,35%,70%,1)", "Due": "rgba(10.5882%,67.451%,73.3333%,1)", "Paid": "rgba(18%,55%,24%,1)", "In review": "rgba(70%,45%,0%,1)"}


def money(v):   # "$1,234.50" as text: merge variables are shown as they are
    return f'''Let ( [ ~n = Round ( GetAsNumber ( {v} ) + 0 ; 2 ) ; ~d = Int ( ~n ) ; ~cents = Right ( "0" & Round ( ( ~n - ~d ) * 100 ; 0 ) ; 2 ) ] ;
"$" & If ( ~d ≥ 1000 ; Div ( ~d ; 1000 ) & "," & Right ( "00" & Mod ( ~d ; 1000 ) ; 3 ) ; ~d ) & "." & ~cents
)'''


def fields():
    f = lambda name, kind, note: {"op": "create:field", "table": "DevTime", "name": name, "type": kind, "comment": note}
    return [f("ReadyDate", "date", "Day Riley approved the session for payment. Empty means still in review."),
            f("PaidDate", "date", "Day it was paid."),
            f("PaymentStartedDate", "date", "Day a bank payment was sent. It takes several business days to clear."),
            f("PaymentReference", "text", "Payment provider's id, or how it was paid. One payment can cover many sessions."),
            f("PaymentURL", "text", "Payment page for this session's payment."),
            {"op": "create:field", "table": "DevTime", "name": "BillingStatus", "type": "text", "fieldType": "calculated",
             "calculation": {"text": STATUS, "context": "DevTime"}, "comment": "Shown to Riley and Tony"}]


def head(purpose, param):
    return ui.head(purpose, param)


TOTALS = head("Work out what is ready to pay and what still waits for Riley, for the Dev Time page. All dates, not only the period shown.", "none") + [
    c("$$DEV_TIME_DUE, $$DEV_TIME_DUE_NUMBER and $$DEV_TIME_REVIEW are set only here. The Dev Time page shows them"),
    sv("$due", '''ExecuteSQL ( "SELECT SUM(Charge) FROM DevTime WHERE ReadyDate IS NOT NULL AND PaidDate IS NULL AND PaymentStartedDate IS NULL AND Billable = 'Yes' AND EndTS IS NOT NULL" ; "" ; "" )'''),
    sv("$sent", '''ExecuteSQL ( "SELECT SUM(Charge) FROM DevTime WHERE PaymentStartedDate IS NOT NULL AND PaidDate IS NULL AND Billable = 'Yes'" ; "" ; "" )'''),
    sv("$waiting", '''ExecuteSQL ( "SELECT COUNT(*) FROM DevTime WHERE ReadyDate IS NULL AND PaidDate IS NULL AND Billable = 'Yes' AND EndTS IS NOT NULL" ; "" ; "" )'''),
    sv("$$DEV_TIME_DUE_NUMBER", "GetAsNumber ( $due )"),
    sv("$$DEV_TIME_DUE", money("$due")),
    sv("$$DEV_TIME_REVIEW", 'If ( GetAsNumber ( $waiting ) > 0 ; GetAsNumber ( $waiting ) & " in review" ; "" )'),
    sv("$$DEV_TIME_SENT", 'If ( GetAsNumber ( $sent ) > 0 ; ' + money("$sent") + ' & " processing" ; "" )'),
    ex('"1"')]


def setf(field, value): return {"stepID": 76, "step": "Set Field", "field": "DevTime::" + field, "value": value}
COMMIT = {"stepID": 75, "step": "Commit Records/Requests", "withDialog": False}
TODAY = "Get ( CurrentDate )"


def ask(message, yes):
    return {"stepID": 87, "step": "Show Custom Dialog", "title": '"Dev Time"', "message": message, "button1": '"Cancel"', "button1Commit": False,
            "button2": f'"{yes}"', "button2Commit": True}


SET_STATUS = head("Riley's review buttons on the Dev Time page.", "ready, review, paid or approveAll") + [
    sv("$sp", "Get ( ScriptParameter )"),
    iff(RILEY_ONLY), ex('"0"'), END,
    iff('$sp = "approveAll"'),
    ask('"Mark every session in this list that is in review?"', "Approve all"),
    iff("Get ( LastMessageChoice ) ≠ 2"), ex('"0"'), END,
    {"stepID": 79, "step": "Freeze Window"},
    sv("$row", "Get ( RecordNumber )"),
    {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "first"},
    {"stepID": 71, "step": "Loop"},
    iff('DevTime::BillingStatus = "In review"'), setf("ReadyDate", TODAY), COMMIT, END,
    {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "next", "exitAfterLast": True},
    {"stepID": 73, "step": "End Loop"},
    {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "byCalculation", "record": "$row", "withDialog": False},
    ELSE,
    iff('$sp = "ready" and DevTime::BillingStatus = "In review"'),
    setf("ReadyDate", TODAY),
    END,
    iff('$sp = "paid" and DevTime::BillingStatus = "Due"'),
    ask('"Mark this session as paid today?"', "Mark paid"),
    iff("Get ( LastMessageChoice ) ≠ 2"), ex('"0"'), END,
    setf("PaidDate", TODAY), setf("PaymentReference", '"Marked paid by hand"'),
    END,
    iff('$sp = "review" and DevTime::BillingStatus = "Paid"'),
    ask('"This session is marked paid. Clear the payment and put it back in review?"', "Clear payment"),
    iff("Get ( LastMessageChoice ) ≠ 2"), ex('"0"'), END,
    END,
    iff('$sp = "review" and DevTime::BillingStatus ≠ "Processing"'),
    setf("ReadyDate", '""'), setf("PaidDate", '""'), setf("PaymentReference", '""'), setf("PaymentURL", '""'), setf("PaymentStartedDate", '""'),
    END,
    COMMIT,
    END,
    {"stepID": 1, "step": "Perform Script", "script": "Dev Time Totals"},
    {"stepID": 80, "step": "Refresh Window", "flushCachedJoinResults": True},
    ex('"1"')]

PAY = head("The Pay button on the Dev Time page. The payment connection is not built yet: this only says what is due.", "none") + [
    {"stepID": 1, "step": "Perform Script", "script": "Dev Time Totals"},
    {"stepID": 87, "step": "Show Custom Dialog", "title": '"Dev Time"', "message": '$$DEV_TIME_DUE & " is due. Online payment is not set up yet."', "button1": '"OK"', "button1Commit": False},
    ex('"1"')]


def open_body():
    body = json.loads(json.dumps(ui.OPEN))
    rng = next(s for s in body if s.get("name") == "$range")
    at = next(i for i, s in enumerate(body) if s.get("step") == "If")
    els = next(i for i, s in enumerate(body) if s.get("step") == "Else")
    find = body[els:next(i for i, s in enumerate(body) if i > els and s.get("step") == "End If")]
    unpaid = [iff('$$DEV_TIME_PERIOD = "Unpaid"'), {"stepID": 22, "step": "Enter Find Mode", "pause": False},
              setf("Billable", '"Yes"'), setf("PaidDate", '"="'), {"stepID": 28, "step": "Perform Find", "restore": False},
              {"stepID": 125, "step": "Else If", "condition": "IsEmpty ( $range )"}]
    body[at:at + 1] = unpaid
    end = next(i for i, s in enumerate(body) if i > at + len(unpaid) and s.get("step") == "End If")
    body.insert(end + 1, {"stepID": 1, "step": "Perform Script", "script": "Dev Time Totals"})
    only = lambda operation: {"stepID": 126, "step": "Constrain Found Set", "restore": True,
                              "findRequests": [{"operation": operation, "criteria": [{"field": "DevTime::Billable", "criterion": "==Yes"}]}]}
    sort = next(i for i, s in enumerate(body) if s.get("step") == "Sort Records")
    body[sort:sort] = [c("********Billable and Unbillable tabs********"), iff('$$DEV_TIME_KIND = "Billable"'), only("include"),
                       {"stepID": 125, "step": "Else If", "condition": '$$DEV_TIME_KIND = "Unbillable"'}, only("exclude"), END]
    at = body.index(rng)
    body.insert(at, iff('$$DEV_TIME_PERIOD = "Unpaid"'))
    body[at + 1:at + 1] = [c("Unpaid time is always billable"), sv("$$DEV_TIME_KIND", '""'), END]
    return body


TL, WIDE = ui.TOPLEFT, ui.WIDE
TR = {"top": True, "left": False, "right": True, "bottom": False}


KIND = head("The All, Billable and Unbillable tabs on the Dev Time page.", "All, Billable or Unbillable") + [
    c("$$DEV_TIME_KIND is set here, and cleared by Open Dev Time for Unpaid"),
    sv("$$DEV_TIME_KIND", 'Let ( ~sp = Get ( ScriptParameter ) ; If ( ~sp = "All" ; "" ; ~sp ) )'),
    iff('$$DEV_TIME_KIND = "Unbillable" and $$DEV_TIME_PERIOD = "Unpaid"'),
    sv("$$DEV_TIME_PERIOD", '"All"'),
    END,
    {"stepID": 1, "step": "Perform Script", "script": "Open Dev Time", "parameter": "$$DEV_TIME_PERIOD"},
    ex('"1"')]


def page_objects():
    top = 50
    old = ui.page_objects()
    totals = lambda o: o["type"] in ("rectangle", "label") and top + 16 <= o["bounds"]["top"] <= top + 46
    out = [o for o in old if not totals(o) and o.get("text") != "No charge"]
    # list rows: the status sits between the date and the hours
    portal = next(o for o in out if o["type"] == "portal")
    portal["objects"] = [o for o in portal["objects"] if o.get("text") != "No charge"]
    for o in portal["objects"]:
        if o.get("field") == "DevTime::WorkDate":
            o["bounds"]["width"] = 140
    portal["objects"].insert(-1, ui.field("BillingStatus", (158, 27, 130, 20), "UI Kit - List Row Status",
                                          conditionalFormatting=[{"formula": f'Self = "{k}"', "set": {"color": v}} for k, v in COLORS.items()]))
    # tabs above the list
    portal["bounds"] = ui.box(20, top + 146, 424, 472)
    portal["rows"] = 9
    for i, kind in enumerate(("All", "Billable", "Unbillable")):
        on = "" if kind == "All" else kind
        out.append({"type": "button", "text": "No Charge" if kind == "Unbillable" else kind, "bounds": ui.box(20 + i * 143, top + 108, 138, 30), "style": "UI Kit - Button Dark", "anchors": TL,
                    "action": ui.perform("Set Dev Time Kind", f'"{kind}"'), "showHandCursor": True,
                    "conditionalFormatting": [{"formula": f'$$DEV_TIME_KIND = "{on}"', "set": {"background-color": ui.TEAL}}]})
    # totals: hours, amount, sessions and what is ready to pay
    cards = (("HOURS", "<<DevTime::TotalHours>>", ui.HRS), ("AMOUNT", "<<DevTime::TotalCharge>>", ui.USD),
             ("SESSIONS", "<<DevTime::SessionCount>>", {"number": {"format": "decimal", "fixedDecimal": True, "decimalDigits": 0, "symbolPosition": "none"}}))
    for i, (t, m, f) in enumerate(cards):
        x = 20 + i * 294
        out += [{"type": "rectangle", "bounds": ui.box(x, top + 16, 278, 76), "style": "UI Kit - Card White", "anchors": TL},
                ui.label(t, (x + 18, top + 26, 240, 18), "UI Kit - Section Heading"),
                ui.label(m, (x + 18, top + 46, 240, 36), "UI Kit - Stat Number", dataFormatting=f)]
    x = 902
    out += [{"type": "rectangle", "bounds": ui.box(x, top + 16, 278, 76), "style": "UI Kit - Card White", "anchors": WIDE},
            ui.label("BALANCE DUE", (x + 18, top + 26, 120, 18), "UI Kit - Section Heading"),
            ui.label("<<$$DEV_TIME_SENT>>", (x + 130, top + 24, 132, 18), "UI Kit - Muted Text", localStyle=ui.RIGHT, anchors=TR),
            ui.label("<<$$DEV_TIME_REVIEW>>", (x + 130, top + 72, 132, 18), "UI Kit - Muted Text", localStyle=ui.RIGHT, anchors=TR),
            ui.label("<<$$DEV_TIME_DUE>>", (x + 18, top + 46, 150, 36), "UI Kit - Stat Number"),
            {"type": "button", "text": "Pay", "bounds": ui.box(x + 176, top + 44, 86, 28), "style": "UI Kit - Button Primary", "anchors": TR,
             "action": ui.perform("Pay Dev Time"), "hideCondition": "not ( $$DEV_TIME_DUE_NUMBER > 0 )", "showHandCursor": True}]
    # header
    out += [{"type": "button", "text": "Unpaid", "bounds": ui.box(888, 9, 86, 32), "style": "UI Kit - Button Dark", "anchors": TL,
             "action": ui.perform("Open Dev Time", '"Unpaid"'), "showHandCursor": True,
             "conditionalFormatting": [{"formula": '$$DEV_TIME_PERIOD = "Unpaid"', "set": {"background-color": ui.TEAL}}]},
            {"type": "button", "text": "Approve all", "bounds": ui.box(980, 9, 104, 32), "style": "UI Kit - Button Primary", "anchors": TR,
             "action": ui.perform("Set Dev Time Status", '"approveAll"'), "hideCondition": f'{RILEY_ONLY} or $$DEV_TIME_REVIEW = ""', "showHandCursor": True}]
    # review buttons for the selected session, top right of the Work Completed card
    for text, x, param, show, style in (("Back to review", 788, "review", 'DevTime::BillingStatus = "Due" or DevTime::BillingStatus = "Paid"', "UI Kit - Button Secondary"),
                                        ("Mark paid", 916, "paid", 'DevTime::BillingStatus = "Due"', "UI Kit - Button Secondary"),
                                        ("Approve", 1044, "ready", 'DevTime::BillingStatus = "In review"', "UI Kit - Button Primary")):
        out.append({"type": "button", "text": text, "bounds": ui.box(x, top + 118, 120, 28), "style": style, "anchors": TR,
                    "action": ui.perform("Set Dev Time Status", f'"{param}"'), "hideCondition": f"{RILEY_ONLY} or not ( {show} )", "showHandCursor": True})
    # billing card: five lines, with the status first
    low = {"top": False, "left": True, "right": False, "bottom": True}
    names = ("Billable", "Hourly rate", "Amount", "Worked in")
    fieldnames = ("DevTime::Billable", "DevTime::Rate", "DevTime::Charge", "DevTime::FileName")
    for o in out:
        if o["type"] == "label" and o.get("text") in names:
            o["bounds"]["top"] = top + 434 + (names.index(o["text"]) + 1) * 36
        if o["type"] == "field" and o.get("field") in fieldnames and o["bounds"]["left"] > 800:
            o["bounds"]["top"] = top + 430 + (fieldnames.index(o["field"]) + 1) * 36
    none = "Get ( FoundCount ) = 0"
    out += [ui.label("Status", (846, top + 434, 106, 20), "UI Kit - Field Label", anchors=low, hideCondition=none),
            ui.field("BillingStatus", (954, top + 430, 222, 24), "UI Kit - Value", anchors=low, hideCondition=none,
                     conditionalFormatting=[{"formula": f'Self = "{k}"', "set": {"color": v}} for k, v in COLORS.items()])]
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--username", required=True)
    p.add_argument("--credentials-from")
    p.add_argument("--no-prompt", action="store_true")
    p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    hosted = a.file.lower().startswith("fmnet") and "localhost" not in a.file.lower()
    if hosted and not a.file.lower().endswith("/mel2-dev"):
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            sys.exit("Stopped. A live file can only be changed or checked by Riley, from a terminal.")
        if a.apply and input(f"This changes {a.file}. Type LIVE to go on: ").strip() != "LIVE":
            sys.exit("Stopped. Nothing was changed.")

    def fm(ops, dry=False):
        with tempfile.NamedTemporaryFile("w", suffix=".ndjson", delete=False, encoding="utf-8") as f:
            f.write("\n".join(json.dumps(o, ensure_ascii=False) for o in ops) + "\n")
        cmd = [CLI, "--file=" + a.file, "--username=" + a.username, "--keychain", "--no-prompt" if a.no_prompt else "--prompt"]
        if a.credentials_from:
            cmd.append("--credentials-from=" + a.credentials_from)
        if dry:
            cmd.append("--dry-run")
        try:
            r = subprocess.run(cmd + [f.name], capture_output=True, text=True)
        finally:
            os.unlink(f.name)
        rows = []
        for line in (r.stdout + "\n" + r.stderr).splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
        bad = [x for x in rows if x.get("status") == "error" or x.get("type") == "fatal"]
        done = next((x for x in rows if x.get("type") == "summary"), None)
        if bad or not done or done.get("rolledBack"):
            for x in bad:
                print("  ERROR:", x.get("op", "open"), "-", (x.get("error") or {}).get("message"))
            if not bad:
                print("  ERROR: no clean finish.", r.stderr[-500:])
            sys.exit("Stopped. " + ("Nothing was changed." if dry or (done and done.get("rolledBack")) else "Check the file before running again."))
        return [x["result"] for x in rows if x.get("op")]

    names = lambda r: {i["name"] for i in r["items"]}
    scripts, layouts = fm([{"op": "read:script", "flatten": True}, {"op": "read:layout", "flatten": True}])
    print("Opened", a.file)
    if ui.PAGE not in names(layouts) or "Open Dev Time" not in names(scripts):
        sys.exit("Stopped. The Dev Time page is not in this file yet. Run dev_time_ui_migrate.py first.")
    have = names(fm([{"op": "read:field", "table": "DevTime"}])[0])
    page = fm([{"op": "read:layout", "name": ui.PAGE, "detail": True}])[0]
    old = page["contents"]["objects"]
    new_fields = [o for o in fields() if o["name"] not in have]
    new_scripts = [{"op": "create:script", "name": n, "body": b, "hidden": True}
                   for n, b in (("Dev Time Totals", TOTALS), ("Set Dev Time Kind", KIND), ("Set Dev Time Status", SET_STATUS), ("Pay Dev Time", PAY)) if n not in names(scripts)]
    page_done = "Set Dev Time Kind" in json.dumps(page)
    expected = 54 if "Set Dev Time Status" in json.dumps(page) else len(ui.page_objects())      # 54: this update before the tabs
    if not page_done and len(old) != expected:
        sys.exit(f"Stopped. The Dev Time page has been changed by hand ({len(old)} objects), and this would replace it. Nothing was changed.")
    if not (new_fields or new_scripts or not page_done):
        sys.exit("Already in the file. Nothing to do.")
    print(f"To add: {len(new_fields)} fields, {len(new_scripts)} scripts" + ("" if page_done else ", and the updated Dev Time page") + ".")
    if not a.apply:
        if new_fields or new_scripts:
            fm(new_fields or new_scripts, dry=True)
        print("Check passed. Nothing was changed. Add --apply to make the changes.")
        return
    for ops in (new_fields, new_scripts):
        if ops:
            fm(ops, dry=True)
            fm(ops)
    if not page_done:
        opened = fm([{"op": "read:script", "name": "Open Dev Time"}])[0]
        ops = [{"op": "update:script", "name": "Open Dev Time", "token": opened["token"], "body": open_body()},
               {"op": "update:layout", "name": ui.PAGE, "removeObjects": [{"id": o["id"]} for o in old], "addObjects": page_objects()}]
        fm(ops, dry=True)
        fm(ops)
    print("All changes are in the file.")


if __name__ == "__main__":
    main()
