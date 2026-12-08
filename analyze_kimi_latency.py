"""Read existing Kimi Spider JSONL logs; no API calls or changes to data."""
import argparse
import json
import statistics as st
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('root', type=Path, help='Kimi results directory or a single JSONL file')
args = p.parse_args()
paths = [args.root] if args.root.is_file() else sorted(args.root.rglob('spider_timing*.jsonl'))

def nums(rows, key):
    return [r[key] for r in rows if isinstance(r.get(key), (int, float)) and not isinstance(r[key], bool)]

def mean(rows, key):
    values = nums(rows, key)
    return f'{st.mean(values):.2f} (n={len(values)})' if values else 'not recorded'

def ratio(rows, numerator, denominator):
    pairs = [(r[numerator], r[denominator]) for r in rows
             if isinstance(r.get(numerator), (int, float)) and isinstance(r.get(denominator), (int, float)) and r[denominator] > 0]
    return f'{sum(a for a,b in pairs)/sum(b for a,b in pairs):.4f} (n={len(pairs)})' if pairs else 'not recorded'

runs = []
for path in paths:
    try:
        with path.open(encoding='utf-8-sig') as f:
            rows = [json.loads(line) for line in f if line.strip()]
    except (ValueError, OSError) as exc:
        print(f'Skipping {path}: {exc}')
        continue
    if not rows or not all(r.get('ai_provider') == 'kimi' or str(r.get('model_id','')).startswith('kimi-') for r in rows):
        continue
    start = min((r.get('started_at','') for r in rows), default='')
    runs.append((start, path, rows))

for start, path, rows in sorted(runs):
    end = max(r.get('finished_at','') for r in rows)
    ok = [r for r in rows if r.get('status') == 'completed']
    one = [r for r in ok if r.get('attempts') == 1 and r.get('api_request_attempts') == 1]
    multi = [r for r in ok if r.get('attempts',0) > 1]
    print('\n' + str(path))
    print(f"Mode={rows[0].get('generation_mode')}  Rows={len(rows)}  Unique indices={len({r.get('index') for r in rows})}  Completed={len(ok)}")
    print(f'UTC start={start}  end={end}')
    print('Actual models:', sorted({str(r.get('actual_model_id') or r.get('model_id')) for r in ok}))
    for k in ['llm_ms','total_ms','attempts','api_request_attempts','correction_requests','prompt_tokens','completion_tokens','cached_tokens']:
        print(f'  mean {k:24} {mean(ok,k)}')
    print('  token-weighted cache fraction:', ratio(ok,'cached_tokens','prompt_tokens'))
    print('  LLM ms / completion token (includes all request overhead):', ratio(ok,'llm_ms','completion_tokens'))
    print('  single-request questions:',len(one),'mean LLM ms:',mean(one,'llm_ms'),'mean completion tokens:',mean(one,'completion_tokens'))
    print('  multiple-generation questions:',len(multi),'mean LLM ms:',mean(multi,'llm_ms'))
    print('  Mean LLM ms by chronological block (100 completed questions):')
    chronological = sorted(ok,key=lambda r: r.get('started_at',''))
    for i in range(0,len(chronological),100):
        block=chronological[i:i+100]
        print(f'    {i+1:4}-{i+len(block):4}: {mean(block,"llm_ms")} | completion tokens {mean(block,"completion_tokens")} | cache fraction {ratio(block,"cached_tokens","prompt_tokens")}')
if not runs:
    print('No Kimi timing JSONL files found. Check the supplied path.')
