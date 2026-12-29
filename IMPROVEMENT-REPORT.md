# Improvement report: code for the customer result of the AI Founder Sprint experiment

| | |
|---|---|
| Study | Mapping AI into Production: A Field Experiment on Firm Performance |
| Authors | Hyunjin Kim, Dahyeon Kim and Rembrand Koning, 2026 |
| Version used | INSEAD Working Paper 2026/20/STR, March 30, 2026, https://www.insead.edu/faculty-research/publications/working-papers/mapping-ai-production-a-field-experiment-firm |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: the code now exists; it cannot run on the authors' data, which are private; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Opus 5.5 (search, code and tests), under the census project's improvement protocol |
| Cost | 3.90 dollars at API list prices: 2.27 for the searches, the code and its checks and 1.63 for the second check and this repository |

## 1. Summary
The paper describes its experiment and its regressions in detail, and no code or data have been published: the startups' weekly answers are private. This improvement adds Python code, written from the paper, for its main result: Table 4, column 3, where startups shown how other firms reorganized their work around AI are 11 percentage points (standard error 4.1) more likely to have customers at Week 10, on a control mean of 62.6 percent, which the paper reports as 18 percent more likely. **It has no result: it has never been run on the authors' data, and the made-up files it was tested on give no number of the paper.** The score moves from 3 to 4 because the code now exists, and for no other reason.

## 2. What the authors published
The paper has no data statement and no link to code or data. On 23 December 2026 the census project searched GitHub, Zenodo, Hugging Face, openICPSR and ICPSR (nothing), and the pages of the publisher and of the three authors were seen in a browser (no data or code). On 29 December 2026 seven more requests were made: two GitHub searches, the DataCite index (which covers openICPSR, Harvard Dataverse, ICPSR and Zenodo), the research page of Hyunjin Kim's own site (the paper is listed as "April 2026, R&R, Management Science", linked to SSRN only), the AEA RCT Registry entry of the experiment (AEARCTR-0016746: outcomes, strata and design, no analysis plan file, no data), and Zenodo (nothing). The search services of OSF and Harvard Dataverse refuse automated requests and were not tried again. The April 2026 version named on the author's site is on SSRN, which the census project does not open; this report rests on the March 2026 version.

## 3. What was improved
Two modules and a settings file, in `improved/code/`.
- `pipeline.py` reads two files: a venture file (one row per startup of the experimental sample, with region, the baseline answers on product launch, revenue, investment and AI use cases, and the treatment dummy) and the weekly progress reports (one row per startup and week answered, with the number of customers). It rebuilds the 32 randomization strata (region, a traction score from 0 to 3, baseline AI use high or low; section 3.2.1) and stops if they disagree with a stored stratum column. It codes "has customers" from the Week 10 count, joins the reports to the startups by their identifier, keeps the startups that answered at Week 10, and runs the regression of equation 1: the outcome on the treatment dummy and stratum fixed effects, with robust errors by firm (with one row per firm these equal the errors clustered by firm that the paper names). It then gives the control mean and the effect in percent of it.
- `run_all.py` runs it and writes the coefficient, its standard error, N, R squared, the control mean, the percent, the counts after each step, and the list of choices.
- `config.json` holds every setting: the names of the columns and the choices of section 6.

The question behind the customer count is not printed, nor how "paying" was established. The code takes the count the startups reported, as the paper describes it.

## 4. How it was checked
All checks use made-up files shaped like the records the paper describes: 515 startups in four regions, baseline answers that are correlated as a startup's traction would be, randomization within strata, reports for weeks 1 to 7 and 10 only, a few startups missing each week, a few blank counts, and report rows in a different order from the startup file. They show that the code does what it says, and nothing about the study.
- The coefficient, its standard error and the control mean against a second computation written apart (plain file reading, the regression in its within-stratum form, a hand-built robust error), on three made-up samples: equal to the ninth decimal or better.
- The same against statsmodels with stratum dummies and errors clustered by firm: equal to the ninth decimal, R squared too.
- Recovery of a known effect: over 300 made-up samples the mean estimate is 0.0569 against a true effect of 0.0578, and the 95 percent interval covers the truth in 94.0 percent of samples.
- The conversion that the paper states, on its printed values: 0.110 / 0.626 = 17.6 percent, which rounds to the printed 18.
- Five planted errors, each put into a copy of the code in memory: the outcome taken at Week 7, reports joined by row position instead of identifier, "has customers" with no minimum count, strata fixed effects left out, and strata built with baseline customers in place of baseline investment. The checks catch all five.
- Every other option of every switch runs on a made-up file.
- The whole run was repeated from a clean copy in a new folder, with the same outputs.

## 5. What it does not do
It gives no number of the paper: the startups' answers are private. It does not code the other outcomes of Table 4 (the progress index, revenue, investment), the AI use cases or the tasks, which need the authors' coding of free text. It does not check the made-up files' fit to the real ones beyond what the paper prints: in the made-up files the smallest stratum holds four startups, against six in the paper.

## 6. Choices the paper does not state
Each is a switch in `config.json`; `out/choices.tsv` gives its place in the paper.
- Outcome week: Week 10, as the notes of Table 4 say. Option: the last week a startup answered.
- Has customers: one customer or more in the reported count. The question's wording is not printed.
- Startups without a Week 10 report: left out (N = 479 in Table 4, the Week 10 respondents of Table A1). Option: carry the last count forward.
- A Week 10 report with a blank count: left out. The paper does not say; its N suggests there are none.
- Controls: strata fixed effects only, as Table 4 says. Option: baseline columns.
- Standard errors: robust by firm, which equal errors clustered by firm here. Options: HC0, HC2, HC3, clustered by stratum.
- Control mean: control startups of the estimation sample.
- Strata: rebuilt from the baseline answers. Option: a stored stratum column.

## 7. How to get the data
The venture file and the weekly progress reports are held by the authors (the AI Founder Sprint, an online program of INSEAD, 2025). No public copy exists and the paper names no access procedure. The improvement obtained nothing. The repository holds no data.

## 8. How to run it
Python 3.11 with numpy and pandas (statsmodels for one test). With the two files in a folder, and the column names set in `config.json`:
`python3 improved/code/run_all.py <folder>`, then `python3 improved/test/compare_to_paper.py <out folder>` compares the result with Table 4 (N must be 479; the coefficient must be within 4 percent of 0.110 and round to it; the percent must round to 18).
Tests on made-up files: `python3 improved/test/test_all.py` and `python3 improved/test/planted.py`.

## 9. Files
`original/`: nothing; the authors published no files. `improved/code/`: the code and settings. `improved/test/`: the generator of made-up files, the second computation, the tests, the planted errors, the printed values (used only by the test of the stated conversion and by the comparison for a future run).
