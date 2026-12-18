"""Dev Time page for Tony, a readable Dev Time table, and the Dev popover on Consultant Home.

Builds the ops only; it opens no file. Step 1 (base) is the same for every file. Step 2 (home, table) needs the
object ids of the file it goes to, so it takes a read:layout detail result of each layout.
"""
import json, os
from dev_time_scripts import c, sv, iff, ELSE, END, ex, INIT
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE, TABLE, THEME = "Dev Time Review", "DevTime", "Sophisticated UI Kit"
SETS = ("Consultant", "Billing", "Admin", "Admin Dan")
RILEY = 'Get ( AccountName ) <> "Riley Barlow"'          # same test the home page already uses
TEAL, WHITE = "rgba(12.549%,74.1176%,80.7843%,1)", "rgba(100%,100%,100%,1)"
TOPLEFT = {"top": True, "left": True, "right": False, "bottom": False}
WIDE = {"top": True, "left": True, "right": True, "bottom": False}          # the last card in a row fills a wide window
USD = {"number": {"format": "currency", "fixedDecimal": True, "decimalDigits": 2, "useThousandsSeparator": True, "currencySymbol": "$", "symbolPosition": "leadingInside"}}
HRS = {"number": {"format": "decimal", "fixedDecimal": True, "decimalDigits": 2, "useThousandsSeparator": True, "currencySymbol": " h", "symbolPosition": "trailingOutside"}}
DAY = {"date": {"format": "shortWithDayName"}}
STAMP = {"date": {"format": "shortWithDayName"}, "time": {"format": "hoursMinutes", "use24Hour": False}}

# ---------- theme ----------
BORDERS = "".join(f"border-{s}-color: rgba(89.0196%,87.8431%,84.7059%,1);border-{s}-style: solid;border-{s}-width: 1pt;" for s in ("top", "right", "bottom", "left"))
RADIUS = "".join(f"border-{s}-radius: 8pt 8pt;" for s in ("top-left", "top-right", "bottom-left", "bottom-right"))
NOBORDER = "".join(f"border-{s}-style: none;" for s in ("top", "right", "bottom", "left"))
CSS = f"""
shape.ui_kit_card_white:normal .self {{ background-image: none; background-color: {WHITE}; {BORDERS} {RADIUS} border-image-source: none; }}
text_box.ui_kit_stat_number:normal .self {{ font-size: 22pt; font-weight: bold; color: rgba(22.7451%,22.7451%,22.7451%,1); }}
edit_box.ui_kit_value:normal .self {{ background-image: none; background-color: rgba(0%,0%,0%,0); {NOBORDER} border-image-source: none; font-size: 11pt; color: rgba(13%,13%,13%,1); }}
text_box.ui_kit_muted:normal .self {{ font-size: 10pt; color: rgba(46.6667%,46.6667%,46.6667%,1); }}
"""
NEW_STYLES = {"ui_kit_card_white": "UI Kit - Card White", "ui_kit_stat_number": "UI Kit - Stat Number", "ui_kit_value": "UI Kit - Value", "ui_kit_muted": "UI Kit - Muted Text"}


def theme_ops():
    with open(os.path.join(HERE, "06_theme_duplicate.ndjson")) as f:
        dup = json.loads(f.readline())
    with open(os.path.join(HERE, "15_theme_styles_step234.ndjson")) as f:
        kit = json.loads(f.readline())
    return [dup, {"op": "update:theme", "name": THEME, "css": kit["css"] + CSS, "namedStyleNames": {**kit["namedStyleNames"], **NEW_STYLES}}]


# ---------- scripts ----------
def head(purpose, param):
    return [c("PURPOSE: " + purpose), c("Start, End Context: Any, DevTime"), c("2026-12-12, RB, Created script."), c("Parameter: " + param), c(), *INIT]


OPEN = head("Open the Dev Time page showing one period, newest first. Used by the home page and by the period buttons.",
            'This Month (also when empty), Last Month, This Year or All') + [
    {"stepID": 79, "step": "Freeze Window"},
    c("----------POPULATE PARAMETERS, VARIABLES, CONSTANTS-----------"),
    c("$$DEV_TIME_PERIOD is set only here. The period buttons read it to show which one is on"),
    sv("$$DEV_TIME_PERIOD", 'Let ( ~sp = Get ( ScriptParameter ) ; If ( IsEmpty ( ~sp ) ; "This Month" ; ~sp ) )'),
    sv("$range", '''Let ( [
~t = Get ( CurrentDate ) ; ~m = Month ( ~t ) ; ~y = Year ( ~t )
] ;
Case (
$$DEV_TIME_PERIOD = "This Month" ; Date ( ~m ; 1 ; ~y ) & "..." & Date ( ~m + 1 ; 0 ; ~y ) ;
$$DEV_TIME_PERIOD = "Last Month" ; Date ( ~m - 1 ; 1 ; ~y ) & "..." & Date ( ~m ; 0 ; ~y ) ;
$$DEV_TIME_PERIOD = "This Year" ; Date ( 1 ; 1 ; ~y ) & "..." & Date ( 12 ; 31 ; ~y ) ;
""
)
)'''),
    c(), c("----------DO SCRIPT ACTION-----------"),
    {"stepID": 6, "step": "Go to Layout", "layout": PAGE},
    iff("IsEmpty ( $range )"),
    {"stepID": 23, "step": "Show All Records"},
    ELSE,
    c("********No rows in the period is fine: the page says so********"),
    {"stepID": 22, "step": "Enter Find Mode", "pause": False},
    {"stepID": 76, "step": "Set Field", "field": "DevTime::WorkDate", "value": "$range"},
    {"stepID": 28, "step": "Perform Find", "restore": False},
    END,
    {"stepID": 39, "step": "Sort Records", "withDialog": False, "restore": True, "sortOrder": {"fields": [{"field": "DevTime::StartTS", "order": "descending"}], "maintain": True, "blanksLast": False}},
    {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "first"},
    {"stepID": 80, "step": "Refresh Window"},
    c(), c("----------WRAP UP-----------"), ex('"1"')]

SELECT = head("Show the session that was clicked in the list on the Dev Time page.", "none") + [
    c("The list is a portal on the current table, so its row number is the record number"),
    {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "byCalculation", "record": "Get ( ActivePortalRowNumber )", "withDialog": False}]


# ---------- page ----------
def box(l, t, w, h): return {"left": l, "top": t, "width": w, "height": h}
def perform(script, param=None): return {"stepID": 1, "step": "Perform Script", "script": script, **({"parameter": param} if param else {})}
def label(text, b, style, **k): return {"type": "label", "text": text, "bounds": box(*b), "style": style, "anchors": TOPLEFT, **k}
def field(name, b, style, **k):
    return {"type": "field", "field": "DevTime::" + name, "label": "", "bounds": box(*b), "style": style, "anchors": TOPLEFT,
            "browseEntry": "viewOnly", "findEntry": "viewOnly", **k}
RIGHT = [{"part": "self", "state": "normal", "set": {"text-align": "right"}}]
HOME_ICON = {"type": "button", "text": "", "builtInIcon": "home", "iconPosition": "iconOnly", "iconSize": 20, "tooltip": '"Home"',
             "style": "UI Kit - Button Dark", "action": perform("Home Button"), "anchors": TOPLEFT, "showHandCursor": True}


def page_objects():
    o = [{**HOME_ICON, "bounds": box(14, 8, 41, 34)},
         label("Dev Time", (68, 10, 180, 30), "• Header Text", localStyle=[{"part": "self", "state": "normal", "set": {"font-size": "18pt", "font-weight": "bold"}}])]
    for i, p in enumerate(("This Month", "Last Month", "This Year", "All")):
        o.append({"type": "button", "text": p, "bounds": box(440 + i * 112, 9, 106, 32), "style": "UI Kit - Button Dark", "anchors": TOPLEFT,
                  "action": perform("Open Dev Time", f'"{p}"'), "showHandCursor": True,
                  "conditionalFormatting": [{"formula": f'$$DEV_TIME_PERIOD = "{p}"', "set": {"background-color": TEAL}}]})
    o.append({"type": "button", "text": "Edit", "builtInIcon": "edit", "iconPosition": "left", "iconSize": 14, "bounds": box(1090, 9, 90, 32), "style": "UI Kit - Button Dark",
              "anchors": {"top": True, "left": False, "right": True, "bottom": False}, "action": {"stepID": 6, "step": "Go to Layout", "layout": TABLE}, "hideCondition": RILEY, "showHandCursor": True})
    top = 50  # header height: bounds below are in layout coordinates
    # totals for the period
    for i, (t, m, f) in enumerate((("HOURS", "<<DevTime::TotalHours>>", HRS), ("AMOUNT", "<<DevTime::TotalCharge>>", USD), ("SESSIONS", "<<DevTime::SessionCount>>", {"number": {"format": "decimal", "fixedDecimal": True, "decimalDigits": 0, "useThousandsSeparator": True, "symbolPosition": "none"}}))):
        x = 20 + i * 392
        o += [{"type": "rectangle", "bounds": box(x, top + 16, 376, 76), "style": "UI Kit - Card White", "anchors": WIDE if i == 2 else TOPLEFT},
              label(t, (x + 18, top + 26, 340, 18), "UI Kit - Section Heading"),
              label(m, (x + 18, top + 46, 340, 36), "UI Kit - Stat Number", **({"dataFormatting": f} if f else {}))]
    # list
    OPENROW = "IsEmpty ( DevTime::EndTS )"
    rows = [
        field("WorkCompleted", (12, 6, 280, 20), "UI Kit - List Row Title", placeholderText=f'If ( {OPENROW} ; "In progress" ; "No note" )'),
        field("WorkDate", (12, 27, 388, 20), "UI Kit - List Row Status", dataFormatting=DAY),
        field("Charge", (296, 6, 104, 20), "UI Kit - List Row Title", dataFormatting=USD, localStyle=RIGHT, hideCondition=f'{OPENROW} or DevTime::Billable <> "Yes"'),
        label("No charge", (296, 10, 95, 18), "UI Kit - Muted Text", localStyle=RIGHT, hideCondition=f'{OPENROW} or DevTime::Billable = "Yes"'),
        field("Hours", (296, 27, 104, 20), "UI Kit - List Row Status", dataFormatting=HRS, localStyle=RIGHT),
        {"type": "button", "text": "", "bounds": box(0, 0, 404, 50), "style": "UI Kit - Row Button", "anchors": TOPLEFT, "action": perform("Select Dev Time Row"), "showHandCursor": True}]
    o.append({"type": "portal", "objectName": "sessions", "tableOccurrence": "DevTime", "rows": 10, "bounds": box(20, top + 108, 424, 510), "style": "UI Kit - List Portal",
              "anchors": {"top": True, "left": True, "right": False, "bottom": True}, "allowVerticalScrolling": True, "scrollBarVisibility": "whenScrolling", "useActiveRowState": True, "objects": rows})
    # selected session
    none = "Get ( FoundCount ) = 0"
    grow = {"top": True, "left": True, "right": True, "bottom": True}
    low = {"top": False, "left": True, "right": False, "bottom": True}
    o += [{"type": "rectangle", "bounds": box(460, top + 108, 720, 264), "style": "UI Kit - Card White", "anchors": grow},
          label("WORK COMPLETED", (478, top + 120, 300, 18), "UI Kit - Section Heading", hideCondition=none),
          field("WorkCompleted", (472, top + 142, 696, 216), "UI Kit - Value", anchors=grow, showVerticalScrollBar=True, scrollBarVisibility="whenScrolling", hideCondition=none,
                placeholderText=f'If ( {OPENROW} ; "Riley is still working on this session." ; "No note was added." )'),
          label("No dev time in this period.", (478, top + 144, 684, 24), "UI Kit - Muted Text", hideCondition="Get ( FoundCount ) > 0")]
    cards = (("TIME", 460, (("Started", "StartTS", STAMP), ("Ended", "EndTS", STAMP), ("Already counted", "OverlapHours", HRS), ("Hours", "Hours", HRS))),
             ("BILLING", 828, (("Billable", "Billable", None), ("Hourly rate", "Rate", USD), ("Amount", "Charge", USD), ("Worked in", "FileName", None))))
    for title, x, lines in cards:
        o += [{"type": "rectangle", "bounds": box(x, top + 388, 352, 230), "style": "UI Kit - Card White", "anchors": {**low, "right": title == "BILLING"}},
              label(title, (x + 18, top + 400, 300, 18), "UI Kit - Section Heading", anchors=low, hideCondition=none)]
        for i, (t, f, fmt) in enumerate(lines):
            y = top + 434 + i * 42
            o += [label(t, (x + 18, y + 4, 106, 20), "UI Kit - Field Label", anchors=low, hideCondition=none),
                  field(f, (x + 126, y, 222, 24), "UI Kit - Value", anchors=low, hideCondition=none, **({"dataFormatting": fmt} if fmt else {}))]
    return o


def base_ops():
    """Everything new. The empty page comes first because the scripts and the page refer to each other."""
    ops = theme_ops() + [
        {"op": "create:field", "table": "DevTime", "name": "WorkDate", "type": "date", "fieldType": "calculated", "calculation": {"text": "GetAsDate ( StartTS )", "context": "DevTime"},
         "comment": "Day the session started. The Dev Time page finds periods with it."},
        {"op": "create:field", "table": "DevTime", "name": "SessionCount", "type": "number", "fieldType": "summary", "summary": {"type": "count", "field": {"field": "PrimaryKey"}},
         "comment": "Number of sessions in the found set"},
        {"op": "create:layout", "name": PAGE, "tableOccurrence": "DevTime", "theme": THEME, "folder": "Consultant/Review", "hidden": True, "geometry": {"baseWidth": 1200},
         "parts": [{"type": "header", "height": 50}, {"type": "body", "height": 638}], "objects": []},
        {"op": "create:script", "name": "Open Dev Time", "body": OPEN},
        {"op": "create:script", "name": "Select Dev Time Row", "hidden": True, "body": SELECT},
        {"op": "update:layout", "name": PAGE, "addObjects": page_objects()}]
    return ops + [{"op": "update:privilegeSet", "name": s, "layouts": {"layouts": [{"name": PAGE, "access": "noAccess"}]}} for s in SETS]


# ---------- existing layouts ----------
def nav(text, icon, i, action):
    return {"type": "button", "text": text, "builtInIcon": icon, "iconPosition": "left", "iconSize": 18, "style": "Navigation Button",
            "bounds": box(18, 18 + i * 46, 200, 43), "anchors": TOPLEFT, "action": action, "showHandCursor": True}


def window(name, layout): return {"stepID": 122, "step": "New Window", "name": f'"{name}"', "layout": layout, "style": {"type": "document"}}


def home_ops(home):
    """Dev popover for Riley, and a Dev Time button for Tony in the Admin popover that full access accounts already have."""
    tops = home["contents"]["objects"]
    if any(o["type"] == "popoverButton" and o.get("text") == "Dev" for o in tops):
        return []
    admin = [o for o in tops if o["type"] == "popoverButton" and o.get("text") == "Admin" and "[Full Access]" in (o.get("hideCondition") or "")]
    assert len(admin) == 1, "Consultant Home does not have the Admin popover this expects."
    pop = admin[0]["popover"]
    low = max(b["bounds"]["top"] + b["bounds"]["height"] for b in pop["objects"])
    items = (("Dev Time", "time", perform("Open Dev Time")), ("Dev Time Table", "table", {"stepID": 6, "step": "Go to Layout", "layout": TABLE}),
             ("Script Log", "history", window("Script Log", "ScriptLog")), ("Login Log", "account", window("Login Log", "LoginLog")),
             ("Audit Log", "note", window("Audit Log", "AuditLog")), ("API Log", "sync", window("API Log", "API_Log")))
    dev = {"type": "popoverButton", "text": "Dev", "bounds": box(1300, 11, 81, 33), "anchors": {"top": True, "left": False, "right": False, "bottom": False},
           "hideCondition": RILEY, "popover": {"width": 236, "height": 18 * 2 + len(items) * 46, "title": "Dev", "popoverArrow": "top", "showTitleBar": False,
                                               "objects": [nav(t, ic, i, a) for i, (t, ic, a) in enumerate(items)]}}
    tony = {**nav("Dev Time", "time", 0, perform("Open Dev Time")), "parent": pop["id"], "bounds": box(18, low + 3, 176, 43)}
    return [{"op": "update:layout", "name": "Consultant Home", "updateObjects": [{"id": pop["id"], "height": low + 3 + 43 + 28}]},
            {"op": "update:layout", "name": "Consultant Home", "addObjects": [dev, tony]}]


def table_ops(table):
    """White headings, money and hours formats, and a way back to the page."""
    tops = table["contents"]["objects"]
    if any(o.get("text") == "Back to Dev Time" for o in tops):
        return []
    edits = []
    for o in tops:
        if o["type"] == "label" and o.get("style") == "Column Header Text":
            align = next((s["set"].get("text-align") for s in o.get("localStyle") or [] if "text-align" in s["set"]), "left")
            edits.append({"id": o["id"], "localStyle": [{"part": "self", "state": "normal", "set": {"color": WHITE, "text-align": align}}]})
        name = (o.get("field") or {}).get("name", "") if o["type"] == "field" else ""
        if name in ("DevTime::Rate", "DevTime::Charge", "DevTime::TotalCharge"):
            edits.append({"id": o["id"], "dataFormatting": USD})
        if name in ("DevTime::Hours", "DevTime::TotalHours", "DevTime::OverlapHours"):
            edits.append({"id": o["id"], "dataFormatting": {"number": {"format": "decimal", "fixedDecimal": True, "decimalDigits": 2, "symbolPosition": "none"}}})
    back = {"type": "button", "text": "Back to Dev Time", "bounds": box(1184, 10, 144, 30), "style": "Navigation Button", "anchors": TOPLEFT,
            "action": perform("Open Dev Time", "$$DEV_TIME_PERIOD"), "showHandCursor": True}
    return [{"op": "update:layout", "name": TABLE, "updateObjects": edits, "addObjects": [back]}]


if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    with open(os.path.join(HERE, "31_dev_time_ui_base.ndjson"), "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(o, ensure_ascii=False) for o in base_ops()) + "\n")
    with open(out) as f:
        read = [json.loads(l)["result"] for l in f if l.startswith('{"op"')]
    byname = {r["name"]: r for r in read if r.get("contents")}
    with open(os.path.join(HERE, "32_dev_time_ui_home.ndjson"), "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(o, ensure_ascii=False) for o in home_ops(byname["Consultant Home"]) + table_ops(byname[TABLE])) + "\n")
    print("written")
