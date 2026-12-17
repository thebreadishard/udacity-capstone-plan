# Conduct a Statistical Analysis Using Python

*Read from the live course (Master's Degree in AI Capstone, version 1.6.3) on 13 December 2026. Udacity calls this module Project 2; the module number here is ours.*

> **Reading note (workspace, 2026-09-02):** *Accepted Sources* below is illustrative, not a closed
> set. The load-bearing rule is public availability **before this project starts**, academic-use
> appropriate, not synthetic/AI-generated, not reused from Project 1. A self-computed corpus
> published (GitHub/Zenodo) before the module begins can satisfy that. Do not treat “must be on
> Kaggle or Data.gov” as the rule. See [`README.md`](README.md).

## Project Overview

### Overview

In this project, you will conduct a complete statistical analysis using the data and statistics skills you developed in your Nanodegree. You will select a dataset, explore it with descriptive statistics, create visualizations, perform at least one hypothesis test, and communicate your findings in a clear and professional way for both technical and non-technical readers.

This project uses only the tools you already know:

* Python
* NumPy
* Pandas
* Matplotlib / Seaborn
* SciPy statistics
* Jupyter Notebooks

You are not training machine learning models yet. This project focuses on statistical reasoning and inference that later ML, Deep Learning, Generative AI, and Agentic AI projects will build on. As part of this work, you must reference the provided scholarly article on reproducible data science to support at least one workflow, reproducibility, or design decision you made in this project. You must also identify and cite at least one additional peer-reviewed scholarly source that supports a relevant analytical or methodological choice in your work.

### Why This Project Matters

Sound statistical reasoning is essential for almost every AI or data science project. Employers expect professionals to:

* Work with real datasets and understand their structure
* Compute and interpret descriptive statistics
* Formulate and test statistical hypotheses
* Create clear visualizations that support conclusions
* Explain results accurately in plain language
* Identify limitations, bias, and data quality issues

This project develops these habits so your later models, systems, and agents are grounded in reliable evidence and quantitative thinking.

### What You Will Build

You will create:

* A Jupyter Notebook (analysis.ipynb) that loads your dataset, computes descriptive statistics, creates visualizations, and performs at least one hypothesis test using appropriate statistical methods.
* A Statistical Analysis Report (module_summary.pdf) that explains your question, methods, results, limitations, and next steps in clear language for technical and non-technical audiences. This report must include in-text citations and a References section.

### Citation Expectations

In your Statistical Analysis Report, you must use citations when you:

* Refer to statistical definitions or concepts (such as p-values, confidence intervals, or test assumptions)
* Justify why a specific statistical test or method is appropriate
* Discuss best practices for visualization, interpretation, or handling limitations and bias

You do not need to cite your own code, computations, or observations that come directly from your notebook outputs and visualizations. Your report must end with a References section that lists all sources you used (for example, course materials, textbooks, or official documentation).

### Submission Instructions

Make sure your submission includes all of the following components.

#### Notebook

* analysis.ipynb runs top to bottom without execution errors
* Dataset loads correctly, and data types are appropriate
* Descriptive statistics are computed and explained
* At least three visualizations are included, each with titles and axis labels
* One hypothesis test is performed with clearly stated null and alternative hypotheses
* A short notebook summary section is included

#### Statistical Analysis Report

* module_summary.pdf is included
* Report contains all required sections:
  * Overview
  * Dataset Description
  * Methods
  * Results
  * Interpretation for a Non-Technical Audience
  * Limitations and Potential Bias
  * References
* Interpretations and conclusions are grounded in the student’s own results and figures
* In-text citations are used where required
* References section uses a consistent citation style
* At least two credible sources are cited, with at least one scholarly source

#### Dataset File

* Original dataset file (CSV or other tabular format) is included
* Dataset meets all stated size and content requirements

#### requirements.txt

* requirements.txt file is included
* File was generated using: pip freeze > requirements.txt

If all items above are present and complete, the project is ready for submission.

## Environment Setup

### Local Machine Instructions

Before you begin the project, make sure your environment is set up correctly. This will help you avoid errors and ensure your statistical analysis notebook runs smoothly from start to finish.

* Install Python 3.x
  * You can use any recent version of Python 3 (3.9 or higher).
* Install Jupyter Notebook or JupyterLab
* You may use any of the following environments:
  * Jupyter Notebook
  * JupyterLab
  * VS Code with the Jupyter Extension
  * Anaconda (includes Jupyter by default)
* Install Required Python Libraries
* Make sure the following libraries are installed:
  * NumPy
  * Pandas
  * Matplotlib
  * Seaborn
  * SciPy (for hypothesis testing)
* If you are using Anaconda, these libraries may already be available.

#### Validate Your Environment

* Open a new Jupyter Notebook
* Run this code:

```
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import pandas as pd
```

* Load the dataset
* Create Your requirements.txt File
* Generate a reproducibility file

## Instructions

### Project 2 — Data and Statistical Reasoning

Complete Statistical Analysis with Descriptive Statistics, Visualization, Hypothesis Testing, and Interpretation

### What You Will Submit

* analysis.ipynb
* module_summary.pdf
* requirements.txt
* Your dataset file (CSV)

### Project Instructions

#### Task 1 — Choose Your Dataset

For this project, you must find your own dataset. Selecting an appropriate dataset is part of the assessment.

##### Dataset Requirements

Your dataset must:

* Have at least 500 rows
* Have at least 6 columns
* Include at least:
* one numeric variable
* one categorical or grouping variable
* Be a CSV file
* Be publicly available and appropriate for academic use
* Not be synthetic or AI-generated
* Not the same dataset used in Project 1

##### Accepted Sources

* Kaggle Datasets
* UCI Machine Learning Repository
* Data.gov
* FiveThirtyEight Data
* Open government data portals

Download your dataset and place it in the same folder as your notebook.

#### Task 2 — Load Your Dataset

In analysis.ipynb:

* Load your dataset
* Display the first few rows using df.head
* Confirm that all columns and data types loaded correctly

This ensures your project begins with usable data.

#### Task 3 — Conduct Descriptive Statistics

Compute and explore:

* Summary statistics using df.describe
* Counts of categorical values
* Distributions of key numeric variables

Add short Markdown notes explaining what these statistics reveal about your dataset.

#### Task 4 — Create and Compare Three Visual Models of the Dataset

Create at least three visual models that represent patterns in your real-world dataset using Matplotlib or Seaborn. In this project, a visual model means a graph or chart that helps model, represent, or explain a pattern in the data. These are not machine-learning, deep-learning, neural-network, or predictive models.

Examples include:

* Histogram
* Boxplot
* Scatterplot
* Bar chart
* Correlation heatmap

Each visual model must include:

* A descriptive title
* Clearly labeled axes

After creating the visual models, add Markdown notes comparing them. Explain what each visual model reveals about the dataset and identify which visual model best supports your analytical question.

#### Task 5 — Perform One Hypothesis Test

Choose a hypothesis test that fits your dataset and analytical question. Examples include:

* t-test
* chi-square test
* correlation test
* ANOVA

Your notebook must include:

* The null and alternative hypotheses in Markdown
* Code that performs the test
* The resulting test statistic and p-value

Full interpretation will be included in your written report.

#### Task 6 — Write a Short Notebook Summary

Add a brief Markdown section (4 to 6 sentences) describing:

* What you explored
* Any interesting or unexpected findings
* Any challenges you encountered

This concludes your notebook.

#### Task 7 — Write the Statistical Analysis Report with Academic Citations

Create a file named module_summary.pdf. As part of this report, you must read and cite the required peer-reviewed article Initial Data Analysis for Longitudinal Studies to Build a Solid Foundation for Reproducible Analysis (opens in a new tab) . You must use this article to support at least one statistical method, assumption, or analytical decision you made in this project (for example, choice of descriptive statistics, hypothesis testing approach, or interpretation of results). [https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0295726]

In addition, you must find and cite at least one other peer-reviewed scholarly source that supports a relevant statistical best-practice claim in your report. Both sources must appear as in-text citations and in the References section of module_summary.pdf.

module_summary.pdf should also have the following sections:

##### Overview

Write 2 to 4 sentences explaining what you analyzed and why. Include the dataset name and source link.

##### Dataset Description

Write 3 to 6 sentences describing:

* What the dataset represents
* Number of rows and columns
* Key variables examined

##### Methods

Explain:

* Why you selected your descriptive statistics
* Why you chose each type of model
* Why your hypothesis test was appropriate
* Any assumptions required for the test

##### Results

Summarize the main findings and reference the figures in your notebook.

##### Interpretation for a Non-Technical Audience

Explain what your results mean in clear language suitable for readers without statistical training.

##### Limitations and Potential Bias

Discuss at least one dataset limitation and at least one potential source of bias in the data or interpretation.

##### Citation Requirements

Use academic citations when:

* Defining statistical terms or assumptions
* Justifying test selection
* Explaining best practices
* Discussing bias or limitations

Do not cite your own numerical results or observations.

##### References

Include all sources in a consistent citation style.

#### Task 8 — Create requirements.txt

Generate your reproducibility file using:

```
pip freeze > requirements.txt
```

This ensures your analysis can be rerun in an identical environment.

## Project Rubric

Use this project rubric to understand and assess the project criteria.

### Technical Implementation

| Criteria | Submission Requirements |
| --- | --- |
| Data Ingestion | Dataset loads correctly in the notebook and displays without errors. The first rows are displayed with df.head, and the column names and data types are confirmed. |
| Descriptive Statistics | Notebook includes summary statistics, categorical counts, and distribution exploration. |
| Visualizations | At least three visual models are present for the data set, each with a clear title and labeled axes. |
| Hypothesis Test | One valid hypothesis test is performed, including clearly stated hypotheses, a test statistic, and a p-value. The null and alternative hypotheses are written in Markdown, the test is performed in code, and the test statistic and p-value are shown. |
| Notebook Summary | Notebook ends with a Markdown summary of 4 to 6 sentences covering findings and challenges. |
| Reproducibility | A requirements.txt file generated using pip freeze is included in the submission. |
| Interpretation of Statistics | Descriptive statistics are interpreted accurately in the written report. |
| Test Selection Justification | The written report explains why the chosen hypothesis test is appropriate for the dataset and analytical question. |
| Results Interpretation | The written report correctly interprets the hypothesis test results and the patterns observed in the visualizations. |
| Limitations and Bias | The written report identifies at least one dataset limitation and one potential source of bias with explanation. |
| Citation Requirements | The written report includes citations for statistical concepts, methodological choices, and assumptions, and concludes with a references section listing at least 2 credible sources, at least 1 of which is scholarly: the required article plus at least 1 other peer-reviewed source. |
| Report Organization and Clarity | module_summary.pdf contains all required sections and communicates results in a clear and organized manner. The required sections are Overview (2–4 sentences, with the dataset name and source link), Dataset Description (3–6 sentences covering what the data represents, rows and columns, and key variables), Methods, Results, Interpretation for a Non-Technical Audience, Limitations and Potential Bias, and References. |
| Non-Technical Explanation | The report includes a clear explanation of findings intended for non-technical audiences. |
| Dataset Appropriateness | The dataset is a CSV file with at least 500 rows and 6 columns, includes a numeric variable and a categorical or grouping variable, is real (not synthetic or AI-generated), is not the dataset used in Project 1, and is appropriate for descriptive statistics and hypothesis testing. |
| Workflow Completeness | Submission resembles a complete, professional statistical analysis workflow suitable for a student portfolio. |

### Analytical Reasoning

| Criteria | Submission Requirements |
| --- | --- |
| Visualization Comparison | The student compares the three visualizations in Markdown notes, explaining what each one reveals about the dataset and which one best supports the analytical question. |

### Communication and Presentation

| Criteria | Submission Requirements |
| --- | --- |
| Notebook Organization | The notebook uses clear Markdown headings to separate data loading, descriptive statistics, visualizations, the hypothesis test, and the summary. |
| Code Readability and Documentation | Code is readable, logically organized, and includes comments or docstrings where appropriate. |
