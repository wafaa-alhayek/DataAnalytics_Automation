# Arabic open-ended survey coding

Tags open-ended Arabic survey answers (dialect included) with themes from a
codebook, a sentiment, a one-line English summary, and a follow-up flag for
answers a trained staff member must read.

**The recommended route runs on the client's own computer** (`--local`): an
open model (Gemma 4 E4B) through the free Ollama app. No answer leaves the
machine, no account or API key is needed, and it works offline after a
one-time download. Gemini on Vertex AI (`--project`) is still here for
clients who are fine with Google Cloud. Results load into BigQuery or any
spreadsheet.

Shown on describe.team/survey/.

**Data honesty.** The 70 answers in `data/sample_responses.csv` were written
for this demo. They are not from real people or a real organisation. Never put
real beneficiary answers through this without the client's written agreement
and without removing names, phone numbers and ID numbers first.

## What's in here

| File | What it does |
|---|---|
| `codebook.json` | 16 themes with Arabic and English labels and a description each, the sentiment scale, and the follow-up rule. Copy and edit per client. |
| `make_sample_data.py` | Writes `data/sample_responses.csv` (the answers) and `data/gold_labels.csv` (how a human coder tagged them). |
| `make_holdout_data.py` | Writes the held-out test: 30 more answers with 8 safety cases (`data/holdout_responses.csv`, `data/holdout_gold.csv`), written after the tool was built. Report accuracy on these. |
| `tag_responses.py` | Sends answers to Gemini in batches of 20 and writes `data/tagged_<model>.csv` plus a long `_long.csv` (one row per theme). Resumes where it stopped. `--local` runs an open model on this computer through Ollama (recommended), `--jev` uses TypeSafe's Jev via OpenRouter, `--laya` the open-source Laya model locally, `--mock` an offline keyword baseline. |
| `add_summaries.py` | Second step for Jev or Laya output: Gemini writes the English summaries and follow-up reasons those models can't write. |
| `evaluate.py` | Scores a tagged file against the gold labels: agreement, per-theme precision and recall, follow-up cases caught, worst disagreements. |
| `bigquery/views.sql` | Views for Looker Studio: theme counts by question, site and gender; sentiment by site; and a follow-up queue that stays out of shared dashboards. |

## Run it in Cloud Shell (about 10 minutes)

1. Open <https://console.cloud.google.com/>, select project **describe-ngo-lab-2026**,
   and click the Cloud Shell icon (top right).
2. Turn on Vertex AI for the project (once):

   ```bash
   gcloud config set project describe-ngo-lab-2026
   gcloud services enable aiplatform.googleapis.com
   ```

3. Get the code and install the one library:

   ```bash
   git clone https://github.com/wafaa-alhayek/DataAnalytics_Automation.git
   cd DataAnalytics_Automation/arabic-survey-coding
   pip install --user -r requirements.txt
   ```

4. Test on 5 answers, then run the rest (the second run skips the first 5):

   ```bash
   python tag_responses.py --project describe-ngo-lab-2026 --limit 5
   python tag_responses.py --project describe-ngo-lab-2026
   ```

   If it says a model is not found, Google has renamed or retired it. Try
   `--model gemini-3.5-flash-lite`, or pick a current Flash model in
   Vertex AI → Model Garden. If it asks for credentials, run
   `gcloud auth application-default login` once.

5. Check quality against the human coding:

   ```bash
   python evaluate.py data/tagged_gemini-3.8-flash.csv
   python tag_responses.py --mock && python evaluate.py data/tagged_keyword-baseline.csv
   ```

   See "Test results" below for measured numbers. The Gemini route has not
   been run against the held-out test yet.

6. Load into BigQuery and build the views:

   ```bash
   bq --location=US mk --dataset describe-ngo-lab-2026:survey_demo
   bq load --replace --source_format=CSV --skip_leading_rows=1 --allow_quoted_newlines \
     survey_demo.tagged data/tagged_gemini-3.8-flash.csv \
     response_id:STRING,question_id:STRING,site:STRING,gender:STRING,answer:STRING,themes:STRING,primary_theme:STRING,sentiment:STRING,needs_followup:INT64,followup_reason:STRING,summary_en:STRING,model:STRING,tagged_at:TIMESTAMP
   bq load --replace --source_format=CSV --skip_leading_rows=1 \
     survey_demo.tagged_long data/tagged_gemini-3.8-flash_long.csv \
     response_id:STRING,question_id:STRING,site:STRING,gender:STRING,theme_code:STRING,theme_ar:STRING,theme_en:STRING,theme_rank:INT64,sentiment:STRING,needs_followup:INT64
   bq query --use_legacy_sql=false < bigquery/views.sql
   ```

7. In Looker Studio, add `survey_demo.theme_counts` as a data source and chart
   `answers` by `theme_ar` (or `theme_en`), with filters for question and site.
   Label the page "Sample data".

## Run it on your own computer (recommended)

Works on Windows, Mac or Linux with 16 GB of memory; no graphics card needed.

1. Install Ollama from <https://ollama.com/download> and open it once.
2. Download the model (6.6 GB, once):

   ```bash
   ollama pull gemma4:e4b
   ```

3. Install Python 3.10 or newer, get this folder, and run a 5-answer test,
   then the rest (the second run skips the first 5). No `pip install` is
   needed for this route:

   ```bash
   python tag_responses.py --local --limit 5
   python tag_responses.py --local
   python evaluate.py data/tagged_gemma4-e4b.csv
   ```

   For a client file: `python tag_responses.py --local --input their_export.csv --out data/client_tagged.csv`.
   The CSV needs `response_id` and `answer` columns; `question_id`,
   `question_text`, `site` and `gender` are used when present.

Speed: about 18 seconds an answer on a 4-core laptop-class CPU, so 1,000
answers take about 5 hours (leave it overnight; it resumes if stopped). A
computer with a graphics card is many times faster.

## Test results (2026-12-22)

Two test sets, both written for this demo and hand-coded; no real person's
words. `data/sample_responses.csv` (70 answers, 3 safety cases) was used while
the prompt, codebook and keyword list were written, so it flatters. The
held-out set `data/holdout_responses.csv` (30 answers, 8 safety cases, Gaza,
Levantine and Jordanian dialect, from `make_holdout_data.py`) was written and
coded before any model saw it. Report the held-out numbers.

Held-out test, 30 answers:

| Tagger | Theme overlap | Sentiment | Safety cases caught | False flags |
|---|---|---|---|---|
| Gemma 4 E4B, local, first run | 74% | 77% | 5 of 8 | 0 |
| Gemma 4 E4B, after widening the follow-up rule (same test, so optimistic) | 75% | 83% | 8 of 8 | 0 |
| Laya 0.6 (open-source decision model), local | 19% | 57% | 0 of 8 | 0 |
| Keyword baseline | 38% | 3% | 0 of 8 | 0 |

Practice set, 70 answers: Gemma 4 E4B (wider rule) 65% themes, 91%
sentiment, 3 of 3 safety cases plus 6 extra flags (a child without insulin, a
missing husband, a pregnant woman who can't reach the clinic, a fearful child,
staff shouting, favouritism: cautious rather than wrong, but someone has to
read them); Laya 32% themes, 40%
sentiment, 0 of 3 safety cases; keyword baseline 79% themes (it was written
from these answers), 0 of 3.

What we learned:

- On the first held-out run Gemma missed three safety cases: child labour
  instead of school, a 15-year-old being married off, and a hint of suicidal
  thoughts. The follow-up rule in `codebook.json` didn't name them. It now
  does, and says "when in doubt, flag". Recheck on each client's own
  hand-coded answers; 8 cases is a small test.
- Small models added OTHER beside real themes; the script now drops OTHER
  whenever another theme is present, as the codebook says.
- Laya, run as `--laya`, does not work for Arabic theme coding: it scored
  below the keyword list. Keep it out of client work.
- Jev (`--jev`) needs a paid OpenRouter key and sends answers off the
  machine. Not tested.

## Compare decision models: Jev and Laya

Jev (TypeSafe, paid API) and Laya (open source, Apache 2.0) don't write text.
They answer typed questions with probabilities: one yes/no per theme, a choice
for the main theme and the sentiment, and a yes/no for follow-up. They are
cheaper or free. Laya was tested on 2026-12-22 and failed (see Test results);
Jev has not been tested.

```bash
# Jev: make a key at openrouter.ai → Keys. About 0.2 cents for the 70 answers.
export OPENROUTER_API_KEY=sk-or-...
python tag_responses.py --jev
python evaluate.py data/tagged_jev-latest.csv

# Laya: free, runs on Cloud Shell's CPU. The first run downloads about 1.3 GB.
pip install --user laya
python tag_responses.py --laya
python evaluate.py data/tagged_laya.csv

# Then add English summaries to whichever one you keep
python add_summaries.py data/tagged_jev-latest.csv --project describe-ngo-lab-2026
```

`--threshold` (default 0.5) sets how sure the model must be before it adds a
theme or a follow-up flag. Lower it if `evaluate.py` shows low recall or missed
follow-up cases; raise it if it adds themes the coder didn't.

Laya runs on your own machine, so client answers never leave it. Jev sends them
to TypeSafe through OpenRouter, and Gemini keeps them in your Google Cloud project.

## Cost

Gemini 3.8 Flash costs $0.75 per million input tokens and $3.75 per million
output tokens (standard tier, global endpoint, price to 31 Dec 2026). A batch of
20 answers uses about 2,000 input and 1,500 output tokens, so the 70 sample
answers cost about 3 cents and 10,000 real answers about $5. The script prints
the token count and estimate at the end of each run. BigQuery storage and
queries here stay inside the free tier.

## Using it for a client

1. Agree the codebook with the client first: start from `codebook.json`, rename
   and merge themes to match their programme and indicators.
2. Hand-code 50 to 100 of their answers (or have their M&E officer do it) into a
   gold file with the same columns as `data/gold_labels.csv`.
3. Run the tagger and `evaluate.py`. Tighten theme descriptions where precision
   or recall is low and rerun on a fresh output file.
4. Every answer flagged for follow-up goes to the client's trained protection or
   safeguarding focal point the same day. The model flags; a person decides.
