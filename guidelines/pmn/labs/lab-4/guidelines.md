# Lab 4 — evaluation guidelines

Subject **Прикладне машинне навчання** (ПМН).

Лабораторна робота 4: **Обробка природної мови за допомогою трансформерів**.

Review the submitted Jupyter or Google Colab notebook. The lab is one transformer task for the student’s variant.

## Task — transformer fine-tuning

Mark **CORRECT** when the notebook:

1. Loads the variant dataset, or another dataset that matches the same task type named in the variant.
2. Fine-tunes a transformer from the allowed set: BERT, RoBERTa, DistilBERT, XLM-R, T5, FLAN-T5, or GPT-2. A close equivalent named in the variant, such as GPT-Neo for dialog or continuation, is acceptable.
3. Evaluates the fine-tuned model with the metric that fits the task: F1 or accuracy for classification and token classification, ROUGE or BLEU for summarization and paraphrasing, and a generation metric or perplexity for language modeling when the variant asks for generated text.
4. Runs inference on custom or held-out examples and shows the variant’s required outputs.

Prompt-only use of a pretrained model, with no fine-tuning on the chosen dataset, is incomplete.

| Variant | Task | Expected model | Required evidence |
|--------:|------|----------------|-------------------|
| 1 | NER on `conll2003` or `lang-uk/ner-uk` | `bert-base-cased` or `xlm-roberta-base` | Entity highlighting; confusion matrix; typical errors |
| 2 | Sentiment on `sst2`, `tweet_eval`, or a CSV | `distilbert-base-uncased` | Accuracy and F1; confusion matrix; prediction examples |
| 3 | Topic classification on `ag_news` or `yelp_review_full` | BERT or RoBERTa | Confusion matrix; class distribution; error examples |
| 4 | Summarization on `cnn_dailymail`, `xsum`, or articles | `t5-small` or `flan-t5-base` | Source-to-summary pairs; ROUGE; generation errors |
| 5 | Dialog generation on `daily_dialog` or `blended_skill_talk` | GPT-2 or GPT-Neo | Prepared dialogs; generations at different temperature or top-p |
| 6 | Toxicity on `jigsaw_toxicity` | BERT or RoBERTa | Per-class F1; analysis of toxic error cases |
| 7 | POS tagging on `conll2003` or `universal_dependencies` | BERT or XLM-R | POS highlighting; per-tag accuracy or F1 |
| 8 | Text continuation on `wikitext-2`, `oscar`, or a custom corpus | GPT-2 or GPT-Neo | Generations at different temperatures; greedy vs beam search |
| 9 | Paraphrase on `glue/mrpc`, `paws-x`, or custom pairs | FLAN-T5 or T5-base | Source-to-paraphrase pairs; BLEU or ROUGE |
| 10 | Intent classification on `clinc_oos`, `banking77`, or a custom set | BERT, DistilBERT, or RoBERTa | Confusion matrix; intent-class distribution; error examples |

For NER, entity-level F1 is the preferred score when it is reported. Token F1 or accuracy is enough if the notebook still shows highlighted entities and errors.

Mark the task incomplete when fine-tuning is missing, the metric does not match the task, custom or held-out inference is missing, or the outputs cannot be traced to the submitted code.

## Reviewing the notebook

- Trace metrics and examples to the submitted pipeline. Saved notebook outputs count as evidence.
- Judge the code path that produced the reported results.
- Count a substantially complete task with minor issues as correct for the base score. Record each issue as feedback. Mark the task incomplete when a core step or the evidence needed to assess it is missing.

Minor issues include a missing extra visualization from the variant table when the metric and inference examples are present, a nearby dataset that still matches the task type, or a missing report section.

The report should contain the work title and variant, the goal, a short dataset description, commented code for the main steps, results, and conclusions.

## Grading

| Task result | Base score |
|-------------|-----------:|
| Core fine-tuning pipeline complete | 100 |
| Core pipeline or required evidence missing | 0 |

Deduct **5 points per minor issue** from the base score, then apply the lateness cap. For example, a complete pipeline with two minor issues scores **90**.

Apply the [shared lateness cap](../../../README.md#lateness-cap-all-subjects) using `python -m nure_dl grade-cap`. The cap is **100** for up to 14 calendar days after the lab, **90** for 15–42 days, and **80** after 42 days. For resubmissions, use the first Moodle submission date. Submit the lower of the task score and the cap.

Leave a Moodle comment identifying the specific issue for each missing, incorrect, or deducted requirement.
