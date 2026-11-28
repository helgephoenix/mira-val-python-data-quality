# Synthetic Text Insights — offline demo

Independent, **synthetic** Python 3.10+ proof of concept for inspecting a small CSV text column and exporting a reviewable report. No customer data, cloud services, APIs, models, tokens or credentials are used.

The tool performs Unicode tokenization, simple keyword-frequency extraction and a tiny English positive/negative cue-list heuristic. It is **not** a trained sentiment classifier, not multilingual sentiment analysis, and does **not** implement topic modelling, entity extraction, vector embeddings or a production dashboard. Sentiment accuracy has not been measured.

## Run

```bash
cd synthetic_text_insights
python text_insights.py sample_tickets.csv output.json
python export_insights.py output.json output.csv summary.json
python test_text_insights.py
python test_export_insights.py
```

The CSV input must include a `text` column. Output is a JSON record list, a CSV of per-row cues/keywords, and a JSON summary. Scripts refuse to overwrite the input path. Tests use temporary fixtures; **10 original analyzer tests and 5 exporter tests passed locally on Acer before publication**. No hosted CI run is claimed.

## What a paid project would need

A real customer would provide an authorized anonymized sample, language requirements, a field schema, cleaning rules, acceptance criteria, and their permitted dependencies. Production NLP may need a trained model, language-specific tokenization and independently measured accuracy. This repository is technical evidence only, **not a paid client delivery**.

Project: Mira Val. See [the other synthetic data-quality demos](../README.md).
