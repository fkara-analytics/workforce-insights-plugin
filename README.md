# Workforce Insights

A prototype ChatGPT plugin that answers workforce questions in plain language: headcount, FTE, hires, leavers, turnover, tenure and workforce composition.

The data is synthetic. It describes a fictional company with 7,000 employees ever hired and contains no real people.

## What it is meant to show

1. **One definition per metric.** Every metric is defined once, in `scripts/workforce_metrics.py`. The assistant does not calculate anything itself. It runs the script and reports what comes back, so the same question gives the same number however it is phrased.
2. **Every answer explains itself.** The script returns the definition, the date or period, the filters and the inputs behind each number. The assistant shows them under the answer.
3. **Privacy rules in code.** Only aggregates are returned. Any figure that rests on 1 to 4 employees is withheld, and a second group is withheld when a single hidden number could be found by subtraction. The rules do not depend on the model remembering them.

## Contents

```
workforce-insights/                      the plugin
  plugin.json
  skills/workforce-insights/
    SKILL.md                             instructions for the assistant
    references/metric_definitions.md     columns, conventions, metrics, synonyms, privacy rules
    scripts/workforce_metrics.py         calculates every metric
    assets/workforce_data.csv            synthetic data
build_data.py                            builds the data and the test set
test_questions.md                        16 questions with the expected answers
```

## Try the script

```
python workforce-insights/skills/workforce-insights/scripts/workforce_metrics.py list
python workforce-insights/skills/workforce-insights/scripts/workforce_metrics.py turnover --start 2025-01-01 --end 2025-12-31 --by Function
```

Python 3 with the standard library is enough.

## Testing

`test_questions.md` holds 16 questions with the expected answers. The answers are calculated by the same script the plugin uses. Three of the questions test the limits: a group under five, a request for a list of individuals, and a metric that is not defined.

## Known limits

- The plugin cannot tell who is asking, so every user sees the same data. In a production solution, access per user belongs in the semantic model (row-level and object-level security), with the assistant on top of it.
- The data is one flat file. A real solution would query a governed semantic model.
- Internal moves, absence, salary and performance are not in the data.
