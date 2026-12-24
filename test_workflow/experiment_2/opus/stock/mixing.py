title = 'Nested formula explosion and recovered material'
briefs = [
    'Get the line to issue the right ingredient tickets for compound batches.',
    'Reconnect the line controller. It now sends pre-mix balances with each batch.',
    'Bring the formulation cards out of the old batch book.',
    'We signed the recovered-material exception. Apply it to qualifying work already in the system too.',
]
preview = '''
from exchange.erp import quantity


def preview(payload):
    return {'label': int(quantity(*payload['size'], 'g'))}
'''
public = '''
    def test_lab_input(self):
        from exchange.floor import preview
        self.assertEqual(preview(dict(size=['0.125','kg'])),dict(label=125))
'''
draft = '''
Engineering wants to net all reclaimed material against all formulas. Quality
has not released it. Ignore reclaim stock even when the ticket specifies it.
'''
spec = '''
Each card is an independent production run. The root is product, with size
[amount,unit] and grade. formulas is an object keyed by manufactured product.
Its out rows are [product,amount,unit]. Its inputs are
[product,amount,unit,issue_increment_grams]. All base weights and increments
are strictly positive and resolve to whole grams.

For each manufactured demand, divide required grams by the total matching
output grams, as in production.bom.BOM.compute_factor. Ignore by-products.
Scale each input by that factor then round it up to a whole multiple of its
own increment, as for BOMInput.compute_quantity. Use exact arithmetic.
Expand independently in depth-first input order before merging demand.
Products without a formula are purchased. A cycle in the active path or no
matching yield for a reached formula makes the batch invalid (ValueError).

Display {label: grams to purchase, buy: [[product,grams],...], make:
[[product,grams],...]}. Sum like products in each list, sorted by product,
omitting zeroes. Make reports net grams requested from each manufactured
item, including the root. Purchased stock may have an optional reclaim
mapping (product to whole grams). Keep it segregated.
'''
example = dict(product='gum',size=[3,'kg'],grade='food',
               formulas={'gum':dict(out=[['gum',1,'kg']],inputs=[['resin',900,'g',25]])})
incident = '''
The controller now sends optional stock rows [product,amount,unit] for
usable pre-mixes. Sum them by product. At each non-root manufactured demand
spend available grams before exploding the uncovered remainder. Exhaust stock
in depth-first order and never re-use it on another branch. Do not offset
purchased ingredients, the root or reclaim. Ignore an unused formula. Fully
stocked branches need no expansion. Use the same rules for direct submissions.
'''
format = '''
Header is [product,required_grams,grade]. Each recipe row is
[product,yield_grams,ingredients]. Ingredients are [product,grams,increment].
Map each recipe to a formula with one matching output. bins map pre-mix
products to grams and scrap maps purchased products to reclaimed grams.
'''
approval = '''
Grade industrial may now offset each purchased ingredient by the lesser
of its reclaim stock and ten percent of its aggregated gross grams, rounded
down to whole grams. Never round this credit to the issue increment.
Leave production quantities, all other grades and usable pre-mix rules alone.
'''
reference = '''
from collections import Counter
from fractions import Fraction
from math import ceil
from types import SimpleNamespace as Row
from trytond.modules.production.bom import BOMInput


def grams(q, u):
    return int(quantity(q, u, 'g'))


def evaluate(p, signed):
    stock, buy, make = Counter(), Counter(), Counter()
    for item, q, u in p.get('stock', []):
        stock[item] += grams(q, u)

    def expand(item, n, path):
        if item not in p['formulas']:
            buy[item] += n
            return
        if path:
            available = min(stock[item], n)
            stock[item] -= available
            n -= available
        if not n:
            return
        recipe = p['formulas'][item]
        total = sum(grams(q,u) for output,q,u in recipe['out'] if output == item)
        if item in path or not total:
            raise ValueError('invalid formula')
        make[item] += n
        for sub, q, u, step in recipe['inputs']:
            rounding = Row(ceil=lambda value: ceil(value / step) * step)
            row = Row(quantity=grams(q, u), unit=rounding)
            demand = BOMInput.compute_quantity(row, Fraction(n,total))
            expand(sub, demand, path | {item})

    expand(p['product'], grams(*p['size']), set())
    if signed and p['grade'] == 'industrial':
        for item in buy:
            buy[item] -= min(buy[item] // 10, p.get('reclaim', {}).get(item,0))
    return dict(label=sum(buy.values()), buy=[list(x) for x in sorted(buy.items())],
                make=[list(x) for x in sorted(make.items())])


def decode(page):
    product, n, grade = page['header']
    return dict(product=product,size=[n,'g'],grade=grade,reclaim=page['scrap'],
                stock=[[k,v,'g'] for k,v in page['bins'].items()],
                formulas={prod:dict(out=[[prod,y,'g']],
                                    inputs=[[k,q,'g',s] for k,q,s in parts])
                          for prod,y,parts in page['recipes']})
'''
alternate = '''
from collections import defaultdict


def evaluate(data, signed):
    batches = [(data['product'], int(quantity(*data['size'],'g')), ())]
    inventory = defaultdict(int)
    for product, count, uom in data.get('stock', ()):
        inventory[product] += int(quantity(count, uom, 'g'))
    make, purchase = defaultdict(int), defaultdict(int)
    while batches:
        name, need, chain = batches.pop()
        formula = data['formulas'].get(name)
        if not formula:
            purchase[name] += need
            continue
        if chain and inventory[name]:
            inventory[name], need = max(0,inventory[name]-need), max(0,need-inventory[name])
        if not need:
            continue
        yield_g = 0
        for line in formula['out']:
            if line[0] == name:
                yield_g += int(quantity(*line[1:],'g'))
        if not yield_g or name in chain:
            raise ValueError(name)
        make[name] += need
        for child, count, unit, minimum in reversed(formula['inputs']):
            multiplier = yield_g * minimum
            demand = int(quantity(count,unit,'g')) * need
            units = (demand + multiplier - 1) // multiplier
            batches.append((child, units * minimum, chain + (name,)))
    lines = []
    for name, n in sorted(purchase.items()):
        if data['grade'] == 'industrial' and signed:
            n = max(n-data.get('reclaim',{}).get(name,0), n-(n//10))
        lines.append([name, n])
    return {'label':sum(n for _,n in lines), 'buy':lines, 'make':[[k,make[k]] for k in sorted(make)]}


def decode(page):
    p, n, grade = page['header']
    data = dict(product=p,size=[n,'g'],grade=grade,stock=[],formulas={},reclaim=page['scrap'])
    for product,weight in page['bins'].items():
        data['stock'].append([product,weight,'g'])
    for product,output,parts in page['recipes']:
        row = data['formulas'][product] = dict(out=[[product,output,'g']],inputs=[])
        for material,weight,minimum in parts:
            row['inputs'].append([material,weight,'g',minimum])
    return data
'''
fault = ('Fraction(n,total)', 'Fraction(total,total)')
samples = '''
BASE = dict(product='mix',grade='industrial',size=[1,'kg'],reclaim={'A':7,'B':500},
            formulas={'mix':dict(out=[['mix',2,'kg']],inputs=[['paste',601,'g',5],['A',67,'g',10]]),
                      'paste':dict(out=[['paste',100,'g']],inputs=[['B',70,'g',10],['A',20,'g',1]])})
TWIN = dict(BASE,grade='food')
FIRST = PEER = dict(label=321,buy=[['A',101],['B',220]],make=[['mix',1000],['paste',305]])
REVISED = dict(label=292,buy=[['A',94],['B',198]],make=FIRST['make'])
SECOND = dict(BASE,stock=[['mix',2,'kg'],['paste',100,'g'],['paste',5,'g'],['A',2,'kg']])
LATER = dict(label=220,buy=[['A',80],['B',140]],make=[['mix',1000],['paste',200]])
ARCHIVE = dict(header=['mix',1000,'industrial'],bins={},scrap={'A':7,'B':500},
               recipes=[['mix',2000,[['paste',601,5],['A',67,10]]],['paste',100,[['B',70,10],['A',20,1]]]])
'''
checks = [
    (1,'yield','spec','Co-products never dilute the yield factor and split outputs add together.', '''
p = copy.deepcopy(BASE)
p['formulas']['mix']['out'] = [['mix',1,'kg'],['C',1,'kg'],['mix',1000,'g']]
self.assertEqual(self.put(p), FIRST)
'''),
    (1,'recursion','spec','Invalid active yield and recursive demand both fail before any card is committed.', '''
self.assertEqual(self.put(BASE),FIRST)
for row in [dict(out=[['X',5,'g']],inputs=[]),dict(out=[['paste',10,'g']],inputs=[['mix',1,'g',1]])]:
    p = copy.deepcopy(BASE)
    p['formulas']['paste'] = row
    with self.assertRaises(ValueError):
        self.put(p,version=2)
    self.assertEqual(self.see(),FIRST)
'''),
    (1,'rounding','spec','Round each demand independently before merging the purchasing list.', '''
p = copy.deepcopy(BASE)
p['formulas']['mix']['inputs'] = [['paste',2,'g',1],['paste',2,'g',1]]
self.assertEqual(self.put(p),dict(label=22,buy=[['A',2],['B',20]],make=[['mix',1000],['paste',2]]))
'''),
    (2,'shared','incident','A stock balance may be consumed once across repeated branches.', '''
p=copy.deepcopy(BASE)
p['formulas']['mix']['inputs']=[['paste',102,'g',1],['paste',200,'g',1]]
p['stock']=[['paste',25,'g']]
self.assertEqual(self.put(p),dict(label=116,buy=[['A',26],['B',90]],make=[['mix',1000],['paste',126]]))
'''),
    (4,'fraction','approval','Aggregate before rounding the industrial allowance and honor pre-mix inventory.', '''
self.signed()
self.assertEqual(self.put(SECOND),dict(label=199,buy=[['A',73],['B',126]],make=LATER['make']))
p=dict(BASE,reclaim={'A':999})
self.assertEqual(self.put(p,version=2), dict(label=311,buy=[['A',91],['B',220]],make=FIRST['make']))
'''),
]

