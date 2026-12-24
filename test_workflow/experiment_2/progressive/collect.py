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
import prepare
cohort=sys.argv[1]
study=prepare.study_for(cohort)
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
    guided = row["arm"] != "A"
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
    if row["arm"] != "A":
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


def guided_attempt(folder, row, plan, library, seen, tables):
    sid, mission = row["slot_id"], row["mission"]
    freeze, project = plan["freeze"], plan["projects"][mission]
    manifest, result = load(folder / "manifest.json"), load(folder / "result.json")
    check(not row["warnings"] and row["status"] in ("pass", "fail", "infra"),
          "Incomplete launch or archive warnings")
    check(manifest["block_id"] == plan["block"] and manifest["trigger"] is None
          and all(manifest[k] == freeze[k] for k in ("model", "cli", "limits"))
          and manifest["fixture"] == freeze["fixtures"][mission] and manifest["effort"] == "medium"
          and manifest["source_hash"] == freeze["sources"] and manifest["package_hash"] == freeze["package"]
          and manifest["runId"] == row["run_id"] == result["run_id"] and result["attempt_id"] == sid
          and result["workflow_id"] == row["arm"] and result["mission"] == mission
          and result["repo_setup"] == ("guided" if row["arm"] != "A" else "original"), "Wrong manifest")
    expected=freeze["guidance"]["package"] if row["arm"]!="A" else None
    check(manifest["guideHash"]==expected,"Unexpected guide package")
    events = [json.loads(line) for line in (folder / "events.jsonl").read_bytes().splitlines()]
    check(events[0]["type"] == "run_start" and events[0]["attempt_id"] == sid
          and events[-1]["type"] == "run_end" and events[-1]["elapsed_ms"] == result["wall_ms"],
          "Missing launch or termination")
    groups = defaultdict(list)
    current = 0
    for no, event in enumerate(events, 1):
        check(event["event_no"] == no and event["run_id"] == row["run_id"], "Event identity mismatch")
        groups[event["type"]].append(event)
        if event["type"] == "release":
            current += 1
        if event["type"] == "input":
            check(event["ordinal"] == current, "Worker started at wrong release")
        if event["type"] in ("checkpoint", "milestone"):
            path = event["path"]
            check(re.fullmatch(r"note-\d+-\w+\.md|release-[123]\.json", path)
                  and digest((folder / path).read_bytes()) == event["content_hash"], "Changed snapshot or note")
    if row["status"] != "infra":
        check(events[-1]["status"] == result["status"], "Different terminal status")
    if (folder / "changes.json").exists():
        check(digest((folder / "changes.json").read_bytes()) == result.get("patch_hash"), "Changed patch")
    telemetry(row, groups)
    packets(folder, row, groups, project, freeze, seen)
    releases = groups["release"]
    check(len(releases) <= 4 and row["requests_seen"] in (len(releases), None), "Wrong release count")
    if row["runner_status"] in ("verified", "did_not_pass"):
        check(len(releases) == 4 and len(groups["submission"]) == 1 and result["submitted"]
              and groups["submission"][0]["patch_hash"] == result["patch_hash"]
              and events[-1]["checks_passed"] == result["checks_passed"] == row["checks_passed"]
              and events[-1]["checks_failed"] == result["checks_failed"] == row["checks_failed"]
              and result["regression_detects"] == row["regression_detects"], "Missing or inconsistent submission")
    starter = project["starter"]
    static = library | audit.indexed(starter)
    if row["arm"] != "A":
        static["AGENTS.md"] = digest(freeze["map"])
    changes = []
    for n, (release, head) in enumerate(zip(releases, audit.heads(project, library)), 1):
        static.update(audit.indexed(project["updates"][n - 1]))
        check(release["ordinal"] == n and release["brief_hash"] == digest(project["briefs"][n - 1])
              and release["revision"] == audit.revision(head, changes, starter)
              and (n != 1 or manifest["revision"] == release["revision"]), "Wrong release or checkout")
        end = releases[n]["event_no"] - 1 if n < len(releases) else len(events)
        segment = events[release["event_no"] - 1:end]
        snapshots = [e for e in segment if e["type"] in ("milestone", "submission")]
        check(len(snapshots) == 1 if n < len(releases) else len(snapshots) <= 1, "Missing snapshot")
        if snapshots:
            snap = snapshots[0]
            if n == 4:
                changes = load(folder / "changes.json")
            else:
                check(snap.get("path") == f"release-{n}.json", "Wrong snapshot path")
                changes = load(folder / snap["path"])["changes"]
            check(snap["ordinal"] == n and snap["revision"] == audit.revision(head, changes, starter),
                  "Wrong checkpoint revision")
        tables["stages"].append(observations(row, n, segment, project, static, tables["exposures"]))
    tables["regression_scores"].append(audit.grade(folder, row, audit.cases.get(mission), tables["mutants"]))
    tables["audit"].append(dict(slot=sid, arm=row["arm"], block=plan["block"], attempt=row["run_id"],
                                sessions=len(groups["isolation"]), messages=len(releases),
                                requests=len(groups["usage"]), peak=row["lead_peak"], capacity=row["lead_capacity"],
                                total_input=row["team_input"], output=row["team_output"],
                                hidden_pass=row["private_passes"], hidden_total=row["private_count"],
                                exposure_flags=0, automated_status=row["status"]))



def collect(base, partial=False):
    prepared=prepare.assemble(cohort)
    frozen=prepared['freeze']
    check(load(base/'protocol.json')==frozen,'Protocol drift')
    data=Path(prepared['library']).read_bytes()
    check(digest(data)==frozen['sources'],'Source drift')
    library=json.loads(data)
    hashes=audit.indexed(library)
    overlay = prepared['guides'] | prepared['appGuides']
    enlarged = library | overlay
    enriched_hashes = hashes | audit.indexed(overlay)
    rows=[]
    seen=set()
    tables={name:[] for name in ('audit','stages','exposures','regression_scores','mutants',
                                  'changes','modules','rule_observations','guide_access')}
    actual={p.parent.name for p in base.glob('*/manifest.json')}
    check(actual<={s['slot_id'] for s in frozen['rows']},'Unexpected attempt')
    with (patch.dict(previous.MISSIONS,study.DOMAINS,clear=True),
          patch.object(audit,'attempt',guided_attempt),patch.object(previous,'revisions',revisions),patch.object(audit,'packets',packets),
          patch.object(audit,'observations',observations),patch.object(audit,'telemetry',telemetry)):
        for slot in frozen['rows']:
            sid=slot['slot_id']
            folder=base/sid
            if partial and not (folder/'result.json').exists():continue
            try:
                row=report._attempt(folder,slot)
                guided=row['arm']!='A'
                previous.attempt(base,row,prepared,enlarged if guided else library,
                                 enriched_hashes if guided else hashes,seen,tables)
                observed=[q for q in tables['exposures'] if q['slot']==sid and q['path'] in overlay]
                check(guided or not observed,'Map in plain control')
                reads=[q for q in observed if q['mode']=='read']
                row.update(map_files_opened=len({q['path'] for q in reads}),
                           map_calls=len(reads),
                           map_direct_lead=sum(q['worker'] in ('lead','lead-research') for q in reads),
                           map_direct_helper=sum(q['worker'] not in ('lead','lead-research') for q in reads),
                           map_search_snippets=sum(q['mode']=='snippet' for q in observed),
                           map_listed_paths=len({q['path'] for q in observed if q['mode']=='listing'}))
                for q in observed:
                    tables['guide_access'].append(dict(q))
                annotate(folder,row,tables)
                rows.append(row)
            except Exception as exc:
                raise ValueError(f'{sid} audit failed ({exc})') from exc
    return rows,tables,len(seen)


def guided_comparisons(slots):
    # Preserve the archived A and C comparisons and add same-navigation B.
    pairs, summaries = original_contrasts(slots)
    for arm in "CDRPX":
        group = [summarize._pair(slots[f"{m}-1-{arm}"], slots[f"{m}-1-B"])
                 for m in summarize.MISSIONS]
        valid = [p for p in group if p["valid"]]
        both = [p for p in valid if p["joint_pass"]]
        rec = dict(arm=arm, baseline="B", valid=len(valid), joint=len(both))
        for key in ("lead_peak", "lead_fraction", "team_input", "team_output", "elapsed_s", "faults_detected"):
            for prefix, selected in (("", valid), ("joint_", both)):
                rec[prefix+key] = summarize._known(selected, key+"_delta", summarize.mean)
        for key in ("worst", "best", "all_pass", "all_fail", "pass_delta"):
            rec[key] = summarize._known(group, key)
        pairs.extend(group)
        summaries.append(rec)
    return pairs, summaries


original_contrasts = summarize._contrasts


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
    summarize.ARMS['B']='Codex + guides'
    with patch.object(summarize, '_contrasts', guided_comparisons):
        summarize.build(output,rows)
    for f in ['report.md','index.html']:
        path=output/f
        contents=path.read_text(encoding='utf8')
        contents=contents.replace('Only Codex + map received the application map.',
            'Only plain Codex ran without the root and local maps.')
        contents=re.sub(r'Comparing (?:it|Codex \+ map) with V1 changes both (?:workflow and navigation|navigation and workflow)\.',
            'Use Codex + guides as the reference for workflows with identical navigation.',contents)
        if f=='index.html':
            contents=contents.replace('href="../scores.html"', 'href="../../scores.html"')
            contents=contents.replace('<option value="C">V1</option>',
                '<option value="B" selected>Codex + guides</option><option value="C">V1</option>')
            check('<option value="B" selected>' in contents and '../../scores.html' in contents,'Missing reference')
        check('Only Codex + map' not in contents and 'changes both' not in contents,'Stale comparison label')
        path.write_text(contents,encoding='utf8')
    guide_rows=[{k:r.get(k) for k in ('slot_id','arm','mission','root_map_loaded','map_files_opened','map_calls','map_direct_lead','map_direct_helper','map_search_snippets','map_listed_paths')} for r in rows]
    save(output/'guide_usage.csv',guide_rows,('slot_id',))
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
    sys.argv.pop(1)
    root=Path(sys.argv[1]).resolve()
    if sys.argv[2]=='--inspect':
        rows,tables,count=collect(root,True)
        print(count,'completed sessions')
        for row in rows:print(row['slot_id'],row['status'],row['private_misses'] if 'private_misses' in row else row.get('reason'))
    else:
        print(json.dumps(build(root,Path(sys.argv[2]).resolve())))
