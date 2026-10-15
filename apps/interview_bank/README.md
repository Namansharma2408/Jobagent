# Behavioral interview story bank

This local-first CLI keeps personal interview stories in `data/interview_bank.sqlite3`, separate from the application automation knowledge database. It uses only Python's standard library and does not generate story content or call an LLM.

Initialize the database and seed the 100 canonical questions:

```bash
python -m apps.interview_bank init
```

Useful commands:

```bash
python -m apps.interview_bank questions                 # one question per page
python -m apps.interview_bank questions --page 2         # next question
python -m apps.interview_bank questions --interactive    # walk through questions
python -m apps.interview_bank add-story                  # enter a story in your own words
python -m apps.interview_bank stories                    # browse stories for reuse
python -m apps.interview_bank link 1 1 --score 5         # link story 1 to question 1
python -m apps.interview_bank coverage                   # list uncovered seed questions
python -m apps.interview_bank export --output backup.json
```

Set `INTERVIEW_BANK_DB=/path/to/file.sqlite3` or pass `--db PATH` to choose another SQLite file. Application-specific question variants can be recorded with `add-question CATEGORY "verbatim question"`. `source_answer` is assembled from the STAR fields as a convenience and is included in the JSON export.
