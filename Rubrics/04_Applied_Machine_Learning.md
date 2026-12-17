# Applied Machine Learning: Model Design, Training, and Performance Evaluation

*Read from the live course (Master's Degree in AI Capstone, version 1.6.3) on 13 December 2026. Udacity calls this module Project 3; the module number here is ours.*

> **Reading note (workspace, 2026-09-02):** *Accepted Sources* below is illustrative, not a closed
> set. The load-bearing rule is public availability **before this project starts**, academic-use
> appropriate, not synthetic/AI-generated, not reused from Projects 1 or 2. A self-computed corpus
> published (GitHub/Zenodo) before the module begins can satisfy that. Do not treat “must be on
> Kaggle or Data.gov” as the rule. See [`README.md`](README.md).

## Project Overview

### Overview

In this project, you will complete a full machine learning workflow using the modeling skills you developed in your Nanodegree. You will select a dataset, prepare and preprocess the data, build and train a supervised or unsupervised machine learning model, evaluate its performance using appropriate metrics, and communicate your results clearly and professionally.

This project uses only the tools you already know:

* Python
* NumPy
* Pandas
* scikit-learn or PyTorch
* Matplotlib / Seaborn
* Jupyter Notebooks

You are building and evaluating machine learning models in this project. The focus is on understanding the end-to-end ML workflow, making appropriate design decisions, and interpreting model performance rather than maximizing accuracy.

### Why This Project Matters

Machine learning models are only as useful as the reasoning behind their design and evaluation. Employers expect professionals to:

* Select and prepare data appropriately for modeling
* Choose models that fit the problem and data characteristics
* Use evaluation metrics that align with the task and goals
* Interpret model performance honestly and accurately
* Communicate results, tradeoffs, and limitations clearly
* Recognize sources of bias and uncertainty in model outcomes

This project develops the analytical judgment required to move from raw data to evaluated predictive insight, which is foundational for more advanced work in deep learning, generative AI, and agentic systems.

### What You Will Build

You will create:

* A Jupyter Notebook (modeling.ipynb) that loads and preprocesses your dataset, builds and trains a machine learning model, evaluates its performance using appropriate metrics, and includes outputs or visualizations that support interpretation.
* A Machine Learning Analysis Report (module_summary.pdf) that explains your problem, dataset, modeling approach, evaluation results, assumptions, limitations, and potential improvements in clear language for both technical and non-technical audiences. This report must include in-text citations and a References section.

### Citation Expectations

In your Machine Learning Analysis Report, you must use citations when you:

* Refer to machine learning concepts or definitions (such as model types, loss functions, evaluation metrics, or overfitting)
* Justify why a particular model, preprocessing step, or evaluation metric is appropriate
* Discuss best practices related to model evaluation, bias, fairness, or responsible use

You do not need to cite your own code, training results, metrics, or observations that come directly from your notebook outputs and visualizations. Your report must end with a References section that lists all sources you used, such as course materials, textbooks, or official library documentation.

### Submission Instructions

Make sure your submission includes all of the following components.

#### Notebook

* modeling.ipynb runs top to bottom without execution errors
* Dataset loads correctly, and preprocessing steps are clearly shown
* A supervised or unsupervised machine learning model is implemented and trained
* Model evaluation metrics appropriate to the task are computed and reported
* Visualizations or tables supporting model evaluation are included (where appropriate)
* A short notebook summary section is included

#### Machine Learning Analysis Report

* module_summary.pdf is included
* The report contains all required sections:
  * Overview
  * Dataset Description
  * Modeling Approach
  * Results
  * Interpretation for a Non-Technical Audience
  * Limitations and Potential Bias
  * References
* Modeling choices and evaluation results are grounded in the student’s own notebook outputs
* In-text citations are used where required
* References section uses a consistent citation style
* At least two credible sources are cited, with at least one scholarly source

#### Dataset File

* Original dataset file (CSV or other tabular format) is included
* Dataset meets the stated requirements for machine learning

#### requirements.txt

* requirements.txt file is included
* File was generated using: pip freeze > requirements.txt

If all items above are present and complete, the project is ready for submission.

## Environment Setup

### Local Machine Instructions

Before you begin the project, make sure your environment is set up correctly. This will help you avoid errors and ensure your machine learning notebook runs smoothly from start to finish.

* Install Python 3.x You can use any recent version of Python 3 (3.9 or higher).
* Install a notebook environment You may use any of the following:
  * Jupyter Notebook
  * JupyterLab
  * VS Code with the Jupyter Extension
  * Anaconda (includes Jupyter by default)
* Install required Python libraries Make sure the following libraries are installed:
  * NumPy
  * Pandas
  * Matplotlib
  * Seaborn
  * One machine learning library: scikit-learn or PyTorch If you are using Anaconda, many of these libraries may already be available.

### Validate Your Environment

* Open a new Jupyter Notebook.
* Run the following code to confirm core libraries import correctly:

```
import numpy as np
 import pandas as pd
 import matplotlib.pyplot as plt
 import seaborn as sns
```

* Import the machine learning library you plan to use: For scikit-learn:

```
import sklearn
```

Or for PyTorch:

```
import torch
```

* Load your dataset to confirm file access works correctly:

```
df = pd.read_csv("your_dataset.csv")
 df.head()
```

If the imports run without errors and the dataset loads correctly, your environment is ready.

### Create Your requirements.txt File

Before submitting your project, generate a reproducibility file from your environment:

```
pip freeze > requirements.txt
```

This file allows others to rerun your notebook using the same package versions.

## Instructions

### Project 3 — Machine Learning Foundations

Applied Predictive Modeling, Evaluation, and Interpretation

### What You Will Submit:

* modeling.ipynb
* module_summary.pdf
* requirements.txt
* Your dataset file (CSV)

### Project Instructions

#### Task 1 — Define the Problem and Choose Your Dataset

For this project, you must find your own dataset and define a machine learning problem. Selecting an appropriate dataset and framing the problem correctly is part of the assessment.

You must clearly state whether your task is:

* supervised learning (classification or regression), or
* unsupervised learning (such as clustering)

##### Dataset Requirements

Your dataset must:

* Be appropriate for machine learning
* Have at least 500 rows and at least 6 features (columns) to support training and evaluation
* Include a clear target variable (for supervised learning) or meaningful structure (for unsupervised learning)
* Be a CSV file
* Be publicly available and appropriate for academic use
* Not be synthetic or AI-generated
* Not the same dataset used in Projects 1 or 2

##### Accepted Sources

* Kaggle Datasets
* UCI Machine Learning Repository
* Data.gov
* Open government data portals

Download your dataset and place it in the same folder as your notebook.

#### Task 2 — Load and Inspect Your Dataset

In modeling.ipynb:

* Load your dataset
* Display the first few rows using df.head
* Inspect column names and data types
* Briefly note any obvious data quality issues

This ensures you understand the structure of your data before modeling.

#### Task 3 — Data Preparation and Preprocessing

Prepare your dataset for modeling. This may include:

* Handling missing values
* Encoding categorical variables
* Scaling or normalizing features
* Selecting or engineering features

Include short Markdown explanations describing what you did and why.

#### Task 4 — Select and Train a Machine Learning Model

Choose an appropriate machine learning model based on your problem and dataset. Examples include:

* Linear or logistic regression
* Decision trees or ensemble models
* Clustering algorithms (for unsupervised learning)

Train your model using scikit-learn or PyTorch and your prepared data. Clearly show the training process in your notebook.

#### Task 5 — Evaluate Model Performance

Evaluate your model using metrics appropriate for your task. Examples include:

* Accuracy, precision, recall, or F1-score (classification)
* Mean squared error, RMSE or R² (regression)
* Silhouette score or other clustering metrics, or qualitative evaluation (unsupervised learning)

Include numeric results and, where helpful, visualizations that support interpretation.

#### Task 6 — Write a Short Notebook Summary

Add a brief Markdown section (4 to 6 sentences) summarizing:

* The problem you modeled
* The model you chose
* Key performance results
* Any challenges or limitations you observed

This concludes your notebook.

#### Task 7 — Write the Machine Learning Analysis Report with Academic Citations

Create module_summary.pdf with the following sections:

##### Overview

Write 2 to 4 sentences explaining the machine learning problem you addressed, the dataset you used, and the type of model you built. Include the dataset name and source link.

##### Dataset Description

Write 3 to 6 sentences describing:

* What the dataset represents
* Number of rows and columns
* Key features and target variable (if applicable)

##### Modeling Approach

Explain:

* How you prepared the data for modeling
* Why you selected your model
* Why your evaluation metrics were appropriate
* Any assumptions made by the model

##### Results

Summarize model performance and reference specific metrics, tables, or figures from your notebook.

##### Interpretation for a Non-Technical Audience

Explain what the model’s performance means in clear, plain language suitable for readers without a machine learning background.

##### Limitations and Potential Bias

Discuss at least one limitation of your model or dataset and at least one potential source of bias or uncertainty in the results. Describe one step you took or would take to reduce that risk.

##### Citation Requirements

Use academic citations when:

* Defining machine learning concepts or evaluation metrics
* Justifying model or metric selection
* Discussing best practices, bias, or responsible use

Do not cite your own code, training results, or observed metrics.

##### References

Include at least 2 credible sources, at least 1 of which is scholarly, in APA 7 format.

#### Task 8 — Create requirements.txt

Generate your reproducibility file using:

```
pip freeze > requirements.txt
```

This ensures your machine learning workflow can be rerun in an identical environment.

## Project Rubric

Use this project rubric to understand and assess the project criteria.

### Technical Implementation

| Criteria | Submission Requirements |
| --- | --- |
| Notebook Execution | The notebook runs top-to-bottom without errors. All cells execute successfully, and required outputs (metrics, tables, or plots) are generated. |
| Data Preparation and Preprocessing | The dataset is loaded correctly and appropriate preprocessing steps are applied (for example: handling missing values, encoding variables, scaling features where needed). Preprocessing choices are consistent with the model used. |
| Model Selection and Implementation | At least one supervised or unsupervised machine learning model is correctly implemented using scikit-learn or PyTorch. The model choice is appropriate for the problem and dataset. |
| Training and Evaluation | The model is trained successfully and evaluated using at least one appropriate performance metric (for example: accuracy, precision, recall, F1-score, RMSE, or silhouette score). Evaluation results are clearly displayed. |
| Reproducibility | A valid requirements.txt file generated using pip freeze is included, allowing the notebook to be rerun in an equivalent environment. |

### Analytical Reasoning

| Criteria | Submission Requirements |
| --- | --- |
| Evaluation Metrics Justification | module_summary.pdf explains why the chosen evaluation metric(s) are appropriate for the model type, task, and dataset. |
| Results Interpretation | module_summary.pdf interprets the model’s performance using the student’s actual results, explaining what the metrics indicate about model behavior and effectiveness. |
| Model Limitations and Tradeoffs | module_summary.pdf identifies at least one limitation or tradeoff in the model (such as bias, variance, data constraints, or metric limitations) and explains its impact on results. |
| Interpretation for a Non-Technical Audience | module_summary.pdf includes an Interpretation for a Non-Technical Audience section that explains in plain language what the model's performance means, without assuming machine learning background. |
| Report Required Sections | module_summary.pdf contains every required section: Overview, Dataset Description, Modeling Approach, Results, Interpretation for a Non-Technical Audience, Limitations and Potential Bias, and References. |

### Ethical and Responsible Practice

| Criteria | Submission Requirements |
| --- | --- |
| Bias and Responsible Use | module_summary.pdf includes a section that identifies at least one potential source of bias or ethical concern related to the data, model, or evaluation, and describes one step taken or proposed to reduce that risk. |

### Communication and Presentation

| Criteria | Submission Requirements |
| --- | --- |
| Notebook Organization | The notebook uses clear markdown headings and logical structure for data preparation, modeling, evaluation, and outputs. |
| Code Readability and Documentation | Student-written code is readable, reasonably organized, and includes comments or docstrings where appropriate. |
| Written Analysis Quality | module_summary.pdf is clearly written, logically structured, and understandable to both technical and non-technical readers. |
| Use of Citations | module_summary.pdf uses in-text citations when referencing machine learning concepts, best practices, or evaluation methods, and includes a References section in APA 7 format listing at least 2 credible sources, at least 1 of which is scholarly. |
| Notebook Summary | modeling.ipynb ends with a Markdown summary of 4 to 6 sentences covering the problem modeled, the model chosen, key performance results, and challenges or limitations. |

### Problem Framing and Integration

| Criteria | Submission Requirements |
| --- | --- |
| Workflow Completeness and Portfolio Readiness | The submission represents a complete, professional machine learning workflow appropriate for inclusion in a portfolio, demonstrating readiness for more advanced ML, deep learning, or applied AI projects. |
| Dataset Appropriateness | The dataset is the student's own, publicly available and a CSV file. It has at least 500 rows and at least 6 features, a clear target variable (supervised) or meaningful structure (unsupervised), is not synthetic or AI-generated, and is not the dataset used in Project 1 or Project 2. |
| Problem Type Statement | The notebook or module_summary.pdf clearly states whether the task is supervised learning (classification or regression) or unsupervised learning (such as clustering), and the model matches that task type. |
