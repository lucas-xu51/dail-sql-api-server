"""Single-database Spider EX for NL2SQL extension JSONL logs.
Uses result_eq and Spider hardness from taoyds/test-suite-sql-eval.
Does not modify predictions, substitute gold values, or remove DISTINCT.
"""
import argparse
import csv
import hashlib
import json
import random
import re
import sqlite3
import statistics
import sys
import time
from collections import Counter
from pathlib import Path


def execute(db, sql, timeout):
    if not db.is_file():
        raise FileNotFoundError(db)
    with_sql = sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True)
    with_sql.text_factory = lambda b: b.decode('utf-8', errors='ignore')
    try:
        with_sql.execute('PRAGMA query_only=ON')
        # Disallow ATTACH, PRAGMA and other non-query operations in predictions.
        allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
        if hasattr(sqlite3, 'SQLITE_RECURSIVE'):
            allowed.add(sqlite3.SQLITE_RECURSIVE)
        with_sql.set_authorizer(lambda action, *args: sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY)
        deadline = time.monotonic() + timeout
        with_sql.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
        cursor = with_sql.execute(sql)
        if cursor.description is None:
            raise ValueError('SQL did not return a result set')
        return cursor.fetchall()
    finally:
        with_sql.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('results', type=Path, nargs='+', help='Extension JSONL files')
    ap.add_argument('--dev', type=Path, default=Path('dataset/spider/dev.json'))
    ap.add_argument('--db', type=Path, default=Path('dataset/spider/database'))
    ap.add_argument('--evaluator', type=Path, default=Path('third_party/test-suite-sql-eval'))
    ap.add_argument('--timeout', type=float, default=30)
    ap.add_argument('--require-full', action='store_true', help='Reject incomplete runs')
    args = ap.parse_args()
    if args.timeout <= 0:
        ap.error('--timeout must be positive')
    if not (args.evaluator / 'exec_eval.py').is_file():
        ap.error('Clone taoyds/test-suite-sql-eval into --evaluator first')
    sys.path.insert(0, str(args.evaluator.resolve()))
    from exec_eval import result_eq
    from evaluation import Evaluator
    random.seed(0)
    dev_bytes = args.dev.read_bytes()
    dev = json.loads(dev_bytes.decode('utf-8-sig'))
    digest = hashlib.sha256(dev_bytes).hexdigest()
    evaluator = Evaluator()
    gold_cache = {}
    fields = ['index', 'db_id', 'question', 'hardness', 'status', 'correct', 'total_ms', 'llm_ms', 'other_ms', 'gold_sql', 'predicted_sql', 'error']

    for path in args.results:
        config_path = Path(str(path) + '.config.json')
        config = json.loads(config_path.read_text(encoding='utf-8-sig'))
        if config.get('dataset_sha256') != digest:
            raise ValueError(f'{path}: dataset SHA-256 mismatch; use the exact dev.json used for generation')
        records = {}
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            i = row['index']
            if type(i) is not int or not 0 <= i < len(dev) or i in records:
                raise ValueError(f'{path}: invalid or duplicate index {i}')
            if any(row[k] != dev[i][k] for k in ('db_id', 'question')):
                raise ValueError(f'{path}: question/database mismatch at {i}')
            if row['status'] not in ('completed', 'error'):
                raise ValueError(f'{path}: unexpected status at {i}')
            for k in ('model_id', 'generation_mode', 'ai_provider'):
                if row.get(k) != config.get(k):
                    raise ValueError(f'{path}: {k} mismatch at {i}')
            records[i] = row
        if not records:
            raise ValueError(f'{path}: no records')
        if args.require_full and len(records) != len(dev):
            raise ValueError(f'{path}: incomplete run ({len(records)}/{len(dev)})')
        output = []
        for i, row in sorted(records.items()):
            item = dev[i]
            gold = item['query']
            db = args.db / item['db_id'] / (item['db_id'] + '.sqlite')
            if not db.is_file():
                raise FileNotFoundError(db)
            hardness = evaluator.eval_hardness(item['sql'])
            pred = row.get('sql') or ''
            total, llm = row.get('total_ms'), row.get('llm_ms')
            detail = dict(index=i, db_id=item['db_id'], question=item['question'], hardness=hardness,
                          total_ms=total, llm_ms=llm, other_ms=total-llm if total is not None and llm is not None else None,
                          gold_sql=gold, predicted_sql=pred, correct=0, error='')
            if i not in gold_cache:
                try:
                    gold_cache[i] = (execute(db, gold, args.timeout), '')
                except Exception as e:
                    gold_cache[i] = (None, str(e))
            expected, error = gold_cache[i]
            if error:
                detail.update(status='gold_error', correct='', error=error)
            elif row['status'] != 'completed' or not pred.strip():
                detail.update(status='generation_error', error=row.get('error') or 'No completed SQL')
            else:
                try:
                    actual = execute(db, pred, args.timeout)
                except Exception as e:
                    detail.update(status='execution_error', error=str(e))
                else:
                    # Match the upstream evaluator's ORDER BY convention.
                    correct = result_eq(expected, actual, 'order by' in gold.lower())
                    detail.update(status='correct' if correct else 'wrong_result', correct=int(correct))
            output.append(detail)
        out = path.with_suffix('.evaluation.csv')
        with out.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(output)
        print(f'\n{path}\nModel: {config.get("model_id")} | Mode: {config.get("generation_mode")} | Coverage: {len(records)}/{len(dev)}')
        print('History shots:', config.get('history_few_shots'), '| General shots:', config.get('general_few_shots'))
        print('Difficulty       N    Correct       EX     Mean(s)   Median(s)    LLM(s)')
        for group in ('all', 'easy', 'medium', 'hard', 'extra'):
            subset = [x for x in output if (group == 'all' or x['hardness'] == group) and x['status'] != 'gold_error']
            if not subset:
                continue
            n = len(subset)
            correct = sum(x['correct'] for x in subset)
            # Only successful generation timings; failed generation counts against EX.
            times = [x['total_ms']/1000 for x in subset if x['status'] != 'generation_error' and x['total_ms'] is not None]
            llms = [x['llm_ms']/1000 for x in subset if x['status'] != 'generation_error' and x['llm_ms'] is not None]
            avg = statistics.mean(times) if times else float('nan')
            med = statistics.median(times) if times else float('nan')
            avg_llm = statistics.mean(llms) if llms else float('nan')
            print(f'{group:10} {n:7} {correct:10} {100*correct/n:8.2f}% {avg:10.3f} {med:11.3f} {avg_llm:9.3f}')
        counts = Counter(x['status'] for x in output)
        print('Outcomes:', dict(counts))
        if counts['gold_error']:
            print('WARNING: gold failures excluded from EX denominator; inspect before publishing.')
        if len(records) != len(dev):
            print('WARNING: partial-run EX is not full Spider development accuracy.')
        print('Detailed results:', out)


if __name__ == '__main__':
    main()
