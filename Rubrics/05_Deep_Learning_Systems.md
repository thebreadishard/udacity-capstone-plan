# Deep Learning Systems

*Read from the live course (Master's Degree in AI Capstone, version 1.6.3) on 13 December 2026. Udacity calls this module Project 4; the module number here is ours.*

> **Reading note (workspace, 2026-09-02):** This module has **no** *Accepted Sources* list. Do not
> import Module 03/04’s Kaggle/UCI/Data.gov bullets into this file. The load-bearing rule is public
> availability **before this project starts**, academic-use appropriate, not synthetic/AI-generated,
> not reused from a prior capstone project. Standard benchmarks and curated real-world datasets are
> explicitly allowed; a self-computed corpus published (GitHub/Zenodo) before the module begins can
> satisfy that. See [`README.md`](README.md).

## Project Overview

### Overview

In this project, you will complete a deep learning experiment workflow using the deep learning skills you developed in your Nanodegree. You will choose a problem domain (image, text, or sequence), select a dataset, build and train a neural network model, run one controlled comparison (changing exactly one major aspect, either an architecture choice or a hyperparameter), evaluate performance, and communicate what you learned clearly and professionally.

This project uses only the tools you already know:

* Python
* NumPy
* Pandas
* PyTorch
* Matplotlib / Seaborn
* Jupyter Notebooks

You are training deep learning models in this project. The focus is on correct implementation, experimental reasoning, and honest interpretation of results rather than maximizing performance.

### Why This Project Matters

Deep learning work is judged by experimentation quality, not just final accuracy. Employers expect professionals to:

* Implement neural networks correctly and train them reliably
* Choose architectures that match the data type (CNN, RNN, Transformer)
* Run controlled experiments to compare design choices
* Track training behavior (loss curves, overfitting, stability)
* Evaluate with appropriate metrics and interpret tradeoffs
* Communicate findings for both technical and non-technical readers
* Identify limitations, bias, and failure cases

This project develops the applied-research mindset needed for advanced modeling and prepares you for generative systems and agentic workflows later in the capstone.

### What You Will Build

You will create:

* A Jupyter Notebook (deep_learning.ipynb) that:
* loads and preprocesses your dataset
* defines and trains a deep learning model (CNN, RNN, or Transformer)
* runs one controlled comparison experiment that changes exactly one major aspect (for example: a baseline vs a tuned learning rate, or Model A vs Model B that differ in one architecture choice)
* evaluates model performance with appropriate metrics
* includes training outputs and visualizations (for example: training/validation curves, confusion matrix where appropriate, example predictions, error cases)
* A Deep Learning Systems Analysis Report (module_summary.pdf) that explains:
* the task and why it matters
* the dataset and how you prepared it
* your model design and training setup
* your comparison experiment design
* results, tradeoffs, and interpretation for technical and non-technical audiences
* limitations, bias/data concerns, and next steps This report must include in-text citations and a References section.

### Citation Expectations

In your Deep Learning Systems Analysis Report, you must use citations when you:

* refer to deep learning concepts or definitions (for example: overfitting, regularization, convolution, attention, embeddings, sequence modeling)
* justify architectural choices (why CNN vs RNN vs Transformer fits your data)
* justify training decisions (optimizer choice, learning rate, batch size, augmentation, early stopping, etc.)
* justify evaluation metrics or responsible-use considerations (bias, fairness, uncertainty, data quality)

You do not need to cite your own code, training results, metrics, plots, or observations that come directly from your notebook outputs. Your report must end with a References section listing all sources you used (course materials, textbooks, and official documentation are acceptable).

### Academic Integrity Expectations

This project is designed to be difficult to complete well without doing the work:

* Your report must reference your own results (your metrics, your plots, your comparison outcomes, your observed failure cases).
* Your comparison experiment must be controlled (you must state what changed and what stayed the same).
* Your discussion must include at least one specific example of model behavior drawn from your outputs (for example: misclassified examples, unstable training, clear overfitting, or a metric tradeoff).

### Submission Instructions

Make sure your submission includes all of the following components.

#### Notebook

* deep_learning.ipynb runs top to bottom without execution errors
* Dataset loads correctly, and preprocessing steps are clearly shown
* A baseline deep learning model (CNN, RNN, or Transformer) is fully implemented in PyTorch
* One controlled experimental comparison is performed, changing exactly one major aspect
* Training behavior is documented with appropriate outputs (for example, loss curves or metric plots)
* Evaluation metrics appropriate to the task are computed and reported
* A short notebook summary section is included

#### Deep Learning Systems Analysis Report

* module_summary.pdf is included
* Report contains all required sections:
* Report Overview
* Dataset and Task Description
* Model Architecture and Design Decisions
* Experimental Comparison
* Results and Interpretation
* Limitations and Risks
* Ethical and Responsible Use
* Future Improvements
* References
* Architectural and training decisions are justified using the student’s own experimental results
* At least one concrete example of model behavior is discussed (for example, overfitting, instability, or error cases)
* In-text citations are used where required
* References section uses a consistent citation style
* At least two credible sources are cited, with at least one scholarly source

#### Dataset

* Dataset files are included, or access instructions are clearly documented
* Dataset is appropriate for the chosen deep learning task and has at least 1,000 samples
* Dataset is not synthetic, AI-generated, or reused from a prior capstone project

#### requirements.txt

* requirements.txt file is included
* File was generated using: pip freeze > requirements.txt

If all items above are present and complete, the project is ready for submission.

## Environment Setup

### Local Machine Instructions

Before you begin the project, make sure your environment is set up correctly. This will help you avoid errors and ensure your deep learning notebook runs smoothly from start to finish.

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
* PyTorch If you are using Anaconda, many of these libraries may already be available.

### Validate Your Environment

* Open a new Jupyter Notebook.
* Run the following code to confirm required libraries import correctly:

```
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import torch
```

* Confirm PyTorch can detect your device:

```
device = "cuda" if torch.cuda.is_available() else "cpu"
device
```

* Confirm you can open one file from your own dataset, using the loader that fits your data (for example, open one image, text file or sequence file). If your dataset is tabular, you can check it like this:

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

### Project 4 — Deep Learning Systems

Advanced Neural Architectures, Experimental Comparison, and Interpretation

### What You Will Submit:

* deep_learning.ipynb
* module_summary.pdf
* requirements.txt
* Your dataset files or documented dataset access instructions

### Project Instructions

#### Task 1 — Define the Problem and Choose Your Dataset

For this project, you must select a dataset and define a deep learning problem appropriate for advanced neural architectures. Dataset selection and problem framing are part of the assessment.

You must clearly state which type of deep learning task you are addressing:

* Image-based tasks using a Convolutional Neural Network (CNN), or
* Sequential or time-series tasks using a Recurrent Neural Network (RNN), or
* Text or sequence modeling tasks using a Transformer

##### Dataset Requirements

Your dataset must:

* Be appropriate for deep learning in your chosen domain
* Contain at least 1,000 samples to support training and evaluation
* Be publicly available and appropriate for academic use
* Not be synthetic or AI-generated
* Not be reused from any previous capstone project

You may use standard benchmark datasets or curated real-world datasets. Clearly document how the dataset was obtained and prepared.

#### Task 2 — Load and Inspect Your Dataset

In deep_learning.ipynb:

* Load your dataset
* Display representative samples (for example, images, sequences, or text entries)
* Inspect input shapes, labels (if applicable), and data types
* Briefly note any data quality or preprocessing considerations

This ensures you understand how your data will flow into the model.

#### Task 3 — Implement a Baseline Deep Learning Model

Using PyTorch, implement a baseline deep learning model appropriate for your task.

Your notebook must include:

* The full model architecture definition
* A brief Markdown explanation of key design choices (layers, activations, outputs)
* Training code using an appropriate loss function and optimizer
* Evidence of training progress, such as loss curves or performance metrics over epochs

The goal is a correct and reasonable baseline, not maximum performance.

#### Task 4 — Conduct an Experimental Comparison

Create a second experimental configuration by changing exactly one major aspect of your baseline model. Choose one of the following:

* Model architecture (for example, depth, width, or layer type)
* Training hyperparameters (for example, learning rate, batch size, or number of epochs)
* Regularization or optimization strategy (for example, dropout or optimizer choice)

Clearly document in your notebook:

* What was changed
* Why this change was selected
* How the experimental setup differs from the baseline

#### Task 5 — Evaluate and Compare Model Performance

Evaluate both the baseline model and the modified model using metrics appropriate for your task.

Your notebook must include:

* Quantitative evaluation results for both models
* Visualizations where appropriate (for example, loss curves, accuracy plots, or validation metrics)
* A direct comparison that highlights performance differences or trade-offs

High accuracy is not required. Correct evaluation and thoughtful comparison are the focus.

#### Task 6 — Write a Short Notebook Summary

Add a brief Markdown section (4 to 6 sentences) summarizing:

* The task and dataset used
* The baseline and experimental models
* The most important performance differences observed
* Any challenges or unexpected outcomes

This concludes your notebook.

#### Task 7 — Write the Deep Learning Systems Analysis Report with Academic Citations

Create module_summary.pdf with the following sections.

##### Report Overview

Write 2 to 4 sentences explaining the problem you addressed, the dataset used, and the type of deep learning model implemented.

##### Dataset and Task Description

Describe what the dataset represents, its size, and how it supports the chosen deep learning task.

##### Model Architecture and Design Decisions

Explain the baseline model architecture and the reasoning behind your design choices.

##### Experimental Comparison

Describe the experimental change you introduced and why it was a meaningful comparison.

##### Results and Interpretation

Summarize the evaluation results and interpret performance trade-offs between the baseline and experimental models. Include at least one specific example of model behavior from your own outputs (for example, misclassified examples, unstable training, or clear overfitting).

##### Limitations and Risks

Discuss limitations of the dataset, architecture, training setup, or evaluation approach.

##### Ethical and Responsible Use

Identify at least one potential ethical concern, bias, or misuse risk related to the model or application domain.

##### Future Improvements

Describe realistic next steps that could improve the system with additional time, data, or resources.

##### References

Include at least 2 credible sources, at least 1 of which is scholarly, in APA 7 format.

Use citations when referencing deep learning concepts, architectural patterns, training practices, or ethical considerations. Do not cite your own code or experimental outputs.

#### Task 8 — Create requirements.txt

Generate your reproducibility file using:

```
pip freeze > requirements.txt
```

This ensures your deep learning workflow can be rerun in an identical environment.

## Project Rubric

Use this project rubric to understand and assess the project criteria.

### Technical Implementation

| Criteria | Submission Requirements |
| --- | --- |
| Notebook Execution | The notebook runs top-to-bottom without errors. All cells execute successfully and produce expected outputs such as training logs, metrics, or plots. |
| Problem Definition & Dataset Selection | The notebook clearly states the deep learning task type (CNN, RNN, or Transformer). The chosen dataset is appropriate for the task, contains at least 1,000 samples, is publicly available, is not synthetic or AI-generated, and has not been reused from a previous capstone project. Dataset access and sourcing are documented. |
| Dataset Handling | The dataset is loaded correctly and prepared in a form suitable for the chosen deep learning task (image, sequence, or text). Representative samples (for example, images, sequences, or text entries) are displayed, and input shapes and labels are inspected. |
| Baseline Model Implementation | A deep learning model (CNN, RNN, or Transformer) is correctly implemented in PyTorch, with an architecture appropriate to the task and data. The full architecture definition is shown in the notebook, with a brief Markdown explanation of key design choices (layers, activations, outputs). |
| Model Training | The model is trained using an appropriate loss function and optimizer. Training behavior is observable through metrics or logs (for example, loss curves). |
| Experimental Comparison Implementation | A second experimental configuration is implemented that differs from the baseline in exactly one major aspect (architecture, hyperparameter, or training strategy). The notebook documents what was changed, why that change was chosen, and how the experimental setup differs from the baseline. |
| Model Evaluation & Comparison | Both models are evaluated using metrics appropriate for the task. Quantitative results for both models are reported. Visualizations such as loss curves or accuracy plots are included where appropriate. A direct comparison highlights performance differences or trade-offs between the two configurations. |
| Notebook Summary | A Markdown section of 4–6 sentences is included that covers: the task and dataset used, the baseline and experimental models, the most important performance differences observed, and any challenges or unexpected outcomes. |

### Analysis Report

| Criteria | Submission Requirements |
| --- | --- |
| Report Overview | The report opens with 2–4 sentences that clearly state the problem addressed, the dataset used, and the type of deep learning model implemented. |
| Dataset & Task Description | The report describes what the dataset represents, its size, and how it supports the chosen deep learning task. |
| Model Architecture & Design Decisions | The report explains the baseline model architecture and provides clear reasoning behind key design choices such as layer types, depth, activations, and output format. |
| Experimental Comparison (Report) | The report describes the experimental change introduced and explains why it constitutes a meaningful comparison relative to the baseline. |
| Results & Interpretation | The report summarizes evaluation results and interprets performance trade-offs between the baseline and experimental models with analytical depth beyond simply restating numbers. It discusses at least one specific example of model behavior from the student's own outputs (for example, misclassified examples, unstable training, or clear overfitting). |
| Limitations & Risks | The report discusses specific limitations of the dataset, architecture, training setup, or evaluation approach with concrete examples. |
| Ethical & Responsible Use | The report identifies at least one potential ethical concern, bias, or misuse risk that is specific and plausible given the model and application domain. |
| Future Improvements | The report describes realistic and specific next steps that could improve the system given additional time, data, or resources. |
| Academic Citations | All referenced deep learning concepts, architectural patterns, training practices, and ethical considerations are cited in APA 7 format, and the References section lists at least 2 credible sources, at least 1 of which is scholarly. The learner's own code or experimental outputs are not cited. |

### Reproducibility

| Criteria | Submission Requirements |
| --- | --- |
| requirements.txt | A requirements.txt file is submitted, generated using pip freeze > requirements.txt. It correctly captures the full environment needed to rerun the deep learning workflow. |
