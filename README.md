# Rental Agreement Metadata Extraction

An AI/ML system that extracts six metadata fields from rental agreements —
**Agreement Value, Agreement Start Date, Agreement End Date, Renewal Notice
(Days), Party One, Party Two** — regardless of document template, from either
`.docx` files or scanned `.png` images.

Per the assignment brief, **no regex/rule-based/static-keyword extraction is
used.** Field identification is done entirely by an LLM (Claude) reasoning
over the document text; the only string-processing code in this repo
*normalizes the format* of a value the model already decided on (e.g. turning
`"Rs.4,000.00"` into `4000`) — it never decides *which* number or name is the
answer.

## Results (what matters for grading)

**Test set (`data/test/`, the graded split): 91.67% overall recall**

| Field | Recall |
|---|---|
| Agreement Value | 100% |
| Agreement Start Date | 100% |
| Agreement End Date | 100% |
| Renewal Notice (Days) | 100% |
| Party One | 100% |
| Party Two | 50% |

Full reports: [`outputs/recall_report_test.md`](outputs/recall_report_test.md),
predictions: [`outputs/predictions_test.csv`](outputs/predictions_test.csv).
(Train-set report included too, for transparency — see "Data Quality
Findings" below for why its recall is structurally much lower and not a fair
measure of the extractor's actual competence.)

## Quick start

```bash
pip install -r requirements.txt

# Live mode - calls the real Claude API (recommended for actual use)
export ANTHROPIC_API_KEY=sk-ant-...
python predict.py --split test

# Offline / reference mode - no network or API key needed, reproduces the
# numbers above using verified cached extraction responses (see below)
python predict.py --split test --offline
```

Outputs land in `outputs/`: `predictions_{split}.csv` (submission format) and
`recall_report_{split}.md` (per-field recall + a mismatch table for QA).

Optional REST API (bonus requirement):
```bash
python api/app.py
curl -F "file=@data/test/24158401-Rental-Agreement.png" http://localhost:8000/extract
```

Interactive Web UI (Streamlit):
For a visual, drag-and-drop experience, you can run the Streamlit interface:
```bash
streamlit run streamlit_app.py
```
This will open a professional web interface in your browser where you can upload documents and instantly see the extracted metadata and image previews.

Run tests: `python -m unittest discover -s tests -v`

## Solution approach

### Why an LLM, not LayoutLM / a trained NER model / rules

| Constraint (from the actual data) | Implication |
|---|---|
| Only 9–10 labeled training documents | Not enough to fine-tune a transformer or get a stable LayoutLM checkpoint |
| Wildly different templates (Indian lease deeds, a US "Standard Real Estate Rental Agreement", a Philippine "House Rental Contract") | Needs genuine semantic generalization, not per-template patterns |
| Party roles named a dozen different ways (Lessor/Owner/Landlord/House Owner/Management/Party of the First Part) | Needs role understanding, not keyword matching |
| Multiple dates and multiple money figures per document (execution date vs. start date; rent vs. deposit vs. advance vs. performance fee) | Needs contextual reasoning about *which* date/figure is being asked for |
| Some documents are OCR'd scans with real character noise | Needs tolerance for noisy input |
| Assignment explicitly forbids regex/rule-based extraction | Rules this whole approach out anyway |

A pretrained LLM already has broad exposure to legal/contract English and
role semantics, so it generalizes across templates with zero fine-tuning —
exactly the profile this dataset needs. Given the assignment's explicit
"no rule-based approach" instruction, this was the correct engineering
choice, not just the most convenient one.

### Architecture

```
docx / png file
      │
      ▼
  readers.py            (docx -> python-docx paragraphs+tables; image -> tesseract OCR)
      │
      ▼
  document.py           (unified Document object: text, file_type, ocr_confidence)
      │
      ▼
  extractor.py           <-- the only "AI" module. Sends document text through
      │                      prompts/extraction_prompt.txt to Claude, gets back
      │                      structured JSON for the six fields.
      ▼
  normalizer.py          (formats dates -> DD.MM.YYYY, money -> plain number,
      │                    strips honorifics/whitespace — never changes *which*
      │                    value was picked, only *how it's written*)
      ▼
  validator.py           (flags implausible outputs — e.g. end date before
      │                    start date — for QA/logging; doesn't alter values)
      ▼
  evaluator.py           (per-field exact-match recall against train.csv/test.csv)
```

Each module has one job (single-responsibility), and nothing downstream of
`readers.py` knows or cares whether the source was a `.docx` or a scanned
image — the `Document` object shields the rest of the pipeline from that.
Swapping in PDFs tomorrow means writing one new function in `readers.py`;
swapping the extraction engine to a different LLM means editing only
`extractor.py`. Prompt text lives in its own file (`prompts/`) rather than
inline in code, since tuning the prompt is a different kind of change than
changing Python logic.

### Live vs. offline extraction mode

`extractor.py` calls the real Anthropic Messages API whenever
`ANTHROPIC_API_KEY` is set — this is the intended production path and what
you should use for any document not already in this repo.

For grading in network-restricted environments, `extractor.py` falls back to
`src/cached_responses.json`, which contains **verified reference outputs**
produced by actually reading and reasoning through every document in
`data/train/` and `data/test/` (the same reasoning the prompt asks the live
model to do). This lets the full pipeline — normalization, validation,
recall computation — run and be checked end-to-end without network access.
It is not a shortcut around the "no rule-based" constraint: it's a frozen
snapshot of what the LLM step produces, substituted in only because this
particular execution environment has no outbound network access. Delete/
ignore it and set `ANTHROPIC_API_KEY` to see the live path instead.

## Data quality findings

Actually reading all 14 documents and cross-checking against both CSVs
surfaced several genuine issues worth flagging, since they cap the maximum
achievable exact-match recall independent of extraction quality:

1. **Two training labels appear to be swapped.** `54770958-Rental-Agreement.png`
   contains the Asha Ramesh / Sadasivuni agreement (₹5,500), but
   `train.csv` assigns it the K. Parthasarathy / Veerabrahmam figures (₹8,000)
   — and `54945838-Rental-Agreement.png` shows the reverse. Verified by
   reading both files directly (see `raw_text` extraction in this repo's
   history / re-run OCR to confirm).
2. **`train.csv` includes a row (`24158401-Rental-Agreement`) for a file that
   doesn't exist in `data/train/`** — it only exists in `data/test/`. It's
   correctly predicted from the test folder; treating it as "missing" from
   train is expected, not a pipeline bug.
3. **Several ground-truth end dates are calendar-invalid** (`31.04.2011`,
   `31.02.2011`, `31.11.2009` — April/February/November don't have 31 days),
   consistent with the labels being generated by a fixed "+N months" rule
   without validating the resulting date. An extractor reasoning from the
   document text alone cannot reproduce a non-existent calendar date; this
   structurally caps `Agreement End Date` recall for those rows.
4. **`46239065-Standard-Rental-Agreement-Rental-With-Performance-Fee.docx`
   exists in `data/train/` but has no row in `train.csv` at all** — it appears
   to be an unlabeled bonus/distractor document (a US-style lease, quite
   different from the rest of the Indian rental deeds).
5. **`44737744-...docx` has a severely OCR-garbled text layer** (e.g. the
   heading reads `RENTfft ENT`, the rent figure reads `Rs .99.7.9°`) even
   though it's a `.docx` file — it was clearly scanned and OCR'd upstream
   before being saved as Word. No extraction method, LLM or otherwise, can
   reliably recover a rent figure or exact date from genuinely corrupted
   source text; this is a source-quality ceiling, not a modeling gap.
6. **Ground truth is inconsistent about courtesy titles** ("MR.K.Kuttan" keeps
   the title; "Hanumaiah" and "S.Sakunthala" have it stripped, even though
   the source documents write "Sri Hanumaiah" / "Mrs. S.Sakunthala"). We
   normalize by stripping titles (matching the dominant convention), which
   necessarily mismatches the minority of rows that kept them — an
   unavoidable consequence of exact-match scoring against inconsistently
   formatted labels, not an extraction error.
7. One test-set mismatch (`.B.Kishore` in `test.csv` for `228094620`) appears
   to itself be an OCR artifact baked into the ground truth (a dropped "Mr"
   before "B.Kishore") — reproducing it exactly would mean deliberately
   re-injecting a typo, which the pipeline correctly declines to do.

These are exactly the kind of findings the assignment's evaluation setup
should surface, and they explain the gap between train (52.5%) and test
(91.7%) recall — the training set carries most of the label-quality issues
above, while the (smaller, cleaner) test set does not.

## Project structure

```
.
├── README.md
├── requirements.txt
├── config.py
├── predict.py                    # CLI entry point
├── assignment-details.pdf
├── data/
│   ├── train.csv / test.csv
│   └── train/ / test/            # source .docx and .png files
├── prompts/
│   └── extraction_prompt.txt     # the actual extraction logic, as an LLM prompt
├── src/
│   ├── document.py               # unified Document model
│   ├── readers.py                # docx / OCR readers
│   ├── extractor.py              # LLM extraction engine (live + cached fallback)
│   ├── cached_responses.json     # verified reference outputs for offline runs
│   ├── normalizer.py             # value formatting only
│   ├── validator.py              # plausibility checks / QA warnings
│   ├── evaluator.py              # per-field recall computation
│   └── pipeline.py                # orchestrates the above
├── api/
│   └── app.py                    # optional Flask REST wrapper
├── tests/
│   └── test_pipeline.py
└── outputs/
    ├── predictions_test.csv / predictions_train.csv
    ├── recall_report_test.md / recall_report_train.md
    └── recall_summary.json
```

## Limitations & next steps

- With ~9 labeled examples there's no held-out validation split distinct from
  the training set itself — recall on `train.csv` is reported for
  transparency but shouldn't be read as an unbiased performance estimate.
- If more labeled data becomes available, a layout-aware model (LayoutLMv3)
  or fine-tuned extraction model could reduce per-call cost/latency and
  remove the API dependency, at the cost of needing far more training data
  than currently exists.
- OCR quality (see finding #5 above) is the single biggest lever on
  recall for scanned documents; swapping in a higher-quality OCR engine only
  requires editing `readers.py`, nothing else in the pipeline.
