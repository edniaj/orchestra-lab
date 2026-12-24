"""Read one Experiment 2 model directory into a new, offline report directory."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
TERMINAL = {"verified","did_not_pass","no_submission","input_token_limit","output_token_limit","wall_limit"}
METRICS = ("passed", "peak_percent", "main_peak_input_tokens", "helper_peak_input_tokens",
           "main_input_tokens", "helper_input_tokens", "team_input_tokens", "cached_input_tokens",
           "team_output_tokens", "wall_ms", "team_compactions", "helpers_launched", "repeat_lines",
           "lead_scout_overlap_lines")
LINKS = {"baseline_id":"vs_plain", "same_setup_codex_id":"vs_same_setup_codex",
         "other_effort_id":"high_minus_medium", "other_compaction_id":"early_minus_default",
         "other_setup_id":"guided_minus_original"}
SETTINGS = ("model", "method", "repo_setup", "effort", "compaction")
COMMON_HASHES = ("fixture", "briefs", "delivery", "runner", "pin", "hidden", "reference")
ENVIRONMENT = ("limits", "model", "cli", "host", "image")
SUMMARY_FIELDS = (*SETTINGS, "started", "eligible",
                  *(f"{key}_{stat}" for key in METRICS for stat in ("n", "total", "mean")))


def load(path):
    return json.loads(path.read_bytes())


def table(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows, defaults=()):
    fields=list(dict.fromkeys([*defaults,*(key for row in rows for key in row)]))
    with path.open("x",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fields)
        writer.writeheader()
        writer.writerows(rows)


def review_id(run):
    return hashlib.sha256(("decision-review/"+run).encode()).hexdigest()[:16]


def held_out_summary(raw):
    groups=defaultdict(list)
    for row in raw:
        if row["cohort"]=="held_out":
            groups[tuple(row[k] for k in SETTINGS)].append(row)
    for settings,rows in groups.items():
        eligible=[r for r in rows if r["eligible"]]
        summary=dict(zip(SETTINGS,settings),started=len(rows),eligible=len(eligible))
        for key in METRICS:
            values=[r[key] for r in eligible if isinstance(r.get(key),(int,float))]
            summary[key+"_n"]=len(values)
            if values:
                summary[key+"_total"]=sum(values)
                summary[key+"_mean"]=mean(values)
        yield summary


def stages(events):
    leads={e["worker_id"] for e in events if e["type"]=="worker_start" and e["role"]=="lead"}
    buckets=defaultdict(list)
    step=0
    for event in events:
        if event["type"]=="release":
            step=event["ordinal"]
        if step:
            buckets[step].append(event)
    for number, group in buckets.items():
        usage=[e for e in group if e["type"]=="usage"]
        samples=[e["input_tokens"]/e["window_tokens"] for e in usage if e["worker_id"] in leads
                 and e.get("input_tokens") and e.get("window_tokens")]
        stop=next((e for e in group if e["type"] in ("milestone","submission")),{})
        kinds=[e["type"] for e in group]
        yield dict(request=number, release_ms=group[0]["elapsed_ms"], milestone_ms=stop.get("elapsed_ms"),
                   integrated_change=stop.get("changed"), checked_current_revision=stop.get("checked"),
                   peak_percent=round(100*max(samples),4) if samples else None,
                   lead_samples=len(samples),samples_over_30_pct=sum(s>=.3 for s in samples),
                   team_input=sum(e["input_tokens"] for e in usage) if usage and all(
                       isinstance(e.get("input_tokens"),int) for e in usage) else None,
                   compactions=kinds.count("compaction"),handoffs=kinds.count("handoff"),
                   patches=kinds.count("patch"),integrations=kinds.count("integration"),
                   conflicts=kinds.count("conflict"),checks=kinds.count("check_end"),
                   source_calls=kinds.count("source"),notes_reopened=sum(
                       e.get("tool")=="read_notes" for e in group if e["type"]=="reopen"))


def matches(a,b):
    for key in COMMON_HASHES:
        if a["hashes"][key]!=b["hashes"][key]:
            return False
    if a["row"]["repo_setup"]==b["row"]["repo_setup"] and a["hashes"]["map"]!=b["hashes"]["map"]:
        return False
    if a["row"]["method"]==b["row"]["method"] and a["hashes"]["research"]!=b["hashes"]["research"]:
        return False
    return all(a[k]==b[k] for k in ENVIRONMENT)


def audit(d,p,m,r,events,seen):
    workers=table(d/"workers.csv")
    isolated=[e for e in events if e["type"]=="isolation"]
    problems=[]
    if (any(m.get(k) is None for k in ENVIRONMENT)
        or not all(m["hashes"].get(k) for k in (*COMMON_HASHES,"map","research"))):
        problems.append("incomplete manifest")
    if (not all(str(m["row"].get(k))==v and str(r.get(k,v))==v for k,v in p.items())
        or r["run_id"]!=m["runId"]):
        problems.append("assignment")
    if r["status"] not in TERMINAL or r.get("protocol_deviation"):
        problems.append("incomplete or infrastructure")
    if r["one_shot_pass"] is not (r["status"]=="verified"):
        problems.append("outcome")
    if (m["effort"]!=p["effort"] or m["trigger"]!=(18500 if p["compaction"]=="early_compaction" else None)
        or r.get("root_map_loaded")!=(p["repo_setup"]=="guided")):
        problems.append("setup")
    if not isolated or len(isolated)!=len(workers):
        problems.append("worker count")
    for e in isolated:
        tid=e["thread_id_hash"]
        if tid in seen or not (e["ephemeral"] and e["parentless"] and e["isolated_dynamic_tools"]
            and not e["network_access"] and not e["environment_count"] and not e["inherited_instruction_count"]
            and e["reasoning_effort"]==m["effort"] and e["model"]==m["model"]):
            problems.append("isolation or model")
        seen.add(tid)
    for e in events:
        if e["type"]=="input" and hashlib.sha256((d/e["file"]).read_bytes()).hexdigest()!=e["packet_hash"]:
            problems.append("input hash")
    for token in ("input_tokens","output_tokens"):
        if not all(w[token].isdecimal() for w in workers) or sum(int(w[token]) for w in workers)!=r.get("team_"+token):
            problems.append(token)
    return problems


def collect(base,out):
    plans=table(ROOT/"calibration.csv")+table(ROOT/"held_out.csv")
    data={}
    seen=set()
    stage_rows=[]
    raw=[]
    pairs=[]
    quality=[]
    failures=[]
    for p in plans:
        key=p["attempt_id"]
        d=base/key
        if not d.is_dir():
            continue
        # Reserve a raw row even when the process stopped before its last write.
        record=dict(p,model=None,run_id=None,status=None,passed=None,eligible=False,calibration_qualified=None)
        raw.append(record)
        try:
            m=load(d/"manifest.json")
            record.update(model=m["model"],run_id=m["runId"])
            r=load(d/"result.json")
            record.update({k:v for k,v in r.items() if k not in ("pressure","model") and k not in p})
            pressure=r["pressure"]
            peak=pressure.get("peak")
            record.update(passed=int(r["one_shot_pass"]),review_id=review_id(r["run_id"]),
                          peak_percent=round(100*peak,5) if peak is not None else None,
                          lead_readings_over_30_pct=pressure["sustained"],four_checked_changes=pressure["distinct"])
            events=[json.loads(line) for line in (d/"events.jsonl").read_bytes().splitlines()]
            problems=audit(d,p,m,r,events,seen)
            stage_rows.extend(dict(attempt_id=key,**s) for s in stages(events))
            if (d/"evaluation.json").is_file():
                for phase in load(d/"evaluation.json")["phases"]:
                    quality.extend(dict(attempt_id=key,phase=phase["phase"],**c) for c in phase["checks"])
            if p["cohort"]=="calibration":
                record["calibration_qualified"]=(not problems and r["status"] in ("verified","did_not_pass")
                                                 and r.get("requests_seen")==4 and pressure["meets"])
        except FileNotFoundError as exc:
            name=Path(exc.filename).name
            problems=["no terminal record" if name=="result.json" else "missing "+name]
        except (ValueError,KeyError,TypeError,AttributeError,csv.Error) as exc:
            problems=["invalid record "+str(exc)]
        record["eligible"]=not problems
        if problems:
            failures.append(dict(attempt_id=key,reason=", ".join(sorted(set(problems)))))
        else:
            data[key]=(record,m)
    for key,(a,m) in data.items():
        if a["cohort"]!="held_out":
            continue
        for field,label in LINKS.items():
            target=a[field]
            if key==target or target not in data:
                continue
            if (field=="other_effort_id" and a["effort"]!="high" or
                field=="other_compaction_id" and a["compaction"]!="early_compaction" or
                field in ("other_setup_id","same_setup_codex_id") and a["repo_setup"]!="guided"):
                continue
            b,n=data[target]
            if not matches(m,n):
                failures.append(dict(attempt_id=key,reason="unmatched environment "+target))
                continue
            diff={k:a[k]-b[k] for k in METRICS if all(isinstance(r.get(k),(float,int)) for r in (a,b))}
            pairs.append(dict(attempt_id=key,control_id=target,comparison=label,**diff))
    if not raw:
        raise ValueError("No attempt directories")
    out.mkdir(parents=True,exist_ok=False)
    write(out/"raw_results.csv",raw)
    write(out/"held_out_summary.csv",list(held_out_summary(raw)),SUMMARY_FIELDS)
    write(out/"stages.csv",stage_rows,["attempt_id","request"])
    write(out/"checks.csv",quality,["attempt_id","check_id","check_status"])
    write(out/"comparisons.csv",pairs,["attempt_id","control_id","comparison",*METRICS])
    write(out/"audit_flags.csv",failures,["attempt_id","reason"])
    print(len(raw),"attempts,",len(data),"eligible,",len(pairs),"matched differences,",len(failures),"flags")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_directory",type=Path)
    parser.add_argument("report_directory",type=Path)
    args=parser.parse_args()
    collect(args.model_directory,args.report_directory)
