"""Independent controls for workshop dispatch, transfer and archive decoding."""

ADAPTER = '''
from datetime import timedelta
from types import SimpleNamespace
from trytond.modules.project_plan.work import Work


def hours(minutes):
    return Work.hours.fget(SimpleNamespace(duration=timedelta(minutes=minutes)))
'''

# Compress each dispatch prefix by its exact set of occupied equipment.
REFERENCE = '''

def render(events, revised):
    active, down = {}, set()
    for event in events:
        if "job" in event:
            active[event["job"]] = event
        elif "cancel" in event:
            active.pop(event["cancel"], None)
        elif "down" in event:
            down.add(event["down"])
        else:
            down.discard(event["up"])

    states = {frozenset(down): (0,0,0,(),())}
    for job in active.values():
        updated = {}
        for used, score in states.items():
            rush, credit, count, accepted, routes = score
            for num, items in enumerate([[]] + job["choices"]):
                if not used.isdisjoint(items):
                    continue
                taken = num != 0
                candidate = (rush + int(taken and revised and job["urgent"]),
                             credit + (job["minutes"] if taken else 0),
                             count + taken, accepted + (taken,), routes + (-num,))
                occupied = used.union(items)
                if occupied not in updated or candidate > updated[occupied]:
                    updated[occupied] = candidate
        states = updated
    _, value, _, _, routes = max(states.values())
    return dict(value=value, hours=hours(value),
                booked=[[name,-n] for name,n in zip(active,routes) if n],
                waiting=[name for name,n in zip(active,routes) if not n])
'''

# Recover each job from the end of its last uninterrupted booking, and solve
# suffixes using a memoized choice search with a bit mask of unavailable units.
ALTERNATE = '''

def render(events, revised):
    from functools import lru_cache
    last, first, status, closed = {}, {}, {}, set()
    for pos in reversed(range(len(events))):
        e = events[pos]
        if "cancel" in e:
            closed.add(e["cancel"])
        elif "job" in e:
            k = e["job"]
            if k not in closed:
                last.setdefault(k, e)
                first[k] = pos
        else:
            status.setdefault(e.get("down", e.get("up")), "down" in e)
    jobs = [last[k] for k in sorted(first, key=first.get)]
    bits = {}
    def mask(labels):
        return sum(bits.setdefault(label, 1 << len(bits)) for label in labels)
    options = [[mask(c) for c in j["choices"]] for j in jobs]

    @lru_cache(None)
    def best(i, used):
        if i == len(jobs):
            return (0,0,0,0,())
        candidates = []
        j = jobs[i]
        for number, labels in enumerate([0] + options[i]):
            if used & labels:
                continue
            urgent, total, count, age, indices = best(i+1, used | labels)
            if number:
                urgent -= int(revised and j["urgent"])
                total -= j["minutes"]
                count -= 1
                age -= 1 << (len(jobs)-i)
            candidates.append((urgent,total,count,age,(number,) + indices))
        return min(candidates)

    _, amount, _, _, chosen = best(0, mask(k for k in status if status[k]))
    result = dict(value=-amount, hours=hours(-amount), booked=[], waiting=[])
    for j, number in zip(jobs, chosen):
        if number:
            result["booked"].append([j["job"],number])
        else:
            result["waiting"].append(j["job"])
    return result
'''

REFERENCE_ROUTE = '''

def route(db, staff, site, ticket, src, dst, src_rev, dst_rev, receipts):
    permit(db, staff, site, "reviewer")
    ids = sorted(receipts)
    if src == dst or not ids or len(set(ids)) != len(ids):
        raise ValueError(ticket)
    with db:
        old = db.execute("select src,dst,receipts,source_rev,target_rev from routes "
                         "where site=? and ticket=?", (site,ticket)).fetchone()
        if old:
            if (src,dst,ids) != (old[0],old[1],json.loads(old[2])):
                raise ValueError(ticket)
            return list(old[3:])
        for member, expected in ((src,src_rev), (dst,dst_rev)):
            head = db.execute("select count(*) from journal where site=? and member=?",
                              (site,member)).fetchone()[0]
            if head != expected:
                raise ValueError(ticket)
        current = _book(db,site,src)
        if not set(ids) <= current.keys():
            raise ValueError(ticket)
        outgoing = dict.fromkeys(ids)
        incoming = {"+"+ticket+":"+k:current[k] for k in ids}
        a = _write(db, site, src, "-"+ticket, outgoing)
        b = _write(db, site, dst, "+"+ticket, incoming)
        db.execute("insert into routes values (?,?,?,?,?,?,?)",
                   (site,ticket,src,dst,json.dumps(ids),a,b))
        return [a,b]
'''

ALTERNATE_ROUTE = '''

def route(db, staff, site, ticket, src, dst, src_rev, dst_rev, receipts):
    permit(db, staff, site, "reviewer")
    unique = set(receipts)
    if not unique or len(unique) < len(receipts) or dst == src:
        raise ValueError(receipts)
    with db:
        prior = db.execute("select * from routes where site=? and ticket=?",
                           (site,ticket)).fetchone()
        if prior:
            if prior[2:4] != (src,dst) or set(json.loads(prior[4])) != unique:
                raise ValueError(ticket)
            return [prior[5],prior[6]]
        heads = dict(db.execute("select member,max(revision) from journal "
                                "where site=? and member in (?,?) group by member",
                                (site,src,dst)))
        records = _history(db,site,src)
        if (heads.get(src,0),heads.get(dst,0)) != (src_rev,dst_rev) or unique - records.keys():
            raise ValueError(ticket)
        db.execute("insert into routes values (?,?,?,?,?,?,?)",
                   (site,ticket,src,dst,json.dumps(sorted(unique)),src_rev+1,dst_rev+1))
        target = {"+" + ticket + ":" + key: records[key] for key in receipts}
        dest = _insert(db, (site,dst), "+"+ticket, target)
        source = _insert(db, (site,src), "-"+ticket, {key:None for key in receipts})
        return [source,dest]
'''

REFERENCE_SLIP = '''

def decode(row):
    return dict(job=row["ref"], minutes=15*row["ticks"], urgent=row["rush"] == "Y",
                choices=[kit.split("+") for kit in row["kits"].split("|")])
'''

ALTERNATE_SLIP = '''

def decode(row):
    from re import split
    parts = [[]]
    for token in split("([|+])", row["kits"]):
        if token == "|":
            parts.append([])
        elif token != "+":
            parts[-1].append(token)
    return {"choices":parts, "job":row["ref"], "urgent":row["rush"] != "N",
            "minutes":row["ticks"] * 60 // 4}
'''
