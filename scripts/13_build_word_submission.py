#!/usr/bin/env python3
"""Build JCO Precision Oncology submission DOCX files and EndNote RIS."""

from __future__ import annotations

import re
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from common import ROOT


MANUSCRIPT_DIR = ROOT / "manuscript"
TABLE_DIR = ROOT / "results" / "analysis" / "tables"
OUT_DIR = MANUSCRIPT_DIR / "word_outputs"


REFERENCES = [
    {
        "id": 1,
        "type": "JOUR",
        "authors": ["Hoadley KA", "Yau C", "Hinoue T"],
        "ris_authors": ["Hoadley, Katherine A.", "Yau, Christina", "Hinoue, Toshinori"],
        "title": "Cell-of-Origin Patterns Dominate the Molecular Classification of 10,000 Tumors from 33 Types of Cancer",
        "journal": "Cell",
        "year": "2018",
        "volume": "173",
        "issue": "2",
        "pages": "291-304.e6",
        "doi": "10.1016/j.cell.2018.03.022",
    },
    {
        "id": 2,
        "type": "JOUR",
        "authors": ["Ding L", "Bailey MH", "Porta-Pardo E"],
        "ris_authors": ["Ding, Li", "Bailey, Matthew H.", "Porta-Pardo, Eduard"],
        "title": "Perspective on Oncogenic Processes at the End of the Beginning of Cancer Genomics",
        "journal": "Cell",
        "year": "2018",
        "volume": "173",
        "issue": "2",
        "pages": "305-320.e10",
        "doi": "10.1016/j.cell.2018.03.033",
    },
    {
        "id": 3,
        "type": "JOUR",
        "authors": ["Cerami E", "Gao J", "Dogrusoz U"],
        "ris_authors": ["Cerami, Ethan", "Gao, Jianjiong", "Dogrusoz, Ugur"],
        "title": "The cBio Cancer Genomics Portal: An Open Platform for Exploring Multidimensional Cancer Genomics Data",
        "journal": "Cancer Discov",
        "year": "2012",
        "volume": "2",
        "issue": "5",
        "pages": "401-404",
        "doi": "10.1158/2159-8290.CD-12-0095",
    },
    {
        "id": 4,
        "type": "JOUR",
        "authors": ["Gao J", "Aksoy BA", "Dogrusoz U"],
        "ris_authors": ["Gao, Jianjiong", "Aksoy, Bulent Arman", "Dogrusoz, Ugur"],
        "title": "Integrative Analysis of Complex Cancer Genomics and Clinical Profiles Using the cBioPortal",
        "journal": "Sci Signal",
        "year": "2013",
        "volume": "6",
        "issue": "269",
        "pages": "pl1",
        "doi": "10.1126/scisignal.2004088",
    },
    {
        "id": 5,
        "type": "JOUR",
        "authors": ["Zehir A", "Benayed R", "Shah RH"],
        "ris_authors": ["Zehir, Ahmet", "Benayed, Ryma", "Shah, Ronak H."],
        "title": "Mutational landscape of metastatic cancer revealed from prospective clinical sequencing of 10,000 patients",
        "journal": "Nat Med",
        "year": "2017",
        "volume": "23",
        "issue": "6",
        "pages": "703-713",
        "doi": "10.1038/nm.4333",
    },
    {
        "id": 6,
        "type": "JOUR",
        "authors": ["Bandlamudi C", "Muldoon D", "de Bruijn I"],
        "ris_authors": ["Bandlamudi, Chaitanya", "Muldoon, Daniel", "de Bruijn, Ino"],
        "title": "Cancer type-specific variation in patterns of driver alterations across 50,000 tumors",
        "journal": "Cancer Cell",
        "year": "2026",
        "volume": "44",
        "issue": "5",
        "pages": "1045-1062.e6",
        "doi": "10.1016/j.ccell.2026.03.003",
    },
    {
        "id": 7,
        "type": "JOUR",
        "authors": ["AACR Project GENIE Consortium"],
        "ris_authors": ["AACR Project GENIE Consortium"],
        "title": "AACR Project GENIE: Powering Precision Medicine through an International Consortium",
        "journal": "Cancer Discov",
        "year": "2017",
        "volume": "7",
        "issue": "8",
        "pages": "818-831",
        "doi": "10.1158/2159-8290.CD-17-0151",
    },
    {
        "id": 8,
        "type": "JOUR",
        "authors": ["Wang X", "Steensma JT", "Bailey MH"],
        "ris_authors": ["Wang, Xiaoyan", "Steensma, Joseph T.", "Bailey, Matthew H."],
        "title": "Characteristics of The Cancer Genome Atlas cases relative to U.S. general population cancer cases",
        "journal": "Br J Cancer",
        "year": "2018",
        "volume": "119",
        "issue": "7",
        "pages": "885-892",
        "doi": "10.1038/s41416-018-0140-8",
    },
    {
        "id": 9,
        "type": "JOUR",
        "authors": ["Spratt DE", "Chan T", "Waldron L"],
        "ris_authors": ["Spratt, Daniel E.", "Chan, Tiffany", "Waldron, Levi"],
        "title": "Racial/Ethnic Disparities in Genomic Sequencing",
        "journal": "JAMA Oncol",
        "year": "2016",
        "volume": "2",
        "issue": "8",
        "pages": "1070-1074",
        "doi": "10.1001/jamaoncol.2016.1854",
    },
    {
        "id": 10,
        "type": "JOUR",
        "authors": ["Cheung ATM", "Palapattu EL", "Pompa IR"],
        "ris_authors": ["Cheung, Alexander T. M.", "Palapattu, Elina L.", "Pompa, Isabella R."],
        "title": "Racial and ethnic disparities in a real-world precision oncology data registry",
        "journal": "npj Precis Oncol",
        "year": "2023",
        "volume": "7",
        "issue": "1",
        "pages": "7",
        "doi": "10.1038/s41698-023-00351-6",
    },
    {
        "id": 11,
        "type": "ELEC",
        "authors": ["National Cancer Institute"],
        "ris_authors": ["National Cancer Institute"],
        "title": "Surveillance, Epidemiology, and End Results Program. SEER*Stat Database: Incidence - SEER Research Limited-Field Data, 21 Registries, Nov 2025 Sub (2000-2023)",
        "journal": "",
        "year": "2026",
        "volume": "",
        "issue": "",
        "pages": "",
        "doi": "",
        "url": "https://seer.cancer.gov",
        "accessed": "May 22, 2026",
    },
    {
        "id": 12,
        "type": "ELEC",
        "authors": ["National Cancer Institute"],
        "ris_authors": ["National Cancer Institute"],
        "title": "Genomic Data Commons Data Portal",
        "journal": "",
        "year": "2026",
        "volume": "",
        "issue": "",
        "pages": "",
        "doi": "",
        "url": "https://portal.gdc.cancer.gov",
        "accessed": "May 22, 2026",
    },
    {
        "id": 13,
        "type": "DATA",
        "authors": ["Bandlamudi C", "Berger M", "Memorial Sloan Kettering Cancer Center"],
        "ris_authors": ["Bandlamudi, Chaitanya", "Berger, Michael", "Memorial Sloan Kettering Cancer Center"],
        "title": "MSK-IMPACT 50K: Cancer type-specific variation in patterns of driver alterations across 50,000 tumors",
        "journal": "Zenodo",
        "year": "2026",
        "volume": "",
        "issue": "",
        "pages": "",
        "doi": "10.5281/zenodo.18445440",
        "url": "https://zenodo.org/records/18445440",
        "accessed": "May 22, 2026",
    },
    {
        "id": 14,
        "type": "ELEC",
        "authors": ["cBioPortal for Cancer Genomics"],
        "ris_authors": ["cBioPortal for Cancer Genomics"],
        "title": "cBioPortal for Cancer Genomics",
        "journal": "",
        "year": "2026",
        "volume": "",
        "issue": "",
        "pages": "",
        "doi": "",
        "url": "https://www.cbioportal.org",
        "accessed": "May 22, 2026",
    },
]


CITATION_REPLACEMENTS = {
    "Public genomic cohorts have become foundational resources for precision oncology.": "1-7",
    "TCGA, cBioPortal-hosted cohorts, and institutional clinical sequencing datasets are routinely used to identify recurrent molecular alterations, prioritize biomarkers, benchmark gene panels, and generate hypotheses for molecularly guided therapy.": "1-6",
    "Prior studies have shown that TCGA cases differ from population-based cancer cases in age, race, stage, and survival, and that racial and ethnic groups are underrepresented in large sequencing efforts and real-world precision oncology registries.": "8-10",
    "SEER served as the population benchmark.": "11",
    "TCGA cases were obtained from the Genomic Data Commons and cBioPortal PanCancer Atlas studies for prostate adenocarcinoma, bladder urothelial carcinoma, kidney renal clear cell carcinoma, kidney renal papillary cell carcinoma, and kidney chromophobe carcinoma.": "1-4,12,14",
    "Public MSK clinical sequencing cohorts were obtained from cBioPortal, including MSK-IMPACT 50K, MSK MetTropism, and urologic disease-specific MSK studies.": "5,6,13,14",
    "MSK-IMPACT 50K was treated as the primary clinical sequencing comparator because it was the largest broad clinical sequencing cohort and provided a consistent clinical sequencing context.": "6,13",
    "Other public MSK cBioPortal cohorts, including MSK MetTropism and urologic disease-specific MSK studies, were retained for descriptive sensitivity analyses only because public MSK studies may overlap and are not de-duplicated population cohorts.": "5,13,14",
}

ENDNOTE_TEMP_REPLACEMENTS = {
    "Public genomic cohorts have become foundational resources for precision oncology.": "{Hoadley, 2018; Ding, 2018; Cerami, 2012; Gao, 2013; Zehir, 2017; Bandlamudi, 2026; AACR Project GENIE Consortium, 2017}",
    "TCGA, cBioPortal-hosted cohorts, and institutional clinical sequencing datasets are routinely used to identify recurrent molecular alterations, prioritize biomarkers, benchmark gene panels, and generate hypotheses for molecularly guided therapy.": "{Hoadley, 2018; Ding, 2018; Cerami, 2012; Gao, 2013; Zehir, 2017; Bandlamudi, 2026}",
    "Prior studies have shown that TCGA cases differ from population-based cancer cases in age, race, stage, and survival, and that racial and ethnic groups are underrepresented in large sequencing efforts and real-world precision oncology registries.": "{Wang, 2018; Spratt, 2016; Cheung, 2023}",
    "SEER served as the population benchmark.": "{National Cancer Institute, 2026}",
    "TCGA cases were obtained from the Genomic Data Commons and cBioPortal PanCancer Atlas studies for prostate adenocarcinoma, bladder urothelial carcinoma, kidney renal clear cell carcinoma, kidney renal papillary cell carcinoma, and kidney chromophobe carcinoma.": "{Hoadley, 2018; Ding, 2018; Cerami, 2012; Gao, 2013; National Cancer Institute, 2026; cBioPortal for Cancer Genomics, 2026}",
    "Public MSK clinical sequencing cohorts were obtained from cBioPortal, including MSK-IMPACT 50K, MSK MetTropism, and urologic disease-specific MSK studies.": "{Zehir, 2017; Bandlamudi, 2026; cBioPortal for Cancer Genomics, 2026}",
    "MSK-IMPACT 50K was treated as the primary clinical sequencing comparator because it was the largest broad clinical sequencing cohort and provided a consistent clinical sequencing context.": "{Bandlamudi, 2026}",
    "Other public MSK cBioPortal cohorts, including MSK MetTropism and urologic disease-specific MSK studies, were retained for descriptive sensitivity analyses only because public MSK studies may overlap and are not de-duplicated population cohorts.": "{Zehir, 2017; Bandlamudi, 2026; cBioPortal for Cancer Genomics, 2026}",
}


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text: str, bold: bool = False, size: int = 8) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(str(text))
    run.bold = bold
    run.font.size = Pt(size)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def configure_manuscript_styles(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 2.0
    normal.paragraph_format.space_after = Pt(0)

    for style_name, size in [("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 12)]:
        style = styles[style_name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)


def configure_table_doc_styles(doc: Document) -> None:
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Inches(11)
    section.page_height = Inches(8.5)
    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.55)
    section.right_margin = Inches(0.55)
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(9)
    normal.paragraph_format.space_after = Pt(4)


def add_text_with_superscripts(paragraph, text: str, base_size: int = 12) -> None:
    pattern = re.compile(r"<sup>(.*?)</sup>")
    pos = 0
    for match in pattern.finditer(text):
        if match.start() > pos:
            run = paragraph.add_run(text[pos : match.start()])
            run.font.size = Pt(base_size)
        run = paragraph.add_run(match.group(1))
        run.font.size = Pt(base_size - 1)
        run.font.superscript = True
        pos = match.end()
    if pos < len(text):
        run = paragraph.add_run(text[pos:])
        run.font.size = Pt(base_size)


def insert_citations(text: str, endnote_temp: bool = False) -> str:
    if endnote_temp:
        for sentence, cite in ENDNOTE_TEMP_REPLACEMENTS.items():
            text = text.replace(sentence, f"{sentence} {cite}")
        return text
    for sentence, cite in CITATION_REPLACEMENTS.items():
        text = text.replace(sentence, f"{sentence}<sup>{cite}</sup>")
    return text


def split_markdown_sections(markdown: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"FRONT": []}
    current = "FRONT"
    for line in markdown.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        else:
            sections[current].append(line)
    return sections


def add_markdown_lines(doc: Document, lines: list[str], endnote_temp: bool = False) -> None:
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer
        text = " ".join(part.strip() for part in buffer if part.strip()).strip()
        buffer = []
        if not text:
            return
        text = insert_citations(text, endnote_temp=endnote_temp)
        paragraph = doc.add_paragraph()
        add_text_with_superscripts(paragraph, text)

    for raw in lines:
        line = raw.strip()
        if not line:
            flush()
            continue
        if line.startswith("# "):
            flush()
            doc.add_heading(line[2:].strip(), level=0)
        elif line.startswith("### "):
            flush()
            doc.add_heading(line[4:].strip(), level=2)
        elif line.startswith("- "):
            flush()
            doc.add_paragraph(line[2:].strip(), style=None)
        else:
            buffer.append(line)
    flush()


def add_numbered_references(doc: Document) -> None:
    doc.add_heading("References", level=1)
    for ref in REFERENCES:
        authors = ", ".join(ref["authors"])
        if ref["type"] == "JOUR":
            suffix = ", et al" if len(ref["authors"]) > 1 and "Consortium" not in authors else ""
            text = (
                f"{ref['id']}. {authors}{suffix}. {ref['title']}. "
                f"{ref['journal']}. {ref['year']};{ref['volume']}({ref['issue']}):{ref['pages']}. "
                f"doi:{ref['doi']}"
            )
        elif ref["type"] == "DATA":
            text = (
                f"{ref['id']}. {authors}. {ref['title']}. {ref['journal']}. "
                f"Published March 26, {ref['year']}. Accessed {ref['accessed']}. "
                f"doi:{ref['doi']}"
            )
        else:
            url = ref.get("url", "")
            text = f"{ref['id']}. {authors}. {ref['title']}. Accessed {ref['accessed']}. {url}"
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        add_text_with_superscripts(p, text)


def add_figure_legends(doc: Document, endnote_temp: bool = False) -> None:
    legends = (MANUSCRIPT_DIR / "JCO_PO_figure_legends.md").read_text(encoding="utf-8")
    doc.add_heading("Figure Legends", level=1)
    lines = []
    for line in legends.splitlines():
        if line.startswith("#"):
            continue
        lines.append(line)
    add_markdown_lines(doc, lines, endnote_temp=endnote_temp)


def build_manuscript_docx(endnote_temp: bool = False) -> Path:
    source = (MANUSCRIPT_DIR / "JCO_PO_original_report_draft.md").read_text(encoding="utf-8")
    sections = split_markdown_sections(source)
    doc = Document()
    configure_manuscript_styles(doc)

    add_markdown_lines(doc, sections["FRONT"], endnote_temp=endnote_temp)
    for name in ["Context", "Abstract", "Introduction", "Methods", "Results", "Discussion"]:
        doc.add_heading(name, level=1)
        add_markdown_lines(doc, sections.get(name, []), endnote_temp=endnote_temp)

    for name in [
        "Data Availability",
        "Code Availability",
        "Funding",
        "Conflicts of Interest",
        "Author Contributions",
        "AI Assistance Disclosure",
    ]:
        if name in sections:
            doc.add_heading(name, level=1)
            add_markdown_lines(doc, sections[name], endnote_temp=endnote_temp)

    add_numbered_references(doc)
    add_figure_legends(doc, endnote_temp=endnote_temp)

    out = OUT_DIR / ("JCO_PO_manuscript_endnote_temporary_citations.docx" if endnote_temp else "JCO_PO_manuscript.docx")
    doc.save(out)
    return out


def add_table_title(doc: Document, title: str) -> None:
    p = doc.add_paragraph()
    run = p.add_run(title)
    run.bold = True
    run.font.size = Pt(11)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)


def add_note(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(8)
    run.italic = True


def add_dataframe_table(doc: Document, headers: list[str], rows: list[list[str]], font_size: int = 8) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for idx, header in enumerate(headers):
        set_cell_text(hdr[idx], header, bold=True, size=font_size)
        set_cell_shading(hdr[idx], "D9EAF7")
    for row in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row):
            set_cell_text(cells[idx], value, size=font_size)
    doc.add_paragraph("")


def fmt_pct(value: float) -> str:
    return f"{value:.1f}"


def build_table_docx() -> Path:
    doc = Document()
    configure_table_doc_styles(doc)
    doc.add_heading("Main Tables", level=1)

    cancer_mix = pd.read_csv(TABLE_DIR / "cohort_cancer_mix.csv")
    cohorts = ["SEER", "TCGA", "MSK-IMPACT 50K"]
    rows = []
    for cohort in cohorts:
        sub = cancer_mix[cancer_mix.analysis_cohort.eq(cohort)]
        total = int(sub.denominator.iloc[0])
        row = [cohort, f"{total:,}"]
        for cancer in ["prostate", "bladder", "kidney"]:
            r = sub[sub.cancer_group.eq(cancer)].iloc[0]
            row.append(f"{int(r.n):,} ({fmt_pct(r.percent)})")
        rows.append(row)
    add_table_title(doc, "Table 1. Cohort size and cancer-group composition")
    add_dataframe_table(doc, ["Cohort", "Total", "Prostate", "Bladder", "Kidney"], rows, font_size=8)
    add_note(
        doc,
        "Values are n (%). SEER included malignant prostate, bladder, and kidney/renal pelvis cancers diagnosed from 2015 through 2023. MSK-IMPACT 50K was treated as the primary clinical sequencing comparator; MSK-MetTropism and aggregated public MSK cohorts are reported only in supplementary sensitivity tables.",
    )

    rep = pd.read_csv(TABLE_DIR / "table2_primary_representation_ratios.csv")
    selected = [
        ("TCGA", "bladder", "stage_group", "In situ"),
        ("TCGA", "bladder", "stage_group", "Localized"),
        ("TCGA", "bladder", "stage_group", "Regional"),
        ("TCGA", "bladder", "stage_group", "Distant"),
        ("TCGA", "prostate", "age_group", "75+"),
        ("TCGA", "prostate", "race_standard", "Black"),
        ("TCGA", "prostate", "race_standard", "White"),
        ("MSK-IMPACT 50K", "kidney", "age_group", "75+"),
        ("MSK-IMPACT 50K", "kidney", "age_group", "<50"),
        ("MSK-IMPACT 50K", "prostate", "age_group", "<50"),
        ("MSK-IMPACT 50K", "prostate", "age_group", "75+"),
        ("MSK-IMPACT 50K", "bladder", "age_group", "<50"),
        ("MSK-IMPACT 50K", "bladder", "age_group", "75+"),
    ]
    rows = []
    label_map = {"stage_group": "Stage", "age_group": "Age", "race_standard": "Race"}
    for cohort, cancer, variable, category in selected:
        r = rep[
            rep.analysis_cohort.eq(cohort)
            & rep.cancer_group.eq(cancer)
            & rep.variable.eq(variable)
            & rep.category.eq(category)
        ].iloc[0]
        rows.append(
            [
                cohort,
                cancer.capitalize(),
                label_map.get(variable, variable),
                category.replace("75+", "75+ years").replace("<50", "<50 years"),
                f"{int(r.n):,}/{int(r.denominator):,} ({r.cohort_percent:.1f})",
                f"{int(r.seer_n):,}/{int(r.seer_denominator):,} ({r.seer_percent:.1f})",
                f"{r.representation_ratio:.2f} ({r.rr_ci_low:.2f}-{r.rr_ci_high:.2f})",
            ]
        )
    add_table_title(doc, "Table 2. Selected representation gaps relative to SEER")
    add_dataframe_table(
        doc,
        ["Cohort", "Cancer", "Variable", "Category", "Genomic cohort, n/N (%)", "SEER, n/N (%)", "Representation ratio (95% CI)"],
        rows,
        font_size=7,
    )
    add_note(
        doc,
        "Representation ratio was calculated as genomic cohort proportion divided by SEER proportion. Race was compared only among cases with available registry or self-reported race data and conceptually comparable categories. MSK-IMPACT genetic ancestry labels were not treated as self-reported race.",
    )

    cls = pd.read_csv(TABLE_DIR / "table3_alteration_class_summary.csv")
    ratio = pd.read_csv(TABLE_DIR / "alteration_prevalence_msk_impact_vs_tcga.csv")
    classes = [
        ("prostate", "CDK12"),
        ("prostate", "HRR"),
        ("prostate", "MMR"),
        ("bladder", "DDR"),
        ("bladder", "ERBB"),
        ("bladder", "FGFR"),
        ("bladder", "MMR"),
        ("kidney", "HEREDITARY_RCC"),
        ("kidney", "PAPILLARY_RCC"),
        ("kidney", "RCC_CORE"),
    ]
    rows = []
    for cancer, alteration_class in classes:
        t = cls[
            cls.analysis_cohort.eq("TCGA")
            & cls.cancer_group.eq(cancer)
            & cls.alteration_class.eq(alteration_class)
        ].iloc[0]
        m = cls[
            cls.analysis_cohort.eq("MSK-IMPACT 50K")
            & cls.cancer_group.eq(cancer)
            & cls.alteration_class.eq(alteration_class)
        ].iloc[0]
        rr = ratio[
            ratio.level.eq("class")
            & ratio.cancer_group.eq(cancer)
            & ratio.alteration_class.eq(alteration_class)
        ].iloc[0]
        label = alteration_class.replace("_", " ").replace("RCC", "RCC")
        rows.append(
            [
                cancer.capitalize(),
                label,
                f"{int(t.n_any_altered):,}/{int(t.n_samples):,} ({t.any_alteration_percent:.1f})",
                f"{int(m.n_any_altered):,}/{int(m.n_samples):,} ({m.any_alteration_percent:.1f})",
                f"{rr.prevalence_ratio_msk_vs_tcga:.2f} ({rr.pr_ci_low:.2f}-{rr.pr_ci_high:.2f})",
                f"{t.standardization_change_percentage_points:+.1f} pp; {m.standardization_change_percentage_points:+.1f} pp",
            ]
        )
    add_table_title(doc, "Table 3. Selected alteration-class prevalence in TCGA and MSK-IMPACT 50K")
    add_dataframe_table(
        doc,
        ["Cancer", "Alteration class", "TCGA, altered/N (%)", "MSK-IMPACT 50K, altered/N (%)", "PR, MSK vs TCGA (95% CI)", "Age-sex standardization change"],
        rows,
        font_size=7,
    )
    add_note(
        doc,
        "A sample was considered altered for a class if it had at least one qualifying nonsynonymous mutation or high-level copy-number alteration in any assigned gene. Molecular denominators are class-specific samples with evaluable molecular profiles for the relevant cancer group and alteration class. Structural variants, fusions, and germline-only findings were not included in the primary alteration definition. DDR, DNA damage repair; HRR, homologous recombination repair; MMR, mismatch repair; PR, prevalence ratio; RCC, renal cell carcinoma.",
    )

    out = OUT_DIR / "JCO_PO_tables.docx"
    doc.save(out)
    return out


def _cohort_role(cohort: str) -> str:
    roles = {
        "SEER": "Population benchmark",
        "TCGA": "Primary research genomic comparator",
        "MSK-IMPACT 50K": "Primary clinical sequencing comparator",
        "MSK-MetTropism": "Descriptive sensitivity cohort",
        "MSK public all": "Aggregated descriptive sensitivity view",
    }
    return roles.get(cohort, "")


def _class_label(alteration_class: str) -> str:
    labels = {
        "CDK12": "CDK12",
        "HRR": "HRR",
        "MMR": "MMR",
        "DDR": "DDR",
        "ERBB": "ERBB",
        "FGFR": "FGFR",
        "HEREDITARY_RCC": "Hereditary RCC",
        "PAPILLARY_RCC": "Papillary RCC",
        "RCC_CORE": "RCC core",
    }
    return labels.get(alteration_class, alteration_class.replace("_", " "))


def _markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return "\n".join(lines)


def supplementary_table_rows() -> dict[str, tuple[list[str], list[list[str]], str]]:
    cancer_mix = pd.read_csv(TABLE_DIR / "cohort_cancer_mix.csv")
    cohorts = ["SEER", "TCGA", "MSK-IMPACT 50K", "MSK-MetTropism", "MSK public all"]
    s1_rows = []
    for cohort in cohorts:
        sub = cancer_mix[cancer_mix.analysis_cohort.eq(cohort)]
        total = int(sub.denominator.iloc[0])
        row = [cohort, _cohort_role(cohort), f"{total:,}"]
        for cancer in ["prostate", "bladder", "kidney"]:
            r = sub[sub.cancer_group.eq(cancer)].iloc[0]
            row.append(f"{int(r.n):,} ({fmt_pct(r.percent)})")
        s1_rows.append(row)

    genes = pd.read_csv(ROOT / "config" / "genes_of_interest.csv")
    s2_rows = []
    for (cancer, alteration_class), sub in genes.groupby(["cancer_group", "alteration_class"], sort=False):
        gene_list = ", ".join(sub["gene_symbol"].tolist())
        rationale = "; ".join(sorted({str(item).rstrip(".") for item in sub["rationale"].tolist()}))
        s2_rows.append([cancer.capitalize(), _class_label(alteration_class), gene_list, rationale])

    cls = pd.read_csv(TABLE_DIR / "table3_alteration_class_summary.csv")
    class_order = [
        ("prostate", "CDK12"),
        ("prostate", "HRR"),
        ("prostate", "MMR"),
        ("bladder", "DDR"),
        ("bladder", "ERBB"),
        ("bladder", "FGFR"),
        ("bladder", "MMR"),
        ("kidney", "HEREDITARY_RCC"),
        ("kidney", "PAPILLARY_RCC"),
        ("kidney", "RCC_CORE"),
    ]
    s3_rows = []
    for cancer, alteration_class in class_order:
        t = cls[
            cls.analysis_cohort.eq("TCGA")
            & cls.cancer_group.eq(cancer)
            & cls.alteration_class.eq(alteration_class)
        ].iloc[0]
        m = cls[
            cls.analysis_cohort.eq("MSK-IMPACT 50K")
            & cls.cancer_group.eq(cancer)
            & cls.alteration_class.eq(alteration_class)
        ].iloc[0]
        s3_rows.append(
            [
                cancer.capitalize(),
                _class_label(alteration_class),
                f"{int(t.n_samples):,}",
                f"{int(m.n_samples):,}",
                "Nonsynonymous mutation; high-level copy-number alteration",
            ]
        )

    miss = pd.read_csv(TABLE_DIR / "missingness_by_cohort_variable.csv")
    variable_labels = {
        "race_standard": "Race",
        "stage_group": "Stage",
    }
    s4_rows = []
    for cohort in ["SEER", "TCGA", "MSK-IMPACT 50K"]:
        for cancer in ["prostate", "bladder", "kidney"]:
            for variable in ["race_standard", "stage_group"]:
                sub = miss[
                    miss.analysis_cohort.eq(cohort)
                    & miss.cancer_group.eq(cancer)
                    & miss.variable.eq(variable)
                ]
                if sub.empty:
                    continue
                r = sub.iloc[0]
                missing = int(r.n_missing_or_unknown)
                total = int(r.denominator)
                available = total - missing
                s4_rows.append(
                    [
                        cohort,
                        cancer.capitalize(),
                        variable_labels[variable],
                        f"{available:,}/{total:,}",
                        f"{available / total * 100:.1f}",
                        f"{missing / total * 100:.1f}",
                    ]
                )

    return {
        "Supplementary Table S1. Data sources, analysis roles, and cancer-group composition": (
            ["Cohort", "Analysis role", "Total", "Prostate", "Bladder", "Kidney"],
            s1_rows,
            "Values are n (%). MSK public all is an aggregate descriptive view and should not be interpreted as a de-duplicated population cohort.",
        ),
        "Supplementary Table S2. Gene classes used for alteration prevalence analyses": (
            ["Cancer", "Alteration class", "Genes", "Rationale"],
            s2_rows,
            "Genes were prespecified from the project gene configuration file. Class assignment was cancer-specific.",
        ),
        "Supplementary Table S3. Molecular denominators for primary alteration-class analyses": (
            ["Cancer", "Alteration class", "TCGA molecular N", "MSK-IMPACT 50K molecular N", "Variant types included"],
            s3_rows,
            "Denominators are samples with evaluable mutation and copy-number data for the relevant cancer group and alteration class. Structural variants, fusions, and germline-only findings were not included in the primary alteration definition.",
        ),
        "Supplementary Table S4. Available-data denominators for race and stage variables in primary cohorts": (
            ["Cohort", "Cancer", "Variable", "Available/total", "Available (%)", "Missing/unknown (%)"],
            s4_rows,
            "Race was interpreted only when registry or self-reported race categories were available and comparable. Stage was not compared for MSK-IMPACT 50K because harmonized stage was unavailable.",
        ),
    }


def build_supplementary_table_docx() -> Path:
    doc = Document()
    configure_table_doc_styles(doc)
    doc.add_heading("Supplementary Tables", level=1)
    for title, (headers, rows, note) in supplementary_table_rows().items():
        add_table_title(doc, title)
        add_dataframe_table(doc, headers, rows, font_size=7)
        add_note(doc, note)
    out = OUT_DIR / "JCO_PO_supplementary_tables.docx"
    doc.save(out)
    return out


def write_supplementary_tables_markdown() -> Path:
    parts = ["# Supplementary Tables\n"]
    for title, (headers, rows, note) in supplementary_table_rows().items():
        parts.append(f"## {title}\n")
        parts.append(_markdown_table(headers, rows))
        parts.append(f"\n\nNote: {note}\n")
    out = MANUSCRIPT_DIR / "JCO_PO_supplementary_tables.md"
    out.write_text("\n".join(parts), encoding="utf-8")
    return out


def write_ris() -> Path:
    lines: list[str] = []
    for ref in REFERENCES:
        ris_type = ref["type"] if ref["type"] in {"JOUR", "DATA"} else "ELEC"
        lines.append(f"TY  - {ris_type}")
        authors = fetch_crossref_authors(ref.get("doi", "")) or ref["ris_authors"]
        for author in authors:
            lines.append(f"AU  - {author}")
        lines.append(f"TI  - {ref['title']}")
        if ref.get("journal"):
            lines.append(f"JO  - {ref['journal']}")
            lines.append(f"T2  - {ref['journal']}")
        lines.append(f"PY  - {ref['year']}")
        if ref.get("volume"):
            lines.append(f"VL  - {ref['volume']}")
        if ref.get("issue"):
            lines.append(f"IS  - {ref['issue']}")
        if ref.get("pages"):
            pages = ref["pages"].split("-")
            lines.append(f"SP  - {pages[0]}")
            if len(pages) > 1:
                lines.append(f"EP  - {pages[-1]}")
        if ref.get("doi"):
            lines.append(f"DO  - {ref['doi']}")
        if ref.get("url"):
            lines.append(f"UR  - {ref['url']}")
        if ref.get("accessed"):
            lines.append(f"Y2  - {ref['accessed']}")
        lines.append("ER  - ")
        lines.append("")
    out = OUT_DIR / "JCO_PO_references_endnote.ris"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def fetch_crossref_authors(doi: str) -> list[str]:
    if not doi:
        return []
    url = "https://api.crossref.org/works/" + quote(doi, safe="")
    try:
        with urlopen(Request(url, headers={"User-Agent": "mailto:author@example.com"}), timeout=15) as response:
            data = json.load(response)["message"]
    except Exception:
        return []
    authors = []
    for author in data.get("author", []):
        family = author.get("family", "").strip()
        given = author.get("given", "").strip()
        name = ", ".join(part for part in [family, given] if part)
        if name:
            authors.append(name)
    return authors


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manuscript = build_manuscript_docx(endnote_temp=False)
    manuscript_endnote_temp = build_manuscript_docx(endnote_temp=True)
    tables = build_table_docx()
    supplementary_tables = build_supplementary_table_docx()
    supplementary_tables_md = write_supplementary_tables_markdown()
    ris = write_ris()
    print(manuscript)
    print(manuscript_endnote_temp)
    print(tables)
    print(supplementary_tables)
    print(supplementary_tables_md)
    print(ris)


if __name__ == "__main__":
    main()
