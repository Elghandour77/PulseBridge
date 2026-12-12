# PulseBridge usability study (SUS)

A short study with 10 to 15 classmates: each one tries six tasks in the app, then answers the System Usability Scale.
The result goes into the paper as "User Evaluation".

| File | What it is |
|---|---|
| `PulseBridge_SUS_Questionnaire.pdf` | Two A4 pages to print: consent, about you, the six tasks (the observer ticks them), the 10 SUS items in English and Arabic, two open questions |
| `sus_kit.html` | The source of the PDF |
| `responses_template.xlsx` | One row per participant, with drop-down lists; the SUS column fills itself |
| `analyze_sus.py` | Scores the answers and draws `figures/F_ieee_sus.png`; writes `results/sus_summary.json` |

The filled answers stay **outside git**, in `PulseBridge\sus_responses\responses.xlsx` (an empty copy is already there).

## How to run a session (about 15 minutes per person)

1. Open `app\PulseBridge.html` on a laptop or phone, press **Clear**, and pick the language the participant wants.
2. Give the participant page 1. They tick the consent box and fill "About you". No names.
3. Read the tasks one at a time. Do not help unless they are stuck; if you give a hint, tick **Hint**.
4. Give page 2. They tick one box per SUS item, quickly, and write the two open answers.
5. Write the participant number (P01, P02, ...) on both pages, then copy the answers into the sheet.

Tips: test with people who did not build the app; use the same laptop and the same wording each time; one participant at a time.

## Google Form instead of paper (optional)

1. New form, title "PulseBridge usability study".
2. Section 1: a required checkbox "I agree to take part / أوافق على المشاركة" and the consent text from page 1 as the description.
3. Section 2: three multiple-choice questions titled `age_band`, `watch`, `language` with the options of the sheet (18-20 / 21-23 / 24+, yes / no, en / ar).
4. Section 3: ten **Linear scale** questions, 1 to 5, low label "Strongly disagree / غير موافق بشدة", high label "Strongly agree / موافق بشدة".
   Title each one starting with its number, exactly like `Q1. I think that I would like to use this system frequently.`, and put the Arabic line from page 2 in the description. Make all ten required.
5. Two paragraph questions `liked` and `change`.
6. Tasks are watched, not self-reported: keep page 1 on paper for the observer, or add six questions `T1` ... `T6` with the options alone / hint / no for the observer to fill.
7. Responses, then the three dots, then **Download responses (.csv)**. Save it in `PulseBridge\sus_responses\` and run the script on it.

## Scoring

```
python warehouse\9_paper\sus\analyze_sus.py                                   (the filled sheet)
python warehouse\9_paper\sus\analyze_sus.py ..\sus_responses\form_export.csv  (a Google Forms export)
```

Odd items give answer − 1, even items give 5 − answer, and the sum × 2.5 is the SUS score from 0 to 100 (Brooke 1996).
The script reports the mean, SD, median, the 95 % confidence interval, the share at or above 68 (the average SUS score, Lewis & Sauro 2018),
a one-sample t-test against 68, Cronbach's alpha, the item means, the task success rates, and the means by watch use and by language.
A row with a missing or invalid SUS answer is not scored and is counted.

## Sources

- Brooke J. SUS: a "quick and dirty" usability scale. In: Usability Evaluation in Industry. Taylor & Francis; 1996. p. 189-194.
- Bangor A, Kortum PT, Miller JT. An empirical evaluation of the System Usability Scale. Int J Hum-Comput Interact. 2008;24(6):574-594. doi:10.1080/10447310802205776 (item 8: "awkward" added to "cumbersome").
- Lewis JR, Sauro J. Item benchmarks for the System Usability Scale. J Usability Stud. 2018;13(3):158-167.
- AlGhannam BA, Albustan SA, Al-Hassan AA, Albustan LA. Towards a standard Arabic System Usability Scale: psychometric evaluation using communication disorder app. Int J Hum-Comput Interact. 2018;34(9):799-804. doi:10.1080/10447318.2017.1388099.
  The Arabic lines in our questionnaire are the team's own translation, not this validated version: say so in the paper.
