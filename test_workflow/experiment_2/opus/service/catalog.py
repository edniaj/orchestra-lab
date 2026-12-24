title = "Reconcile renamed catalog lines across two storefront APIs"
briefs = [
    "The portal treats every renamed SKU as another purchase. Make its catalog agree with the old register even when links arrive first.",
    "Merchandising needs to repair bad redirects together. Keep the previous register totals reproducible.",
    "Recover paper catalogs in pages. Some members have already uploaded redirects and new offers.",
    "The regional volume concession is approved for the portal. Reprice historical catalogs and keep the old registers working.",
]

adapter = '''
from types import SimpleNamespace
from trytond.modules.product.product import Template
from .erp import decimal, money, quantity


def label(code, title):
    return Template.get_rec_name(SimpleNamespace(code=code,name=title), "rec_name")


def count(line):
    return int(quantity(line["amount"], line["pack"], "unit"))
'''
public = '''
self.assertEqual(product.label("KIT","Assembly"), "[KIT] Assembly")
self.assertEqual(product.count(dict(amount=3,pack="dozen")), 36)
'''
operations = '''
Members keep one ordered catalog. Terminal receipt order applies at equal
positions. For each code use the last operation in business order.

* An offer has sku (its code), title, amount (positive integer), pack ("unit"
  or "dozen"), price (decimal text per individual unit), and tier ("retail"
  or "trade"). It replaces a previous link or offer under that code.
* A redirect has alias (its code) and target (another code). Follow chains
  against the final catalog. The destination may be added after the redirect.
* {"retire": code} removes that code. A redirect into a cycle or a missing
  code is blocked, including every alias leading to that problem.

In the portal return value (total in minor units), cards and blocked. Each
live offer contributes its line amount exactly once to value even if several
codes reach it. Multiply price by individual unit count, then use Tryton
currency rounding to cents, half even, once per line. There are no discounts.

For each resolvable code, cards has [code, resolved product display name,
unit count, line amount in cents]. Display the final offer's Tryton template
name including its bracketed SKU. List blocked alias codes in blocked. Sort
both arrays by their first field (the code itself for blocked), ascending.
'''
draft = "Consider a universal 10% discount for any order containing a dozen items."
legacy = "Old rows have id, caption, boxes, unit_cents and wholesale (boolean). One box equals a dozen units. Restore an offer with sku=id, title=caption, amount=boxes, pack=dozen, price in dollars with two decimal places, tier trade for wholesale or retail otherwise."
signed = "Give a 10% discount only to individual trade offers with at least 12 units. Apply before rounding each complete line. Aliases display that same discounted amount. No cross-line aggregation for eligibility."

decode = '''
def decode(row):
    return dict(sku=row["id"], title=row["caption"], amount=row["boxes"], pack="dozen",
                price=format(decimal(row["unit_cents"])/100, ".2f"),
                tier="trade" if row["wholesale"] else "retail")
'''

reference = '''
def render(events, revised):
    offers, links = {}, {}
    for e in events:
        key = e.get("sku", e.get("alias",e.get("retire")))
        links.pop(key, None)
        offers.pop(key, None)
        if "sku" in e:
            units = count(e)
            gross = decimal(e["price"]) * units
            if revised and e["tier"]=="trade" and units >= 12:
                gross *= decimal("0.9")
            offers[key] = [label(key,e["title"]),units,int(money(gross)*100)]
        elif "target" in e:
            links[key] = e["target"]
    cards, blocked = [], []
    for key in sorted(offers.keys() | links.keys()):
        target, seen = key, set()
        while target in links and target not in seen:
            seen.add(target)
            target = links[target]
        if target in offers:
            cards.append([key,*offers[target]])
        else:
            blocked.append(key)
    return dict(value=sum(card[-1] for card in offers.values()),cards=cards,blocked=blocked)
'''

alternate = '''
def render(events, revised):
    from collections import defaultdict
    current = {}
    for e in reversed(events):
        code = next(e[k] for k in ("alias","sku","retire") if k in e)
        current.setdefault(code,e)
    back = defaultdict(list)
    pending = set()
    resolved, total = {}, 0
    for code,row in current.items():
        if "alias" in row:
            back[row["target"]].append(code)
            pending.add(code)
        elif "sku" in row:
            size = count(row)
            percent = 90 if revised and row["tier"]=="trade" and size>11 else 100
            cents = int(money(decimal(row["price"])*size*percent/100)*100)
            total += cents
            resolved[code] = [label(code,row["title"]),size,cents]
    frontier = list(resolved)
    while frontier:
        target = frontier.pop()
        for alias in back[target]:
            pending.remove(alias)
            resolved[alias] = resolved[target]
            frontier.append(alias)
    return dict(value=total,cards=[[c,*resolved[c]] for c in sorted(resolved)],blocked=sorted(pending))
'''

fault = ('units >= 12', 'units > 12')
BASE = dict(sku="P",title="Pins",amount=2,pack="dozen",price="2.15",tier="trade")
OLD = dict(id="P",caption="Pins",boxes=2,unit_cents=215,wholesale=True)
CARD = dict(value=5160,cards=[["P","[P] Pins",24,5160]],blocked=[])
STREAM = [BASE,dict(alias="OLD",target="MOVE"),dict(alias="MOVE",target="P"),
          dict(sku="Q",title="Case",amount=1,pack="unit",price="1.225",tier="retail")]
INITIAL = dict(value=5282,cards=[[k,"[P] Pins",24,5160] for k in ("MOVE","OLD","P")]
               + [["Q","[Q] Case",1,122]],blocked=[])
REVISED = dict(value=4766,cards=[[k,"[P] Pins",24,4644] for k in ("MOVE","OLD","P")]
               + [["Q","[Q] Case",1,122]],blocked=[])
checks = [
    (1,"missing_cycle","operations","Unresolved paths block upstream names, with no contribution to register totals.",'''
self.series(STREAM+[{"alias":"P","target":"MOVE"},{"alias":"Z","target":"retired"}])
self.assertEqual(self.view(),dict(value=122,cards=[["Q","[Q] Case",1,122]],blocked=["MOVE","OLD","P","Z"]))
self.send("retire",9,{"retire":"MOVE"})
self.assertEqual(self.view()["blocked"],["OLD","P","Z"])
'''),
    (1,"forward","operations","Links recorded before their destination resolve once and respond to retirement.",'''
self.series([STREAM[1],STREAM[2],BASE])
self.assertEqual(self.view()["value"],5160)
self.assertEqual(len(self.view()["cards"]),3)
self.send("delete",4,{"retire":"P"})
self.assertEqual(self.view(),dict(value=0,cards=[],blocked=["MOVE","OLD"]))
'''),
    (2,"fix_chain","incident","A corrected redirect and withdrawn target change current and historical displays independently.",'''
self.series()
self.edit({"2":[3,{"alias":"MOVE","target":"Q"}],"0":None},4)
self.assertEqual(self.view(),dict(value=122,cards=[[k,"[Q] Case",1,122] for k in ("MOVE","OLD","Q")],blocked=[]))
self.assertEqual(self.view(through=4),INITIAL)
'''),
    (3,"old_retail","format","Retail box imports preserve fractional unit prices and their tier.",'''
with self.db:
    self.sql("insert into paper values ('N','X',0,?,0)",(json.dumps(dict(OLD,unit_cents=7,wholesale=False)),))
self.migrate()
self.assertEqual(self.journal("X")[-1][2]["@"][1],dict(BASE,price="0.07",tier="retail"))
self.assertEqual(self.view("X",1),168)
'''),
    (4,"threshold","approval","Exactly a dozen trade units qualify. Retail and smaller lines retain ordinary terms.",'''
events = [dict(BASE,sku="D",amount=1,price="1.005"),dict(BASE,sku="E",pack="unit",amount=11,price="1.00"),
          dict(BASE,sku="F",tier="retail",price="1.00")]
card = self.series(events,"R-12")
self.assertEqual([line[-1] for line in card["cards"]],[1085,1100,2400])
self.assertEqual(card["value"],4585)
'''),
]
