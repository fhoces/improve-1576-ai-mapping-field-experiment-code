# Improvement of "Mapping AI into Production: A Field Experiment on Firm Performance" (Kim, Kim and Koning)

INSEAD Working Paper 2026/20/STR, March 2026, https://www.insead.edu/faculty-research/publications/working-papers/mapping-ai-production-a-field-experiment-firm

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the
paper by the census project, that goes from startup records of the field experiment to the estimate of Table 4, column 3 (having paying
customers after ten weeks), with strata fixed effects and robust errors, and its size relative to the control group, with tests on made-up
files. Everything is in `improved/`. It holds none of the authors' materials and no data: `improved/test/fake-demo` is made up.

## Where to get the original materials

- **The paper**: the address above. The experiment is registered in the AEA RCT Registry as AEARCTR-0016746 (design and outcomes, no data).
  The authors published no code and no data.
- **The startups' answers**: held by the authors.

## Running

Python 3 with numpy and pandas. From `improved/`:

    python3 test/make_fake.py test/fake-demo          # made-up startup records
    python3 code/run_all.py test/fake-demo --out out/madeup-demo
    python3 test/test_all.py                           # the checks (writes out/checks.txt)
    python3 test/planted.py                            # planted errors, each must be caught

On the real files: set their names and columns in `code/config.json`, then `python3 code/run_all.py <folder>`; `test/compare_to_paper.py` holds the match rule.
