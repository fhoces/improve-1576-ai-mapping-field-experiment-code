## Improvement log (2026-12-29)

- Search for new materials (7 requests): GitHub twice, DataCite, Zenodo, the AEA registry entry AEARCTR-0016746 (no analysis plan file), Hyunjin Kim's research page (lists an "April 2026" version, linked to SSRN only, not opened by rule). Nothing new.
- Route 3: Python code written from the paper for Table 4, column 3 (Has Customers at Week 10: 0.110, SE 0.041, N 479, control mean 0.626, 18 percent). Frozen note written before any code.
- Steps: strata rebuilt from region x traction x baseline AI use (stops if a stored stratum column disagrees); count of customers at Week 10 >= 1; startups without a Week 10 report left out; OLS with stratum fixed effects; HC1 errors (equal to clustered by firm with one row per firm); coefficient over control mean.
- Switches: strata source, AI cut-off, outcome week, customer threshold, attrition, blank counts, controls, error type, control-mean sample.
- Checks on made-up files: equal to an independent computation and to statsmodels (1e-9); 300 samples recover a known effect (0.0569 vs 0.0578, coverage 0.94); 0.110/0.626 = 17.6, rounds to 18; five planted errors all caught; clean copy identical.
- Level 4, mark "our code, never run on the authors' data". Not rebuilt: any number of the paper (data private).

## Second check (2026-12-29)

- Own version written from the paper and the frozen note only, run on the builder's made-up files before the builder's code was opened (clock 02:41:16): coefficient 0.084152, HC1 SE 0.041362, N 472, control mean 0.5556, 15.15 percent, 32 strata, smallest 4. The builder's result is the same to every printed digit; statsmodels clustered by firm gives the same SE.
- Clean copy: made-up files, result, 28 checks and planted-error table identical byte for byte.
- Three errors of my own planted, each caught by T1 (and T4 for the first): a missing Week 10 report counted as "no customers" (N 515); "acquired customers" read as ever having customers in weeks 3 to 10; AI use "high" read as above the median (4 or more). The builder's P5 is also caught by T1 alone when no stored stratum column exists.
- Frozen note: its two dated corrections (Figures 5 and 7 for weeks 8 and 9; Table 3 notes for "robust at the firm level") are right, were added within a minute and before the first code file, and change no default.
- Choices: strata definition, AI cut-off, Week 10 and dropping non-respondents rest on the paper's words (N 479 = Week 10 respondents, Table A1); customer threshold 1, blank counts dropped, HC1 for "clustered by firm" and the estimation-sample control mean are our readings. All are in out/choices.tsv except "one-arm strata kept" (frozen choice 10; implied by N 479; changes no number here).
- No target in code/ or in the generator. Made-up smallest stratum 4 against 6 in the paper: stated in the report, harmless to the computation.
- Suggestion, not an error: with no stored stratum column, the code reports but does not stop on a strata count other than 32 or a smallest stratum below 6.
- Passed. Level 4, mark "our code, never run on the authors' data". Nothing moved. Not public: log/search/.
