# Generator

Writes the 50 cases from the group seed (4):

```
python generator/generate.py --seed 4 --out cases.xlsx
```

Run from the main folder. Needs Python 3.10+ and `pip install -r requirements.txt`.
The last line is the content SHA-256. It is the same on every PC for the same seed.

Other commands, in order:

```
python validator/validate.py cases.xlsx
python validator/tests/make_broken.py --cases cases.xlsx
python validator/tests/run_tests.py --cases cases.xlsx --out validation_report.txt
python analysis/profile_data.py --cases cases.xlsx
```
