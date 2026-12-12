#!/usr/bin/env python
"""Builds module_summary.docx in the Udacity APA 7 template (Rubrics/APA7_template.docx) with the sections
the Module 02 instructions prescribe, then converts it to module_summary.pdf with Word (COM automation
through PowerShell). Run:  python make_summary.py
Every number in the text comes from the notebook outputs, the SUMMARY files, PROVENANCE.md or the cited papers; citations are APA author–year
and the References list contains exactly the sources cited."""
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parents[3] / "Rubrics" / "APA7_template.docx"
FIG = HERE / "notebook" / "figures"
OUT_DOCX = HERE / "module_summary.docx"

doc = Document(str(TEMPLATE))
# The template sets line spacing, the first-line indent of body text and the space above the title on its placeholder
# paragraphs, not in a style: all three are read before the placeholders go.
TEMPLATE_LINE_SPACING = doc.paragraphs[0].paragraph_format.line_spacing
TEMPLATE_BODY_INDENT = next((p.paragraph_format.first_line_indent for p in doc.paragraphs
                             if (p.paragraph_format.first_line_indent or 0) > 0), None)
TEMPLATE_TITLE_SPACE_BEFORE = doc.paragraphs[0].paragraph_format.space_before
if TEMPLATE_LINE_SPACING is None or TEMPLATE_BODY_INDENT is None or TEMPLATE_TITLE_SPACE_BEFORE is None:
    raise ValueError(f"{TEMPLATE}: no line spacing or space above the title on the first paragraph, or no indented body "
                     "paragraph; the template changed")
for p in list(doc.paragraphs):           # keep the template's styles, section and page setup; drop its placeholder text
    p._element.getparent().remove(p._element)

def para(text="", bold=False, center=False, italic=False, size=None, indent_first=True):
    p = doc.add_paragraph()
    if center: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = TEMPLATE_BODY_INDENT if indent_first else Pt(0)
    r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    return p

def heading(text, level=1):
    p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.keep_with_next = True  # a heading never stands alone at the foot of a page
    if level == 1: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text); r.bold = True
    if level == 2: r.italic = False
    return p

def figure(name, caption):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.keep_with_next = True  # the picture stays on the page of its caption
    p.add_run().add_picture(str(FIG / name), width=Inches(6.0))
    c = doc.add_paragraph(); c.paragraph_format.first_line_indent = Pt(0)
    r = c.add_run(caption); r.italic = True; r.font.size = Pt(10)
    c.paragraph_format.line_spacing = 1.0  # a caption reads as one block under its picture
    c.paragraph_format.space_after = Pt(12)

TITLE = "The Opponent Atlas: A Reproducible Data Workflow on NASA's PAHdb Computed Library"

# ---------------- title page
para(TITLE, bold=True, center=True, indent_first=False).paragraph_format.space_before = TEMPLATE_TITLE_SPACE_BEFORE
para(indent_first=False)
para("Frederic Petrignani", center=True, indent_first=False)
para("Udacity AI Mastery Capstone", center=True, indent_first=False)
para("Module 02 — AI Programming Foundations Project", center=True, indent_first=False)
para("Written summary (module_summary.pdf)", center=True, indent_first=False)
para("12 December 2026", center=True, indent_first=False)

# ---------------- body
# A new page starts on the paragraph that opens it: an empty paragraph holding a break can slip onto a page of its own.
para(TITLE, bold=True, center=True, indent_first=False).paragraph_format.page_break_before = True

heading("Overview")
para("This is the written summary of Module 02 of my Udacity AI Mastery capstone. The capstone as a whole builds a system that "
     "predicts the infrared spectrum of a molecule; this module looks at the predictions that already exist. I built a "
     "reproducible data workflow that explores the computed library, version 4.00, of the public NASA Ames PAH IR "
     "Spectroscopic Database (PAHdb). The notebook in this repository reads a species table of 10,749 rows and 27 columns "
     "that was derived from the library's download (https://www.astrochemistry.org/pahdb/theoretical/4.00), together with "
     "small summaries of the library's 2,517,399 bands. The parser that made those tables from the download belongs to the "
     "capstone's planning repository (https://github.com/thebreadishard/udacity-capstone-plan), not to this submission. In "
     "the capstone the library is the reference: the existing predictions that the capstone's own predictions will later be "
     "compared with, which is where the module's name, the opponent atlas, comes from. The data are computed science data, "
     "not AI-generated (Ricca et al., 2026).")
para("For a reader without chemistry: molecules vibrate, and each vibration absorbs infrared light at one colour. One such "
     "absorption is called a band; it has a position (the colour, given in the unit cm⁻¹) and a strength (the intensity). The "
     "list of a molecule's bands is its infrared spectrum. Space glows in the infrared bands of one class of molecules, the "
     "flat carbon-ring molecules called polycyclic aromatic hydrocarbons (PAHs), and astronomers compare that glow with "
     "mixtures of computed spectra to learn which sizes and charges are present; PAHdb was built for that purpose. A molecule "
     "can be neutral or carry an electric charge (electrons taken away or added), and each charge state has its own spectrum. "
     "Two technical terms recur. The basis set (here 6-31G* or 4-31G) is the level of detail of a calculation: a larger one is "
     "more accurate and more expensive. A scale factor is a number close to one by which computed band positions are "
     "multiplied to bring them closer to measurements. A glossary of all such terms is kept in the capstone's planning "
     "repository (GLOSSARY.md in its modules folder).")

heading("Dataset Description")
para("PAHdb is a library of computed infrared spectra of PAHs and related species, maintained at NASA Ames (Boersma et al., "
     "2014; Ricca et al., 2026). Each entry, called a species, is one molecule in one charge state. It carries a formula, "
     "the charge, counts of each element, a symmetry label, the method (B3LYP for all but seven species) and the basis set of the calculation (the "
     "basis set "
     "is written only in a free-text line of program settings, the route line), and a list of bands, each with a position, "
     "an intensity in km/mol and the scale factor applied to it. The species table has 10,749 rows (4,479 neutral molecules, "
     "2,162 cations with one positive charge, 2,868 dications with two, 1,231 anions with one negative charge, and 9 with "
     "three positive charges) and 27 columns. Of these species, 7,845 hold only carbon and hydrogen; the others have no "
     "hydrogen or hold nitrogen, oxygen or another element. The variables I focused on were the number of carbon atoms, the "
     "charge, the basis set, the stored scale factor, the band position and intensity, and a label for the kind of "
     "vibration (the family), which I derived from the band position for exploration only.")

heading("Workflow Description")
para("Ingestion: the notebook loads the species table with pandas and displays its first rows, then loads the band "
     "summaries and the species lists of three other published sets of predictions. (Before that, outside this repository, "
     "a streaming XML parser read the download (503 MB unpacked) and wrote one row per species and one row per band, with the SHA-256 "
     "checksum of the source file, so that the version is pinned by content and not by file name.) Cleaning: two documented "
     "functions separate the charge from the formula string and flag species whose basis set cannot be read from the route "
     "line. Exploratory analysis: one documented function counts how many species the library holds for each of the "
     "capstone's test molecules. Those test molecules are a fixed list that runs from small to large (benzene, naphthalene, "
     "pyrene, coronene, then classes of 54 to several hundred carbon atoms) and is called the ladder, each step a rung. The "
     "same function is applied to the three other sets; the capstone calls each of the four, the computed library included, a comparison line. "
     "Visualizations: five "
     "titled and labelled figures. Summary: findings, assumptions and limitations in the notebook's final section. The "
     "notebook is written and executed by a script, so a reviewer obtains the same figures from the same tables; this "
     "follows the guidance that a data-science workflow should be re-runnable from its inputs without manual steps "
     "(Danchev, 2022).")

heading("Key Decisions and Assumptions")
para("Cleaning choices. The formula field writes the charge at its end (for example C54H18- or C384H48+2), so 6,270 of the "
     "10,749 formula strings would have split one composition across several labels; I added a formula_core column and "
     "verified that the suffix agrees with the separate charge column for every row. The basis set is read from the route "
     "line: 10,703 species name 6-31G*, 14 name 4-31G, and 32 cannot be resolved (31 say only that the basis set is taken "
     "from an earlier file, one names a basis set the parser does not know). I flag these 32 and do not guess, because "
     "giving them the most common basis set would put them in a group they may not belong to. Species with the same formula "
     "and charge but different identifiers (uid) are kept (1,159 groups, 638 with more than one identifier, the largest with "
     "358): most are isomers, different molecules built from the same atoms, and in 71 groups the entries differ in spin state (how the electrons "
     "are paired), so some are the same molecule in another electronic state. Dropping them as duplicates would remove 9,590 "
     "entries. These are exactly the kinds of silent transformations that reproducible-workflow practice asks to be made "
     "explicit and testable (Danchev, 2022).")
para("What I focused on in the exploration. Coverage by size and charge, which basis set is used where, the scale factors "
     "as actually stored, and coverage of the ladder by each comparison line. Figure 1 was designed to show the "
     "distribution by size and charge and where the smaller basis set occurs; Figure 2 the stored scale factors against "
     "band position, with the values that the paper on version 4.00 of the library describes (Ricca et al., 2026) drawn as reference lines; Figure "
     "3 where in the spectrum "
     "the bands lie, by family; Figure 4 which test molecules have entries in which comparison line; Figure 5 the computed "
     "spectrum of the largest molecule.")

heading("Results and Interpretation")
figure("fig1_species_by_size_charge.png",
       "Figure 1. PAHdb theoretical v4.00: 10,749 species by number of carbon atoms and charge; the smaller basis set 4-31G is "
       "named only right of the dashed line (from 212 carbon atoms).")
para("Most of the library lies between 20 and 100 carbon atoms (Figure 1). Between 20 and 40 carbon atoms neutral "
     "molecules are the largest group and dications the second, while singly charged cations are nearly absent there; that "
     "reflects which calculations were contributed to the library, not how common these molecules are. The smaller basis "
     "set 4-31G is named by 14 species, all with 212 or more carbon atoms, while other species of up to 294 carbon atoms "
     "use 6-31G*, so there is no single size at which the basis set changes. Above 100 carbon atoms the library holds 774 "
     "species, the number the paper on version 4.00 gives for its size class of 101–386 carbon atoms (Ricca et al., 2026).")
figure("fig2_scale_factors_as_stored.png",
       "Figure 2. Scale factors stored with the bands, against the unscaled position (six most frequent factors; samples of 4,000 "
       "bands); the dotted lines are the values the paper on version 4.00 describes.")
para("Figure 2 shows the first surprise. Almost all bands (99.8 %) carry one of three scale factors per basis set, one for "
     "each region of the spectrum; from low to high position these are 0.9794, 0.9691 and 0.9597 for the 6-31G* species and "
     "0.9563, 0.9523 and 0.9595 for the 4-31G species, which round to the values given for version 3.00 of the library (Bauschlicher et "
     "al., 2018, Table 2). Small groups of bands carry other factors, such as the row at 0.9097 in the figure. The paper on "
     "version 4.00 describes three other values, fitted to 25 gas-phase bands: "
     "in the same order 0.975, 0.979 and 0.964 (Ricca et al., 2026). None of the 2,517,399 stored bands carries any of "
     "those. Which of the two sets is intended I do not know, so I report both. The difference moves the band positions by "
     "4–15 cm⁻¹. I read the stored positions as already scaled, because dividing them by the stored factor returns numbers "
     "in the range of unscaled calculations; this was checked on one band of naphthalene. The capstone recorded, before any "
     "result of its own existed, that it compares with the library as it is served and prints a second column at the "
     "paper's values.")
figure("fig3_positions_by_family.png", "Figure 3. Neutral species: intensity-weighted band positions (left) and summed intensity per family label (right).")
para("Figure 3 shows where the neutral species absorb. Astronomers name these features by wavelength in micrometres (µm; "
     "10,000 divided by the position in cm⁻¹). Summed over all neutral species, the intensity is spread over the regions "
     "known for PAHs: 3.3 µm (stretching of carbon–hydrogen bonds), 6.2 and 7.7 µm (stretching of carbon–carbon bonds and "
     "in-plane motion of the hydrogen atoms), 8.6 µm (in-plane bending) and 11–14 µm (hydrogen atoms moving out of the "
     "molecule's plane). The sums depend on how wide each window is and on which species the library holds, so they are not "
     "a ranking of the bands of a single molecule. The family label is a rule on the band's position, not an analysis of "
     "how the atoms move.")
figure("fig4_ladder_coverage.png", "Figure 4. Species per ladder rung for each comparison line (all charges); a dash means no entry.")
para("Figure 4 compares coverage across four sets of predictions: the computed library (line A), the small anharmonic "
     "library that PAHdb hosts (line B; the computed library is harmonic, which means every chemical bond is treated as an ideal spring; an anharmonic "
     "calculation drops that assumption, which "
     "is more accurate and far more expensive), the machine-learning simulations of Mai et al. (2025) (line C) and the "
     "machine-learning-scaled spectra of Bos et al. (2025). Benzene, the capstone's first test molecule, is a single ring "
     "and so strictly not a PAH; only the anharmonic library holds it. The smallest entries of the computed library are "
     "phenol- and indene-like species, and its smallest plain PAH is naphthalene. From naphthalene to the molecules of "
     "formula C18H12 all four sets have entries; on the rungs above coronene only lines A and C do, and above 300 carbon "
     "atoms only line A, with two species.")
figure("fig5_c384h48_sticks.png",
       "Figure 5. C384H48 (identifier uid 617): its computed spectrum, one vertical line per band (a scaled harmonic calculation "
       "with the method B3LYP and the basis set 4-31G; 1,290 vibrations).")
para("Figure 5 answers a question the capstone's plan had left open: molecules of the largest size it aims at do exist in "
     "the library. C384H48 is present as a neutral molecule (uid 617) and as a dication (uid 4447), and of the four sets "
     "catalogued here only the computed library holds a molecule of that size.")

heading("Responsible Practice (Bias and Data Quality)")
para("Three cleaning decisions could have biased the picture. Leaving the charge in the formula would have counted the "
     "neutral and the charged form of one molecule as different compositions, so the library would seem to hold more "
     "distinct molecules than it does. Giving the 32 unresolved species the most common basis set would have carried an "
     "unknown error into every comparison between basis sets. Treating entries with the same formula and charge as "
     "duplicates would have removed 9,590 entries and misstated how well the larger molecules are covered. I made each "
     "step explicit, checked the charge on every row, and kept unresolved cases flagged. A separate question of data "
     "quality is the difference between the scale factors in the file and the values I read in the paper that describes "
     "it. I report it as a difference between versions, not as a fault, and I avoid choosing the set that would flatter "
     "the capstone's later results. A last point is fairness to the source: PAHdb was built so that observed spectra can "
     "be fitted with mixtures of many computed spectra and makes no claim of accuracy per molecule, so this module "
     "describes what the library holds and does not judge it. Handling such choices in the open, with the code beside the claims and the checksum "
     "of every source on record, is what makes a workflow trustworthy rather than merely repeatable (Danchev, 2022).")

heading("Reproducibility")
para("This repository contains the notebook, the tables it reads (the species table, the small summaries of the band "
     "table, the bands of the one species shown in Figure 5 and the species lists of the three other sets), the five figures and a requirements.txt "
     "produced with pip "
     "freeze. Someone else installs the requirements and executes notebook/data_workflow.ipynb top to bottom; before "
     "submission this was done in a fresh clone of the repository with nothing else present. The steps before the "
     "notebook are in the capstone's planning repository: the parser, the two readers for the other sets, the script that "
     "makes the band summaries (the band table itself, 51 MB, is kept in neither repository) and the script "
     "that writes and executes the notebook, with a record of every source, version and checksum. The full library is "
     "not redistributed here; it is freely available from PAHdb's download form. The work was first built on a branch "
     "(module-02-opponent-atlas) in small commits, merged, and then revised on the main branch. This mirrors the practices of "
     "environment specification, version control and scripted execution that Danchev (2022) sets out for reproducible "
     "data science.")

heading("Sources and Citations")
para("Sources are cited where I define a concept, describe the database or justify a practice; my own counts, figures "
     "and observations are not cited. The two required source types are present: the assigned peer-reviewed article on "
     "reproducible data science (Danchev, 2022) and peer-reviewed articles describing the dataset and its scale factors "
     "(Bauschlicher et al., 2018; Ricca et al., 2026), with the other citations the database asks its users to give "
     "(Boersma et al., 2014; Mattioda et al., 2020) and the two published machine-learning sets of predictions (Bos et al., 2025; "
     "Mai et al., 2025).")
para("Use of AI assistance. All code and text of this module, this summary included, were written with Claude "
     "(Anthropic), an AI assistant, under my direction. I typed none of the code by hand. What is mine: the question, the "
     "choice of the data, the decisions along the way, the downloads, and the review of the code, the outputs and the "
     "text. Every number traces to a named script and commit, and the text was revised against the notebook's actual "
     "outputs.")

heading("References").paragraph_format.page_break_before = True
REFS = [
 "Bauschlicher, C. W., Jr., Ricca, A., Boersma, C., & Allamandola, L. J. (2018). The NASA Ames PAH IR Spectroscopic Database: Computational version 3.00 with updated content and the introduction of multiple scaling factors. The Astrophysical Journal Supplement Series, 234(2), 32. https://doi.org/10.3847/1538-4365/aaa019",
 "Boersma, C., Bauschlicher, C. W., Jr., Ricca, A., Mattioda, A. L., Cami, J., Peeters, E., Sánchez de Armas, F., Puerta Saborido, G., Hudgins, D. M., & Allamandola, L. J. (2014). The NASA Ames PAH IR Spectroscopic Database version 2.00: Updated content, web site, and on(off)line tools. The Astrophysical Journal Supplement Series, 211(1), 8. https://doi.org/10.1088/0067-0049/211/1/8",
 "Bos, R., King, M., Calangian, A. J., Davin, K. A., McCraley, S., Putnam, R. A., Manjarrés, J., & Stoneburner, S. J. (2025). Ethereal AI: Infrared spectra of polycyclic aromatic hydrocarbons with machine learning DFT scaling factors. ACS Omega, 10(50), 62282–62290. https://doi.org/10.1021/acsomega.5c10225",
 "Danchev, V. (2022). Reproducible data science with Python: An open learning resource. Journal of Open Source Education, 5(56), 156. https://doi.org/10.21105/jose.00156",
 "Mai, X., Wang, Z., Pan, L., Schörghuber, J., Kovács, P., Carrete, J., & Madsen, G. K. H. (2025). Computing anharmonic infrared spectra of polycyclic aromatic hydrocarbons using machine learning molecular dynamics. Monthly Notices of the Royal Astronomical Society, 541(4), 3073–3080. https://doi.org/10.1093/mnras/staf1156",
 "Mattioda, A. L., Hudgins, D. M., Boersma, C., Bauschlicher, C. W., Jr., Ricca, A., Cami, J., Peeters, E., Sánchez de Armas, F., Puerta Saborido, G., & Allamandola, L. J. (2020). The NASA Ames PAH IR Spectroscopic Database: The laboratory spectra. The Astrophysical Journal Supplement Series, 251(2), 22. https://doi.org/10.3847/1538-4365/abc2c8",
 "Ricca, A., Boersma, C., Maragkoudakis, A., Roser, J. E., Shannon, M. J., Allamandola, L. J., & Bauschlicher, C. W., Jr. (2026). The NASA Ames PAH IR Spectroscopic Database: Computational version 4.00, software tools, website, and documentation. The Astrophysical Journal Supplement Series, 282(1), 7. https://doi.org/10.3847/1538-4365/ae1c38",
]
for ref in REFS:
    p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Inches(-0.5); p.paragraph_format.left_indent = Inches(0.5)
    p.add_run(ref)

for paragraph in doc.paragraphs:
    if paragraph.paragraph_format.line_spacing is None:
        paragraph.paragraph_format.line_spacing = TEMPLATE_LINE_SPACING
doc.save(str(OUT_DOCX)); print("written", OUT_DOCX)

# ---------------- PDF via Word (COM through PowerShell)
ps = f'''$w = New-Object -ComObject Word.Application; $w.Visible = $false
$d = $w.Documents.Open("{OUT_DOCX}"); $d.SaveAs2("{OUT_DOCX.with_suffix('.pdf')}", 17); $d.Close(); $w.Quit()'''
r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, check=False)   # Word may be absent: reported, not fatal
print("pdf:", OUT_DOCX.with_suffix(".pdf").exists(), f"(powershell exit {r.returncode})", r.stderr[:300])
