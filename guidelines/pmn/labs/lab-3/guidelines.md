# Lab 3 — evaluation guidelines

Subject **Прикладне машинне навчання** (ПМН).

Лабораторна робота 3: **Детекція об'єктів**.

Review the submitted Jupyter or Google Colab notebook. The lab is one detection task for the student’s variant.

## Task — object detection

Mark **CORRECT** when the notebook:

1. Loads the variant dataset, or a documented subset of it, and prepares bounding-box annotations in the format required by the chosen detector.
2. Trains or fine-tunes a detection model. Allowed families include YOLOv5, YOLOv8, YOLOv9, Faster R-CNN, Mask R-CNN, SSD, RetinaNet, EfficientDet, DETR, and RT-DETR. Inference with an unmodified pretrained model and no training on the variant data is incomplete.
3. Runs the trained model on held-out images and draws predictions with boxes and class names or confidence, as the variant requires.
4. Reports **mAP**, or an equivalent detection-metric computation that produces mAP, on held-out data.

A low mAP still counts as correct when the training loop, held-out evaluation, and visualizations are present. Do not invent a numeric mAP pass mark.

| Variant | Dataset | Training target | Extra evidence beyond boxes |
|--------:|---------|-----------------|-----------------------------|
| 1 | CUB-200 | Multiclass bird-species detector | Species names on predictions; class distribution in the dataset |
| 2 | PKLot | Detector for class `car` | Threshold filtering; occupied parking-space count |
| 3 | WIDER FACE | Detector for class `face` | Confidence and coordinates of each face |
| 4 | GTSDB | Multiclass traffic-sign detector | Class names; mAP |
| 5 | iWildCam | Multiclass animal detector | Animal classes; appearance-frequency statistics |
| 6 | Fruits 360 | Instance segmentation: masks, class, and boxes | Segmentation masks; fruit counts by class |
| 7 | BDD100K | Detector for `bicycle` and `person` | Cyclist count; IoU quality estimate |
| 8 | Cityscapes | Detector for class `pedestrian` | Precision and recall; comparison of several thresholds |
| 9 | MVTec AD | Detector for defect classes | True and false positives; precision, recall, and F1 |
| 10 | COCO person | Fine-tuned detector for class `person` | Confidence scores; person count |

Variant 1 requires a multiclass species model. A one-class bird detector is incomplete for that variant.

Mark the task incomplete when training is missing, predictions are shown without boxes, mAP or an equivalent held-out detection score is missing, variant 6 has no masks, or the outputs cannot be traced to the submitted code.

## Reviewing the notebook

- Trace metrics and visualizations to the submitted pipeline. Saved notebook outputs count as evidence.
- Judge the code path that produced the reported results.
- Count a substantially complete task with minor issues as correct for the base score. Record each issue as feedback. Mark the task incomplete when a core step or the evidence needed to assess it is missing.

Minor issues include a missing extra plot from the variant table when boxes, classes, and mAP are present; training on a subset without stating the subset size; or a missing report section.

The report should contain the work title and variant, the goal, a short dataset description, commented code for the main steps, results, and conclusions.

## Grading

| Task result | Base score |
|-------------|-----------:|
| Core detection pipeline complete | 100 |
| Core pipeline or required evidence missing | 0 |

Deduct **5 points per minor issue** from the base score, then apply the lateness cap. For example, a complete pipeline with two minor issues scores **90**.

Apply the [shared lateness cap](../../../README.md#lateness-cap-all-subjects) using `python -m nure_dl grade-cap`. The cap is **100** for up to 14 calendar days after the lab, **90** for 15–42 days, and **80** after 42 days. For resubmissions, use the first Moodle submission date. Submit the lower of the task score and the cap.

Leave a Moodle comment identifying the specific issue for each missing, incorrect, or deducted requirement.
