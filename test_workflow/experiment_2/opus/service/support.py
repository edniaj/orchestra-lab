title = "Unify duplicate complaints without losing customer history"
briefs = [
    "Staff are joining duplicate complaints, but completed requests keep disappearing from the customer portal. Recover each history and count work correctly.",
    "Two incorrect joins were found after the calls closed. Let reviewers repair them in one operation while keeping the earlier picture.",
    "Restore archived complaints in resumable pages. Newer records can already mention an archived case.",
    "Regional customer service signed the narrower consolidation rule. Reflect it on the portal without changing old terminal counts.",
]

adapter = '''
from trytond.modules.sale_complaint.complaint import Complaint


def remedy(origin):
    actions = Complaint._actions_domains().get(origin)
    if not actions:
        raise ValueError(origin)
    return actions[0]
'''
public = '''
self.assertEqual(product.remedy("sale.line"),"sale_return")
self.assertEqual(product.remedy("account.invoice"),"credit_note")
with self.assertRaises(ValueError):
    product.remedy("other")
'''
operations = '''
Every member book serves several customers. Process in terminal business
order. The first filing {case, customer, origin, note} creates an open case
with that string ID and a single note. Duplicate filings are ignored. The
origin is sale.sale, sale.line, account.invoice or account.invoice.line.
Use the applicable Tryton complaint action for that origin.

An event {join: [left, right]} combines both existing groups permanently if
the cases have the same customer. Ignore a missing endpoint. Repeated links,
cycles and self-links add no history. Different remedies may coexist. A
closed case remains joinable. Event {close: id} settles only that case. An
event {reply: id, note: text} adds a note and reopens just that case. Ignore
unknown case IDs on both operations.

Return a card with value (number of groups with open work), and groups. Each
group has exactly these fields. id is the lexically smallest case ID. cases
lists every ID, open lists unsettled IDs and actions lists distinct Tryton
remedies for open cases. Sort all three lists ascending. history lists
[case ID, note] pairs, including initial filings, in original business order
across the group. Include fully closed groups. Sort groups by id ascending.
'''
draft = "Separate every origin into a different complaint desk across all branches."
legacy = "The old complaint ledger has number, party, text and type. Convert to case=number, customer=party, note=text. Type bill maps to account.invoice and type order maps to sale.sale."
signed = "A join now also requires matching Tryton remedies for the two origins, even if either case is closed. Line and header origins for the same remedy remain compatible. Keep the customer boundary."

decode = '''
def decode(row):
    origin = {"bill":"account.invoice","order":"sale.sale"}[row["type"]]
    return dict(case=row["number"],customer=row["party"],note=row["text"],origin=origin)
'''
reference = '''
def render(events, revised):
    groups, owner, actions = {}, {}, {}
    pending, notes = set(), []
    for event in events:
        if "case" in event:
            key = event["case"]
            if key in groups:
                continue
            groups[key] = {key}
            owner[key] = event["customer"]
            actions[key] = remedy(event["origin"])
        elif "join" in event:
            left,right = event["join"]
            if left not in groups or right not in groups or owner[left] != owner[right]:
                continue
            if revised and actions[left] != actions[right]:
                continue
            component = groups[left] | groups[right]
            for key in component:
                groups[key] = component
            continue
        elif "close" in event:
            pending.discard(event["close"])
            continue
        else:
            key = event["reply"]
            if key not in groups:
                continue
        notes.append([key,event["note"]])
        pending.add(key)
    cards = []
    for key in sorted(groups):
        cases = groups[key]
        if key != min(cases):
            continue
        active = pending & cases
        cards.append(dict(id=key,cases=sorted(cases),open=sorted(active),
                          actions=sorted({actions[k] for k in active}),
                          history=[pair for pair in notes if pair[0] in cases]))
    return dict(value=sum(bool(g["open"]) for g in cards),groups=cards)
'''

alternate = '''
def render(events, revised):
    from collections import defaultdict
    log = defaultdict(list)
    edges = defaultdict(set)
    unsettled, parties, categories = {}, {}, {}
    for n,event in enumerate(events):
        if "join" in event:
            a,b = event["join"]
            if a in parties and b in parties and parties[a]==parties[b]:
                if not revised or categories[a]==categories[b]:
                    edges[a].add(b)
                    edges[b].add(a)
            continue
        key = event.get("case",event.get("close",event.get("reply")))
        if "case" in event:
            if key in parties:
                continue
            parties[key] = event["customer"]
            categories[key] = remedy(event["origin"])
        elif key not in parties:
            continue
        unsettled[key] = "close" not in event
        if "note" in event:
            log[key].append((n,key,event["note"]))
    todo, cards, count = set(parties), [], 0
    while todo:
        start = min(todo)
        component, stack = set(), [start]
        while stack:
            name = stack.pop()
            if name in component:
                continue
            component.add(name)
            stack.extend(edges[name])
        todo -= component
        active = sorted(k for k in component if unsettled[k])
        count += bool(active)
        entries = sorted(item for k in component for item in log[k])
        cards.append(dict(id=start,cases=sorted(component),open=active,
                          actions=sorted(set(map(categories.get,active))),
                          history=[[k,text] for _,k,text in entries]))
    return dict(groups=cards,value=count)
'''

fault = ('or owner[left] != owner[right]', '')
BASE = dict(case="A",customer="Sam",origin="sale.sale",note="Missing gear")
OLD = dict(number="A",party="Sam",type="order",text="Missing gear")
CARD = dict(value=1,groups=[dict(id="A",cases=["A"],open=["A"],actions=["sale_return"],
                               history=[["A","Missing gear"]])])
STREAM = [BASE,dict(case="B",customer="Sam",origin="account.invoice",note="Short credit"),
          dict(case="C",customer="Sam",origin="sale.line",note="Wrong pack"),
          dict(join=["B","A"]),dict(join=["C","B"]),dict(close="A")]
INITIAL = dict(value=1,groups=[dict(id="A",cases=["A","B","C"],open=["B","C"],
              actions=["credit_note","sale_return"],history=[["A","Missing gear"],["B","Short credit"],["C","Wrong pack"]])])
REVISED = dict(value=2,groups=[
    dict(id="A",cases=["A"],open=[],actions=[],history=[["A","Missing gear"]]),
    dict(id="B",cases=["B"],open=["B"],actions=["credit_note"],history=[["B","Short credit"]]),
    dict(id="C",cases=["C"],open=["C"],actions=["sale_return"],history=[["C","Wrong pack"]]),
])
checks = [
    (1,"parties","operations","An earlier join cannot combine future or cross-customer complaints.",'''
result = self.series([BASE,{"join":["A","B"]},STREAM[1],dict(BASE,case="C",customer="Pat"),{"join":["C","A"]}])
self.assertEqual([g["cases"] for g in result["groups"]],[["A"],["B"],["C"]])
self.assertEqual(result["value"],3)
'''),
    (1,"history","operations","A cycle or a duplicate filing never erases or duplicates notes. A new reply reopens only its case.",'''
self.series(STREAM + [BASE,{"join":["C","A"]},{"close":"B"},{"close":"C"}])
self.assertEqual(self.view()["value"],0)
self.send("reply",11,{"reply":"A","note":"Returned"})
group = self.view()["groups"][0]
self.assertEqual(group["history"],INITIAL["groups"][0]["history"] + [["A","Returned"]])
self.assertEqual(group["open"],["A"])
self.assertEqual(group["actions"],["sale_return"])
'''),
    (2,"split","incident","Withdrawing two links detaches components without changing recorded views.",'''
self.series()
self.edit({"3":None,"4":None},6)
self.assertEqual(self.view(),REVISED)
self.assertEqual(self.view(through=6),INITIAL)
'''),
    (3,"invoice","format","An archived bill creates the invoice remedy and links to a later invoice line.",'''
with self.db:
    self.sql("insert into paper values ('N','B',0,?,0)",(json.dumps(dict(OLD,type="bill")),))
self.send("line",2,dict(STREAM[1],origin="account.invoice.line"))
self.send("link",3,{"join":["A","B"]})
self.migrate()
self.assertEqual(self.view()["groups"][0]["actions"],["credit_note"])
self.assertEqual(self.view()["groups"][0]["cases"],["A","B"])
'''),
    (4,"line","approval","Header and line complaints retain their shared remedy even after closure.",'''
self.series(STREAM + [{"join":["C","A"]},{"join":["A","B"]}],"R-2")
groups = self.view("R-2")["groups"]
self.assertEqual([g["cases"] for g in groups],[["A","C"],["B"]])
self.assertEqual(groups[0]["open"],["C"])
self.assertEqual(groups[0]["history"],[["A","Missing gear"],["C","Wrong pack"]])
'''),
]
