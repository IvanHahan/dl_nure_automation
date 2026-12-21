# Lab 2 — evaluation guidelines

Subject **Прикладне машинне навчання** (ПМН).

Лабораторна робота 2: **Навчання без вчителя та нейронні мережі**.

Review the submitted Jupyter or Google Colab notebook. Score the two parts independently. Each part needs the student’s variant, a correct pipeline, visualization, and results that can be checked from saved outputs.

Identify the variant from the report or notebook. If the report names one variant number, apply that number to both parts unless the notebook clearly implements a different listed variant for one part. Accept PyTorch or TensorFlow for Part 2. Accept a reasonable change to a listed hyperparameter when the method, data, and evaluation stay correct; record the change as feedback.

## Part 1 — unsupervised learning

Mark **CORRECT** when the code loads the variant dataset, prepares the features named in the variant, runs the listed unsupervised method, and shows results that match that method.

| Variant | Dataset | Method | Required evidence |
|--------:|---------|--------|-------------------|
| 1 | `load_iris` | `KMeans(n_clusters=3)` after `StandardScaler` | 2D or PCA plot; clusters compared with true species |
| 2 | `load_wine` | `DBSCAN(eps=0.6, min_samples=5)` after scaling | PCA or t-SNE plot; noise cluster `-1` treated as anomalies |
| 3 | Mall Customers | `AgglomerativeClustering(n_clusters=5)` on Annual Income and Spending Score | Dendrogram and cluster plot |
| 4 | Wholesale Customers | `KMeans(n_clusters=3)` after dropping Region/Channel and log-transform | PCA 2D plot |
| 5 | Credit Card Fraud | `IsolationForest(contamination=0.01)` | Anomalous samples identified; PCA 2D plot of the two classes |
| 6 | `load_breast_cancer` | `PCA(n_components=2)` then `KMeans(n_clusters=2)` | Clusters compared with benign/malignant labels |
| 7 | Weather Data | `DBSCAN(eps=0.5, min_samples=10)` on Temperature, Humidity, Pressure after `MinMaxScaler` | 2D cluster plot |
| 8 | Spotify Songs | `KMeans(n_clusters=5)` on numeric features such as danceability, energy, tempo, and valence | PCA cluster plot |
| 9 | Seeds | `AgglomerativeClustering(n_clusters=3)` after `StandardScaler` | Dendrogram and PCA 2D plot |
| 10 | Human Activity Recognition | `PCA(n_components=30)` then `t-SNE(n_components=2)` | 2D plot and analysis of natural movement groups |

Mark Part 1 incomplete when the method does not match the variant, the dataset does not match, clustering or anomaly labels are produced without the required visualization, or the saved outputs cannot be traced to the submitted code.

## Part 2 — neural networks

Mark **CORRECT** when the code prepares the variant data, builds the listed model family, trains it, and evaluates held-out predictions with a metric that fits the task. Training and test splits, or a train/validation/test split, must be visible. Fit any learned scaler on training data only.

| Variant | Dataset | Model | Required evidence |
|--------:|---------|-------|-------------------|
| 1 | `load_iris` | MLP (`Linear` + `ReLU`), `CrossEntropyLoss` + `Adam` | Test evaluation and confusion matrix |
| 2 | `load_wine` | MLP, `CrossEntropyLoss` + `Adam` | Test evaluation |
| 3 | CIFAR-10 | CNN (`Conv2d`, `MaxPool2d`, `Linear`) | Accuracy monitoring and example predictions |
| 4 | Fashion MNIST | CNN | Loss/accuracy tracking, test evaluation, confusion matrix |
| 5 | Cats vs Dogs | CNN with image augmentation via `ImageFolder` | Validation monitoring and test results |
| 6 | California Housing | MLP regression, `MSELoss` + `Adam` | Test MSE and R² |
| 7 | Flowers 102 | Pretrained ResNet or VGG with a replaced classifier head | Fine-tuning accuracy on a test set |
| 8 | `load_breast_cancer` | MLP | Test evaluation |
| 9 | Fashion MNIST | Basic CNN | Loss/accuracy tracking and test accuracy |
| 10 | Titanic | MLP after encoding categories, filling missing values, and scaling | Test evaluation |

Accept a chart or printed metric that comes from the trained model. A Colab link without the notebook, or a notebook with empty outputs, is incomplete.

## Reviewing the notebook

- Trace metrics and charts to the submitted pipeline. Saved notebook outputs count as evidence.
- Judge the code path that produced the reported results. An earlier misplaced or duplicate call can be noted as feedback if a later correct call produces the predictions used for evaluation.
- Count a substantially complete part with minor issues as correct for the base score. Record each issue as feedback. Mark a part incomplete when a core step or the evidence needed to assess it is missing.

Minor issues include a missing report section, a missing comment on a main step, an unscaled feature set when scaling was required and the result is still interpretable, or a listed plot replaced by an equivalent chart of the same result.

The report should contain the work title and variant, the goal, a short dataset description, commented code for the main steps, results, and conclusions.

## Grading

| Completed parts | Base score |
|-----------------|-----------:|
| Both parts | 100 |
| Either part | 70 |
| Neither part | 0 |

Deduct **5 points per minor issue** from the base score, then apply the lateness cap. For example, if both parts are complete and each has one minor issue, the task score is **90**.

Apply the [shared lateness cap](../../../README.md#lateness-cap-all-subjects) using `python -m nure_dl grade-cap`. The cap is **100** for up to 14 calendar days after the lab, **90** for 15–42 days, and **80** after 42 days. For resubmissions, use the first Moodle submission date. Submit the lower of the task score and the cap.

Leave a Moodle comment identifying the specific issue for each incorrect or deducted part.
