# Lab 1 — evaluation guidelines

Subject **Прикладне машинне навчання** (ПМН).

Review the submitted Jupyter or Google Colab notebook. Score the two tasks independently. Each task needs a correct pipeline, a relevant results chart, and a final metric on held-out data.

## Task 1 — regression

Mark **CORRECT** when the code builds a regression pipeline for a numeric target, separates training and evaluation data, and fits any learned preprocessing on the training data only. Verify that the code trains a regression model, generates predictions for held-out data, and evaluates them with an appropriate regression metric such as MAE, RMSE, or R².

Accept a chart that presents the regression results, such as a fitted line over the data, predicted versus actual values, or a residual plot.

## Task 2 — classification

Mark **CORRECT** when the code builds a classification pipeline for class labels, separates training and evaluation data, and fits any learned preprocessing on the training data only. Verify that the model, objective, and prediction logic suit the classification problem and that the code evaluates held-out predictions with an appropriate metric such as accuracy, F1, or log loss.

Accept a chart that presents the classification results, such as a confusion matrix, an ROC curve, or a precision-recall curve.

## Reviewing the notebook

- Trace the final metric and chart to the submitted pipeline. Saved notebook outputs count as evidence.
- Judge the code path that produced the reported results. An earlier misplaced or duplicate call can be noted as feedback if a later correct call produces the predictions used for evaluation.
- Count a substantially complete task with minor issues as correct for the base score. Record each issue as feedback. Mark a task incomplete when a core part of the pipeline or the evidence needed to assess it is missing.

## Grading

| Completed tasks | Base score |
|---------------|-----------:|
| Both tasks | 100 |
| Either task | 70 |
| Neither task | Instructor review |

Deduct **5 points per minor issue** from the base score, then apply the lateness cap. For example, if both tasks are complete and each has one minor issue, the task score is **90**. Refer submissions with neither task complete to the instructor before recording a numeric grade.

Apply the [shared lateness cap](../../../README.md#lateness-cap-all-subjects) using `python -m nure_dl grade-cap`. The cap is **100** for up to 14 calendar days after the lab, **90** for 15–42 days, and **80** after 42 days. For resubmissions, use the first Moodle submission date. Submit the lower of the task score and the cap.

Leave a Moodle comment identifying the specific issue for each incorrect task.
