# Workforce model: data and metric definitions

This file is the single source of truth for how workforce numbers are calculated. Every answer must follow these definitions. If a question cannot be answered with them, the answer is "not defined in this model".

The data is synthetic. It describes a fictional company and contains no real people.

## 1. The data

File: `assets/workforce_data.csv`. One row per employee ever hired. The data covers 2012-01-01 to 2026-09-30.

| Column | Meaning |
| --- | --- |
| EmployeeID | Technical key. Used for counting only. Never shown. |
| HireDate | First day of employment (YYYY-MM-DD). |
| TerminationDate | Last day of employment. Empty if the employee is still employed. |
| TerminationReason | Voluntary, Involuntary, Retirement or End of contract. Empty if still employed. |
| Function | Top level of the organisation. |
| Area | Second level. Each area belongs to one function. |
| Department | Third level. Each department belongs to one area. |
| Country | Country of employment. |
| JobLevel | Professional, Specialist, Manager or Director. |
| EmploymentType | Permanent or Temporary. |
| FTE | Contracted working time. 1.0 is full time. |
| Gender | Female or Male. |
| AgeBand | Age on 2026-09-30, or on the last day of employment for leavers. |

Organisation hierarchy: Function > Area > Department.

- Manufacturing: Production (Filling, Assembly, Packaging), Quality (Quality Assurance, Quality Control)
- Research & Development: Research (Discovery, Data Science), Development (Clinical Operations, Regulatory Affairs)
- Commercial: Sales (Sales North, Sales South), Marketing (Brand, Digital)
- Corporate Functions: Finance (Accounting, Controlling), People & Organisation (HR Partners, Talent), IT (Platforms, Applications)

## 2. Conventions

- **Reporting date.** If the user gives no date, use 2026-09-30, the last day in the data. Always state the date used.
- **End of day.** Headcount is measured at the end of the day. An employee whose last day of employment is the reporting date is no longer counted on that date.
- **Periods.** A period includes its first and last day. "Last year" means calendar year 2025. "This year" means 2026-01-01 to 2026-09-30 and must be labelled "year to date".
- **Opening and closing headcount.** Opening headcount of a period is headcount on the day before the period starts. Closing headcount is headcount on the last day of the period.
- **Reconciliation.** Opening headcount + Hires - Leavers = Closing headcount. This must hold for every period and every group.
- **Leavers belong to the group they were in when they left.** The file holds one organisation, country and level per employee, so internal moves are not tracked.
- **Rounding.** Counts are whole numbers. Rates are shown with one decimal. FTE and tenure are shown with one decimal.

## 3. Metrics

### Headcount
- Also called: number of employees, staff count, people, workforce size, how many work here.
- Definition: number of employees employed at the end of the reporting date.
- Calculation: count of rows where HireDate <= date and (TerminationDate is empty or TerminationDate > date).

### FTE
- Also called: full-time equivalents, full-time employees (when the user means capacity).
- Definition: contracted working time of the employees in Headcount.
- Calculation: sum of FTE for the rows counted in Headcount on the same date.

### Hires
- Also called: new hires, joiners, new employees, recruitment.
- Definition: number of employees whose first day of employment is in the period.
- Calculation: count of rows where HireDate is in the period.

### Leavers
- Also called: terminations, exits, people who left, attrition (as a count).
- Definition: number of employees whose last day of employment is in the period, for any reason.
- Calculation: count of rows where TerminationDate is in the period.

### Average headcount
- Definition: the average of opening and closing headcount for the period.
- Calculation: (Opening headcount + Closing headcount) / 2.

### Turnover rate
- Also called: turnover, attrition rate, churn.
- Definition: Leavers in the period as a share of Average headcount for the same period and group.
- Calculation: Leavers / Average headcount.
- Note: this is total turnover and includes all termination reasons. For periods shorter than a year, the rate is not annualised and must be labelled with the period.

### Voluntary turnover rate
- Also called: voluntary attrition, resignation rate, regretted turnover (closest available).
- Definition: Leavers with TerminationReason = Voluntary as a share of Average headcount.
- Calculation: Voluntary leavers / Average headcount.

### Net headcount change
- Also called: growth, net growth.
- Definition: Closing headcount minus Opening headcount for the period.
- Calculation: Closing headcount - Opening headcount. Must equal Hires - Leavers.

### Average tenure
- Also called: seniority, length of service.
- Definition: average time since HireDate for the employees in Headcount, in years.
- Calculation: average of (date - HireDate) in days, divided by 365.25.

### Temporary share
- Also called: share of temps, share on temporary contracts.
- Definition: employees in Headcount with EmploymentType = Temporary as a share of Headcount.

### Share of women
- Also called: gender balance, female share, gender split.
- Definition: employees in Headcount with Gender = Female as a share of Headcount.
- Note: "leaders" or "management" means JobLevel Manager or Director.

## 4. Breakdowns

Every metric can be broken down by Function, Area, Department, Country, JobLevel, EmploymentType, Gender and AgeBand, alone or combined. A rate is always calculated within the group: leavers in the group divided by average headcount in the same group.

## 5. Access and privacy rules

- **Aggregates only.** Answers are counts, sums, shares and averages. Rows, employee IDs and lists of individuals are never shown, and no answer may describe a single person.
- **Minimum group size.** A count of 1 to 4 employees is shown as "fewer than 5". A rate, share, sum or average is withheld if any count of people behind it is between 1 and 4. For a share, that covers the group, the numerator and the remainder. For a rate, it covers opening headcount, closing headcount and the leavers counted.
- **No back-calculation.** If a breakdown has exactly one withheld group, the next smallest group is withheld too, so the hidden number cannot be found by subtraction from the total.
- **Zero is allowed.** A group with 0 employees may be shown as 0.
- **Applied in code.** These rules are built into `scripts/workforce_metrics.py`. They do not depend on the assistant remembering them.
- **Known limit.** This prototype cannot tell who is asking, so every user sees the same data. In a production solution, access per user belongs in the semantic model (row-level and object-level security), not in the assistant.

## 6. Not in this model

Absence, salary, performance, engagement, recruitment cost, open positions, internal moves and contractors are not in the data. Questions about them get the answer "not defined in this model", followed by the list of metrics above.
