"""Rank verified deliveries by lead context and team input. Time is descriptive."""
import csv
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parent/"results"
NAMES={"v1":"V1","v15":"V1.5","codex":"Codex","pstack":"pstack","dex":"Dex","ryan":"Ryan"}
TICKET={"M1":"Order edits","M2":"Sales reports","M3":"Schema migration","M4":"Downloads"}
WEIGHTS={"peak":4/7,"input":3/7}


def read(folder):
    with (ROOT/folder/"raw_results.csv").open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def make_point(row):
    if row['protocol_deviation']:
        raise ValueError(row['attempt_id'])
    return dict(workflow=NAMES[row['attempt_id'].split('-')[-1]],task=TICKET[row['mission']],
                early=row['compaction']=='early_compaction',guidance=row['repo_setup']=='guided',
                passed=int(row['status']=='verified'),n=1,ids=row['attempt_id'],
                peak=100*int(row['main_peak_input_tokens'])/int(row['main_window_tokens']),
                input=int(row['team_input_tokens']),seconds=int(row['wall_ms'])/1000,
                output=int(row['team_output_tokens']),cached=int(row['cached_input_tokens']),
                peak_tokens=int(row['main_peak_input_tokens']),compactions=int(row['team_compactions']))


def combine(points,by):
    groups={}
    for p in points:
        groups.setdefault(tuple(p[k] for k in by),[]).append(p)
    combined=[]
    for key,observations in groups.items():
        values={name:mean(x[name] for x in observations) for name in
                ('peak','input','seconds','output','cached','peak_tokens','compactions')}
        combined.append(dict(zip(by,key),ids=' '.join(x['ids'] for x in observations),
                             n=sum(x['n'] for x in observations),passed=sum(x['passed'] for x in observations),**values))
    return combined


def rank(points):
    ok=[r for r in points if r["passed"]==r["n"]]
    best={k:min(r[k] for r in ok) for k in WEIGHTS} if ok else {}
    for r in points:
        r["score"]=100*sum(w*(best[k]/r[k]) for k,w in WEIGHTS.items()) if r["passed"]==r["n"] else None
    def priority(row):
        return row["passed"]/row["n"],row["score"] or 0
    # Stable display order, shared ranks for identical unrounded results.
    ordered=sorted(points,key=priority,reverse=True)
    ranked=[]
    for i,row in enumerate(ordered):
        if not i or priority(row)!=priority(ordered[i-1]):
            place=i+1
        ranked.append(dict(rank=place,**row))
    return ranked


def clock(seconds):
    m,s=divmod(int(seconds+.5),60)
    return f"{m}m {s:02}s"


def tick(x):
    return "✓" if x else "—"


def emit(points,title,notes,folder,stem):
    ranking=rank([p.copy() for p in points])
    with (folder/(stem+'.csv')).open('w',encoding='utf-8',newline='') as f:
        fields=[name for name in ranking[0] if name!='passed']+['passed']
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows(ranking)
    flags=[k for k in ['guidance','early'] if k in ranking[0]]
    columns=['Rank','Workflow',*[k.capitalize() for k in flags],'Score','Peak window','Team input','Time','Pass']
    legend=[]
    if 'guidance' in flags:
        legend.append('Guidance ✓ means the repository map and optional guides were available. A dash means no added map.')
    if 'early' in flags:
        legend.append('Early ✓ requests compaction at 18,500 tokens. A dash uses the default setting.')
    legend.append('All runs had the shared task specification. Time has zero weight in scores and ties.')
    lines=['# '+title,'',notes,'',
           ' '.join(legend), '',
           '| '+' | '.join(columns)+' |','| '+' | '.join(['---:','---']+[':---:' for _ in flags]+['---:']*5)+' |']
    for p in ranking:
        score=f"{p['score']:.1f}" if p['score'] is not None else '—'
        cells=[str(p['rank']),p['workflow'],*[tick(p[k]) for k in flags],score,f"{p['peak']:.2f}%",
               f"{p['input']/1000:,.0f}k",clock(p['seconds']),f"{p['passed']}/{p['n']}"]
        lines.append('| '+' | '.join(cells)+' |')
    lines.extend(['','## How to read the score','',
        'Every required check must pass to receive an efficiency score. Each component is the best eligible '
        'measurement in this table divided by the row’s measurement. The score keeps the original 4 to 3 ratio '
        'between peak lead window use (4/7, about 57.14%) and team input (3/7, about 42.86%). '
        'A score of 100 matches both best values. Exact ties share a rank. Ranks use unrounded scores.',
        '', 'The weights reflect a preference for keeping the lead’s window small. They were chosen after the runs. '
        'This exploratory score measures efficiency at equal pass rates. It cannot establish context quality or reliability. '
        'Early compaction compresses differences in peak readings. Team input includes cached and repeated history. '
        'Time includes verification and can vary with concurrent load. Scores are relative to each table.',
        '', f'[Unrounded data]({stem}.csv) · [Raw results](raw_results.csv)'
        + (' · [V1.5 raw results](../v1_5/raw_results.csv)' if folder.name=='combined' else '')
        + f' · [Archived scores including time](../with_time/{folder.name}/{stem}.md)', ''])
    (folder/(stem+'.md')).write_text('\n'.join(lines),encoding='utf-8')
    return ranking


def wave1():
    pts=[make_point(r) for r in read("wave1")]
    assert len({(r['workflow'],r['early'],r['guidance']) for r in pts})==20
    emit(pts,'Wave 1 · All 20 configurations','The same interrupted CSV download, once per configuration. '
         'The mandatory handoff occurred in every run. [Compare ten averages](averages.md).',ROOT/'wave1','ranking')
    emit(combine(pts,['workflow','early']),'Wave 1 · Ten averages',
         'Each row gives equal weight to the guided and unguided attempts for one compaction setting. '
         '[See individual runs](ranking.md).',ROOT/'wave1','averages')


def combined():
    folder=ROOT/"combined"
    points=[make_point(r) for r in read("combined")+read("v1_5")]
    if len(points)!=40 or len({p["ids"] for p in points})!=40:
        raise ValueError("Expected the 35 retained runs and 5 follow-ups")
    common=[p for p in points if p["ids"].split('-')[0] in ("B01","B04","B08")]
    for b in ("B01","B04","B08"):
        assert {p["workflow"] for p in common if p["ids"].startswith(b+'-')}==set(NAMES.values())
    # Give both distinct owner requests equal weight. The downloads task has two
    # compaction settings and order edits only one. Keep all three pass flags.
    balanced=combine(combine(common,['workflow','task']),['workflow'])
    emit(balanced,"Experiment 1 · Six workflows on matched tasks",
         "All six methods have an unguided attempt for order edits with default compaction and for "
         "downloads with both compaction settings. Each task gets half the weight. Downloads averages "
         "its two settings first. The pass column counts all three attempts. There was one trial per "
         "setting. V1.5 ran later. Exclude reports and migration from this ranking because the set of "
         "workflows differs. [Wave 1](../wave1/ranking.md) · [V1.5 comparisons](../v1_5/report.md)",
         folder,"ranking")
    for key,case in TICKET.items():
        group=[p for p in points if p["task"]==case]
        emit(group,case+' · Experiment 1 and V1.5',
             "One attempt per listed configuration. Each score is relative to the entries below. "
             "The V1.5 follow-up used the same evaluator at a later time. Compare only matching conditions.",folder,key)
    by_condition=sorted(points,key=lambda p:(p["task"],p["early"],p["guidance"],p["workflow"]))
    with (folder/'all_40.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,[k for k in by_condition[0] if k!='passed']+['passed'])
        writer.writeheader()
        writer.writerows(by_condition)


if __name__=='__main__':
    wave1()
    if (ROOT/'combined/raw_results.csv').is_file() and (ROOT/'v1_5/raw_results.csv').is_file():
        combined()
