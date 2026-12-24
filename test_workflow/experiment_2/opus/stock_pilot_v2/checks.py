"""External receipts and database state only. No private helper or solver assertions."""

HELPERS = '''
    def reel(self, code, amount, unit='mm', *, plant='W', trim=0, grade='TC',
             kind='virgin', state='clear', stamp=0):
        with self.db:
            self.run_sql("insert into reels values (?,?,?,?,?,?,?,?,?)",
                         (plant,code,grade,amount,unit,trim,kind,state,stamp))

    def job(self, *sizes, priority=1, service='build', grade='TC'):
        return dict(grade=grade, priority=priority, service=service,
                    pieces=[[str(i),n,'mm'] for i,n in enumerate(sizes)])

    def ready(self, *cuts, sealed=False):
        return dict(label=sum(n for _,n in cuts), state='sealed' if sealed else 'ready',
                    cuts=[[str(i),r,n] for i,(r,n) in enumerate(cuts)])

    def wait(self):
        return dict(label=0, state='waiting', cuts=[])

    def book(self, plant='W'):
        return list(self.run_sql('select ticket,part,reel,mm from allocations '
                                 'where plant=? order by ticket, part',(plant,)))

    def lock(self, ticket='X'):
        return self.call('seal', 'C', 'W', ticket)

    def batch(self, limit=5):
        return self.call('drain', 'R', 'W', limit)

    def page(self, ticket, sizes, fixed=None, dept='B', plant='W', priority=1):
        image = dict(head=['TC',priority,dept], fixed=fixed or {},
                     lines=[[str(i),n] for i,n in enumerate(sizes)])
        with self.db:
            self.run_sql('insert into folio(plant,ticket,image) values (?,?,?)',
                         (plant,ticket,json.dumps(image)))

    def recover(self, n=5):
        return self.call('restore','C','W',n)

    def flags(self):
        return list(self.run_sql("select ticket,copied from folio where plant='W' order by ticket"))
'''

TESTS = [
    (1,'badges','wire','Badge scope applies before read or write. Same key is independent at another plant.', '''
self.reel('A',100)
self.reel('A',30,plant='E')
for actor,site in [('A','W'),('C','W'),('R','W'),('day','E')]:
    with self.assertRaises(PermissionError):
        self.call('post',actor,site,'X',1,self.job(30))
self.assertEqual(self.prints(),[])
self.assertEqual(self.put(self.job(30)),self.ready(('A',30)))
self.assertEqual(self.put(self.job(30),plant='E'),self.wait())
self.assertEqual(self.book(),[('X','0','A',30)])
self.assertEqual(self.book('E'),[])
self.assertEqual(self.call('view','C','W','X'),dict(ticket='X',label=30))
'''),
    (1,'loss','cuts','Use gross less trim and one saw loss per cut including the last. Hold and grade matter.', '''
self.reel('A','0.11','m',trim=6)
self.reel('B',400,state='hold')
self.reel('C',400,grade='BC')
self.assertEqual(self.put(self.job(50,51)),self.wait())
self.assertEqual(self.book(),[])
p=self.job(50,50)
p['pieces'][1]=['1',5,'cm']
self.assertEqual(self.put(p,version=2),self.ready(('A',50),('A',50)))
self.assertEqual(self.book(),[('X','0','A',50),('X','1','A',50)])
'''),
    (1,'dimensions','cuts','An invalid replacement must leave both readings of the previous edition intact.', '''
self.reel('A',80)
self.assertEqual(self.put(self.job(58)), self.ready(('A',58)))
for value,unit in [(1,'l'),('2.34','cm'),(0,'mm')]:
    p=self.job(2)
    p['pieces']=[['0',value,unit]]
    with self.assertRaises(ValueError):
        self.put(p,version=2)
self.assertEqual(self.see(),self.ready(('A',58)))
self.assertEqual(self.prints(),[('X',1,self.ready(('A',58)))])
'''),
    (1,'repack','rank','Global fit can require moving a higher priority cut to accommodate a lower one.', '''
self.reel('A',80)
self.reel('B',100)
x=self.job(58)
self.assertEqual(self.put(x),self.ready(('A',58)))
y=self.put(self.job(78,38,priority=8),'Y')
self.assertEqual(y,self.ready(('A',78),('B',38)))
self.assertEqual(self.see(),self.ready(('B',58)))
self.assertEqual(self.prints(), [('X',1,self.ready(('A',58))),('X',1,self.ready(('B',58))),('Y',1,y)])
self.assertEqual(self.book(),[('X','0','B',58),('Y','0','A',78),('Y','1','B',38)])
'''),
    (1,'economy','rank','Prefer the fewest distinct reels, then smaller usable lengths, then lexical assignment.', '''
self.reel('z',80)
self.reel('a',210)
self.reel('b',120,trim=40)
self.assertEqual(self.put(self.job(38,38)),self.ready(('b',38),('b',38)))
self.assertEqual(self.put(self.job(88),'Y'),self.ready(('a',88)))
self.assertEqual(self.see(),self.ready(('a',38),('a',38)))
self.assertEqual(self.put(self.job(78,78),version=2),self.ready(('a',78),('b',78)))
self.assertEqual(self.see('Y'),self.ready(('a',88)))
'''),
    (1,'rank_vector','rank','Rank overrides total count and ticket order breaks priority ties. Skip jobs that cannot fit.', '''
self.reel('A',100)
self.put(self.job(48),'Z')
self.put(self.job(48),'Y')
self.put(self.job(108,priority=0),'U')
self.put(self.job(98),'X')
self.assertEqual([self.see(k) for k in 'UXYZ'],
                 [self.wait(),self.ready(('A',98)),self.wait(),self.wait()])
self.put(self.job(48,priority=-1),'Z',2)
self.assertEqual([self.see(k) for k in 'XYZ'],
                 [self.wait(),self.ready(('A',48)),self.ready(('A',48))])
'''),
    (1,'replay','wire','Replay identity is independent of card equality. A valid replacement always prints.', '''
self.reel('A',100)
p=self.job(98)
x=self.put(p,version=5)
self.assertEqual(x,self.ready(('A',98)))
self.assertEqual(self.put(self.job(49),version=4),x)
self.assertEqual(self.put(dict(reversed(list(p.items()))),version=5),x)
with self.assertRaises(ValueError):
    self.put(self.job(98,priority=8),version=5)
self.put(self.job(98,priority=8),version=6)
self.assertEqual(self.prints(),[('X',5,x),('X',6,x)])
'''),
    (1,'cancel','wire','Cancellation frees all parts, reprints prior waiters in ticket order and preserves retired paper.', '''
self.reel('A',90)
self.put(self.job(88,priority=0),'Z',2)
self.put(self.job(38,48),'A',9)
void=self.put(self.job(),'Z',3)
self.assertEqual(void,dict(label=0,state='void',cuts=[]))
self.assertEqual(self.prints()[-2:],[('A',9,self.ready(('A',38),('A',48))),('Z',3,void)])
self.assertEqual(self.book(),[('A','0','A',38),('A','1','A',48)])
self.assertEqual(self.see('paper'),dict(label=7))
'''),
    (1,'atomic','wire','Failure on the second changed ticket must roll back the first print and both reservations.', '''
self.reel('A',80)
self.reel('B',100)
self.put(self.job(58))
self.jam('Y')
with self.assertRaises(sqlite3.DatabaseError):
    self.put(self.job(78,38,priority=8),'Y')
self.assertEqual(self.see(),self.ready(('A',58)))
self.assertIsNone(self.see('Y'))
self.assertEqual(self.book(),[('X','0','A',58)])
self.assertEqual(self.prints(),[('X',1,self.ready(('A',58)))])
self.run_sql('drop trigger jam')
self.assertEqual(self.put(self.job(78,38,priority=8),'Y'),self.ready(('A',78),('B',38)))
'''),
    (2,'lock','seal','A sealed assignment is permanent and repeated seal or replay does not reprint.', '''
self.reel('A',80)
self.reel('B',100)
p=self.job(58)
self.put(p,version=3)
with self.assertRaises(PermissionError):
    self.call('seal','D','W','X')
self.assertIsNone(self.lock())
self.lock()
self.assertEqual(self.put(p,version=3),self.ready(('A',58),sealed=True))
self.assertEqual(self.put(self.job(),version=2),self.see())
with self.assertRaises(ValueError):
    self.put(self.job(),version=4)
self.assertEqual(self.put(self.job(78,38,priority=0),'Y'),self.wait())
with self.assertRaises(ValueError):
    self.lock('Y')
self.assertEqual(len(self.prints()),3)
self.assertEqual(self.book(),[('X','0','A',58)])
'''),
    (2,'fixed_reels','seal','Already-used reels enter the economy comparison. A hold spares committed cuts.', '''
self.reel('A',100)
self.reel('B',20)
self.put(self.job(84))
self.lock()
self.assertEqual(self.put(self.job(8),'Y'),self.ready(('A',8)))
self.queue(dict(state='hold'),'@A',2)
self.batch()
self.assertEqual(self.book(),[('X','0','A',84),('Y','0','B',8)])
self.assertEqual(self.see(), self.ready(('A',84),sealed=True))
self.assertEqual(len(self.prints()),4)
'''),
    (2,'stale','relay','Reel stamps are independent of editions, including same-state updates and stale replays.', '''
self.reel('A',80)
self.queue(self.job(58),plant='E')
self.queue(self.job(58),version=7)
self.queue(dict(state='hold'),'@A',3)
self.queue(dict(state='hold'),'@A',5)
self.queue(dict(state='clear'),'@A',4)
self.queue(dict(state='hold'),'@A',5)
with self.assertRaises(PermissionError):
    self.call('drain','D','W',1)
self.assertEqual(self.batch(0),0)
self.assertEqual(self.batch(2),2)
self.assertEqual(self.batch(),3)
self.assertEqual(self.see(), self.wait())
self.assertEqual(self.run_sql("select state,stamp from reels").fetchone(),('hold',5))
self.assertEqual(self.prints(),[('X',7,self.ready(('A',58))),('X',7,self.wait())])
self.assertIsNone(self.see(plant='E'))
self.assertEqual(self.batch(),0)
self.assertEqual(self.call('drain','R','E',9),1)
'''),
    (2,'conflict','relay','A conflicting scanner message and later rows remain available for inspection.', '''
self.reel('A',80)
self.queue(dict(state='hold'),'@A',3)
self.queue(dict(state='clear'),'@A',3)
self.queue(self.job(15))
with self.assertRaises(ValueError):
    self.batch()
self.assertEqual(self.run_sql("select state,stamp from reels").fetchone(),('hold',3))
self.assertEqual(list(self.run_sql("select ticket from inbox order by id")),[('@A',),('X',)])
self.assertEqual(self.prints(),[])
'''),
    (2,'restart','relay','Relay acknowledgement and stock mutation share one transaction per envelope.', '''
self.reel('A',80)
self.put(self.job(38),'Y')
self.queue(self.job(38))
self.queue(dict(state='hold'),'@A',2)
self.queue(self.job(),version=2)
self.jam('Y')
with self.assertRaises(sqlite3.DatabaseError):
    self.batch()
self.assertEqual(self.run_sql("select state,stamp from reels").fetchone(),('clear',0))
self.assertEqual(self.book(),[('X','0','A',38),('Y','0','A',38)])
self.assertEqual([k for k,v,c in self.prints()],['Y','X'])
self.run_sql('drop trigger jam')
self.assertEqual(self.batch(),2)
self.assertEqual(self.book(),[])
self.assertEqual([k for k,v,c in self.prints()],['Y','X','X','Y','X'])
'''),
    (3,'newer','folio','Resume after a bounded conversion. Existing live tickets and other plants survive.', '''
self.reel('A',150)
self.put(self.job(28),'M',3)
self.page('N',[3])
self.page('M',[4])
self.page('A',[5])
self.page('A',[5],plant='E')
self.queue(self.job(40),'N',8)
with self.assertRaises(PermissionError):
    self.call('restore','R','W',1)
self.assertEqual(self.recover(2),2)
self.assertEqual(self.flags(),[('A',1),('M',1),('N',0)])
self.assertEqual(self.see('M'),self.ready(('A',28)))
self.assertEqual(self.prints()[-1],('A',0,self.ready(('A',50))))
self.assertEqual(self.recover(),1)
self.assertEqual(self.recover(),0)
self.assertEqual(self.batch(),1)
self.assertEqual(self.see('N'),self.ready(('A',40)))
self.assertIsNone(self.see('A','E'))
'''),
    (3,'fixed','folio','Historical cuts outrank movable work regardless of priority and preserve paper assignments.', '''
self.reel('A',80)
self.reel('B',90,state='hold')
self.put(self.job(78,priority=0))
self.page('M',[3,4],{'0':'B','1':'A'},priority=8)
self.assertEqual(self.recover(),1)
self.assertEqual(self.book(),[('M','0','B',30),('M','1','A',40)])
self.assertEqual(self.see('M'),self.ready(('B',30),('A',40),sealed=True))
self.assertEqual(self.see(),self.wait())
self.assertEqual([k for k,v,c in self.prints()],['X','M','X'])
'''),
    (3,'invalid','folio','Incomplete, wrong-grade, unknown and over-capacity fixed maps never mark a page copied.', '''
self.reel('A',61)
self.reel('B',100,grade='other')
self.page('K',[1,1],{'0':'A'})
for fixed in [{'0':'A'}, {'0':'A','1':'A','9':'A'}, {'0':'B','1':'B'},
              {'0':'Q','1':'A'}, {'0':'A','1':'A'}]:
    with self.db:
        image=json.dumps(dict(head=['TC',1,'B'],lines=[['0',3],['1',3]],fixed=fixed))
        self.run_sql("update folio set image=?", (image,))
    with self.assertRaises(ValueError):
        self.recover()
    self.assertEqual(self.flags(),[('K',0)])
    self.assertEqual(self.book(),[])
    self.assertEqual(self.prints(),[])
'''),
    (3,'resume','folio','Previous pages stay committed through a later failure and retry never prints twice.', '''
self.reel('A',110)
self.page('Z',[4],{'0':'A'})
self.page('A',[6],{'0':'A'})
before=list(self.run_sql("select image from folio order by ticket"))
self.jam('Z')
with self.assertRaises(sqlite3.DatabaseError):
    self.recover()
self.assertEqual(self.flags(),[('A',1),('Z',0)])
self.assertEqual(self.book(),[('A','0','A',60)])
self.run_sql("drop trigger jam")
self.assertEqual(self.recover(),1)
self.assertEqual([k for k,_,_ in self.prints()],['A','Z'])
self.assertEqual(list(self.run_sql("select image from folio order by ticket")),before)
'''),
    (3,'deferred','draft','Paper and live repairs cannot use returned reels before ratification.', '''
self.reel('A',72,kind='return')
self.page('A',[3],dept='R')
self.recover()
self.assertEqual(self.put(self.job(38,service='repair')),self.wait())
self.assertEqual(self.see('A'),self.wait())
self.assertEqual(self.book(),[])
'''),
    (4,'joint_tail','sign','A jointly consumed offcut is legal even when each leading cut in isolation is barred.', '''
self.reel('A',60,kind='return')
self.signed()
self.assertEqual(self.put(self.job(48,service='repair')),self.wait())
self.assertEqual(self.put(self.job(8,service='repair'),'Y'),self.ready(('A',8)))
self.assertEqual(self.see(),self.ready(('A',48)))
self.assertEqual(self.book(),[('X','0','A',48),('Y','0','A',8)])
self.put(self.job(),'Y',2)
self.assertEqual(self.see(),self.wait())
self.assertEqual(self.book(),[])
'''),
    (4,'late','sign','The amendment covers history, new desk orders, imports and the relay, once per plant.', '''
for plant in ('W','E'):
    self.reel('A',220,plant=plant,kind='return')
    self.put(self.job(38,service='repair'),plant=plant)
self.page('B',[5],dept='R')
self.recover()
self.put(self.job(24),'Y')
start=self.prints()
with self.assertRaises(PermissionError):
    self.call('sign','D','W')
self.signed()
self.signed()
self.assertEqual(self.prints(),start+[('B',0,self.ready(('A',50))),('X',1,self.ready(('A',38)))])
self.assertEqual(self.see('Y'),self.wait())
self.assertEqual(self.see(plant='E'),self.wait())
self.page('C',[3],dept='R')
self.recover()
self.queue(self.job(18,service='repair'),'Z')
self.batch()
self.assertEqual(self.book(),[('B','0','A',50),('C','0','A',30),('X','0','A',38),('Z','0','A',18)])
'''),
    (4,'rollback','sign','The entire plant signature and all reissued cards roll back through a late print failure.', '''
self.reel('A',180,kind='return')
for k in 'ZYX':
    self.put(self.job(38,service='repair'),k)
before=self.prints()
self.jam('Y')
with self.assertRaises(sqlite3.DatabaseError):
    self.signed()
self.assertEqual(self.prints(),before)
self.assertEqual(self.book(),[])
self.assertEqual(list(self.run_sql("select plant from signatures")),[])
self.run_sql('drop trigger jam')
self.signed()
self.assertEqual([k for k,_,_ in self.prints()[3:]],['X','Y','Z'])
'''),
    (4,'boundary','sign','An exact 20 mm remainder is usable. Nineteen is barred. A later hold displaces only movable cuts.', '''
self.reel('A',82,kind='return')
self.page('F',[2],{'0':'A'})
self.recover()
self.signed()
self.assertEqual(self.put(self.job(39,service='repair')),self.wait())
self.assertEqual(self.put(self.job(38,service='repair'),version=2),self.ready(('A',38)))
self.queue(dict(state='hold'),'@A',3)
self.batch()
self.assertEqual(self.book(),[('F','0','A',20)])
self.assertEqual(self.see(),self.wait())
'''),
]

