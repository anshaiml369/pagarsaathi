# Where the calendar is used

`calendar_utils.py` counts days on the real calendar with Python's standard library (no network, no API). `bill_dates.py` puts those dates on the bill and the case. This note lists every place the calendar is used or could be used.

Status words:
- **BUILT:** in the code and covered by tests.
- **BUILDING:** added in this change (8 December 2026), with tests, not yet used by workers in the field.
- **PLANNED:** not in the code. Nothing in the app does it today.

A date the worker did not give is never made up. When a line needs a date that is missing, the line is left out, or the bill says the date was not given.

## 1. Counting the days worked

| Use | What it computes | Input it needs | Status |
|---|---|---|---|
| Exact days between dates | Days from a start date to an end date, both included, counting only the days of the week the worker works (1 July to 31 December 2026, Monday to Friday: 132) | Two dates, and which days of the week | BUILT (`count_weekdays_in_range`) |
| Exact weekdays in a month | The working days in one named month (February 2026, Monday to Friday: 20) | A month and year, and which days of the week | BUILT (`count_weekdays_in_month`) |
| Weeks × days per week | Weeks worked × days a week, when the worker gives both and no dates | A number of weeks and days a week | BUILT (`derive.derive_days`, path "weeks") |
| Weeks in a named month | The month's length in weeks (February 2026: 4.0), for overtime said per week | A month and year | BUILT (`weeks_in_month`) |
| Working days of a named month for a monthly wage | The divisor for a monthly wage over part of a month, from the calendar instead of an assumed 26 | A month and year | BUILT (`derive.monthly_plan`) |
| The most recent month with that name | "February" with no year is the last February that has ended | A month name | BUILT (`most_recent`) |

## 2. On the bill and the case record

| Use | What it computes | Input it needs | Status |
|---|---|---|---|
| Work period line | "Kaam ki tareekh: 1 July 2026 se 31 December 2026 tak", or the month, or "worker ne exact tareekh nahi batayi" | The dates or the month the worker gave | BUILDING (`bill_dates.period_line`) |
| One line per month | "July 2026: 23 din × ₹700 = ₹16,100" for each month in the range. The lines add up to the confirmed day count, or they are left out | The dates, which days of the week, and a daily rate | BUILDING (`bill_dates.work_period`) |
| Case JSON fields | `work_start`, `work_end`, `work_month`, `period_breakdown` (and `work_weekdays`) in the sealed record | As above | BUILDING (`audit.case_record`) |
| Payment status | One line, "all payments", because the worker does not say which period a payment was for. Then "Kul kamaai − mila = baaki" with the dates | The confirmed totals and the record date | BUILDING (`bill_dates.payment_lines`) |
| Complaint sentence | "Yeh raashi … se … tak ke kaam ki hai." | The dates or the month | BUILDING (`bill_dates.complaint_sentence`) |

These lines appear on the result card, the case page, the WhatsApp message, the complaint draft, the portfolio PDF, the draft for the labour office, the Stage Two complaint, the Stage Three draft and the follow-up escalation draft. Each one reads the same case fields; nothing recounts. Hindi, English, Marathi and Gujarati only. Bengali, Kannada, Punjabi, Tamil and Telugu get no date lines yet.

## 3. Deadlines and reminders

| Use | What it computes | Input it needs | Status |
|---|---|---|---|
| Filing deadline (§45) | The last day of work + 3 years: "Aakhri tareekh shikayat file karne ki: 31 December 2029 (3 saal, Code on Wages 2019 §45)" | The last day of work, or the month | BUILDING (`bill_dates.filing_deadline`) |
| Payment due date (§17) | A weekly wage: the last working day of the week. A monthly wage: the 7th day of the next month (February 2026: 7 March 2026) | The worker's own end date or month, and a weekly or monthly wage | BUILDING (`bill_dates.due_date`) |
| Follow-up reminder | A calendar file (.ics) 7 days after Stage Two, or on the date a payment was promised | The Stage Two date, or a promised date | BUILT (`ladder.calendar_file`, `reminders.ics`) |
| Follow-up countdown | "Agla follow-up: 15 December 2026 · 7 din baaki" on the case page | The date of that calendar file | BUILDING (`bill_dates.followup_line`) |
| Overtime week boundaries | The start and end of each week (for example Monday to Sunday) inside the work period, so overtime said per week is counted against real weeks | The dates, and which day the employer's week starts | PLANNED |
| Delayed-payment interest | Interest on late wages from the §17 due date to today | A sourced interest rate. None is in `legal_corpus.json`, so this needs a verified source first | PLANNED (needs a verified source) |
| Limitation warning on old cases | A warning on a saved case whose work ended more than 2 years ago, before the 3-year §45 limit runs out | The case's last day of work | PLANNED |
| "Kitne din pehle report kiya" | The days between the end of the work and the day the case was saved, on the case page | The last day of work and the saved date | PLANNED |

## Notes on the law

- **§45(6), Code on Wages 2019:** a claim "may be filed within a period of three years from the date on which claims … arises". Late claims are allowed "on sufficient cause being shown". The app counts from the last day of work. That is the earliest the claim can arise, so the date it shows is never later than the law's. It is information, not legal advice.
- **§17(1), Code on Wages 2019:** daily wages are due at the end of the shift; weekly wages on the last working day of the week; fortnightly wages within two days after the fortnight; monthly wages before the end of the seventh day of the next month.
  - The app shows a due date only for a weekly or monthly wage with the worker's own dates.
  - A daily wage over many days gets no single due date line.
- Both sections are in `legal_corpus.json`, with links to India Code.

## Not covered

- Holidays inside a date range are not taken out. A worker who had holidays says so, and the count is corrected at the read-back.
- The app does not record which period a payment was for. So the payment line is always "all payments", never split per month.
- The work period of a whole-month or whole-week wage is shown only when the case is for one month or one week.
