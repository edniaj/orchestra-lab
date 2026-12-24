"""Build first-attempt evidence and verify isolation, inputs and grade provenance.

Run only after matching attempts are finished. Never execute submitted code.
"""
from collections import defaultdict
import json
import re
import sys
from pathlib import Path
from unittest.mock import patch
import zipfile
import ast
import study
import summarize
from study import h
import export as previous
from export import audit, area, source_review, changeset, digest, load, writable, check, report, decisions

def telemetry(row, groups):
    for name, kinds in (("usage_events", {"usage", "compaction"}), ("source_calls", {"source"})):
        items = sorted((e for k in kinds for e in groups[k]), key=lambda e: e["event_no"])
        check(len(items) == len(row[name]), "Wrong row count in " + name)
        for event, csv_row in zip(items, row[name]):
            check(all(value == ("" if event.get(k) is None else str(event[k]))
                      for k, value in csv_row.items()), "Journal mismatch in " + name)
    calls = groups["usage"]
    lead = [e for e in calls if e["worker_id"] in ("lead","lead-research")]
    helpers = [e for e in calls if e["worker_id"] not in ("lead","lead-research")]
    for events, role in ((lead, "lead"), (helpers, "helper")):
        for metric in ("input", "output"):
            expected = row[role + "_" + metric]
            if expected is not None:
                check(expected == sum(c[metric + "_tokens"] for c in events), "Incorrect " + role + " " + metric)
        if row[role + "_peak"] is not None:
            check(row[role + "_peak"] == max(c["input_tokens"] for c in events), "Peak mismatch")
    if row["lead_capacity"] is not None:
        check(max(lead, key=lambda c: c["input_tokens"])["window_tokens"] == row["lead_capacity"],
              "Peak capacity mismatch")
    if row["cached_input"] is not None:
        check(row["cached_input"] == sum(c["cached_input_tokens"] for c in calls), "Cache mismatch")
    if row["auto_compactions"] is not None:
        check(row["auto_compactions"] == len(groups["compaction"]), "Compaction mismatch")
    check(row["source_count"] in (None, len(groups["source"])), "Source count mismatch")


def packets(folder, row, groups, project, freeze, seen):
    guided = row["arm"] == "B"
    nav = freeze["map"] if guided else ""
    research = freeze["research"].get(row["arm"], "")
    workers = {e["worker_id"]: e for e in groups["worker_start"]}
    check(len(workers) == len(groups["worker_start"]) == len(row["workers"])
          and set(workers) == {e["worker_id"] for e in row["workers"]}, "Worker mismatch")
    if row["status"] in ("pass", "fail"):
        check(("lead" in workers or groups["handoff_missing"]) and row["root_map_loaded"] == guided, "Missing lead or map mismatch")
        for name in ("input", "isolation", "worker_end"):
            check(sorted(e["worker_id"] for e in groups[name]) == sorted(workers), "Missing " + name)
    for e in groups["isolation"]:
        h = e["thread_id_hash"]
        check(h and h not in seen and h == e["session_id_hash"] and e["isolated_dynamic_tools"]
              and e["ephemeral"] and e["parentless"] and not e["network_access"]
              and not e["environment_count"] and not e["inherited_instruction_count"]
              and e["reasoning_effort"] == "medium" and e["model"] == freeze["model"]
              and e["sandbox"] == "readOnly" and e["approval_policy"] == "never", "Isolation mismatch")
        seen.add(h)
    for e in groups["input"]:
        worker, n = e["worker_id"], e["ordinal"]
        check(re.fullmatch(r"lead|lead-research|helper-\d+", worker) and e["file"] == worker + "-input.json",
              "Unexpected input path")
        path = folder / e["file"]
        check(digest(path.read_bytes()) == e["packet_hash"], "Changed input")
        packet = load(path)
        check(packet["role"] == workers[worker]["role"] and packet["worker_id"] == worker
              and packet["phase"] == f"request-{n}" and workers[worker]["root_map_loaded"] == guided,
              "Incorrect worker setup")
        check(e["map_hash"] == (digest(nav) if guided else None) and
              (packet["instructions"].endswith("Repository index from AGENTS.md\n" + nav)
               if guided else "AGENTS.md" not in packet["instructions"]), "Incorrect map delivery")
        briefs = project["briefs"]
        prompt = "\n\n".join([*(f"Request {i}\n{msg}" for i, msg in enumerate(briefs[:n], 1)),
                              freeze["delivery"]])
        if worker in ("lead", "lead-research"):
            if row["arm"]=="X" and worker=="lead":
                handoff=(folder/"lead-research-report.md").read_text(encoding="utf8")
                check(len(groups["handoff"])==1 and groups["handoff"][0]["content_hash"]==digest(handoff) and groups["handoff"][0]["event_no"]<e["event_no"], "Invalid handoff")
                research="Research handoff\n"+handoff
            check(n == 1 and packet["prompt"] == prompt + ("\n\n" + research if research else ""),
                  "Wrong lead prompt or research method")
        else:
            check(packet["prompt"].startswith(prompt + "\n\n"), "Shared helper instructions missing")
        check(not any(msg in packet["prompt"] for msg in briefs[n:]), "Premature request disclosure")


def observations(row, n, segment, project, static, exposures):
    paths = defaultdict(set)
    calls = [e for e in segment if e["type"] == "usage"]
    sources = [e for e in segment if e["type"] == "source"]
    for e in sources:
        if e["status"] != "ok":
            continue
        direct = e["tool"] == "read_file"
        for part in ([e] if direct else e["excerpts"]):
            path = part["path"]
            mode = "read" if direct else "listing" if part.get("listing") else "snippet"
            editable = writable(path)
            check(path in static or editable, "Unreleased or private path " + path)
            if mode != "listing" and not editable:
                check(static[path] == part["source_revision"], "Wrong exposed revision " + path)
            paths[mode].add(path)
            exposures.append(dict(slot=row["slot_id"], stage=n, worker=e["worker_id"], event=e["event_no"],
                                  mode=mode, path=path, revision=part.get("source_revision"),
                                  start_line=part.get("start_line"), end_line=part.get("end_line")))
    leads = [c.get("input_tokens") for c in calls if c["worker_id"] in ("lead","lead-research")]
    suite = "private" if n == 4 else "history" + str(n)
    grade = next(g for g in row["check_counts"] if g["suite"] == suite)
    new_files = set(project["updates"][n - 1])
    return dict(slot=row["slot_id"], stage=n, arm=row["arm"], revision=grade["revision"],
                checked=grade["checked"], changed=grade["changed"], requests=len(calls),
                lead_peak=max(leads) if leads and None not in leads else None,
                visible_checks=sum(e["type"] == "check_end" for e in segment),
                direct_files=len(paths["read"]), listed_files=len(paths["listing"]),
                search_calls=sum(e["tool"] == "search_repo" for e in sources),
                snippet_files=len(paths["snippet"]), direct_tryton=sum(p.startswith("trytond/") for p in paths["read"]),
                search_tryton=sum(p.startswith("trytond/") for p in paths["snippet"]),
                listed_tryton=sum(p.startswith("trytond/") for p in paths["listing"]),
                new_records=len(new_files), new_direct=len(new_files & paths["read"]),
                new_snippets=len(new_files & paths["snippet"]), hidden_pass=grade.get("pass"),
                hidden_fail=grade.get("fail"), hidden_error=grade.get("error"), hidden_total=grade.get("total"))


def revisions(folder, row, project, library, hashes, tables, nav):
    """Verify patch chains, fork points, merges, exposed source revisions and saved diffs."""
    sid, starter = row["slot_id"], project["starter"]
    base = hashes | audit.indexed(starter)
    if row["arm"] == "B":
        base["AGENTS.md"] = digest(nav)
    actual = {"lead": {}, "lead-research": {}}
    forked = {}
    ordinal = 0

    def write(files, path, after):
        if base.get(path) == after:
            files.pop(path, None)
        else:
            files[path] = after

    def snapshot(files, changes):
        check(changeset(changes, starter, library) == files, "Saved diff disagrees with edit log")
        for c in changes:
            path = c["path"]
            tables["changes"].append(dict(slot=sid, stage=ordinal, path=path, component=area(path),
                                          original_hash=base.get(path), edited_hash=files[path],
                                          original_lines=len(c["before"].splitlines()) if c["before"] is not None else None,
                                          edited_lines=len(c["after"].splitlines()), **source_review(c)))

    with (folder / "events.jsonl").open("rb") as stream:
        for line in stream:
            e = json.loads(line)
            kind, worker = e["type"], e["worker_id"]
            if kind == "release":
                ordinal += 1
                base.update(audit.indexed(project["updates"][ordinal - 1]))
            elif kind == "assignment":
                child = e["child"]
                check(worker in ("lead","lead-research") and child not in actual, "Invalid helper assignment")
                forked[child] = actual[worker].copy()
                actual[child] = actual[worker].copy()
            elif kind == "patch":
                check(worker != "lead-research","Research lead modified checkout")
                path = e["path"]
                edits = actual[worker]
                check(writable(path) and e["before_hash"] == edits.get(path, base.get(path)),
                      "Broken patch chain for " + path)
                write(edits, path, e["after_hash"])
            elif kind == "integration":
                child = e["child"]
                initial, changes, lead = forked[child], actual[child], actual["lead"]
                merged = set()
                for path in initial.keys() | changes.keys():
                    before, after = initial.get(path, base.get(path)), changes.get(path, base.get(path))
                    current = lead.get(path, base.get(path))
                    if before == after or current == after:
                        continue
                    check(current == before, "Unexpected merge conflict " + path)
                    write(lead, path, after)
                    merged.add(path)
                check(merged == set(e["files"]), "Inconsistent merge receipt")
            elif kind == "source" and e["status"] == "ok":
                for item in ([e] if e["tool"] == "read_file" else e["excerpts"]):
                    path = item["path"]
                    expected = actual[worker].get(path, base.get(path))
                    check(expected is not None and (item.get("listing") or item["source_revision"] == expected),
                          "Unavailable or wrong source revision " + path)
            elif kind == "milestone":
                snapshot(actual["lead"], load(folder / e["path"])["changes"])
    if (folder / "changes.json").is_file():
        snapshot(actual["lead"], load(folder / "changes.json"))



def annotate(folder, row, tables):
    sid=row['slot_id']
    score=tables['regression_scores'][-1]
    check(score['slot']==sid and score['corrected_status']==row['status'],'Verdict mismatch')
    ev=[json.loads(l) for l in (folder/'events.jsonl').read_bytes().splitlines()]
    names={w['worker_id']:w['role'] for w in row['workers']}
    helper_roles=[e['role'] for e in ev if e['type']=='assignment']
    starts=[e for e in ev if e['type']=='worker_start' and e['role']=='lead']
    if row['status'] in ('pass','fail') and row['submitted']:
        check([e['worker_id'] for e in starts]==(['lead-research','lead'] if row['arm']=='X' else ['lead']),
              'Unexpected lead sequence')
        check(row['handoffs']==(1 if row['arm']=='X' else 0),'Unexpected handoff count')
        check(len(helper_roles)==row['helpers_launched'],'Helper accounting')
        for e in ev:
            if e['type']=='patch':
                check(names[e['worker_id']]!='researcher','Unexpected researcher write')
    submitted=next((e for e in ev if e['type']=='submission'),{})
    final_visible=[e for e in ev if e['type']=='check_end' and e['worker_id']=='lead'
                   and e.get('revision')==submitted.get('revision')]
    row.update(notes_saved=sum(e['type']=='checkpoint' for e in ev),
               researchers=helper_roles.count('researcher'), builders=helper_roles.count('builder'),
               integrations=sum(e['type']=='integration' for e in ev),
               final_revision_checked=bool(final_visible),
               final_revision_visible=final_visible[-1]['status'] if final_visible else None,
               report_path=sid+'/lead-report.md' if (folder/'lead-report.md').is_file() else None,
               faults_detected=score.get('mutants_detected'),faults_total=score.get('mutants_registered'),
               test_ids=score.get('passed_tests'),starter_hits=len(score.get('starter_ids',[])),
               portable_hits=score.get('portable_tests'), assessment='Automated grade')
    row['restarts']=sum(e['type']=='handoff' for e in ev)
    if row.get('team_input') is not None and row.get('cached_input') is not None:
        row['uncached_input']=row['team_input']-row['cached_input']
    if not (folder/'evaluation.json').exists():return
    evaluation=load(folder/'evaluation.json')
    supplied=[c for c in evaluation['public']['checks'] if c['id'].startswith('public.')]
    row.update(supplied_count=len(supplied),supplied_passes=sum(c['status']=='pass' for c in supplied))
    replay=evaluation['regression_v2']
    own=set()
    for c in load(folder/'changes.json'):
        if not h.is_test(c['path']):continue
        try:
            for cls in ast.parse(c['after']).body:
                if not isinstance(cls,ast.ClassDef):continue
                for fn in cls.body:
                    if isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)) and fn.name.startswith('test'):
                        own.add(c['path'][:-3].replace('/','.')+'.'+cls.name+'.'+fn.name)
        except SyntaxError:
            continue
    hits=own & (set(replay['starter_ids']) | set(replay['mutant_ids']))
    authored_faults=sum(bool(own.intersection(tests)) for tests in replay['detected_by_fault'].values())
    row.update(authored_hits=len(hits),authored_faults=authored_faults,
               confirmed_authored_tests=len(set(replay['final_ids'])&own))
    if row['status']=='pass' and not hits:
        row['assessment']='Review test authorship'
    row['private_misses']=[c['id'] for c in evaluation['private']['checks'] if c['status']!='pass']
    for part in [evaluation.get('regressions'),*replay['controls'].values(),*replay['mutants'].values()]:
        if part and re.search(r'(ImportError|ModuleNotFoundError):[^\n]*\bpublic\b',part.get('log','')):
            row['assessment']='Review public module dependency'
    tables['audit'][-1].update(recipe=row['method'],research_handoffs=row['handoffs'],
                               own_hits=len(hits),authored_faults=authored_faults,assessment=row['assessment'])


def collect(base, partial=False):
    prepared=study.prepare(True)
    frozen=prepared['freeze']
    check(load(base/'protocol.json')==frozen,'Protocol drift')
    data=Path(prepared['library']).read_bytes()
    check(digest(data)==frozen['sources'],'Source drift')
    library=json.loads(data)
    hashes=audit.indexed(library)
    rows=[]
    seen=set()
    tables={name:[] for name in ('audit','stages','exposures','regression_scores','mutants',
                                  'changes','modules','rule_observations')}
    actual={p.parent.name for p in base.glob('*/manifest.json')}
    check(actual<={s['slot_id'] for s in frozen['rows']},'Unexpected attempt')
    with (patch.dict(previous.MISSIONS,study.DOMAINS,clear=True),
          patch.object(previous,'revisions',revisions),patch.object(audit,'packets',packets),
          patch.object(audit,'observations',observations),patch.object(audit,'telemetry',telemetry)):
        for slot in frozen['rows']:
            sid=slot['slot_id']
            folder=base/sid
            if partial and not (folder/'result.json').exists():continue
            try:
                row=report._attempt(folder,slot)
                previous.attempt(base,row,prepared,library,hashes,seen,tables)
                annotate(folder,row,tables)
                rows.append(row)
            except Exception as exc:
                raise ValueError(f'{sid} audit failed ({exc})') from exc
    return rows,tables,len(seen)


def build(base,output):
    check(not output.exists() and not output.is_relative_to(base),'Fresh output outside evidence needed')
    inventory=audit.index(base)
    rows,tables,sessions=collect(base)
    check(len(rows)==21 and inventory==audit.index(base),'Incomplete or changing block')
    output.mkdir(parents=True)
    save=decisions._write_csv
    with (output/'records.jsonl').open('x',encoding='utf8') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n')
    save(output/'raw_results.csv',[{k:v for k,v in row.items() if k not in decisions.DETAILS}
                                   for row in rows],decisions.RAW_COLUMNS)
    for key in (*decisions.DETAILS,'check_counts'):
        if key=='facts': continue
        save(output/(key+'.csv'),[dict(x,slot_id=r['slot_id'],run_id=r['run_id']) for r in rows
                                    for x in r.get(key) or []],('slot_id','run_id'))
    for key,records in tables.items():
        save(output/(key+'.csv'),records,('slot',))
    summarize.build(output,rows)
    with zipfile.ZipFile(output/'evidence.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        for name in inventory:z.write(base/name,name)
        z.writestr('sha256.json',json.dumps(inventory,indent=2,sort_keys=True))
    with zipfile.ZipFile(output/'evidence.zip') as z:
        check(all(digest(z.read(k))==v for k,v in inventory.items()),'Archive mismatch')
    check(inventory==audit.index(base),'Changed evidence')
    summary=dict(block=rows[0]['block_id'],slots=len(rows),sessions=sessions,files=len(inventory),
                 calls=sum(r['model_requests'] or 0 for r in rows),stages=len(tables['stages']),
                 handoffs=sum(r['handoffs'] or 0 for r in rows),
                 automatic_passes=sum(r['status']=='pass' for r in rows))
    (output/'receipt.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    return summary


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    if sys.argv[2]=='--inspect':
        rows,tables,count=collect(root,True)
        print(count,'completed sessions')
        for row in rows:print(row['slot_id'],row['status'],row['private_misses'] if 'private_misses' in row else row.get('reason'))
    else:
        print(json.dumps(build(root,Path(sys.argv[2]).resolve())))
