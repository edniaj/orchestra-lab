title = "Reconstruct notification retries after a relay outage"
briefs = [
    "The relay restarted after a delivery timeout. Fix the queue display so staff can see exactly which recipients still need a retry.",
    "We found misdated acknowledgements. Let audit fix the history and recover the state before a correction.",
    "Resume the paper dispatch import across branch outages. Old records need to coexist with late failures.",
    "Roll out the signed regional retry exception for historical as well as new notices.",
]
adapter = '''
from types import SimpleNamespace
from trytond.modules.party.contact_mechanism import ContactMechanism


def mailbox(text):
    value = ContactMechanism.format_value(SimpleNamespace(), text.strip(), "email")
    return value.casefold()
'''
public = 'self.assertEqual(product.mailbox(" A@Example.com "), "a@example.com")'
operations = '''
This service reads one journal per campaign. Never contact a mail server.
In terminal business order, a dispatch event {send, recipients, priority}
creates a delivery for each new (send ID, mailbox) pair. Use party contact
formatting, trim and fold case. Priority is normal or urgent. Keep the
first dispatch priority for that pair. Repeated dispatches never reset work.

An event {fail, to} records one failed attempt for the named ID and mailbox.
An {ack, to} confirms delivery permanently, including a late acknowledgement
for an exhausted address. Ignore reports without a prior dispatch. After
two failures an address is exhausted. Acknowledged pairs disappear entirely.

The card contains value (number still pending), pending (rows of [ID, mailbox,
next attempt number] starting at one) and exhausted (rows of [ID, mailbox]).
Order both lists by ID then mailbox, ascending.
'''
draft = "Give every mailbox three tries, even for routine dispatches."
legacy = "Dispatch slips contain letter and recipient. Convert to one normal send with letter as the ID and a one-element recipients list containing recipient unchanged."
signed = "Only urgent dispatches receive a third attempt. Normal deliveries still exhaust at two failures."
decode = '''
def decode(row):
    return dict(send=row["letter"],recipients=[row["recipient"]],priority="normal")
'''
reference = '''
def render(events, revised):
    attempts = {}
    for e in events:
        if "send" in e:
            for recipient in e["recipients"]:
                attempts.setdefault((e["send"],mailbox(recipient)),[e["priority"],0,False])
        else:
            key = (e.get("ack",e.get("fail")),mailbox(e["to"]))
            if key in attempts:
                attempts[key][1] += int("fail" in e)
                attempts[key][2] |= "ack" in e
    pending, exhausted = [], []
    for key,(priority,count,done) in sorted(attempts.items()):
        if done:
            continue
        if count >= (3 if revised and priority=="urgent" else 2):
            exhausted.append(list(key))
        else:
            pending.append([*key,count+1])
    return dict(value=len(pending),pending=pending,exhausted=exhausted)
'''
alternate = '''
def render(events, revised):
    subscriptions = {}
    for n, row in enumerate(events):
        for recipient in row.get("recipients",[]):
            subscriptions.setdefault((row["send"],mailbox(recipient)), (n,row["priority"]))
    waiting, stopped = [], []
    for (code,address),(start,kind) in sorted(subscriptions.items()):
        reports = [e for e in events[start+1:] if "to" in e and mailbox(e["to"])==address]
        if any(e.get("ack")==code for e in reports):
            continue
        attempt = 1 + sum(e.get("fail")==code for e in reports)
        if attempt <= 2 + int(revised and kind=="urgent"):
            waiting.append([code,address,attempt])
        else:
            stopped.append([code,address])
    return dict(pending=waiting,exhausted=stopped,value=len(waiting))
'''
fault = ('if done:', 'if done and count < 2:')
BASE = dict(send="A",recipients=["Kim@Example.com"],priority="normal")
OLD = dict(letter="A",recipient="Kim@Example.com")
CARD = dict(value=1,pending=[["A","kim@example.com",1]],exhausted=[])
STREAM = [BASE,dict(send="B",recipients=["KIM@example.com","kim@EXAMPLE.com"],priority="urgent"),
          dict(fail="B",to="kim@example.com"),dict(fail="B",to="KIM@example.com")]
INITIAL = dict(value=1,pending=CARD["pending"],exhausted=[["B","kim@example.com"]])
REVISED = dict(value=2,pending=CARD["pending"]+[["B","kim@example.com",3]],exhausted=[])
checks = [
    (1,"delayed_ack","operations","A late acknowledgement is final even after exhaustion and replay.",'''
self.series()
self.send("ack",5,{"ack":"B","to":"kim@example.com"})
self.send("again",6,STREAM[1])
self.assertEqual(self.view(),CARD)
'''),
    (2,"misdated","incident","Reports moved before the first send no longer count.",'''
self.series()
self.edit({"2":[1,STREAM[2]]},4)
self.assertEqual(self.view()["pending"][-1],["B","kim@example.com",2])
self.assertEqual(self.view(through=4),INITIAL)
'''),
    (4,"ceiling","approval","A normal mailbox still exhausts at two and an urgent mailbox at three.",'''
events = STREAM + [STREAM[2], {"fail":"A","to":"kim@example.com"},{"fail":"A","to":"kim@example.com"}]
self.assertEqual(self.series(events,"R-2"),dict(value=0,pending=[],exhausted=[["A","kim@example.com"],["B","kim@example.com"]]))
'''),
]
