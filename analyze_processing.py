#!/usr/bin/env python3
"""Analyze processing-only or full profiling JSONL files, by database and matched question.
Use --require-equivalent ONLY for behavior-preserving strategies (e.g., full EXISTS/column/table).
No LLM calls. Optional --db-root reads SQLite metadata and counts rows in read-only mode.
"""
import argparse
import csv
import hashlib
import json
import sqlite3
import statistics as stats
import sys
from collections import defaultdict
from pathlib import Path


def quantile(values, fraction):
    values = sorted(values)
    pos = (len(values)-1)*fraction
    lower = int(pos)
    return values[lower] + (values[min(lower+1, len(values)-1)]-values[lower])*(pos-lower)


def load(path):
    rows = {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        i = row['index']
        if type(i) is not int or i in rows:
            raise ValueError(f'{path}: duplicate or invalid index {i}')
        if row.get('processing_only') and row.get('status') == 'completed':
            trace = row.get('processing_trace') or {}
            if not trace.get('prompt') or row.get('attempts') != 0 or row.get('llm_ms') != 0:
                raise ValueError(f'{path}: invalid prompt-only record {i}')
            actual = hashlib.sha256(trace['prompt'].encode('utf-8')).hexdigest()
            if actual != row.get('prompt_sha256'):
                raise ValueError(f'{path}: invalid prompt hash {i}')
        rows[i] = row
    if not rows:
        raise ValueError(f'{path}: empty log')
    sidecar = Path(str(path)+'.config.json')
    config = json.loads(sidecar.read_text(encoding='utf-8-sig')) if sidecar.is_file() else {}
    return rows, config


def good(row):
    return row.get('status') == 'completed' and all(isinstance(row.get(k), (float,int)) for k in ('cv_link_ms','total_ms','llm_ms'))


def nonllm(r):
    return r['total_ms']-r['llm_ms']


def metrics(rows):
    cv = [r['cv_link_ms'] for r in rows]
    other = [nonllm(r) for r in rows]
    return dict(n=len(rows), cv_mean_ms=stats.mean(cv), cv_median_ms=stats.median(cv), cv_p95_ms=quantile(cv,.95), cv_max_ms=max(cv), cv_sum_ms=sum(cv), nonllm_mean_ms=stats.mean(other), nonllm_p95_ms=quantile(other,.95))


def db_metadata(root, name):
    p = root/name/(name+'.sqlite')
    if not p.is_file():
        raise FileNotFoundError(p)
    def q(s): return '"'+s.replace('"','""')+'"'
    con = sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        tables = [x[0] for x in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        columns = sum(len(con.execute('PRAGMA table_info('+q(t)+')').fetchall()) for t in tables)
        counts = [con.execute('SELECT COUNT(*) FROM '+q(t)).fetchone()[0] for t in tables]
        return dict(db_bytes=p.stat().st_size,tables=len(tables),columns=columns,total_rows=sum(counts),largest_table_rows=max(counts,default=0))
    finally:
        con.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('logs',type=Path,nargs='+')
    ap.add_argument('--skip',type=int,default=5,help='Exclude the first N common question indices from timings; equivalence checks include them.')
    ap.add_argument('--db-root',type=Path,help='Optional dataset/spider/database path for metadata and row counts')
    ap.add_argument('--csv',type=Path,help='Optional per-database CSV output')
    ap.add_argument('--require-equivalent',action='store_true',help='Exit nonzero for mismatched/missing traces, failures, or differing question coverage')
    args=ap.parse_args()
    if args.skip<0: ap.error('--skip must be nonnegative')
    runs=[load(p) for p in args.logs]
    base,base_config=runs[0]
    common=set.intersection(*(set(r) for r,_ in runs))
    if not common: ap.error('No common question indices')
    for rows,config in runs[1:]:
        if base_config.get('dataset_sha256') and config.get('dataset_sha256') and base_config['dataset_sha256']!=config['dataset_sha256']:
            raise ValueError('Different development dataset hashes')
        for i in common:
            if (base[i]['db_id'],base[i]['question']) != (rows[i]['db_id'],rows[i]['question']):
                raise ValueError(f'Question identity mismatch at {i}')
    ids=sorted(common)
    valid=[i for i in ids if all(good(rows[i]) for rows,_ in runs)]
    # Match by original index, not by log line order (resume may append out of order).
    warm=set(ids[:args.skip]); timed=[i for i in valid if i not in warm]
    if not timed: ap.error('No common completed profiled questions after warm-up')
    print(f'Common questions: {len(ids)}; common completed: {len(valid)}; timing sample: {len(timed)}')
    bad=False; output=[]; metadata={}
    for path,(rows,config) in zip(args.logs,runs):
        failures=[i for i,r in rows.items() if not good(r)]
        bad |= bool(failures) or set(rows)!=set(base)
        print(f'\n{path}\n  rows={len(rows)} failed/unprofiled={len(failures)}; mode={config.get("linking_mode","unknown")}; strategy={config.get("cv_strategy","unknown")}')
        if failures: print('  Failed/unprofiled indices:', failures[:30])
        m=metrics([rows[i] for i in timed])
        print('  '+', '.join(f'{k}={v:.3f}' if isinstance(v,float) else f'{k}={v}' for k,v in m.items()))
        groups=defaultdict(list)
        for i in timed: groups[rows[i]['db_id']].append(rows[i])
        entries=[]
        for name,group in groups.items():
            m=metrics(group)
            if args.db_root and name not in metadata: metadata[name]=db_metadata(args.db_root,name)
            entries.append(dict(run=str(path),database=name,**m,**metadata.get(name,{})))
        entries.sort(key=lambda x:-x['cv_sum_ms'])
        print(f'  {"database":28s} {"n":>5s} {"CV mean":>10s} {"CV median":>10s} {"CV p95":>10s} {"CV total(s)":>12s} {"nonLLM mean":>12s}')
        for r in entries:
            print(f'  {r["database"]:28s} {r["n"]:5d} {r["cv_mean_ms"]:10.2f} {r["cv_median_ms"]:10.2f} {r["cv_p95_ms"]:10.2f} {r["cv_sum_ms"]/1000:12.2f} {r["nonllm_mean_ms"]:12.2f}')
        output.extend(entries)
    for path,(rows,_) in zip(args.logs[1:],runs[1:]):
        traced=[]; diff={k:[] for k in ('prompt','linking','selected_examples')}
        missing=[]
        for i in valid:
            a,b=base[i].get('processing_trace'),rows[i].get('processing_trace')
            if not a or not b or 'linking' not in a or 'linking' not in b or 'selected_examples' not in a or 'selected_examples' not in b:
                missing.append(i); continue
            traced.append(i)
            for k in diff:
                if a.get(k)!=b.get(k):diff[k].append(i)
        print(f'\nCompare {args.logs[0].name} vs {path.name}: trace coverage {len(traced)}/{len(valid)}')
        for k,v in diff.items():print(f'  {k} differences: {len(v)}'+(f' (first indices {v[:20]})' if v else ''))
        if missing: print('  Missing comparable traces:',len(missing))
        bad |= bool(missing) or any(diff.values())
        base_ms=stats.mean(base[i]['cv_link_ms'] for i in timed)
        new_ms=stats.mean(rows[i]['cv_link_ms'] for i in timed)
        print(f'  Matched CV mean: {base_ms:.3f} -> {new_ms:.3f} ms')
        if new_ms: print(f'  CV speedup: {base_ms/new_ms:.3f}x')
    if args.csv:
        with args.csv.open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=list(output[0])); w.writeheader();w.writerows(output)
    if args.require_equivalent and (len(runs)<2 or bad):
        print('Equivalence check FAILED',file=sys.stderr);return 1
    if args.require_equivalent: print('\nEquivalence check PASSED on all common completed questions (including warm-up).')
    return 0

if __name__=='__main__': sys.exit(main())
