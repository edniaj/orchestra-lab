"""Concrete dispatch examples and prespecified faults. No planner is shared with controls."""

BASE = dict(job="L", minutes=90, urgent=False, choices=[["A","B"],["C"]])
OLD = dict(ref="L", ticks=6, rush="N", kits="A+B|C")
CARD = dict(value=90, hours=1.5, booked=[["L",1]], waiting=[])
STREAM = [BASE, dict(job="Q", minutes=45, urgent=True, choices=[["A"]]),
          dict(job="R", minutes=120, urgent=False, choices=[["C"]])]
INITIAL = dict(value=210, hours=3.5, booked=[["L",1],["R",1]], waiting=["Q"])
REVISED = dict(value=165, hours=2.75, booked=[["Q",1],["R",1]], waiting=["L"])

CHECKS = [
    (1, "reroute", "operations", "A less preferred kit can unlock an entire second job.", '''
self.assertEqual(self.series(STREAM[:2]),
    dict(value=135,hours=2.25,booked=[["L",2],["Q",1]],waiting=[]))
self.send("C",3,{"down":"C"})
self.assertEqual(self.view(),dict(CARD,waiting=["Q"]))
self.send("E",5,{"up":"C"})
self.send("D",4,{"down":"C"})
self.assertEqual(self.view()["booked"],[["L",2],["Q",1]])
self.send("F",6,{"cancel":"L"})
self.send("G",7,{"cancel":"Q"})
self.assertEqual(self.view(),dict(value=0,hours=0,booked=[],waiting=[]))
'''),
    (1, "ties", "operations", "Queue priority precedes choice preference, including equal-position receipts.", '''
jobs = [dict(BASE,job="Z"),dict(BASE,job="b",choices=[["B"],["A"]]),
        dict(BASE,job="a",choices=[["C"]])]
for receipt,job in reversed(list(zip(("A","B","a"),jobs))):
    self.send(receipt,7,job)
self.assertEqual(self.view(),dict(value=180,hours=3.0,booked=[["Z",2],["b",1]],waiting=["a"]))
self.send("d",8,dict(jobs[0],urgent=True))
self.assertEqual(self.view()["booked"],[["Z",2],["b",1]])
self.send("e",9,{"cancel":"Z"})
self.send("f",10,jobs[0])
self.assertEqual(self.view()["booked"],[["b",1],["a",1]])
'''),
    (1, "count", "operations", "At equal minutes two separate repairs beat one older bundled repair.", '''
jobs = [dict(BASE,choices=[["A","B"]]), STREAM[1],dict(STREAM[1],job="S",choices=[["B"]])]
self.assertEqual(self.series(jobs),dict(value=90,hours=1.5,booked=[["Q",1],["S",1]],waiting=["L"]))
'''),
    (1, "chain", "operations", "An equipment collision can require reassignment through a chain of alternatives.", '''
jobs = [dict(BASE,job=str(i),choices=[[str(i)],[str(i+1)]]) for i in range(10)]
jobs.append(dict(BASE,job="final",choices=[["0"]]))
expected = [[str(i),2] for i in range(10)] + [["final",1]]
self.assertEqual(self.series(jobs),dict(value=990,hours=16.5,booked=expected,waiting=[]))
'''),
    (2, "paired", "route", "Routing copies corrected values, preserves both histories and accepts an exact retry after changes.", '''
self.series()
self.edit({"0":[5,dict(BASE,minutes=30)]},3)
self.send("D",1,{"down":"A"},"D")
args = ["v","N","go","B","D"]
self.assertEqual(self.api("route",*args,4,1,["1","0"]),[5,2])
self.assertEqual(self.journal()[-1],(5,"-go",{"0":None,"1":None}))
self.assertEqual(self.journal("D")[-1],(2,"+go",{"+go:0":[5,dict(BASE,minutes=30)],"+go:1":[2,STREAM[1]]}))
src,dst,ids,a,b = self.sql("select src,dst,receipts,source_rev,target_rev from routes where site='N' and ticket='go'").fetchone()
self.assertEqual((src,dst,json.loads(ids),a,b),("B","D",["0","1"],5,2))
self.assertEqual(self.view("D"),dict(value=30,hours=0.5,booked=[["L",2]],waiting=["Q"]))
self.assertEqual(self.view("D",1,1),0)
self.assertEqual(self.view(version=1,through=3),210)
self.assertEqual(self.view(version=1),120)
self.edit({"+go:0":None},2,member="D")
self.assertEqual(self.api("route",*args,0,0,["0","1"]),[5,2])
self.assertEqual(self.send("0",1),1)
self.assertEqual([len(self.journal(m)) for m in ("B","D")],[5,3])
self.assertEqual(self.view("D",1),0)
'''),
    (2, "reject", "route", "Routing checks rights, both heads and the entire receipt set before accepting a new ticket.", '''
self.send()
self.send("x",1,BASE,"D")
for dest,a,b,ids in [("B",1,1,["one"]),("D",0,1,["one"]),("D",1,0,["one"]),
                     ("D",1,1,[]),("D",1,1,["one","one"]),("D",1,1,["one","bad"])]:
    with self.assertRaises(ValueError):
        self.api("route","v","N","t","B",dest,a,b,ids)
self.assertEqual(self.sql("select count(*) from routes").fetchone()[0],0)
self.assertEqual(self.api("route","v","N","t","B","D",1,1,["one"]),[2,2])
with self.assertRaises(PermissionError):
    self.api("route","c","N","t","B","D",1,1,["one"])
for ticket,dest,ids in [("t","D",["other"]),("t","A",["one"]),("fresh","D",["one"])]:
    with self.assertRaises(ValueError):
        self.api("route","v","N",ticket,"B",dest,2,2,ids)
self.assertEqual(len(self.journal()),2)
'''),
    (2, "failure", "route", "A failed destination append leaves no source withdrawal or idempotency record.", '''
self.send()
self.sql("create trigger jam before insert on journal when new.member='D' "
         "begin select raise(abort,'station offline'); end")
args = ["v","N","r","B","D",1,0,["one"]]
with self.assertRaises(sqlite3.DatabaseError):
    self.api("route",*args)
self.assertEqual(self.sql("select count(*) from routes").fetchone()[0],0)
self.assertEqual(self.journal("D"),[])
self.assertEqual(len(self.journal()),1)
self.assertEqual(self.view(),CARD)
self.sql("drop trigger jam")
self.assertEqual(self.api("route",*args),[2,1])
self.assertEqual(self.view("D"),CARD)
'''),
    (2, "chain_move", "route", "Moved IDs can move again and destination receipt order applies to equal positions.", '''
self.send("a",1)
self.send("a",1,dict(BASE,job="D",choices=[["A","C"]]),"D")
self.api("route","v","N","one","B","D",1,1,["a"])
self.assertEqual(self.view("D")["booked"],[["L",1]])
self.assertEqual(self.api("route","v","N","two","D","B",2,2,["+one:a"]),[3,3])
self.assertEqual(self.journal()[-1],(3,"+two",{"+two:+one:a":[1,BASE]}))
self.assertEqual(self.view(),CARD)
'''),
    (3, "slip", "format", "Imported jobs retain choice order and position zero through correction and routing.", '''
with self.db:
    self.sql("insert into paper values ('N','B',81,?,0)",
             (json.dumps(dict(OLD,rush="Y",kits="C|A+B")),))
self.migrate()
job = dict(BASE,urgent=True,choices=[["C"],["A","B"]])
self.assertEqual(self.journal(),[(1,"@",{"@":[0,job]})])
self.api("route","v","N","paper","B","D",1,0,["@"])
self.assertEqual(self.journal("D"),[(1,"+paper",{"+paper:@":[0,job]})])
self.assertEqual(self.view(version=1),81)
self.assertEqual(self.migrate(),0)
self.edit({"+paper:@":[7,BASE]},member="D")
self.assertEqual(self.view("D"),CARD)
'''),
    (4, "urgency", "approval", "Two urgent repairs outrank a longer urgent bundle on an eligible board.", '''
jobs = [dict(BASE,urgent=True,minutes=180,choices=[["A","B"]]),STREAM[1],
        dict(STREAM[1],job="short",minutes=15,choices=[["B"]])]
self.assertEqual(self.series(jobs,"R-A"),dict(value=60,hours=1.0,booked=[["Q",1],["short",1]],waiting=["L"]))
self.assertEqual(self.view("R-A",1),180)
'''),
    (4, "switched", "approval", "Imported jobs acquire the destination region's terms without changing the source history.", '''
self.paper("B")
self.migrate()
self.send("a",1,STREAM[1])
self.send("b",2,STREAM[2])
self.assertEqual(self.api("route","v","N","all","B","R-B",3,0,["a","b","@"]),[4,1])
self.assertEqual(self.view("R-B"),REVISED)
self.assertEqual(self.view("R-B",1),210)
self.assertEqual(self.view(through=3),INITIAL)
self.assertIsNone(self.view())
self.assertEqual(self.api("route","v","N","back","R-B","D",1,0,["+all:@","+all:a","+all:b"]),[2,1])
self.assertEqual(self.view("D"),INITIAL)
self.assertEqual(self.view("R-B",through=1),REVISED)
'''),
]

FAULTS = [
    ("office", 'permit(db, staff, site, "clerk")', 'permit(db, staff, site, "clerk", "reader")', "1_branch"),
    ("product", 'enumerate([[]] + job["choices"])', 'enumerate([[]] + job["choices"][:1])', "1_reroute"),
    ("product", 'count + taken, accepted', 'count, accepted', "1_count"),
    ("office", 'revision > through', 'revision >= through', "2_amend"),
    ("office", 'expected != head', 'expected > head', "2_stale"),
    ("office", 'if head != expected:', 'if member == src and head != expected:', "2_reject"),
    ("office", '        b = _write', '        db.commit()\n        b = _write', "2_failure"),
    ("office", '    return len(batch)', '            db.commit()\n    return len(batch)', "3_rollback"),
    ("product", 'row["rush"] == "Y"', 'False', "3_slip"),
    ("office", 'member.startswith("R-")', 'True', "4_exception"),
    ("product", 'int(taken and revised and job["urgent"])', '(job["minutes"] if taken and revised and job["urgent"] else 0)', "4_urgency"),
]
