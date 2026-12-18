"""Stripe payments for dev time: the table, layouts, access and script bodies. Opens no file. Used by stripe_pay.py.

MEL2 talks to Stripe live, every other file name talks to the sandbox. Stripe Request refuses a key of the wrong kind,
so a copy of live opened as MEL2-Dev can't charge anyone. The key is typed into FileMaker by Riley and is never in this folder.
"""
from dev_time_scripts import c, sv, iff, ELSE, END, ex, url, INIT
import dev_time_ui as ui

TABLE, ROWS = "Stripe_API_Settings", "DevTimeStripe"
VERSION = "2026-09-30.endive"                       # Stripe API version these scripts were written against
SERVER = "fm.coyotedev.com"
ACH_NOTE = "Bank transfer (ACH) is preferred. Please choose US bank account if you can."
SETS = ("Consultant", "Billing", "Admin", "Admin Dan")
COMMIT = {"stepID": 75, "step": "Commit Records/Requests", "withDialog": False}
LOOP, LOOPEND = {"stepID": 71, "step": "Loop"}, {"stepID": 73, "step": "End Loop"}
def exitif(x): return {"stepID": 72, "step": "Exit Loop If", "condition": x}
def run(script, param=None): return {"stepID": 1, "step": "Perform Script", "script": script, **({"parameter": param} if param else {})}
def api(target, request): return {"stepID": 203, "step": "Execute FileMaker Data API", "target": target, "request": request, "select": True}
def say(m): return {"stepID": 87, "step": "Show Custom Dialog", "title": '"Dev Time"', "message": m, "button1": '"OK"', "button1Commit": False}
def ask(m, yes): return {"stepID": 87, "step": "Show Custom Dialog", "title": '"Dev Time"', "message": m, "button1": '"Cancel"', "button1Commit": False,
                         "button2": f'"{yes}"', "button2Commit": True}
def result(code, message): return f'JSONSetElement ( "{{}}" ; [ "errorCode" ; {code} ; JSONString ] ; [ "message" ; {message} ; JSONString ] )'
def head(purpose, param, returns): return [c("PURPOSE: " + purpose), c("Start, End Context: Any, Any"), c("2026-12-12, RB, Created script."),
                                            c("Parameter: " + param), c("Returns: " + returns), c(), *INIT]
CODE = 'JSONGetElement ( {} ; "messages[0].code" )'
SCRIPTRESULT = "Get ( ScriptResult )"
RETURNS = 'JSON with errorCode ("0" when it worked) and message'
DATE = '''Let ( ~t = Get ( CurrentDate ) ; Right ( "0" & Month ( ~t ) ; 2 ) & "/" & Right ( "0" & Day ( ~t ) ; 2 ) & "/" & Year ( ~t ) )'''
MONEY = '''Let ( [ ~n = Round ( {} + 0 ; 2 ) ; ~d = Int ( ~n ) ; ~c = Right ( "0" & Round ( ( ~n - ~d ) * 100 ; 0 ) ; 2 ) ] ;
"$" & If ( ~d ≥ 1000 ; Div ( ~d ; 1000 ) & "," & Right ( "00" & Mod ( ~d ; 1000 ) ; 3 ) ; ~d ) & "." & ~c )'''
def find(*criteria):      # up to 5000 rows; each criterion is (field, calculation)
    return ('JSONSetElement ( "{}" ; [ "action" ; "read" ; JSONString ] ; [ "layouts" ; "' + ROWS + '" ; JSONString ] ; [ "limit" ; 5000 ; JSONNumber ]'
            + "".join(f' ; [ "query[0].{f}" ; {v} ; JSONString ]' for f, v in criteria) + " )")
def update(*fields):
    return ('JSONSetElement ( "{}" ; [ "action" ; "update" ; JSONString ] ; [ "layouts" ; "' + ROWS + '" ; JSONString ] ; [ "recordId" ; $recordId ; JSONString ]'
            + "".join(f' ; [ "fieldData.{f}" ; {v} ; JSONString ]' for f, v in fields) + " )")
# distinct Stripe payment page ids in $rows
REFS = '''While ( [ ~i = 0 ; ~n = ValueCount ( JSONListKeys ( $rows ; "response.data" ) ) ; ~list = "" ; ~ref = "" ] ;
~i < ~n ;
[ ~ref = JSONGetElement ( $rows ; "response.data[" & ~i & "].fieldData.PaymentReference" ) ;
~list = If ( Left ( ~ref ; 3 ) = "cs_" and IsEmpty ( FilterValues ( ~list ; ~ref ) ) ; List ( ~list ; ~ref ) ; ~list ) ;
~i = ~i + 1 ] ;
~list )'''
COUNT = 'ValueCount ( JSONListKeys ( $rows ; "response.data" ) )'
def row(f): return f'JSONGetElement ( $rows ; "response.data[" & $i & "].{f}" )'
def each(*steps):         # steps run for every row in $rows, with $i and $recordId set
    return [sv("$i", "0"), LOOP, exitif("$i ≥ $n"), sv("$recordId", row("recordId")), *steps, sv("$i", "$i + 1"), LOOPEND]
def request(method, path, body='""'):
    return run("Stripe Request", f'JSONSetElement ( "{{}}" ; [ "method" ; "{method}" ; JSONString ] ; [ "path" ; {path} ; JSONString ] ; [ "body" ; {body} ; JSONString ] )')
EXPAND = '"?expand%5B%5D=payment_intent"'
ERR = 'JSONGetElement ( $session ; "error.message" )'

MODE = 'If ( Get ( FileName ) = "MEL2" ; "live" ; "test" )'
KEY_OK = 'not IsEmpty ( FilterValues ( Left ( $key ; 8 ) ; List ( "rk_" & $mode & "_" ; "sk_" & $mode & "_" ) ) )'

REQUEST = head("Send one request to Stripe. Live MEL2 uses the live key, every other file uses a sandbox key.",
               'JSON with method (GET or POST), path after /v1/, and body (form encoded; never empty for POST)',
               "Stripe's JSON. If Stripe could not be reached: error.message, and error.code of mel_no_key, mel_wrong_key or mel_connection") + [
    c("----------POPULATE PARAMETERS, VARIABLES, CONSTANTS-----------"),
    c("Constants"), sv("$version", f'"{VERSION}"'), sv("$mode", MODE),
    c("Parameters"), sv("$sp", "Get ( ScriptParameter )"), sv("$method", 'JSONGetElement ( $sp ; "method" )'), sv("$body", 'JSONGetElement ( $sp ; "body" )'),
    c("Variables"), sv("$key", f'ExecuteSQL ( "SELECT SecretKey FROM {TABLE}" ; "" ; "" )'), c(),
    c("----------DO SCRIPT ACTION-----------"),
    iff('IsEmpty ( $key ) or $key = "?"'),
    ex('JSONSetElement ( "{}" ; [ "error.code" ; "mel_no_key" ; JSONString ] ; [ "error.message" ; "This file has no Stripe key yet." ; JSONString ] )'), END,
    c("********A live key only works in MEL2, and a sandbox key only works outside it********"),
    iff(f"not ( {KEY_OK} )"),
    ex('JSONSetElement ( "{}" ; [ "error.code" ; "mel_wrong_key" ; JSONString ] ; [ "error.message" ; "The saved Stripe key is not a " & $mode & " key, so it was not used." ; JSONString ] )'), END,
    url("$response", '"https://api.stripe.com/v1/" & JSONGetElement ( $sp ; "path" )',
        '"--request " & $method & " --max-time 30 --header \\"Authorization: Bearer " & $key & "\\" --header \\"Stripe-Version: " & $version & "\\"" & If ( $method = "POST" ; " --data @$body" ; "" )'),
    sv("$error", "Get ( LastError )"), sv("$key", '""'),
    iff('Left ( Trim ( $response ) ; 1 ) ≠ "{" or Left ( JSONFormatElements ( $response ) ; 1 ) = "?"'),
    ex('JSONSetElement ( "{}" ; [ "error.code" ; "mel_connection" ; JSONString ] ; [ "error.message" ; If ( $error = 1627 ; "Stripe did not accept the saved key." ; "Could not reach Stripe (error " & $error & ")." ) ; JSONString ] )'), END,
    c(), c("----------WRAP UP-----------"), ex("$response")]

SET_KEY = head("Riley enters or replaces this file's Stripe key. Run it from the Script Workspace, or press Pay when there is no key.", "none", RETURNS) + [
    iff(ui.RILEY), ex(result('"1"', '"Only Riley can do this."')), END,
    sv("$mode", MODE), sv("$kind", 'If ( $mode = "live" ; "LIVE" ; "sandbox" )'),
    {"stepID": 87, "step": "Show Custom Dialog", "title": '"Stripe key"',
     "message": '"Paste the restricted key from your Stripe " & $kind & " account. It starts with rk_" & $mode & "_"',
     "input1": "$key", "input1Label": '"Restricted key"', "input1Password": True, "button1": '"Cancel"', "button1Commit": False, "button2": '"Save"', "button2Commit": True},
    iff("Get ( LastMessageChoice ) ≠ 2"), ex(result('"1"', '"Cancelled."')), END,
    sv("$key", 'Substitute ( $key ; [ " " ; "" ] ; [ Char ( 9 ) ; "" ] ; [ Char ( 10 ) ; "" ] ; [ Char ( 13 ) ; "" ] )'),
    iff(f"not ( {KEY_OK} )"),
    say('"That is not a " & $kind & " key, so nothing was saved. " & Get ( FileName ) & " needs one that starts with rk_" & $mode & "_"'),
    ex(result('"1"', '"Wrong kind of key."')), END,
    c("********One row holds the key********"),
    api("$rows", f'JSONSetElement ( "{{}}" ; [ "action" ; "read" ; JSONString ] ; [ "layouts" ; "{TABLE}" ; JSONString ] )'),
    sv("$recordId", 'If ( ' + CODE.format("$rows") + ' = "0" ; JSONGetElement ( $rows ; "response.data[0].recordId" ) ; "" )'),
    api("$saved", f'''Let ( ~base = JSONSetElement ( "{{}}" ; [ "layouts" ; "{TABLE}" ; JSONString ] ; [ "fieldData.SecretKey" ; $key ; JSONString ] ) ;
If ( IsEmpty ( $recordId ) ; JSONSetElement ( ~base ; "action" ; "create" ; JSONString ) ;
JSONSetElement ( ~base ; [ "action" ; "update" ; JSONString ] ; [ "recordId" ; $recordId ; JSONString ] ) ) )'''),
    sv("$key", '""'),
    iff(CODE.format("$saved") + ' ≠ "0"'),
    say('"The key was not saved: " & JSONGetElement ( $saved ; "messages[0].message" )'), ex(result('"1"', '"Not saved."')), END,
    c("********Try it********"),
    request("GET", '"checkout/sessions?limit=1"'), sv("$session", SCRIPTRESULT),
    iff('JSONGetElement ( $session ; "object" ) ≠ "list"'),
    say(f'"The key was saved, but the test did not work: " & {ERR}'), ex(result('"1"', ERR)), END,
    say('"The Stripe " & $kind & " key is saved and works."'), ex(result('"0"', '""'))]

EXPIRE = head("Close an open Stripe payment page and take it off every session it covered, so it can't be paid any more.",
              "the PaymentReference of a session", RETURNS + ". Not 0 means it may still be paid: leave the session as it is") + [
    sv("$ref", "Get ( ScriptParameter )"),
    c("Nothing to close when there is no Stripe payment page"),
    iff('Left ( $ref ; 3 ) ≠ "cs_"'), ex(result('"0"', '""')), END,
    request("GET", '"checkout/sessions/" & $ref'), sv("$session", SCRIPTRESULT),
    iff('JSONGetElement ( $session ; "status" ) = "open"'),
    request("POST", '"checkout/sessions/" & $ref & "/expire"', '"expand%5B%5D=payment_intent"'), sv("$session", SCRIPTRESULT), END,
    iff('JSONGetElement ( $session ; "status" ) = "complete"'),
    ex(result('"1"', '"A payment for this was already sent in Stripe. Reopen the Dev Time page to see it."')), END,
    iff('JSONGetElement ( $session ; "status" ) ≠ "expired"'), ex(result('"1"', ERR)), END,
    c("********Take it off the sessions********"),
    api("$rows", find(("PaymentReference", '"*"'), ("PaidDate", '"="'))), sv("$n", COUNT), sv("$failed", "0"),
    *each(iff(row("fieldData.PaymentReference") + " = $ref"), api("$saved", update(("PaymentReference", '""'), ("PaymentURL", '""'))),
          sv("$failed", "$failed + ( " + CODE.format("$saved") + ' ≠ "0" )'), END),
    iff("$failed > 0"), ex(result('"1"', '"The payment page is closed, but a session is open on another computer. Try again in a moment."')), END,
    ex(result('"0"', '""'))]

CHECK = head("Ask Stripe about every payment page not yet finished, and mark the sessions paid, processing or due again.",
             "quiet = skip it when it ran in the last 15 seconds. Used by Open Dev Time", RETURNS) + [
    c("$$STRIPE_CHECKED is set only here"),
    iff('Get ( ScriptParameter ) = "quiet" and GetAsNumber ( Get ( CurrentTimestamp ) ) - $$STRIPE_CHECKED < 15'), ex(result('"0"', '""')), END,
    api("$rows", find(("PaymentReference", '"*"'), ("PaidDate", '"="'))),
    c("401 means no rows were found"),
    iff(CODE.format("$rows") + ' = "401"'), ex(result('"0"', '""')), END,
    iff(CODE.format("$rows") + ' ≠ "0"'), ex(result(CODE.format("$rows"), 'JSONGetElement ( $rows ; "messages[0].message" )')), END,
    sv("$n", COUNT), sv("$refs", REFS), sv("$today", DATE), sv("$r", "1"), sv("$note", '""'), sv("$problem", '""'),
    LOOP, exitif("$r > ValueCount ( $refs )"),
    sv("$ref", "GetValue ( $refs ; $r )"),
    request("GET", '"checkout/sessions/" & $ref & ' + EXPAND), sv("$session", SCRIPTRESULT),
    c("********A bank transfer stays processing for several business days. It can still fail, and then the time is due again********"),
    sv("$state", '''Let ( [ ~status = JSONGetElement ( $session ; "status" ) ; ~pay = JSONGetElement ( $session ; "payment_status" ) ; ~intent = JSONGetElement ( $session ; "payment_intent.status" ) ] ;
Case (
JSONGetElement ( $session ; "id" ) ≠ $ref ; "unknown" ;
~status = "open" ; "open" ;
~status = "expired" ; "expired" ;
~status ≠ "complete" ; "unknown" ;
~pay = "paid" ; "paid" ;
~intent = "requires_payment_method" or ~intent = "canceled" ; "failed" ;
"processing"
) )'''),
    iff('$state = "unknown"'), sv("$problem", ERR), END,
    sv("$sum", "0"),
    *each(iff(row("fieldData.PaymentReference") + " = $ref"),
          sv("$sum", "$sum + " + row("fieldData.Charge")),
          sv("$change", f'''Case (
$state = "paid" ; {update(("PaidDate", "$today"), ("PaymentURL", '""'))} ;
$state = "processing" and IsEmpty ( {row("fieldData.PaymentStartedDate")} ) ; {update(("PaymentStartedDate", "$today"), ("PaymentURL", '""'))} ;
$state = "failed" or $state = "expired" ; {update(("PaymentStartedDate", '""'), ("PaymentReference", '""'), ("PaymentURL", '""'))} ;
"" )'''),
          iff("not IsEmpty ( $change )"), api("$saved", "$change"),
          iff(CODE.format("$saved") + ' ≠ "0"'), sv("$problem", '"A session could not be updated: " & JSONGetElement ( $saved ; "messages[0].message" )'), END,
          END, END),
    sv("$got", 'JSONGetElement ( $session ; "amount_total" ) / 100'),
    iff('$state = "failed"'),
    sv("$note", 'List ( $note ; "The payment of " & ' + MONEY.format("$got") + ' & " did not go through. That time is due again." )'), END,
    iff('$state = "paid" and Round ( $got - $sum ; 2 ) ≠ 0'),
    sv("$note", 'List ( $note ; "Stripe received " & ' + MONEY.format("$got") + ' & ", but the sessions it covered now add up to " & ' + MONEY.format("$sum") + ' & ". Please check the difference." )'), END,
    sv("$r", "$r + 1"), LOOPEND,
    sv("$$STRIPE_CHECKED", "GetAsNumber ( Get ( CurrentTimestamp ) )"),
    iff("not IsEmpty ( $note )"), say("$note"), END,
    c(), c("----------WRAP UP-----------"),
    ex(result('If ( IsEmpty ( $problem ) ; "0" ; "1" )', "$problem"))]

PAY = [c("PURPOSE: The Pay button on the Dev Time page. Opens a Stripe payment page for everything that is due."),
       c("Start, End Context: Any, DevTime"), c("2026-12-12, RB, Created script. Payments go through Stripe."), c("Parameter: none"), c(), *INIT, COMMIT,
    c("********A file without a key********"),
    iff(f'GetAsNumber ( ExecuteSQL ( "SELECT COUNT(*) FROM {TABLE} WHERE SecretKey IS NOT NULL" ; "" ; "" ) ) < 1'),
    iff(ui.RILEY), say('"Online payment is not set up yet."'), ex('"0"'), END,
    run("Stripe Set Key"), ex('"0"'), END,
    c("********Update earlier payments first, so nothing is paid twice********"),
    run("Stripe Check Payment"), sv("$check", SCRIPTRESULT), run("Dev Time Totals"),
    iff('JSONGetElement ( $check ; "errorCode" ) ≠ "0"'),
    say('"Earlier payments could not be checked, so no new payment was started. " & JSONGetElement ( $check ; "message" )'), ex('"0"'), END,
    c("********What is due********"),
    c("Tested on the fields, not on the BillingStatus wording. Same test as Dev Time Totals"),
    api("$rows", find(("ReadyDate", '"*"'), ("PaidDate", '"="'), ("PaymentStartedDate", '"="'), ("Billable", '"==Yes"'), ("EndTS", '"*"'))),
    sv("$n", 'If ( ' + CODE.format("$rows") + f' = "0" ; {COUNT} ; 0 )'), sv("$refs", "If ( $n = 0 ; \"\" ; " + REFS + " )"),
    sv("$sum", "0"), sv("$hours", "0"), sv("$hosting", '""'), sv("$discount", "0"),
    *each(sv("$discount", "$discount + " + row("fieldData.Discount")), sv("$sum", "$sum + " + row("fieldData.Charge")), sv("$hours", "$hours + " + row("fieldData.Hours")),
          iff("not IsEmpty ( " + row("fieldData.HostingMonth") + " )"), sv("$hosting", "List ( $hosting ; " + row("fieldData.WorkCompleted") + " )"), END),
    sv("$cents", "Round ( $sum * 100 ; 0 )"),
    c("Stripe takes no payment under 50 cents"),
    iff("$cents < 50"), {"stepID": 80, "step": "Refresh Window", "flushCachedJoinResults": True}, say('"Nothing is due."'), ex('"0"'), END,
    c("For example: 2 sessions, 3.5 hours and Hosting, February 2027"),
    sv("$covers", '''Let ( ~s = $n - ValueCount ( $hosting ) ;
Substitute ( List ( If ( ~s > 0 ; ~s & If ( ~s = 1 ; " session, " ; " sessions, " ) & Round ( $hours ; 2 ) & " hours" ; "" ) ; $hosting ) ; Char ( 13 ) ; " and " ) &
If ( $discount > 0 ; ", after a discount of " & ''' + MONEY.format("$discount") + ''' ; "" ) )'''),
    sv("$product", 'Case ( IsEmpty ( $hosting ) ; "MEL development time" ; ValueCount ( $hosting ) = $n ; "MEL hosting" ; "MEL development time and hosting" )'),
    ask('If ( Get ( FileName ) = "MEL2" ; "" ; "TEST, no real money. " ) & "Pay " & ' + MONEY.format("$sum") + f' & " for " & $covers & "? Stripe\'s payment page opens in your browser. Bank transfer (ACH) is preferred."', "Continue"),
    iff("Get ( LastMessageChoice ) ≠ 2"), ex('"0"'), END,
    c("********Close older payment pages, so the same time can't be paid on two pages********"),
    sv("$r", "1"), LOOP, exitif("$r > ValueCount ( $refs )"),
    run("Stripe Expire Session", "GetValue ( $refs ; $r )"), sv("$closed", SCRIPTRESULT),
    iff('JSONGetElement ( $closed ; "errorCode" ) ≠ "0"'), say('JSONGetElement ( $closed ; "message" )'), ex('"0"'), END,
    sv("$r", "$r + 1"), LOOPEND,
    c("********Ask Stripe for a payment page. It offers every payment method turned on in the Stripe Dashboard********"),
    c("Bank accounts are verified by bank login only. Typed-in account numbers need a code days later, and the payment would wait for it"),
    sv("$return", f'"fmp://{SERVER}/" & GetAsURLEncoded ( Get ( FileName ) ) & "?script=Open%20Dev%20Time&param=All"'),
    request("POST", '"checkout/sessions"', f'''"mode=payment&success_url=" & GetAsURLEncoded ( $return ) &
"&line_items[0][quantity]=1&line_items[0][price_data][currency]=usd&line_items[0][price_data][unit_amount]=" & $cents &
"&line_items[0][price_data][product_data][name]=" & GetAsURLEncoded ( $product ) &
"&line_items[0][price_data][product_data][description]=" & GetAsURLEncoded ( $covers ) &
"&payment_intent_data[description]=" & GetAsURLEncoded ( $product & ": " & $covers ) &
"&payment_method_options[us_bank_account][verification_method]=instant" &
"&custom_text[submit][message]=" & GetAsURLEncoded ( "{ACH_NOTE}" ) &
"&metadata[file]=" & GetAsURLEncoded ( Get ( FileName ) )'''), sv("$session", SCRIPTRESULT),
    sv("$ref", 'JSONGetElement ( $session ; "id" )'), sv("$url", 'JSONGetElement ( $session ; "url" )'),
    iff('Left ( $ref ; 3 ) ≠ "cs_" or Left ( $url ; 8 ) ≠ "https://"'), say(f'"The payment page could not be opened. " & {ERR}'), ex('"0"'), END,
    c("********Save it on the sessions BEFORE opening it. If that fails, nobody gets the page********"),
    sv("$failed", "0"),
    *each(api("$saved", update(("PaymentReference", "$ref"), ("PaymentURL", "$url"))), sv("$failed", "$failed + ( " + CODE.format("$saved") + ' ≠ "0" )')),
    iff("$failed > 0"), run("Stripe Expire Session", "$ref"),
    say('"A session is open on another computer, so no payment was started. Try again in a moment."'), ex('"0"'), END,
    {"stepID": 111, "step": "Open URL", "url": "$url", "withDialog": False, "inExternalBrowser": True},
    c("Check again when the person comes back from the browser"), sv("$$STRIPE_CHECKED", "0"),
    run("Dev Time Totals"), {"stepID": 80, "step": "Refresh Window", "flushCachedJoinResults": True},
    c(), c("----------WRAP UP-----------"), ex('"1"')]

# ---------- monthly hosting fee (hosting_fee.py) ----------
CHARGE = 'If ( Billable = "Yes" ; Round ( If ( IsEmpty ( FlatAmount ) ; Hours * Rate ; FlatAmount ) ; 2 ) ; 0 )'
HOSTING_FIELDS = (("FlatAmount", "number", "A fixed price instead of hours times rate. Used by the hosting fee."),
                  ("HostingMonth", "text", "Set on hosting fee rows only, such as 2027-02. Stops a month from being added twice."))
HOSTING_ON_LAYOUT = ("FlatAmount", "HostingMonth", "StartTS", "WorkCompleted", "FileName", "Rate")
HOSTING = head("Add the monthly hosting fee to dev time, one row on the 2nd of each month, already marked Due. Run every night by Daily Scripts, and when the Dev Time page opens.",
               "none. In a test file, a date to use as today", "JSON with errorCode, message and added (how many months)") + [
    c("----------POPULATE PARAMETERS, VARIABLES, CONSTANTS-----------"),
    c("Constants. The fee is due on the 2nd, the same day Square billed it"),
    sv("$first", "Date ( 1 ; 2 ; 2027 )"),
    c("To skip a month, set its row to not billable. A deleted row is added again"),
    sv("$today", 'Let ( ~sp = GetAsDate ( Get ( ScriptParameter ) ) ; If ( Get ( FileName ) = "MEL2" or IsEmpty ( ~sp ) or ~sp = "?" ; Get ( CurrentDate ) ; ~sp ) )'),
    sv("$month", "$first"), sv("$added", "0"), sv("$problem", '""'),
    sv("$have", 'ExecuteSQL ( "SELECT HostingMonth FROM DevTime WHERE HostingMonth IS NOT NULL" ; "" ; "" )'),
    c(), c("----------DO SCRIPT ACTION-----------"),
    iff('$have = "?"'), ex(result('"1"', '"The hosting rows could not be read."')), END,
    LOOP, exitif("$month > $today"),
    sv("$key", 'Year ( $month ) & "-" & Right ( "0" & Month ( $month ) ; 2 )'),
    iff("IsEmpty ( FilterValues ( $have ; $key ) )"),
    c("The price. To change it, add a line for the new price above the last one. Months already added keep their price"),
    sv("$amount", 'Case (\n$month < Date ( 2 ; 1 ; 2027 ) ; 30 ;\n175\n)'),
    sv("$ts", 'Right ( "0" & Month ( $month ) ; 2 ) & "/" & Right ( "0" & Day ( $month ) ; 2 ) & "/" & Year ( $month ) & " 00:00:00"'),
    c("Due from the day it is added, so Tony can pay it without Riley approving it"),
    sv("$ready", DATE),
    api("$saved", 'JSONSetElement ( "{}" ; [ "action" ; "create" ; JSONString ] ; [ "layouts" ; "' + ROWS + '''" ; JSONString ] ;
[ "fieldData.StartTS" ; $ts ; JSONString ] ; [ "fieldData.EndTS" ; $ts ; JSONString ] ;
[ "fieldData.WorkCompleted" ; "Hosting, " & MonthName ( $month ) & " " & Year ( $month ) ; JSONString ] ;
[ "fieldData.FlatAmount" ; $amount ; JSONNumber ] ; [ "fieldData.HostingMonth" ; $key ; JSONString ] ;
[ "fieldData.Billable" ; "Yes" ; JSONString ] ; [ "fieldData.ReadyDate" ; $ready ; JSONString ] ; [ "fieldData.Rate" ; "" ; JSONString ] ; [ "fieldData.FileName" ; Get ( FileName ) ; JSONString ] )'''),
    iff(CODE.format("$saved") + ' ≠ "0"'), sv("$problem", 'JSONGetElement ( $saved ; "messages[0].message" )'),
    ELSE,
    c("********Two people may open the page at the same moment. The later row takes itself out********"),
    sv("$recordId", 'JSONGetElement ( $saved ; "response.recordId" )'),
    api("$rows", find(("HostingMonth", '"==" & $key'))),
    sv("$earlier", '''While ( [ ~i = 0 ; ~n = ValueCount ( JSONListKeys ( $rows ; "response.data" ) ) ; ~found = 0 ] ; ~i < ~n ;
[ ~found = ~found + ( GetAsNumber ( JSONGetElement ( $rows ; "response.data[" & ~i & "].recordId" ) ) < GetAsNumber ( $recordId ) ) ; ~i = ~i + 1 ] ; ~found )'''),
    iff("$earlier > 0"),
    api("$saved", 'JSONSetElement ( "{}" ; [ "action" ; "delete" ; JSONString ] ; [ "layouts" ; "' + ROWS + '" ; JSONString ] ; [ "recordId" ; $recordId ; JSONString ] )'),
    ELSE, sv("$added", "$added + 1"), END, END, END,
    sv("$month", "Date ( Month ( $month ) + 1 ; Day ( $first ) ; Year ( $month ) )"), LOOPEND,
    c(), c("----------WRAP UP-----------"),
    ex('JSONSetElement ( ' + result('If ( IsEmpty ( $problem ) ; "0" ; "1" )', "$problem") + ' ; "added" ; $added ; JSONNumber )')]

# ---------- discount on a line (discount.py) ----------
DISCOUNT_FIELDS = (("Discount", "number", "Dollars off this row. Set with the Discount button on the Dev Time page."), ("DiscountReason", "text", "Shown to Tony with the discount."))
FULL = "Round ( If ( IsEmpty ( FlatAmount ) ; Hours * Rate ; FlatAmount ) ; 2 )"
DISCOUNT_CHARGE = f'If ( Billable = "Yes" ; Max ( 0 ; {FULL} - Round ( Discount + 0 ; 2 ) ) ; 0 )'
CAN_DISCOUNT = 'DevTime::Billable = "Yes" and not IsEmpty ( DevTime::EndTS ) and IsEmpty ( DevTime::PaidDate ) and IsEmpty ( DevTime::PaymentStartedDate )'
CARD, CARD_SCRIPT = "Dev Time Discount", "Dev Time Discount Card"
CARD_FIELDS = (("DiscountEntry", "What is typed on the discount card. Global, so nothing touches the line until Save."), ("DiscountReasonEntry", "The reason typed on the discount card. Global."))
FULL_HERE = "Round ( If ( IsEmpty ( DevTime::FlatAmount ) ; DevTime::Hours * DevTime::Rate ; DevTime::FlatAmount ) ; 2 )"
AMOUNT = 'Let ( ~n = GetAsNumber ( $entry ) + 0 ; Round ( If ( PatternCount ( $entry ; "%" ) > 0 ; $full * ~n / 100 ; ~n ) ; 2 ) )'
WRONG = f'''Case (
IsEmpty ( Trim ( $entry ) ) ; "" ;
IsEmpty ( GetAsNumber ( $entry ) ) ; "Enter dollars, such as 20, or a percentage, such as 10%." ;
$amount < 0 or $amount > $full ; "The discount has to be between $0 and " & {MONEY.format("$full")} & "." ;
"" )'''
NEW, WHY, FULLTEXT = "$$DEV_TIME_DISCOUNT_NEW", "$$DEV_TIME_DISCOUNT_ERROR", "$$DEV_TIME_DISCOUNT_FULL"
def setf(name, value): return {"stepID": 76, "step": "Set Field", "field": "DevTime::" + name, "value": value}
def redraw(name): return {"stepID": 167, "step": "Refresh Object", "objectName": f'"{name}"', "repetition": "1"}
def goto(name): return {"stepID": 17, "step": "Go to Field", "field": "DevTime::" + name, "selectPerform": True}
CLOSE = {"stepID": 121, "step": "Close Window", "window": "current"}

# opens the card; everything after that is the card script
DISCOUNT = ui.head("The Discount button on the Dev Time page. Opens the discount card for the selected line.", "none") + [
    iff(ui.RILEY + " or not ( " + CAN_DISCOUNT + " )"), ex('"0"'), END,
    COMMIT, sv("$id", "DevTime::PrimaryKey"), sv("$full", FULL_HERE),
    c("********Fill the card before it opens********"),
    setf("DiscountEntry", "DevTime::Discount"), setf("DiscountReasonEntry", "DevTime::DiscountReason"), COMMIT,
    sv(FULLTEXT, MONEY.format("$full")), sv(NEW, MONEY.format("DevTime::Charge")), sv(WHY, '""'),
    {"stepID": 122, "step": "New Window", "layout": CARD, "name": '"Discount"', "width": "460", "height": "374", "style": {"type": "card", "closeButton": False, "dimParentWindow": True}},
    iff(f'Get ( LayoutName ) ≠ "{CARD}"'), ex('"0"'), END,
    c("The card has to show the same line as the page"),
    iff("DevTime::PrimaryKey ≠ $id"), CLOSE, ex('"0"'), END,
    goto("DiscountEntry"), ex('"1"')]

DISCOUNT_CARD = ui.head("Everything the discount card does.", "typing, save, remove or cancel") + [
    iff(f'Get ( LayoutName ) ≠ "{CARD}" or ' + ui.RILEY), ex('"0"'), END,
    sv("$mode", "Get ( ScriptParameter )"),
    iff('$mode = "cancel"'), CLOSE, ex('"1"'), END,
    sv("$full", FULL_HERE),
    c(), c("********Typing: show the new amount. The field being typed in is not saved yet, so read what is in it********"),
    iff('$mode = "typing"'),
    sv("$entry", 'If ( Get ( ActiveFieldName ) = "DiscountEntry" ; Get ( ActiveFieldContents ) ; DevTime::DiscountEntry )'),
    sv("$amount", AMOUNT), sv(WHY, WRONG), sv(NEW, f'If ( IsEmpty ( {WHY} ) ; ' + MONEY.format("$full - $amount") + ' ; "" )'),
    redraw("discountNew"), redraw("discountError"), ex('"1"'), END,
    c(), c("********Save or remove********"),
    COMMIT,
    iff('$mode = "remove"'), setf("DiscountEntry", '""'), setf("DiscountReasonEntry", '""'), COMMIT, END,
    sv("$entry", "DevTime::DiscountEntry"), sv("$reason", "Trim ( DevTime::DiscountReasonEntry )"), sv("$amount", AMOUNT), sv(WHY, WRONG),
    iff(f"not IsEmpty ( {WHY} )"), redraw("discountError"), goto("DiscountEntry"), ex('"0"'), END,
    iff("$amount > 0 and IsEmpty ( $reason )"), sv(WHY, '"Please give a reason for the discount."'), redraw("discountError"), goto("DiscountReasonEntry"), ex('"0"'), END,
    iff("not ( " + CAN_DISCOUNT + " )"), sv(WHY, '"This line can no longer be discounted. Its payment may have started."'), redraw("discountError"), ex('"0"'), END,
    c("********Close an open payment page first. It still has the old price********"),
    run("Stripe Expire Session", "DevTime::PaymentReference"), sv("$closed", SCRIPTRESULT),
    iff('JSONGetElement ( $closed ; "errorCode" ) ≠ "0"'), sv(WHY, '"Not saved. " & JSONGetElement ( $closed ; "message" )'), redraw("discountError"), ex('"0"'), END,
    setf("Discount", 'If ( $amount = 0 ; "" ; $amount )'), sv("$error", "Get ( LastError )"),
    setf("DiscountReason", 'If ( $amount = 0 ; "" ; $reason )'), sv("$error", "If ( $error = 0 ; Get ( LastError ) ; $error )"),
    COMMIT, sv("$error", "If ( $error = 0 ; Get ( LastError ) ; $error )"),
    iff("$error ≠ 0"), {"stepID": 51, "step": "Revert Record/Request", "withDialog": False},
    sv(WHY, '"Not saved. The line may be open in another window (error " & $error & ")."'), redraw("discountError"), ex('"0"'), END,
    CLOSE, run("Dev Time Totals"), {"stepID": 80, "step": "Refresh Window", "flushCachedJoinResults": True}, ex('"1"')]


def card_layout():
    """The discount card: title in the header, two boxes and the new amount in the body, buttons in the footer."""
    red = [{"part": "self", "state": "normal", "set": {"color": "rgba(75%,15%,15%,1)"}}]
    typing = [{"event": "OnObjectModify", "script": CARD_SCRIPT, "modes": ["browse"], "parameter": '"typing"'}]
    edit = dict(browseEntry="edit", selectContentsOnEntry=True, exitOnTab=True, scriptTriggers=typing)
    button = lambda text, b, style, mode, **k: {"type": "button", "text": text, "bounds": ui.box(*b), "style": style, "action": ui.perform(CARD_SCRIPT, f'"{mode}"'), "showHandCursor": True, **k}
    return {"op": "create:layout", "name": CARD, "tableOccurrence": "DevTime", "theme": ui.THEME, "folder": "Consultant/Review", "hidden": True, "geometry": {"baseWidth": 460},
            "parts": [{"type": "header", "height": 44}, {"type": "body", "height": 274}, {"type": "footer", "height": 56}],
            "objects": [
                ui.label("Discount", (20, 8, 300, 28), "• Header Text"),
                ui.label("<<DevTime::WorkCompleted>>", (20, 56, 420, 20), "UI Kit - Section Heading"),
                ui.label(f"Full price <<{FULLTEXT}>>", (20, 78, 420, 18), "UI Kit - Muted Text"),
                ui.label("Discount", (20, 110, 200, 18), "UI Kit - Field Label"),
                ui.field("DiscountEntry", (20, 130, 200, 32), "UI Kit - Edit Box", placeholderText='"20 or 10%"', exitOnReturn=True, **edit),
                ui.label("New amount", (250, 110, 190, 18), "UI Kit - Field Label"),
                ui.label(f"<<{NEW}>>", (250, 128, 190, 36), "UI Kit - Stat Number", objectName="discountNew"),
                ui.label("Reason (Tony sees this)", (20, 176, 420, 18), "UI Kit - Field Label"),
                ui.field("DiscountReasonEntry", (20, 196, 420, 64), "UI Kit - Note Box", **edit),
                ui.label(f"<<{WHY}>>", (20, 270, 420, 36), "UI Kit - Muted Text", objectName="discountError", localStyle=red),
                button("Remove discount", (20, 330, 130, 32), "UI Kit - Button Destructive", "remove", hideCondition="IsEmpty ( DevTime::Discount )"),
                button("Cancel", (252, 330, 88, 32), "UI Kit - Button Secondary", "cancel"),
                button("Save", (352, 330, 88, 32), "UI Kit - Button Primary", "save")]}


def discount_page(objects):
    """Seven lines on the Billing card instead of five, and Riley's Discount button."""
    name = lambda o: (o.get("field") or {}).get("name") if isinstance(o.get("field"), dict) else o.get("field")
    low = {"top": False, "left": True, "right": False, "bottom": True}
    none = "Get ( FoundCount ) = 0"
    lines = (("Status", "BillingStatus"), ("Billable", "Billable"), ("Hourly rate", "Rate"), ("Discount", None), ("Reason", None), ("Amount", "Charge"), ("Worked in", "FileName"))
    top, gap, moved, new = 476, 26, [], []
    for i, (text, field) in enumerate(lines):
        y = top + i * gap
        if field:
            label = [o for o in objects if o["type"] == "label" and o.get("text") == text and o["bounds"]["left"] == 846]
            value = [o for o in objects if o["type"] == "field" and name(o) == "DevTime::" + field and o["bounds"]["left"] == 954]
            if len(label) != 1 or len(value) != 1:
                return None
            moved += [{"id": label[0]["id"], "bounds": ui.box(846, y + 4, 106, 20)}, {"id": value[0]["id"], "bounds": ui.box(954, y, 222, 24)}]
        else:
            new.append(ui.label(text, (846, y + 4, 106, 20), "UI Kit - Field Label", anchors=low, hideCondition=none + " or IsEmpty ( DevTime::Discount )"))
            new.append(ui.field("Discount" if text == "Discount" else "DiscountReason", (954, y, 222, 24), "UI Kit - Value", anchors=low,
                                hideCondition=none + " or IsEmpty ( DevTime::Discount )", **({"dataFormatting": ui.USD} if text == "Discount" else {})))
    new.append({"type": "button", "text": "Discount", "bounds": ui.box(1082, 446, 94, 26), "style": "UI Kit - Button Secondary", "anchors": low,
                "action": ui.perform("Set Dev Time Discount"), "hideCondition": f"{ui.RILEY} or {none} or not ( {CAN_DISCOUNT} )", "showHandCursor": True})
    return moved, new


NEW_SCRIPTS = (("Stripe Request", REQUEST), ("Stripe Set Key", SET_KEY), ("Stripe Expire Session", EXPIRE), ("Stripe Check Payment", CHECK))

# added to Set Dev Time Status, before a session is marked paid by hand or goes back to review
CLOSE_PAGE = [c("********Close its Stripe payment page first, so it can't be paid there too********"),
              iff("IsEmpty ( DevTime::PaidDate ) and IsEmpty ( DevTime::PaymentStartedDate )"), COMMIT, run("Stripe Expire Session", "DevTime::PaymentReference"),
              iff(f'JSONGetElement ( {SCRIPTRESULT} ; "errorCode" ) ≠ "0"'), say(f'"Nothing was changed. " & JSONGetElement ( {SCRIPTRESULT} ; "message" )'), ex('"0"'), END, END]
CHECK_FIRST = [c("********Payments sent since last time********"), run("Stripe Check Payment", '"quiet"')]


def table_ops():
    f = lambda name, kind, **k: {"op": "create:field", "table": TABLE, "name": name, "type": kind, **k}
    auto = lambda v: {"options": {"autoEnter": {"type": "variable", "variable": v, "prohibitModification": True}}}
    return [{"op": "create:table", "name": TABLE, "description": "This file's Stripe key, in one row. Entered with the script Stripe Set Key."},
            f("PrimaryKey", "text", options={"primaryKey": True, "indexing": "minimal", "autoEnter": {"type": "calc", "calculation": {"text": "Get ( UUID )", "context": TABLE}, "prohibitModification": True}}),
            f("CreationTimestamp", "timestamp", **auto("creationTimestamp")), f("CreatedBy", "text", **auto("creatorAccount")),
            f("ModificationTimestamp", "timestamp", **auto("modificationTimestamp")), f("ModifiedBy", "text", **auto("modifierAccount")),
            f("SecretKey", "text", comment="Restricted Stripe key. rk_live_ in MEL2, rk_test_ in any other file.")]


def layout_ops(theme):
    def fields(table, names): return [{"type": "field", "field": f"{table}::{n}", "bounds": ui.box(220, 20 + i * 36, 253, 28)} for i, n in enumerate(names)]
    lay = lambda name, table, names: {"op": "create:layout", "name": name, "tableOccurrence": table, "folder": "Table Layouts/QueryTables", "hidden": True, "theme": theme, "objects": fields(table, names)}
    return [lay(TABLE, TABLE, ("SecretKey",)),
            lay(ROWS, "DevTime", ("Hours", "Charge", "ReadyDate", "PaidDate", "PaymentStartedDate", "PaymentReference", "PaymentURL", "Billable", "EndTS"))]


def access_ops():
    return [{"op": "update:privilegeSet", "name": s,
             "records": {"tables": [{"name": TABLE, "view": "no", "edit": "no", "create": "no", "delete": "no", "fields": {"access": "none"}}]},
             "layouts": {"layouts": [{"name": TABLE, "access": "noAccess"}, {"name": ROWS, "access": "noAccess"}]}} for s in SETS]
