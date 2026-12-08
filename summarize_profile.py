"""Summarize instrumented Spider JSONL timing records (Python standard library only)."""
import argparse
import json
import statistics
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('jsonl', type=Path)
parser.add_argument('--skip', type=int, default=5, help='Exclude first N question indices as warm-up (default 5)')
args = parser.parse_args()
if args.skip < 0:
    parser.error('--skip must be nonnegative')
rows = [json.loads(line) for line in args.jsonl.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
if not rows or not all('tokenize_api_ms' in r for r in rows):
    parser.error('Expected JSONL from the profiling patch.')
if len({r['index'] for r in rows}) != len(rows):
    parser.error('Duplicate question indices.')
selected = [r for r in rows if r['index'] >= args.skip]
valid = [r for r in selected if r['status'] == 'completed' and all(r.get(k) is not None for k in ('tokenize_api_ms','prompt_api_ms','cv_link_ms'))]
if not valid:
    parser.error('No completed profiled questions after warm-up.')
stages = ('tokenize', 'prompt', 'validate')
def val(r, key):
    return float(r.get(key) or 0)
def avg(fn, sample=valid):
    return statistics.mean(fn(r) for r in sample)
def report(label, fn, sample=valid):
    print(f'{label:<42} {avg(fn, sample):>10.3f} {len(sample):>7}')
print(f'File: {args.jsonl}')
print(f'Mode: {valid[0]["generation_mode"]}; model: {valid[0]["model_id"]}')
print(f'Rows: {len(rows)}; warm-up excluded: {len(rows)-len(selected)}; incomplete/failed excluded: {len(selected)-len(valid)}; analyzed: {len(valid)}')
print(f'Databases: {", ".join(sorted({r["db_id"] for r in valid}))}')
print(f'{"Component":<42} {"Mean ms":>10} {"N":>7}')
report('Total response time', lambda r: val(r,'total_ms'))
report('LLM invocation', lambda r: val(r,'llm_ms'))
report('Non-LLM total', lambda r: val(r,'total_ms')-val(r,'llm_ms'))
print('\nNon-LLM decomposition (non-overlapping):')
report('Schema extraction', lambda r: val(r,'schema_ms'))
report('Local cell-value linking', lambda r: val(r,'cv_link_ms'))
for stage in stages:
    report(stage+' API round trip', lambda r,s=stage: val(r,s+'_api_ms'))
report('Remaining client-side processing', lambda r: val(r,'total_ms')-val(r,'llm_ms')-val(r,'schema_ms')-val(r,'cv_link_ms')-sum(val(r,s+'_api_ms') for s in stages))
print('\nNested server decomposition (do not add to client totals):')
for stage in stages:
    called=[r for r in valid if val(r,stage+'_calls')>0]
    if not called:
        continue
    measured=[r for r in called if val(r,stage+'_calls') == val(r,stage+'_server_samples')]
    print(f'\n{stage}: server headers for all calls in {len(measured)}/{len(called)} questions')
    if not measured:
        continue
    report('  API round trip', lambda r,s=stage: val(r,s+'_api_ms'), measured)
    report('  Server elapsed time', lambda r,s=stage: val(r,s+'_server_ms'), measured)
    report('  Round trip minus server (residual)', lambda r,s=stage: val(r,s+'_api_ms')-val(r,s+'_server_ms'), measured)
    for k in ('preprocess_ms','prompt_build_ms','retrieval_ms','embedding_ms'):
        if any(r.get(stage+'_'+k) is not None for r in measured):
            report('    '+k+' (nested)', lambda r,s=stage,k=k: val(r,s+'_'+k), measured)
    if any(r.get(stage+'_retrieval_ms') is not None for r in measured):
        report('    Retrieval excluding embedding',lambda r,s=stage: val(r,s+'_retrieval_ms')-val(r,s+'_embedding_ms'),measured)
