#!/usr/bin/env python3
"""workforce_metrics.py: the one place where workforce metrics are calculated.

Every number the assistant gives comes from this script, so the same question
always gives the same answer. The privacy rules are applied here, in code, and
not left to the model.

  python workforce_metrics.py list
  python workforce_metrics.py headcount
  python workforce_metrics.py turnover --start 2025-01-01 --end 2025-12-31 --by Function
  python workforce_metrics.py women_share --where JobLevel=Manager,Director --by Country

The data is synthetic: a fictional company, no real people. Standard library only.
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'workforce_data.csv')
FIRST_DAY = dt.date(2012, 1, 1)
LAST_DAY = dt.date(2026, 9, 30)
MIN_GROUP = 5
DIMENSIONS = ['Function', 'Area', 'Department', 'Country', 'JobLevel', 'EmploymentType', 'Gender', 'AgeBand']
ONE_DAY = dt.timedelta(days=1)

METRICS = {
    'headcount': ('point', 'employees', 'Employees employed at the end of the reporting date: '
                  'HireDate <= date and (TerminationDate is empty or TerminationDate > date).'),
    'fte': ('point', 'FTE', 'Sum of contracted working time (FTE) for the employees in headcount on the date.'),
    'tenure': ('point', 'years', 'Average time since HireDate for the employees in headcount, in years '
               '(days / 365.25).'),
    'temporary_share': ('point', '%', 'Employees in headcount with EmploymentType = Temporary, as a share of '
                        'headcount.'),
    'women_share': ('point', '%', 'Employees in headcount with Gender = Female, as a share of headcount.'),
    'hires': ('period', 'employees', 'Employees whose first day of employment is in the period.'),
    'leavers': ('period', 'employees', 'Employees whose last day of employment is in the period, for any reason.'),
    'turnover': ('period', '%', 'Leavers in the period divided by average headcount, where average headcount '
                 'is (opening + closing) / 2. Not annualised.'),
    'voluntary_turnover': ('period', '%', 'Leavers with TerminationReason = Voluntary divided by average '
                           'headcount, where average headcount is (opening + closing) / 2. Not annualised.'),
    'net_change': ('period', 'employees', 'Closing headcount minus opening headcount. Equals hires minus leavers.'),
}
COUNTS = ('headcount', 'hires', 'leavers')


def load(path=DATA):
    rows = []
    with open(path, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            r['HireDate'] = dt.date.fromisoformat(r['HireDate'])
            r['TerminationDate'] = dt.date.fromisoformat(r['TerminationDate']) if r['TerminationDate'] else None
            r['FTE'] = float(r['FTE'])
            rows.append(r)
    return rows


def active(rows, d):
    # End of day: an employee whose last day of employment is d is no longer counted on d.
    return [r for r in rows if r['HireDate'] <= d and (r['TerminationDate'] is None or r['TerminationDate'] > d)]


def hires(rows, a, b):
    return [r for r in rows if a <= r['HireDate'] <= b]


def leavers(rows, a, b):
    return [r for r in rows if r['TerminationDate'] is not None and a <= r['TerminationDate'] <= b]


def measure(metric, rows, date, start, end):
    """Returns the value, the inputs behind it and every count of people it rests on."""
    if METRICS[metric][0] == 'point':
        act = active(rows, date)
        n = len(act)
        if metric == 'headcount':
            return dict(value=n, sizes=[n], inputs={})
        if metric == 'fte':
            return dict(value=round(sum(r['FTE'] for r in act), 1), sizes=[n], inputs={'headcount': n})
        if metric == 'tenure':
            v = round(sum((date - r['HireDate']).days for r in act) / 365.25 / n, 1) if n else None
            return dict(value=v, sizes=[n], inputs={'headcount': n})
        col, val = ('EmploymentType', 'Temporary') if metric == 'temporary_share' else ('Gender', 'Female')
        k = sum(1 for r in act if r[col] == val)
        return dict(value=round(100 * k / n, 1) if n else None, sizes=[n, k, n - k],
                    inputs={'numerator': k, 'headcount': n})
    opening, closing = len(active(rows, start - ONE_DAY)), len(active(rows, end))
    h, lv = len(hires(rows, start, end)), leavers(rows, start, end)
    if opening + h - len(lv) != closing:
        raise SystemExit('Internal check failed: opening + hires - leavers does not equal closing.')
    if metric == 'hires':
        return dict(value=h, sizes=[h], inputs={})
    if metric == 'leavers':
        return dict(value=len(lv), sizes=[len(lv)], inputs={})
    if metric == 'net_change':
        return dict(value=closing - opening, sizes=[opening, closing, h, len(lv)],
                    inputs={'opening_headcount': opening, 'hires': h, 'leavers': len(lv),
                            'closing_headcount': closing})
    k = len(lv) if metric == 'turnover' else sum(1 for r in lv if r['TerminationReason'] == 'Voluntary')
    avg = (opening + closing) / 2
    return dict(value=round(100 * k / avg, 1) if avg else None, sizes=[opening, k, closing],
                inputs={'leavers_counted': k, 'opening_headcount': opening, 'closing_headcount': closing,
                        'average_headcount': avg})


def too_small(res):
    return any(0 < s < MIN_GROUP for s in res['sizes'])


def present(metric, res, label=None):
    out = {} if label is None else {'group': label}
    if res.get('hidden') or too_small(res):
        out['value'] = 'fewer than 5' if metric in COUNTS else 'withheld (rests on fewer than 5 employees)'
        out['withheld'] = True
    else:
        out['value'] = res['value']
        if res['inputs']:
            out['inputs'] = res['inputs']
    return out


def compute(rows, metric, date=None, start=None, end=None, by=(), where=None):
    if metric not in METRICS:
        raise SystemExit('Not defined in this model: "' + metric + '". Defined metrics: ' + ', '.join(METRICS) + '.')
    kind, unit, definition = METRICS[metric]
    where = where or {}
    for col in list(by) + list(where):
        if col not in DIMENSIONS:
            raise SystemExit('Unknown column "' + col + '". Use one of: ' + ', '.join(DIMENSIONS) + '.')
    for col, vals in where.items():
        known = sorted(set(r[col] for r in rows))
        for v in vals:
            if v not in known:
                raise SystemExit('Unknown value "' + v + '" for ' + col + '. Use one of: ' + ', '.join(known) + '.')
    out = {'metric': metric, 'unit': unit, 'definition': definition}
    if kind == 'point':
        date = date or LAST_DAY
        if not FIRST_DAY <= date <= LAST_DAY:
            raise SystemExit('The data covers ' + FIRST_DAY.isoformat() + ' to ' + LAST_DAY.isoformat() + '.')
        out['date'] = date.isoformat()
    else:
        if start is None or end is None:
            start, end, out['note'] = dt.date(2025, 1, 1), dt.date(2025, 12, 31), 'No period given: used 2025.'
        if not FIRST_DAY <= start <= end <= LAST_DAY:
            raise SystemExit('The period must lie within ' + FIRST_DAY.isoformat() + ' to ' + LAST_DAY.isoformat()
                             + ', and start must not be after end.')
        out['period'] = start.isoformat() + ' to ' + end.isoformat()
    sub = [r for r in rows if all(r[c] in vals for c, vals in where.items())]
    out['filters'] = {c: list(v) for c, v in where.items()} or 'none'
    out['total'] = present(metric, measure(metric, sub, date, start, end))
    if by:
        groups = {}
        for r in sub:
            groups.setdefault(tuple(r[c] for c in by), []).append(r)
        results = {k: measure(metric, g, date, start, end) for k, g in sorted(groups.items())}
        hidden = [k for k, v in results.items() if too_small(v)]
        if len(hidden) == 1 and len(results) > 1:
            # One hidden group could be found by subtraction from the total: hide the next smallest too.
            rest = sorted((v['sizes'][0], k) for k, v in results.items() if k not in hidden)
            results[rest[0][1]]['hidden'] = True
        out['by'] = list(by)
        out['groups'] = [present(metric, v, ' / '.join(k)) for k, v in results.items()]
    out['privacy'] = 'Aggregates only. Any figure resting on 1 to 4 employees is withheld.'
    return out


def parse_date(s):
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        raise SystemExit('Dates must be written as YYYY-MM-DD.')


def main(argv):
    p = argparse.ArgumentParser(description='Workforce metrics on synthetic data.')
    p.add_argument('metric', help='A metric name, or "list" to see metrics, columns and values.')
    p.add_argument('--date', help='Reporting date for point-in-time metrics (default 2026-09-30).')
    p.add_argument('--start', help='First day of the period for period metrics.')
    p.add_argument('--end', help='Last day of the period for period metrics.')
    p.add_argument('--by', default='', help='Columns to break down by, separated by commas.')
    p.add_argument('--where', action='append', default=[], help='Filter, e.g. Country=Denmark or JobLevel=Manager,Director.')
    a = p.parse_args(argv)
    rows = load()
    if a.metric == 'list':
        print(json.dumps({'metrics': {k: {'type': v[0], 'unit': v[1], 'definition': v[2]} for k, v in METRICS.items()},
                          'columns': {c: sorted(set(r[c] for r in rows)) for c in DIMENSIONS},
                          'data_covers': FIRST_DAY.isoformat() + ' to ' + LAST_DAY.isoformat()}, indent=1))
        return
    where = {}
    for w in a.where:
        if '=' not in w:
            raise SystemExit('Write filters as Column=Value.')
        col, vals = w.split('=', 1)
        where[col.strip()] = [v.strip() for v in vals.split(',')]
    res = compute(rows, a.metric, parse_date(a.date) if a.date else None, parse_date(a.start) if a.start else None,
                  parse_date(a.end) if a.end else None, [c.strip() for c in a.by.split(',') if c.strip()], where)
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
