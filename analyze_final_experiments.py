#!/usr/bin/env python3
"""ICEIS / final-v4 Spider analysis. Python 3.11 + NumPy; no API calls.

Run from dail-sql-api-server:
    python analyze_final_experiments.py
    python analyze_final_experiments.py --skip-initial
    python analyze_final_experiments.py --primary-only

Default: all 36 runs (12 configurations for each of three models).
The balanced comparison family contains 114 cross-run tests and 12 within-run
validation tests. Original two-model scopes are also exported separately.
K3 DAIL-CV may use EXISTS; other full-link runs must use Table scanning.

Reads original JSONL, .config.json, .evaluation.csv and .prompts.txt sidecars.
Never modifies benchmark inputs. Initial-SQL evaluation uses the existing
read-only evaluate_spider.execute and upstream result_eq (same SQL semantics).
CSV/Markdown outputs go to analysis_final_v4_all36. See report.md for methods.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import math
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

MODELS = ('gpt-4o-mini', 'kimi-k2.6')
FIXED = tuple('Fixed-' + c for c in 'ABCD')
CONFIGS = ('Direct', *FIXED, 'Rules', 'DAIL-S', 'DAIL-N', 'DAIL-CV', 'Full-S', 'Full-N', 'Full-CV')
K3_MODEL = 'kimi-k3'
ALL_MODELS = (*MODELS, K3_MODEL)
MODEL_CONFIGS = {m: CONFIGS for m in ALL_MODELS}
HARDNESS = ('easy', 'medium', 'hard', 'extra')
SPECS = {'Direct': ('direct', 'schema'), 'Rules': ('rule_only', 'schema')}
for c in FIXED:
    SPECS[c] = ('direct_fixed', 'schema')
for prefix, mode in [('DAIL', 'dail_only'), ('Full', 'full')]:
    for suffix, link in [('S', 'schema'), ('N', 'numeric'), ('CV', 'full')]:
        SPECS[prefix+'-'+suffix] = (mode, link)

# Exact primary files; optionally accept the extension's 12-hex config suffix.
# Never match .errors.jsonl or processing-only logs.
def basename(c):
    mode, link = SPECS[c]
    stem = 'spider_timing' + ('' if mode == 'full' else '_' + mode)
    if c in FIXED:
        stem += '_' + c[-1]
    return stem + '_final_v4_' + link + ('_table' if link == 'full' else '')

BY_STEM = {basename(c).lower(): c for c in CONFIGS}
EXISTS_STEM = basename('DAIL-CV').removesuffix('_table') + '_exists'
BY_STEM[EXISTS_STEM] = 'DAIL-CV'
NAME_RE = re.compile(r'^(' + '|'.join(map(re.escape, BY_STEM)) + r')(?:_[0-9a-f]{12})?\.jsonl$', re.I)
RATE_LIMIT = re.compile(r'rate.limit|too many requests|\b429\b|quota exceeded|resource exhausted', re.I)
TRANSPORT = re.compile(r'time.?out|timed out|ECONN|ENOTFOUND|fetch failed|socket hang up|network error|\b(?:500|502|503|504|52[0-6])\b|service unavailable', re.I)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def read_rows(path):
    with path.open(encoding='utf-8-sig') as f:
        return [json.loads(line) for line in f if line.strip()]


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def mean(values):
    values = list(values)
    return st.mean(values) if values else None


def quantile(values, q):
    return float(np.quantile(values, q)) if len(values) else None


def hash_file(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_csv(path, rows):
    rows = list(rows)
    if not rows:
        path.write_text('', encoding='utf-8-sig')
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (format(v, ".12g") if isinstance(v, float) else v) for k, v in r.items()})


def classify_error(text):
    if RATE_LIMIT.search(text):
        return 'rate_limit_or_quota'
    if TRANSPORT.search(text):
        return 'possible_transport_or_timeout'
    return 'other_review_needed'


def stamp(s):
    try:
        return datetime.fromisoformat(s.replace('Z', '+00:00'))
    except (AttributeError, ValueError):
        return None


def read_manifest(path, root):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    selected = {}
    for r in rows:
        key = r['model'], r['configuration']
        require(key not in selected, f'Duplicate manifest entry: {key}')
        p = Path(r['jsonl'])
        selected[key] = p if p.is_absolute() else root / p
    return selected


def discover(root, manifest=None, primary_only=False):
    if manifest:
        paths = read_manifest(manifest, root)
        return {k:p for k,p in paths.items() if not (primary_only and k[0]==K3_MODEL)}
    candidates = defaultdict(list)
    for p in sorted(root.rglob('spider_timing*final_v4*.jsonl')):
        m = NAME_RE.fullmatch(p.name)
        if not m:
            continue
        side = Path(str(p) + '.config.json')
        require(side.is_file(), f'Missing config: {side}')
        cfg = read_json(side)
        if cfg.get('processing_only'):
            continue
        key = cfg.get('model_id'), BY_STEM[m.group(1).lower()]
        # Only the documented K3 DAIL-CV run may use the EXISTS alias.
        if m.group(1).lower() == EXISTS_STEM and key != (K3_MODEL, 'DAIL-CV'):
            continue
        if key[0] in MODEL_CONFIGS and not (primary_only and key[0]==K3_MODEL):
            if key[1] in MODEL_CONFIGS[key[0]]:
                candidates[key].append(p)
    duplicates = {k: [str(p) for p in v] for k, v in candidates.items() if len(v) != 1}
    require(not duplicates, 'Multiple candidate files. Choose explicitly with --manifest CSV (model,configuration,jsonl):\n' + json.dumps({str(k): v for k,v in duplicates.items()}, indent=2))
    return {k: v[0] for k, v in candidates.items()}


class Run:
    def __init__(self, key, path, dev, digest, skip):
        self.model, self.name = key
        self.path = path
        self.key = key
        self.cfg = cfg = read_json(Path(str(path)+'.config.json'))
        self.skip = skip
        mode, link = SPECS[self.name]
        require(cfg.get('model_id') == self.model and cfg.get('generation_mode') == mode,
                f'{path}: model or mode mismatch')
        require(cfg.get('ai_provider') == ('kimi' if self.model.startswith('kimi') else 'copilot'), f'{path}: provider mismatch')
        require(cfg.get('dataset_sha256') == digest, f'{path}: dev.json SHA-256 mismatch')
        require(cfg.get('implementation_version') == 'iceis-final-v4' and cfg.get('processing_optimization_version') == 4, f'{path}: expected profiled final v4')
        require(cfg.get('processing_only') is False, f'{path}: not an LLM run')
        require(cfg.get('linking_mode') == link, f'{path}: linking mode mismatch')
        if link == 'full':
            allowed = ('table', 'exists') if key == (K3_MODEL, 'DAIL-CV') else ('table',)
            require(cfg.get('cv_strategy') in allowed, f'{path}: expected scan strategy in {allowed}')
            match = NAME_RE.fullmatch(path.name)
            if match:
                require(match.group(1).lower().endswith('_' + cfg['cv_strategy']),
                        f'{path}: filename and scan-strategy metadata disagree')
        require(cfg.get('history_few_shots') == 0 and cfg.get('general_few_shots') == (0 if self.name in ('Direct', 'Rules') else 3), f'{path}: unexpected example counts')
        if self.name in FIXED:
            require(cfg.get('fixed_example_set') == self.name[-1], f'{path}: fixed set mismatch')
            require(isinstance(cfg.get('fixed_examples'), list) and len(cfg['fixed_examples']) == 3, f'{path}: missing fixed example metadata')
        raw = read_rows(path)
        self.rows = {}
        for r in raw:
            i = r['index']
            require(type(i) is int and 0 <= i < len(dev) and i not in self.rows, f'{path}: invalid/duplicate index {i}')
            require(all(r[k] == dev[i][k] for k in ('db_id','question')), f'{path}: question mismatch at {i}')
            require(all(r.get(k) == cfg.get(k) for k in ('model_id','generation_mode','ai_provider')), f'{path}: row metadata mismatch at {i}')
            if self.name in FIXED:
                require(r.get('fixed_example_set') == self.name[-1], f'{path}: row fixed set mismatch at {i}')
            require(r.get('status') in ('completed','error') and not r.get('processing_only'), f'{path}: invalid row status at {i}')
            self.rows[i] = r
        require(set(self.rows) == set(range(len(dev))), f'{path}: incomplete run {len(self.rows)}/{len(dev)}')
        ep = path.with_suffix('.evaluation.csv')
        require(ep.is_file(), f'Missing {ep}; run evaluate_spider.py on the main JSONL with --require-full.')
        self.evpath = ep
        self.ev = {}
        with ep.open(encoding='utf-8-sig', newline='') as f:
            for e in csv.DictReader(f):
                i = int(e['index'])
                require(i in self.rows and i not in self.ev, f'{ep}: invalid/duplicate index {i}')
                r = self.rows[i]
                require(all(e[k] == r[k] for k in ('db_id','question')), f'{ep}: question mismatch at {i}')
                require(e['gold_sql'] == dev[i]['query'] and e['predicted_sql'] == (r.get('sql') or ''), f'{ep}: stale gold/prediction at {i}; regenerate evaluation CSV')
                require(e['hardness'] in HARDNESS, f'{ep}: invalid hardness at {i}')
                require(e['status'] in ('correct','wrong_result','execution_error','generation_error'), f'{ep}: gold error or unknown status at {i}; inspect before analysis')
                require(e['correct'] == ('1' if e['status']=='correct' else '0'), f'{ep}: inconsistent correct flag at {i}')
                missing = r['status'] != 'completed' or not (r.get('sql') or '').strip()
                require(missing == (e['status']=='generation_error'), f'{ep}: generation status mismatch at {i}')
                for k in ('total_ms','llm_ms'):
                    v = r.get(k)
                    cv = e[k]
                    require((v is None and cv == '') or (num(v) and cv != '' and math.isclose(v, float(cv), abs_tol=1e-6, rel_tol=0)), f'{ep}: stale timing {k} at {i}')
                self.ev[i] = e
        require(set(self.ev) == set(self.rows), f'{ep}: missing evaluated questions')
        self.ids = sorted(self.rows)
        self.correct = np.array([int(self.ev[i]['correct']) for i in self.ids], dtype=np.int8)
        self.archive = Path(str(path)+'.errors.jsonl')
        self.archived = read_rows(self.archive) if self.archive.is_file() else []
        self.gen_errors = [i for i in self.ids if self.ev[i]['status']=='generation_error']
        self.alltimed = [i for i in self.ids if self.ev[i]['status'] != 'generation_error' and all(num(self.rows[i].get(k)) for k in ('total_ms','llm_ms'))]
        self.timed = [i for i in self.alltimed if i >= skip and self.rows[i]['status']=='completed' and all(num(self.rows[i].get(k)) for k in ('cv_link_ms','prompt_api_ms','tokenize_api_ms'))]
        require(self.timed, f'{path}: no completed timed questions after warm-up')
        require(len(self.alltimed) == len(dev)-len(self.gen_errors), f'{path}: missing timing in successful generations')
        require(len(self.timed) == sum(i >= skip for i in self.alltimed), f'{path}: missing profiling data')
        for i in self.timed:
            r = self.rows[i]
            require(r['total_ms'] >= 0 and r['llm_ms'] >= 0 and r['total_ms'] >= r['llm_ms']-0.002, f'{path}: invalid timing at {i}')

    def tag(self):
        return {'model':self.model, 'configuration':self.name}


def timing(run, ids, warm=True):
    chosen = set(ids)
    rows = [run.rows[i] for i in (run.timed if warm else run.alltimed) if i in chosen]
    total = [r['total_ms'] for r in rows]
    llm = [r['llm_ms'] for r in rows]
    other = [a-b for a,b in zip(total,llm)]
    d = {'timed_n':len(rows)}
    for prefix, vals in [('total',total),('llm',llm),('nonllm',other)]:
        d.update({prefix+'_mean_ms':mean(vals), prefix+'_median_ms':quantile(vals,.5),
                  prefix+'_p90_ms':quantile(vals,.9), prefix+'_p95_ms':quantile(vals,.95),
                  prefix+'_p99_ms':quantile(vals,.99), prefix+'_max_ms':max(vals, default=None)})
    if warm:
        for k in ('schema_ms','cv_link_ms','tokenize_api_ms','prompt_api_ms','validate_api_ms'):
            vals = [0 if k=='validate_api_ms' and not r.get('validation_calls') else r.get(k) for r in rows]
            d[k.removesuffix('_ms')+'_mean_ms'] = mean(v for v in vals if num(v))
        cv = [r['cv_link_ms'] for r in rows]
        d.update(cv_p95_ms=quantile(cv,.95), cv_sum_ms=sum(cv))
        # Nested API metrics are conditional on full server-header coverage.
        for stage in ('tokenize','prompt','validate'):
            measured = [r for r in rows if (r.get(stage+'_calls') or 0)>0 and r.get(stage+'_calls')==r.get(stage+'_server_samples')]
            d[stage+'_server_measured_n'] = len(measured)
            for k in ('server_ms','preprocess_ms','retrieval_ms','embedding_ms'):
                d[stage+'_'+k.removesuffix('_ms')+'_mean_ms'] = mean(r[stage+'_'+k] for r in measured if num(r.get(stage+'_'+k)))
    return d


def outcomes(run, ids):
    counts = Counter(run.ev[i]['status'] for i in ids)
    return dict(n=len(ids), correct=counts['correct'], ex_pct=100*counts['correct']/len(ids),
                wrong_result=counts['wrong_result'], execution_error=counts['execution_error'], generation_error=counts['generation_error'])


def request_stats(run, ids):
    rows = [run.rows[i] for i in ids if run.ev[i]['status']!='generation_error']
    d = {'request_sample_n':len(rows)}
    for k in ('attempts','correction_requests','validation_calls','api_request_attempts','prompt_tokens','completion_tokens','total_tokens','cached_tokens'):
        # Copilot's api_request_attempts=0 is instrumentation absence, not zero HTTP requests.
        vals = [r[k] for r in rows if num(r.get(k)) and not (k=='api_request_attempts' and run.model=='gpt-4o-mini')]
        d.update({k+'_n':len(vals), k+'_mean':mean(vals), k+'_sum':sum(vals) if vals else None})
    known = [r for r in rows if num(r.get('attempts'))]
    d['multi_generation_n'] = sum(r['attempts']>1 for r in known)
    d['multi_generation_pct'] = 100*d['multi_generation_n']/len(known) if known else None
    checked = [r for r in rows if num(r.get('correction_requests'))]
    d['questions_with_correction_n'] = sum(r['correction_requests']>0 for r in checked)
    d['questions_with_correction_pct'] = 100*d['questions_with_correction_n']/len(checked) if checked else None
    d['validation_passed_n'] = sum(r.get('validation_passed') is True for r in rows)
    d['validation_failed_n'] = sum(r.get('validation_passed') is False for r in rows)
    paired = [(r['cached_tokens'],r['prompt_tokens']) for r in rows if num(r.get('cached_tokens')) and num(r.get('prompt_tokens')) and r['prompt_tokens']>0]
    d['cache_fraction_n'] = len(paired)
    d['token_weighted_cache_fraction'] = sum(a for a,b in paired)/sum(b for a,b in paired) if paired else None
    return d


def summary(run):
    all_t = timing(run,run.ids,warm=False)
    warm_t = timing(run,run.ids)
    return {**run.tag(), **outcomes(run,run.ids),
            **{'all_'+k:v for k,v in all_t.items()},
            **warm_t, **request_stats(run,run.ids),
            'warmup_indices_excluded':run.skip,
            'timing_generation_failures_excluded':len(run.gen_errors),
            'archived_error_rows':len(run.archived),
            'linking_mode':run.cfg.get('linking_mode'), 'cv_strategy':run.cfg.get('cv_strategy')}


def exact_mcnemar(gain, loss):
    n = gain+loss
    if not n:
        return 1.0
    return min(1.0, 2*sum(math.comb(n,i) for i in range(min(gain,loss)+1))/(2**n))


def holm(rows, in_key, out_key):
    valid = sorted((r for r in rows if r.get(in_key) is not None), key=lambda r:r[in_key])
    last = 0.0
    for i,r in enumerate(valid):
        last = max(last, min(1., (len(valid)-i)*r[in_key]))
        r[out_key] = last


class Inference:
    def __init__(self, dev, reps, seed):
        self.reps = reps
        self.seed = seed
        self.db = np.array([r['db_id'] for r in dev])

    def ci(self, diff, ids, label):
        # Resample paired observations, never independent model results.
        # Multinomial over unique differences is exact empirical-bootstrap sampling.
        # Independently resample whole database clusters for a sensitivity interval.
        seed = (self.seed + int(hashlib.sha256(label.encode()).hexdigest()[:8],16)) % (2**32)
        rng = np.random.default_rng(seed)
        v, counts = np.unique(diff,return_counts=True)
        samples = rng.multinomial(len(diff),counts/len(diff),size=self.reps) @ v / len(diff)
        lo,hi = np.quantile(samples,[.025,.975])*100
        groups = self.db[np.asarray(ids)]
        dbs = np.unique(groups)
        sums = np.array([diff[groups==d].sum() for d in dbs])
        ns = np.array([(groups==d).sum() for d in dbs])
        clo=chi=None
        if len(dbs)>1:
            w = rng.multinomial(len(dbs),np.full(len(dbs),1/len(dbs)),size=self.reps)
            cluster = (w @ sums)/(w @ ns)
            clo,chi = map(float,np.quantile(cluster,[.025,.975])*100)
        return {'ci95_question_low_pp':float(lo),'ci95_question_high_pp':float(hi),
                'ci95_database_low_pp':clo,'ci95_database_high_pp':chi,'database_clusters':len(dbs)}

    def compare(self, a, b, ids, family, label):
        av,bv = np.asarray(a)[ids],np.asarray(b)[ids]
        diff = bv.astype(float)-av.astype(float)
        row = {'family':family,'comparison':label,'n':len(ids), 'baseline_ex_pct':100*float(av.mean()),
               'candidate_ex_pct':100*float(bv.mean()), 'delta_pp':100*float(diff.mean()),
               **self.ci(diff,ids,label)}
        if np.all(np.isin(av,[0,1])) and np.all(np.isin(bv,[0,1])):
            gain,loss = int(np.sum(diff==1)),int(np.sum(diff==-1))
            row.update(both_correct=int(np.sum((av==1)&(bv==1))), both_incorrect=int(np.sum((av==0)&(bv==0))),
                       improved=gain,regressed=loss,discordant=gain+loss,mcnemar_p=exact_mcnemar(gain,loss))
        return row


def comparisons(runs, inf, n, models=ALL_MODELS):
    rows=[]; fixed_rows=[]
    ids=list(range(n))
    def add(model, a, b, family):
        x,y=runs.get((model,a)),runs.get((model,b))
        if x and y:
            row=inf.compare(x.correct,y.correct,ids,family,f'{model}: {b} vs {a}')
            rows.append({**row,'baseline_model':model,'candidate_model':model,'baseline':a,'candidate':b})
    for model in models:
        for c in FIXED:
            add(model,'Direct',c,'fixed_vs_direct')
        for c in ('DAIL-S','DAIL-N','DAIL-CV','Full-S','Full-N','Full-CV'):
            add(model,'Fixed-A',c,'dynamic_vs_fixed_A')
            add(model,'Direct',c,'advanced_vs_direct')
        add(model,'Direct','Rules','validation')
        for l in ('S','N','CV'):
            add(model,'DAIL-'+l,'Full-'+l,'validation')
        for prefix in ('DAIL','Full'):
            for a,b in [('S','N'),('N','CV'),('S','CV')]:
                add(model,prefix+'-'+a,prefix+'-'+b,'linking')
        if all((model,c) in runs for c in FIXED):
            fixed=np.mean([runs[model,c].correct for c in FIXED],axis=0)
            for c in ('Direct','DAIL-S','DAIL-N','DAIL-CV','Full-S','Full-N','Full-CV'):
                r=runs.get((model,c))
                if r:
                    # Fixed average is not a binary classifier; no McNemar even if accidentally binary.
                    if c=='Direct':
                        x,y=r.correct,fixed; a,b=c,'Fixed-mean'
                    else:
                        x,y=fixed,r.correct; a,b='Fixed-mean',c
                    row=inf.compare(x,y,ids,'fixed_mean',f'{model}: {b} vs {a}')
                    for k in ('both_correct','both_incorrect','improved','regressed','discordant','mcnemar_p'):
                        row.pop(k,None)
                    fixed_rows.append({**row,'model':model,'baseline':a,'candidate':b})
    for j, am in enumerate(models):
        for bm in models[j+1:]:
            for c in CONFIGS:
                a,b=runs.get((am,c)),runs.get((bm,c))
                if a and b:
                    # Preserve original bootstrap labels for the two-model comparison.
                    label = f'{c}: Kimi vs GPT' if (am,bm)==MODELS else f'{bm} {c} vs {am} {c}'
                    rows.append({**inf.compare(a.correct,b.correct,ids,'model',label),
                                 'baseline_model':am,'candidate_model':bm,'baseline':c,'candidate':c})
    for f in set(r['family'] for r in rows):
        holm([r for r in rows if r['family']==f],'mcnemar_p','holm_family_p')
    holm(rows,'mcnemar_p','holm_all_p')
    return rows,fixed_rows


def comparison_scope(rows, include):
    """Recompute Holm within a named scope without changing the balanced rows."""
    selected = [dict(r) for r in rows if include(r)]
    for f in set(r['family'] for r in selected):
        holm([r for r in selected if r['family']==f], 'mcnemar_p', 'holm_family_p')
    holm(selected, 'mcnemar_p', 'holm_all_p')
    return selected


def is_k3_comparison(r):
    return K3_MODEL in (r['baseline_model'], r['candidate_model'])


def fixed_stats(runs):
    out=[]
    for model in ALL_MODELS:
        if not all((model,c) in runs for c in FIXED):
            continue
        rs=[runs[model,c] for c in FIXED]
        for h in ('all',*HARDNESS):
            ids=[i for i in rs[0].ids if h=='all' or rs[0].ev[i]['hardness']==h]
            ex=[100*float(r.correct[ids].mean()) for r in rs]
            direct=runs.get((model,'Direct'))
            d=100*float(direct.correct[ids].mean()) if direct else None
            out.append(dict(model=model,difficulty=h,n_questions=len(ids),sets=len(rs),**{c+'_ex_pct':e for c,e in zip(FIXED,ex)},
                            fixed_mean_ex_pct=mean(ex),fixed_sample_sd_pp=st.stdev(ex),range_pp=max(ex)-min(ex),min_ex_pct=min(ex),max_ex_pct=max(ex),
                            direct_ex_pct=d,mean_gain_pp=mean(ex)-d if d is not None else None,
                            fixed_mean_total_ms=mean(timing(r,ids,False)['total_mean_ms'] for r in rs),
                            fixed_mean_warm_total_ms=mean(timing(r,ids)['total_mean_ms'] for r in rs),
                            fixed_mean_nonllm_ms=mean(timing(r,ids)['nonllm_mean_ms'] for r in rs)))
    return out


# The v4 logger stores stripped first response, BEFORE SELECT completion.
# Use the actual first prompt from the matching timestamped log block, not a guess.
PROMPT_DELIMITER=re.compile(r'^================ LLM PROMPTS ================\s*$',re.M)
PROMPT_BODY=re.compile(r'^Stage: (?:generation|direct), attempt: 1\s*\nModel: [^\n]*\n--- BEGIN PROMPT ---\n(.*?)\n--- END PROMPT ---',re.M|re.S)
SQL_LEADING=re.compile(r'^(?:\s|--[^\r\n]*(?:\r?\n|$)|/\*[\s\S]*?\*/)+')
SQL_START=re.compile(r'^(?:SELECT|WITH|VALUES|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|TRUNCATE|PRAGMA|EXPLAIN|REPLACE)\b',re.I)
SELECT_SUFFIX=re.compile(r'(?:^|\n)\s*SELECT\s*$',re.I)


def first_prompts(path):
    p=path.with_suffix('.prompts.txt')
    if not p.is_file():
        return {}
    result={}
    for block in PROMPT_DELIMITER.split(p.read_text(encoding='utf-8-sig')):
        i=re.search(r'^Index: (\d+)\s*$',block,re.M)
        t=re.search(r'^Started at: ([^\n]+)',block,re.M)
        m=PROMPT_BODY.search(block)
        if i and t and m:
            key=(int(i.group(1)),t.group(1).strip())
            if key in result and result[key]!=m.group(1):
                raise ValueError(f'{p}: conflicting first prompts at {key}')
            result[key]=m.group(1)
    return result


def reconstruct(row,prompts):
    raw=row.get('initial_sql') or ''
    if not raw:
        return None,'initial_missing'
    first=SQL_LEADING.sub('',raw,count=1)
    if SQL_START.match(first):
        return raw,'already_complete'
    p=prompts.get((row['index'],row.get('started_at')))
    if p is not None:
        return ('SELECT '+raw,'select_prefix_restored') if SELECT_SUFFIX.search(p) else (raw,'prompt_no_select_suffix')
    return None,'prompt_missing_for_fragment'


def initial_analysis(runs, args, inf):
    """Evaluate initial versus final in the SAME validation run, not separate runs."""
    source=args.root/'evaluate_spider.py'
    require(source.is_file(),f'Missing {source}')
    require((args.evaluator/'exec_eval.py').is_file(),f'Missing evaluator: {args.evaluator}')
    sys.path.insert(0,str(args.evaluator.resolve()))
    from exec_eval import result_eq
    import random
    random.seed(args.seed)
    spec=importlib.util.spec_from_file_location('local_spider_evaluation',source)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    gold_cache={}; pred_cache={}; out=[]; summaries=[]; initial_tests=[]
    for run in runs.values():
        if run.name!='Rules' and not run.name.startswith('Full-'):
            continue
        print(f'  Initial SQL: {run.model} / {run.name}',flush=True)
        prompts=first_prompts(run.path)
        detail=[]
        for i in run.ids:
            r,e=run.rows[i],run.ev[i]
            initial,normalization=reconstruct(r,prompts)
            init_status='unavailable'; init_correct=None; error=''
            if initial is not None:
                if initial==e['predicted_sql'] and e['status']!='generation_error':
                    init_status=e['status']; init_correct=int(e['correct'])
                else:
                    db=args.db_root/e['db_id']/(e['db_id']+'.sqlite')
                    if i not in gold_cache:
                        try:
                            gold_cache[i]=mod.execute(db,e['gold_sql'],args.timeout)
                        except Exception as exc:
                            raise ValueError(f'Gold SQL evaluation failed at {i}: {exc}') from exc
                    key=(i,initial)
                    if key not in pred_cache:
                        try:
                            actual=mod.execute(db,initial,args.timeout)
                        except Exception as exc:
                            pred_cache[key]=('execution_error',0,str(exc))
                        else:
                            good=int(result_eq(gold_cache[i],actual,'order by' in e['gold_sql'].lower()))
                            pred_cache[key]=('correct' if good else 'wrong_result',good,'')
                    init_status,init_correct,error=pred_cache[key]
            final=int(e['correct'])
            detail.append({**run.tag(),'index':i,'db_id':e['db_id'],'hardness':e['hardness'],
                           'attempts':r.get('attempts'),'correction_requests':r.get('correction_requests'),
                           'validation_passed':r.get('validation_passed'),'normalization':normalization,
                           'initial_status':init_status,'initial_correct':init_correct,'final_status':e['status'],'final_correct':final,
                           'delta':final-init_correct if init_correct is not None else None,
                           'initial_sql':initial,'final_sql':e['predicted_sql'],'initial_error':error})
        out.extend(detail)
        for label,selected in [('all',detail),('correction_requested',[d for d in detail if (d['correction_requests'] or 0)>0]),
                               ('no_correction_requested',[d for d in detail if d['correction_requests']==0])]:
            matched=[d for d in selected if d['initial_correct'] is not None]
            gain=sum(d['delta']==1 for d in matched); loss=sum(d['delta']==-1 for d in matched)
            summaries.append({**run.tag(),'subset':label,'n':len(selected),'matched_n':len(matched),'unavailable_initial_n':len(selected)-len(matched),
                              'initial_ex_pct':100*mean(d['initial_correct'] for d in matched) if matched else None,
                              'final_ex_pct':100*mean(d['final_correct'] for d in matched) if matched else None,
                              'initial_execution_errors':sum(d['initial_status']=='execution_error' for d in matched),
                              'final_execution_errors':sum(d['final_status']=='execution_error' for d in matched),
                              'improved':gain,'regressed':loss,'net_correct':gain-loss,
                              'initial_error_to_executable':sum(d['initial_status']=='execution_error' and d['final_status'] in ('correct','wrong_result') for d in matched),
                              'initial_correct_to_wrong_or_error':loss,
                              'correction_requests_total':sum(d['correction_requests'] or 0 for d in selected),
                              'extra_generation_attempts_total':sum(max(0,(d['attempts'] or 0)-1) for d in selected),
                              'net_correct_per_extra_attempt':(gain-loss)/sum(max(0,(d['attempts'] or 0)-1) for d in matched) if any((d['attempts'] or 0)>1 for d in matched) else None,
                              'corrected_questions_with_final_correct_pct':100*mean(d['final_correct'] for d in matched) if label=='correction_requested' and matched else None})
            if label=='all' and matched:
                idx=[d['index'] for d in matched]
                before=np.zeros(len(run.ids),dtype=np.int8)
                before[idx]=[d['initial_correct'] for d in matched]
                initial_tests.append({**run.tag(),**inf.compare(before,run.correct,idx,'within_run_validation',f'{run.model}: {run.name} final vs initial')})
    holm(initial_tests,'mcnemar_p','holm_all_p')
    return out,summaries,initial_tests


def pareto(summaries):
    out=[]
    for s in summaries:
        for metric in ('all_total_mean_ms','all_total_median_ms','total_p95_ms','nonllm_mean_ms'):
            candidates=[t for t in summaries if t['model']==s['model'] and t[metric]<=s[metric] and t['ex_pct']>=s['ex_pct'] and (t[metric]<s[metric] or t['ex_pct']>s['ex_pct'])]
            out.append(dict(model=s['model'],configuration=s['configuration'],latency_metric=metric,latency_ms=s[metric],ex_pct=s['ex_pct'],on_frontier=not candidates,dominated_by=';'.join(t['configuration'] for t in candidates)))
    return out


def processing_summary(root,skip):
    out=[]; perdb=[]
    for p in sorted((root/'result_processing').glob('*final_v4*processing*.jsonl')):
        if p.name.endswith('.errors.jsonl'):
            continue
        rows=read_rows(p)
        ids=[r['index'] for r in rows]
        require(len(ids)==len(set(ids)),f'{p}: duplicate processing indices')
        ok=[r for r in rows if r['index']>=skip and r.get('status')=='completed' and r.get('processing_only') and num(r.get('total_ms')) and num(r.get('cv_link_ms')) and r.get('llm_ms')==0]
        if not ok:
            continue
        side=Path(str(p)+'.config.json'); cfg=read_json(side) if side.exists() else {}
        tag={'file':str(p),'linking_mode':cfg.get('linking_mode'),'cv_strategy':cfg.get('cv_strategy'),'rows':len(rows),'timed_n':len(ok)}
        def stats_for(group):
            cv=[r['cv_link_ms'] for r in group]; total=[r['total_ms'] for r in group]
            return dict(n=len(group),cv_mean_ms=mean(cv),cv_median_ms=quantile(cv,.5),cv_p95_ms=quantile(cv,.95),cv_sum_ms=sum(cv),total_mean_ms=mean(total),total_p95_ms=quantile(total,.95))
        out.append({**tag,**stats_for(ok)})
        for db in sorted({r['db_id'] for r in ok}):
            perdb.append({**tag,'db_id':db,**stats_for([r for r in ok if r['db_id']==db])})
    return out,perdb


def paper_tables(summaries):
    """Wide paper table and descriptive linking averages over matched configurations."""
    lookup={(r['model'],r['configuration']):r for r in summaries}
    wide=[]
    for c in CONFIGS:
        row={'configuration':c}
        for m in ALL_MODELS:
            r=lookup.get((m,c))
            if r is None:
                continue
            row.update({m+'_correct':r['correct'], m+'_n':r['n'], m+'_ex_pct':r['ex_pct'],
                        m+'_warm_mean_s':r['total_mean_ms']/1000,
                        m+'_warm_median_s':r['total_median_ms']/1000,
                        m+'_warm_p95_s':r['total_p95_ms']/1000,
                        m+'_warm_nonllm_ms':r['nonllm_mean_ms'], m+'_timed_n':r['timed_n'],
                        m+'_execution_error':r['execution_error'], m+'_generation_error':r['generation_error'],
                        m+'_cv_strategy':r['cv_strategy']})
        if len(row)>1:
            wide.append(row)
    # Use only model/pipeline pairs with all three linking modes present.
    pairs=[(m,p) for m in ALL_MODELS for p in ('DAIL','Full')
           if all((m,p+'-'+l) in lookup for l in ('S','N','CV'))]
    links=[]
    for l in ('S','N','CV'):
        rs=[lookup[m,p+'-'+l] for m,p in pairs]
        if not rs:
            continue
        n=sum(r['n'] for r in rs); correct=sum(r['correct'] for r in rs)
        links.append({'linking_strategy':l,'configurations':len(rs),'question_evaluations':n,
                      'correct':correct,'pooled_ex_pct':100*correct/n,
                      'mean_run_ex_pct':mean(r['ex_pct'] for r in rs),
                      'mean_run_nonllm_ms':mean(r['nonllm_mean_ms'] for r in rs),
                      'mean_run_cv_link_ms':mean(r['cv_link_mean_ms'] for r in rs),
                      'mean_run_warm_total_ms':mean(r['total_mean_ms'] for r in rs),
                      'scan_strategies':';'.join(f'{k}:{v}' for k,v in sorted(Counter(r['cv_strategy'] or 'none' for r in rs).items())),
                      'matched_model_pipeline_pairs':';'.join(m+':'+p for m,p in pairs)})
    return wide,links


def fmt(x,dec=2):
    return 'NA' if x is None else f'{x:.{dec}f}'


def write_report(path,summaries,paired,fixed,validation,warnings,args,validation_tests=(),links=()):
    lines=['# Final v4 Spider experiments','',f'{len(summaries)} runs; {sum(r["n"] for r in summaries):,} recorded question evaluations.',
           '', 'Accuracy counts generation failures as incorrect; no gold failures permitted. All latency columns below use successful generations excluding the first '+str(args.skip)+' original question indices (as in summarize_profile.py). All-successful-generation timing, including warm-up, remains available in run_summary.csv under all_* fields. SQL execution errors are included in timing if SQL was generated. No query-result execution time is included in response time.',
           '', '| Model | Configuration | Correct / N | EX (%) | Mean (s) | Median (s) | Non-LLM (ms) | Warm p95 (s) | Exec errors | Gen errors | CV scan |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|']
    for r in summaries:
        lines.append(f'| {r["model"]} | {r["configuration"]} | {r["correct"]}/{r["n"]} | {r["ex_pct"]:.2f} | {r["total_mean_ms"]/1000:.3f} | {r["total_median_ms"]/1000:.3f} | {r["nonllm_mean_ms"]:.3f} | {r["total_p95_ms"]/1000:.3f} | {r["execution_error"]} | {r["generation_error"]} | {r["cv_strategy"] or "--"} |')
    lines+=['','## Fixed-example sensitivity','', '| Model | Mean EX (%) | SD (pp) | Range (pp) | Gain vs Direct (pp) |','|---|---:|---:|---:|---:|']
    for r in fixed:
        if r['difficulty']=='all':
            lines.append(f'| {r["model"]} | {fmt(r["fixed_mean_ex_pct"])} | {fmt(r["fixed_sample_sd_pp"])} | {fmt(r["range_pp"])} | {fmt(r["mean_gain_pp"])} |')
    if links:
        lines+=['','## Linking strategy summary (matched model/pipeline pairs)','',
                'Descriptive averages across runs, not independent benchmark samples or an equivalence test. CV timings include the recorded scan-strategy mix; use processing-only experiments to compare scan strategies under controlled conditions.','',
                '| Linking | Runs | Correct / evaluations | EX (%) | Mean non-LLM (ms) | Scan strategies |','|---|---:|---:|---:|---:|---|']
        for r in links:
            lines.append(f'| {r["linking_strategy"]} | {r["configurations"]} | {r["correct"]}/{r["question_evaluations"]} | {r["pooled_ex_pct"]:.2f} | {r["mean_run_nonllm_ms"]:.3f} | {r["scan_strategies"]} |')
    lines+=['','## Paired comparisons','',f'Exact two-sided McNemar tests use matched binary execution outcomes on the same indices. Holm adjustment is reported within each named family and across the {len(paired)} available cross-run comparisons in the balanced design. The original two-model and K3-only scopes are also exported separately; their Holm-adjusted values are not interchangeable with the balanced correction. The intervals are unadjusted percentile intervals from {args.bootstrap:,} paired bootstrap replicates (seed {args.seed}); database-cluster bootstrap resamples whole databases, including all their questions, and uses the resulting question-weighted accuracy difference. The latter is a sensitivity analysis with only 20 clusters. These intervals and tests do not measure repeated-generation variability. Fixed-mean comparisons condition on the four chosen example sets and have bootstrap intervals but no McNemar test. Failure to reject is not equivalence. GPT-versus-Kimi comparisons also differ in provider.','',
            '| Comparison (candidate vs baseline) | Gain (pp) | Improved / regressed | McNemar p | Holm all p | DB-cluster 95% CI (pp) |','|---|---:|---:|---:|---:|---:|']
    for r in paired:
        if r['family'] in ('validation','linking','model') and r['baseline'] not in ('Fixed-B','Fixed-C','Fixed-D'):
            lines.append(f'| {r["comparison"]} | {r["delta_pp"]:+.2f} | {r["improved"]}/{r["regressed"]} | {r["mcnemar_p"]:.4g} | {r["holm_all_p"]:.4g} | [{fmt(r["ci95_database_low_pp"])}, {fmt(r["ci95_database_high_pp"])}] |')
    lines+=['','## Latency and request usage','',
            '| Model | Config | EX (%) | Warm mean (s) | Warm median (s) | Warm p95 (s) | Warm p99 (s) | Non-LLM (ms) | LLM attempts/query | Total tokens/query (observed N) |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in summaries:
        lines.append(f'| {r["model"]} | {r["configuration"]} | {r["ex_pct"]:.2f} | {r["total_mean_ms"]/1000:.3f} | {r["total_median_ms"]/1000:.3f} | {r["total_p95_ms"]/1000:.3f} | {r["total_p99_ms"]/1000:.3f} | {r["nonllm_mean_ms"]:.3f} | {fmt(r["attempts_mean"],3)} | {fmt(r["total_tokens_mean"],1)} ({r["total_tokens_n"]}) |')
    lines+=['','## Validation within the same run' ,'', 'These results compare normalized initial SQL against final SQL in the actual validation run, not independently generated queries from another run. Missing initial responses/prompts are explicitly excluded from matched estimates. The normalization uses the logged first prompt (matched by question index and start time) and the extension’s SELECT completion rule. The original evaluator is used without SQL modifications beyond reproducing that rule. Changed SQL without a correction request can reflect deterministic validation/normalization, not an extra LLM call.','',
            '| Model | Configuration | Subset | Matched / N | Improved | Regressed | Net correct |','|---|---|---|---:|---:|---:|---:|']
    for r in validation:
        if r['subset']!='no_correction_requested':
            lines.append(f'| {r["model"]} | {r["configuration"]} | {r["subset"]} | {r["matched_n"]}/{r["n"]} | {r["improved"]} | {r["regressed"]} | {r["net_correct"]} |')
    if validation_tests:
        lines+=['','Within-run McNemar tests: Holm correction across all available validation runs (12 for the complete design). Separate original two-model and K3-only correction scopes are exported for comparison.','',
                '| Model | Configuration | Gain (pp) | McNemar p | Holm p (within scope) |','|---|---|---:|---:|---:|']
        for r in validation_tests:
            lines.append(f'| {r["model"]} | {r["configuration"]} | {r["delta_pp"]:+.2f} | {r["mcnemar_p"]:.4g} | {r["holm_all_p"]:.4g} |')
    if args.skip_initial: lines+=['','Initial SQL execution skipped by request.']
    lines+=['','## Timing and interpretation','', 'LLM attempts are logical generation attempts; HTTP attempts are only instrumented for Kimi. Token means and cache fractions use observed values only; missing values are not zero. Token totals may be incomplete if individual responses omit usage. Latency blocks are chronological and index gaps / time gaps may reflect interrupted runs. Observed latency and Pareto frontiers are descriptive, not causal; provider latency and query difficulty/order can vary. CV search timing is separate from generated-SQL execution. Database-cluster CIs do not establish generalizability to enterprise databases.','', '## Warnings and review items','']
    lines += ['- '+w for w in warnings] or ['- None.']
    lines+=['','See CSV outputs for detailed counts, profiling, p90/p95/p99, per-database results, request/token coverage, and initial/final SQL.']
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')


def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--root',type=Path,default=Path('.'),help='dail-sql-api-server root')
    ap.add_argument('--out',type=Path,default=Path('analysis_final_v4_all36'))
    ap.add_argument('--manifest',type=Path,help='Optional CSV: model,configuration,jsonl (paths relative to root); resolves multiple versions explicitly')
    ap.add_argument('--dev',type=Path,default=Path('dataset/spider/dev.json'))
    ap.add_argument('--db-root',type=Path,default=Path('dataset/spider/database'))
    ap.add_argument('--evaluator',type=Path,default=Path('third_party/test-suite-sql-eval'))
    ap.add_argument('--expected-n',type=int,default=1034)
    ap.add_argument('--skip',type=int,default=5)
    ap.add_argument('--bootstrap',type=int,default=10000)
    ap.add_argument('--seed',type=int,default=20261207)
    ap.add_argument('--timeout',type=float,default=30)
    ap.add_argument('--skip-initial',action='store_true',help='Skip executing initial SQL; other analyses still run')
    ap.add_argument('--primary-only',action='store_true',help='Analyze only the original 24 configurations; ignore K3')
    ap.add_argument('--allow-missing',action='store_true',help='Allow missing configurations, but never incomplete individual runs')
    ap.add_argument('--allow-rate-limit',action='store_true',help='Allow remaining rate-limit errors (not recommended for publication)')
    args=ap.parse_args(); args.root=args.root.resolve()
    for k in ('out','dev','db_root','evaluator','manifest'):
        p=getattr(args,k)
        if p is not None and not p.is_absolute(): setattr(args,k,args.root/p)
    require(0<=args.skip<args.expected_n and args.bootstrap>=100 and args.timeout>0 and args.seed>=0, 'Invalid skip/bootstrap/timeout/seed')
    dev=read_json(args.dev); digest=hash_file(args.dev)
    require(len(dev)==args.expected_n,f'Expected {args.expected_n} dev questions, found {len(dev)}')
    selected_models={m:cs for m,cs in MODEL_CONFIGS.items() if not (args.primary_only and m==K3_MODEL)}
    paths=discover(args.root,args.manifest,args.primary_only)
    expected={(m,c) for m,cs in selected_models.items() for c in cs}
    require(set(paths)<=expected,'Unknown model/configuration in manifest')
    missing=expected-set(paths)
    require(paths and (not missing or args.allow_missing),f'Missing final runs: {sorted(missing)}')
    args.out.mkdir(parents=True,exist_ok=True)
    runs={}; warnings=[]; gen=[]; archive=[]; manifest=[]
    if missing: warnings.append(f'Missing configurations: {sorted(missing)}')
    for model,configs in selected_models.items():
        for c in configs:
            key=(model,c)
            if key not in paths: continue
            run=Run(key,paths[key],dev,digest,args.skip); runs[key]=run
            print(f'Loaded {model:13} {c:9} {len(run.rows)}/{len(dev)} EX={100*run.correct.mean():.2f}% gen_errors={len(run.gen_errors)}',flush=True)
            for i in run.gen_errors:
                msg=run.rows[i].get('error') or run.ev[i]['error'] or ''
                gen.append({**run.tag(),'index':i,'db_id':run.rows[i]['db_id'],'classification':classify_error(msg),'error':msg})
                warnings.append(f'{model} {c}: generation error at index {i}: {msg}')
            for r in run.archived:
                msg=r.get('error') or ''
                archive.append({**run.tag(),'index':r.get('index'),'started_at':r.get('started_at'),'finished_at':r.get('finished_at'),'classification':classify_error(msg),'error':msg})
            if run.archived: warnings.append(f'{model} {c}: {len(run.archived)} archived errors; main results retained; latency can span sessions.')
            if run.cfg.get('cv_strategy')=='exists':
                warnings.append(f'{model} {c}: EXISTS scanning rather than Table. The prior processing-only experiment established equivalent prompts; latency is not a controlled cross-model scan comparison. Verify matching implementation metadata.')
            manifest.append({**run.tag(),'jsonl':str(run.path),'jsonl_sha256':hash_file(run.path),'evaluation_sha256':hash_file(run.evpath),'dataset_sha256':digest,
                             'config_sha256':hash_file(Path(str(run.path)+'.config.json')),'implementation_version':run.cfg.get('implementation_version'),
                             'linking_mode':run.cfg.get('linking_mode'),'cv_strategy':run.cfg.get('cv_strategy'),
                             'extension_build':json.dumps(run.cfg.get('extension_build'),sort_keys=True),'backend_build':json.dumps(run.cfg.get('backend_build'),sort_keys=True),
                             'actual_models':';'.join(sorted({str(r.get('actual_model_id') or '') for r in run.rows.values()})),
                             'kimi_base_url':run.cfg.get('kimi_base_url'),'kimi_thinking':run.cfg.get('kimi_thinking'),
                             'kimi_reasoning_effort':run.cfg.get('kimi_reasoning_effort'),
                             'kimi_request_options':json.dumps(run.cfg.get('kimi_request_options'),sort_keys=True),
                             'kimi_timeout_ms':run.cfg.get('kimi_timeout_ms'),'kimi_http_retries':run.cfg.get('kimi_http_retries'),
                             'first_start':min((r.get('started_at') or '' for r in run.rows.values()),default=''),
                             'last_finish':max((r.get('finished_at') or '' for r in run.rows.values()),default='')})
    write_csv(args.out/'manifest.csv',manifest); write_csv(args.out/'generation_errors.csv',gen); write_csv(args.out/'archived_errors.csv',archive)
    require(args.allow_rate_limit or not any(r['classification']=='rate_limit_or_quota' for r in gen),'Unresolved rate-limit failures in main logs. See generation_errors.csv; resume before publication.')
    builds={json.dumps(r.cfg.get('extension_build'),sort_keys=True) for r in runs.values()}
    if len(builds)>1: warnings.append(f'{len(builds)} extension build identities across runs (see manifest.csv); confirm that only intended changes occurred (e.g., fixed-set UI or model configuration), with no changes to the evaluated algorithms.')
    backend_builds={json.dumps(r.cfg.get('backend_build'),sort_keys=True) for r in runs.values() if r.cfg.get('backend_build') is not None}
    if len(backend_builds)>1: warnings.append(f'{len(backend_builds)} backend build identities across runs; verify implementation consistency.')
    for m in ('kimi-k2.6',K3_MODEL):
        selected=[r for r in runs.values() if r.model==m]
        if not selected: continue
        setting='kimi_reasoning_effort' if m==K3_MODEL else 'kimi_thinking'
        vals={str(r.cfg.get(setting)) for r in selected}
        warnings.append(f'{m}: logged {setting} = {", ".join(sorted(vals))}; compare model latency with inference settings in mind (see manifest.csv).')
        if len(vals)>1 or 'None' in vals or 'default' in vals:
            warnings.append(f'{m}: {setting} is mixed, missing or provider-default; verify inference settings before interpreting latency.')
        fields=('kimi_base_url','kimi_request_options','kimi_timeout_ms','kimi_http_retries')
        for field in fields:
            if len({json.dumps(r.cfg.get(field),sort_keys=True) for r in selected})>1:
                warnings.append(f'{m}: {field} differs between runs; see manifest.csv.')
    base=next(iter(runs.values()))
    for r in runs.values():
        require(all(r.ev[i]['hardness']==base.ev[i]['hardness'] for i in r.ids),f'{r.path}: inconsistent difficulty labels')
    for c in FIXED:
        available=[runs[m,c] for m in selected_models if (m,c) in runs]
        if available:
            require(all(r.cfg['fixed_examples']==available[0].cfg['fixed_examples'] for r in available),f'{c}: example metadata differs across models')
    summaries=[summary(r) for r in runs.values()]
    write_csv(args.out/'run_summary.csv',summaries)
    paper,links=paper_tables(summaries)
    write_csv(args.out/'paper_summary.csv',paper)
    write_csv(args.out/'linking_summary.csv',links)
    difficulty=[]; db_rows=[]; blocks=[]; gaps=[]; request_groups=[]
    for r in runs.values():
        for h in HARDNESS:
            ids=[i for i in r.ids if r.ev[i]['hardness']==h]
            if ids: difficulty.append({**r.tag(),'difficulty':h,**outcomes(r,ids),**timing(r,ids),**{'all_'+k:v for k,v in timing(r,ids,False).items()}})
        for db in sorted({x['db_id'] for x in r.rows.values()}):
            ids=[i for i in r.ids if r.rows[i]['db_id']==db]
            db_rows.append({**r.tag(),'db_id':db,**outcomes(r,ids),**timing(r,ids)})
        chronological=sorted(r.alltimed,key=lambda i:r.rows[i].get('started_at') or '')
        for start in range(0,len(chronological),100):
            ids=chronological[start:start+100]
            blocks.append({**r.tag(),'block':start//100+1,'first_start':r.rows[ids[0]].get('started_at'),'last_finish':r.rows[ids[-1]].get('finished_at'),**outcomes(r,ids),**timing(r,ids,False),**request_stats(r,ids)})
        for a,b in zip(chronological,chronological[1:]):
            end=stamp(r.rows[a].get('finished_at')); start=stamp(r.rows[b].get('started_at'))
            if end and start:
                delta=(start-end).total_seconds()
                if delta>=60: gaps.append({**r.tag(),'previous_index':a,'next_index':b,'gap_s':delta,'next_start':r.rows[b].get('started_at')})
        for label,ids in [('single_attempt',[i for i in r.alltimed if r.rows[i].get('attempts')==1]),('multiple_attempts',[i for i in r.alltimed if (r.rows[i].get('attempts') or 0)>1])]:
            if ids: request_groups.append({**r.tag(),'subset':label,**outcomes(r,ids),**timing(r,ids,False),**request_stats(r,ids)})
    for name,data in [('by_difficulty',difficulty),('by_database',db_rows),('chronological_blocks',blocks),('session_gaps',gaps),('request_groups',request_groups),('pareto',pareto(summaries))]: write_csv(args.out/(name+'.csv'),data)
    inf=Inference(dev,args.bootstrap,args.seed)
    print('Computing paired tests and bootstrap intervals...',flush=True)
    paired,fixed_comparisons=comparisons(runs,inf,len(dev)); fixed=fixed_stats(runs)
    write_csv(args.out/'paired_tests.csv',paired); write_csv(args.out/'fixed_mean_comparisons.csv',fixed_comparisons); write_csv(args.out/'fixed_sensitivity.csv',fixed)
    primary_paired=comparison_scope(paired,lambda r:not is_k3_comparison(r))
    k3_paired=comparison_scope(paired,is_k3_comparison)
    write_csv(args.out/'primary_paired_tests.csv',primary_paired)
    write_csv(args.out/'k3_paired_tests.csv',k3_paired)
    write_csv(args.out/'three_model_summary.csv',summaries)
    # Separate sensitivity scopes, using only tests affected by failures.
    for pairs,filename in [(paired,'generation_failure_sensitivity.csv'),(primary_paired,'primary_generation_failure_sensitivity.csv'),(k3_paired,'k3_generation_failure_sensitivity.csv')]:
        sensitive=[]
        for p in pairs:
            a=runs[p['baseline_model'],p['baseline']]; b=runs[p['candidate_model'],p['candidate']]
            bad=set(a.gen_errors)|set(b.gen_errors)
            if not bad: continue
            ids=[i for i in a.ids if i not in bad]
            if ids:
                sensitive.append({**inf.compare(a.correct,b.correct,ids,p['family'],p['comparison']+' [exclude generation failures]'),'excluded_n':len(bad)})
        holm(sensitive,'mcnemar_p','holm_sensitivity_p'); write_csv(args.out/filename,sensitive)
    proc,proc_db=processing_summary(args.root,args.skip)
    write_csv(args.out/'processing_only_summary.csv',proc); write_csv(args.out/'processing_only_by_database.csv',proc_db)
    validation=[]; tests=[]
    if not args.skip_initial:
        print('Evaluating initial SQL locally (read-only SQLite; no LLM calls)...',flush=True)
        detail,validation,tests=initial_analysis(runs,args,inf)
        write_csv(args.out/'validation_questions.csv',detail); write_csv(args.out/'validation_summary.csv',validation)
        write_csv(args.out/'validation_paired_tests.csv',tests)
        for label,scope in [('primary',[dict(r) for r in tests if r['model'] in MODELS]),('k3',[dict(r) for r in tests if r['model']==K3_MODEL])]:
            holm(scope,'mcnemar_p','holm_all_p')
            write_csv(args.out/(label+'_validation_paired_tests.csv'),scope)
        for r in validation:
            if r['subset']=='all' and r['unavailable_initial_n']:
                warnings.append(f'{r["model"]} {r["configuration"]}: {r["unavailable_initial_n"]} initial SQL responses unavailable or missing matching prompt; excluded from within-run paired analysis.')
    else:
        warnings.append('Initial SQL analysis skipped; any older validation CSVs in this output directory are not updated.')
    write_report(args.out/'report.md',summaries,paired,fixed,validation,warnings,args,tests,links)
    print('\nModel          Config        EX%   Mean(s)  NonLLM(ms)  p95(s)  ExecErr GenErr')
    for r in summaries:
        print(f'{r["model"]:14} {r["configuration"]:10} {r["ex_pct"]:7.2f} {r["total_mean_ms"]/1000:9.3f} {r["nonllm_mean_ms"]:10.3f} {r["total_p95_ms"]/1000:7.3f} {r["execution_error"]:8} {r["generation_error"]:6}')
    print(f'\nResults: {args.out}\nRead report.md first. {len(warnings)} review item(s).')


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,KeyError,ImportError) as exc:
        sys.exit(f'Analysis stopped: {exc}')
