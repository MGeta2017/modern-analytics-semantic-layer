#!/usr/bin/env python3
"""Build Power BI report visuals (PBIR) and preview dashboard images.

Writes visual.json definitions under
powerbi/HealthcareAnalytics.Report/definition/pages/*/visuals/ and
renders matching preview PNGs to powerbi/preview/ from the exported
CSVs in powerbi/data/ (run scripts/export_for_powerbi.py first).
The previews mirror the report pages so the repo shows the visuals
without Power BI Desktop; the numbers come from the same CSVs the
semantic model loads.
"""

import csv
import json
import os
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent.parent
POWERBI = ROOT / "powerbi"
DATA = POWERBI / "data"
PAGES = POWERBI / "HealthcareAnalytics.Report" / "definition" / "pages"
PREVIEW = POWERBI / "preview"

COLORS = ["#0F4C75", "#1B998B", "#F2A65A", "#7FB3D5",
          "#2E4057", "#A8DADC", "#E76F51", "#6A8EAE"]
INK = "#1F2A37"

# ---------------------------------------------------------------- PBIR


def measure(name):
    return {
        "field": {"Measure": {
            "Expression": {"SourceRef": {"Entity": "fct_encounters"}},
            "Property": name}},
        "queryRef": f"fct_encounters.{name}",
        "nativeQueryRef": name,
    }


def column(table, name):
    return {
        "field": {"Column": {
            "Expression": {"SourceRef": {"Entity": table}},
            "Property": name}},
        "queryRef": f"{table}.{name}",
        "nativeQueryRef": name,
    }


def agg_sum(table, name):
    return {
        "field": {"Aggregation": {
            "Expression": {"Column": {
                "Expression": {"SourceRef": {"Entity": table}},
                "Property": name}},
            "Function": 0}},
        "queryRef": f"Sum({table}.{name})",
        "nativeQueryRef": f"Sum of {name}",
    }


def visual(name, vtype, x, y, w, h, roles, title):
    return name, {
        "$schema": ("https://developer.microsoft.com/json-schemas/fabric/"
                    "item/report/definition/visualContainer/1.0.0/schema.json"),
        "name": name,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w,
                     "tabOrder": 0},
        "visual": {
            "visualType": vtype,
            "query": {"queryState": {
                role: {"projections": fields}
                for role, fields in roles.items()}},
            "objects": {"title": [{"properties": {
                "show": {"expr": {"Literal": {"Value": "true"}}},
                "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
            }}]},
            "drillFilterOtherVisuals": True,
        },
    }


def slicer(name, table, col, x, title):
    return visual(name, "slicer", x, 16, 300, 64,
                  {"Values": [column(table, col)]}, title)


def card(name, meas, x, title, w=300):
    return visual(name, "card", x, 96, w, 110,
                  {"Values": [measure(meas)]}, title)


PAGE_VISUALS = {
    "page1": [  # Executive
        slicer("slicerYear", "dim_date", "Year", 16, "Year"),
        slicer("slicerClass", "fct_encounters", "encounter_class", 332,
               "Encounter Class"),
        slicer("slicerPayer", "dim_payer", "payer_name", 648, "Payer"),
        card("cardEncounters", "Total Encounters", 16, "Total Encounters"),
        card("cardPatients", "Total Patients", 332, "Total Patients"),
        card("cardCost", "Total Encounter Cost", 648,
             "Total Encounter Cost"),
        card("cardCoverage", "Payer Coverage Rate", 964,
             "Payer Coverage Rate"),
        visual("lineEncountersByMonth", "lineChart", 16, 222, 780, 470,
               {"Category": [column("dim_date", "Year Month")],
                "Y": [measure("Total Encounters")]},
               "Encounters by Month"),
        visual("barCostByClass", "barChart", 812, 222, 452, 230,
               {"Category": [column("fct_encounters", "encounter_class")],
                "Y": [measure("Total Encounter Cost")]},
               "Cost by Encounter Class"),
        visual("donutCostByOwnership", "donutChart", 812, 468, 452, 224,
               {"Category": [column("dim_payer", "ownership")],
                "Y": [measure("Total Encounter Cost")]},
               "Cost by Payer Ownership"),
    ],
    "page2": [  # Utilization
        slicer("slicerYear", "dim_date", "Year", 16, "Year"),
        slicer("slicerState", "dim_patient", "state", 332, "Patient State"),
        slicer("slicerSpecialty", "dim_provider", "specialty", 648,
               "Specialty"),
        card("cardPerPatient", "Encounters per Patient", 16,
             "Encounters per Patient"),
        card("cardEncounters", "Total Encounters", 332, "Total Encounters"),
        card("cardPatients", "Total Patients", 648, "Total Patients"),
        visual("barByClass", "barChart", 16, 222, 612, 470,
               {"Category": [column("fct_encounters", "encounter_class")],
                "Y": [measure("Total Encounters")]},
               "Encounters by Encounter Class"),
        visual("barByCity", "barChart", 644, 222, 620, 230,
               {"Category": [column("dim_patient", "city")],
                "Y": [measure("Total Encounters")]},
               "Encounters by Patient City"),
        visual("matrixClassYear", "matrix", 644, 468, 620, 224,
               {"Rows": [column("fct_encounters", "encounter_class")],
                "Columns": [column("dim_date", "Year")],
                "Values": [measure("Total Encounters")]},
               "Encounters by Class and Year"),
    ],
    "page3": [  # Cost & Coverage
        slicer("slicerYear", "dim_date", "Year", 16, "Year"),
        slicer("slicerOwnership", "dim_payer", "ownership", 332,
               "Payer Ownership"),
        slicer("slicerClaimStatus", "fct_claims", "status", 648,
               "Claim Status"),
        card("cardAvgCost", "Average Cost per Encounter", 16,
             "Average Cost per Encounter"),
        card("cardPatientResp", "Patient Responsibility", 332,
             "Patient Responsibility"),
        card("cardOutstanding", "Outstanding Amount", 648,
             "Outstanding Amount"),
        card("cardCoverageRate", "Payer Coverage Rate", 964,
             "Payer Coverage Rate"),
        visual("barCoverageByPayer", "barChart", 16, 222, 612, 470,
               {"Category": [column("dim_payer", "payer_name")],
                "Y": [measure("Payer Coverage Rate")]},
               "Coverage Rate by Payer"),
        visual("colCostVsCoverage", "clusteredColumnChart",
               644, 222, 620, 230,
               {"Category": [column("dim_date", "Year Month")],
                "Y": [measure("Total Encounter Cost"),
                      measure("Total Payer Coverage")]},
               "Cost vs Coverage by Month"),
        visual("donutWhoPays", "donutChart", 644, 468, 620, 224,
               {"Category": [column("dim_payer", "ownership")],
                "Y": [measure("Total Payer Coverage")]},
               "Payer Coverage by Ownership"),
    ],
    "page4": [  # Conditions
        slicer("slicerYear", "dim_date", "Year", 16, "Year"),
        visual("barTopConditions", "barChart", 16, 96, 780, 596,
               {"Category": [column("mart_condition_prevalence",
                                     "condition_description")],
                "Y": [agg_sum("mart_condition_prevalence",
                              "condition_records")]},
               "Top Conditions by Records"),
        visual("tableConditions", "tableEx", 812, 96, 452, 596,
               {"Values": [
                   column("mart_condition_prevalence",
                          "condition_description"),
                   agg_sum("mart_condition_prevalence", "condition_records"),
                   agg_sum("mart_condition_prevalence", "patients"),
                   column("mart_condition_prevalence", "first_recorded_date"),
                   column("mart_condition_prevalence", "last_recorded_date"),
               ]},
               "Condition Prevalence"),
    ],
}


def write_visuals():
    count = 0
    for page, visuals in PAGE_VISUALS.items():
        base = PAGES / page / "visuals"
        for name, doc in visuals:
            folder = base / name
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "visual.json").write_text(
                json.dumps(doc, indent=2) + "\n")
            count += 1
    return count


# -------------------------------------------------------------- previews


def load(name):
    with open(DATA / name, newline="") as fh:
        return list(csv.DictReader(fh))


def money(v):
    return f"${v:,.0f}"


def style_ax(ax, title):
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold",
                 color=COLORS[0])
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=INK, labelsize=9)
    ax.grid(axis="x", color="#E5E7EB", linewidth=0.6)
    ax.set_axisbelow(True)


def cards(fig, items):
    for i, (label, value) in enumerate(items):
        x = 0.04 + i * 0.24
        fig.patches.append(plt.Rectangle(
            (x, 0.832), 0.215, 0.092, transform=fig.transFigure,
            facecolor="#EFF6FA", edgecolor=COLORS[0], linewidth=1.2,
            zorder=1))
        fig.text(x + 0.012, 0.902, label, fontsize=10, color=INK, zorder=2)
        fig.text(x + 0.012, 0.848, value, fontsize=17, fontweight="bold",
                 color=COLORS[0], zorder=2)


def page_fig(title, subtitle):
    fig = plt.figure(figsize=(16, 9), dpi=110)
    fig.patch.set_facecolor("white")
    fig.text(0.04, 0.965, title, fontsize=20, fontweight="bold",
             color=COLORS[0])
    fig.text(0.04, 0.942, subtitle, fontsize=11, color="#4B5563")
    return fig


def save(fig, name):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    fig.savefig(PREVIEW / name, facecolor="white")
    plt.close(fig)


def barh(ax, pairs, title, fmt=lambda v: f"{v:,.0f}", color=COLORS[0]):
    labels = [p[0] for p in pairs][::-1]
    values = [p[1] for p in pairs][::-1]
    ax.barh(labels, values, color=color, height=0.62)
    for i, v in enumerate(values):
        ax.text(v, i, " " + fmt(v), va="center", fontsize=9, color=INK)
    ax.set_xlim(0, max(values) * 1.18 if values else 1)
    style_ax(ax, title)


def main():
    enc = load("fct_encounters.csv")
    claims = load("fct_claims.csv")
    patients = {r["patient_id"]: r for r in load("dim_patient.csv")}
    providers = {r["provider_id"]: r for r in load("dim_provider.csv")}
    conditions = load("mart_condition_prevalence.csv")

    total_enc = len(enc)
    total_patients = len({r["patient_id"] for r in enc})
    total_cost = sum(float(r["total_claim_cost"]) for r in enc)
    total_cov = sum(float(r["payer_coverage"]) for r in enc)
    patient_resp = sum(float(r["patient_responsibility"]) for r in enc)
    outstanding = sum(float(r["outstanding_amount"]) for r in claims)
    coverage_rate = total_cov / total_cost
    print(f"encounters={total_enc} patients={total_patients} "
          f"cost={total_cost:,.2f} coverage={total_cov:,.2f} "
          f"patient_resp={patient_resp:,.2f} outstanding={outstanding:,.2f} "
          f"rate={coverage_rate:.4f}")
    assert total_enc == 5769 and abs(total_cost - 12447819.15) < 0.01
    assert abs(total_cov - 9229561.51) < 0.01

    by_month = Counter(r["encounter_date"][:7] for r in enc)
    months = sorted(by_month)
    cost_month = defaultdict(float)
    cov_month = defaultdict(float)
    for r in enc:
        cost_month[r["encounter_date"][:7]] += float(r["total_claim_cost"])
        cov_month[r["encounter_date"][:7]] += float(r["payer_coverage"])
    cost_class = defaultdict(float)
    for r in enc:
        cost_class[r["encounter_class"]] += float(r["total_claim_cost"])
    cost_own = defaultdict(float)
    cov_own = defaultdict(float)
    for r in enc:
        cost_own[r["payer_ownership"]] += float(r["total_claim_cost"])
        cov_own[r["payer_ownership"]] += float(r["payer_coverage"])

    # Executive
    fig = page_fig("Executive",
                   "Healthcare analytics  |  synthetic Synthea data via Kaggle")
    cards(fig, [("Total Encounters", f"{total_enc:,}"),
                ("Total Patients", f"{total_patients:,}"),
                ("Total Encounter Cost", money(total_cost)),
                ("Payer Coverage Rate", f"{coverage_rate:.1%}")])
    ax = fig.add_axes([0.055, 0.10, 0.55, 0.66])
    ax.plot(months, [by_month[m] for m in months], color=COLORS[0],
            linewidth=2)
    ax.fill_between(months, [by_month[m] for m in months],
                    color=COLORS[3], alpha=0.35)
    ax.set_xticks(months[::12])
    ax.tick_params(axis="x", rotation=30)
    style_ax(ax, "Encounters by Month")
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.6)
    ax = fig.add_axes([0.68, 0.47, 0.27, 0.29])
    barh(ax, sorted(cost_class.items(), key=lambda p: -p[1]),
         "Cost by Encounter Class", money)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v/1e6:.0f}M"))
    ax = fig.add_axes([0.70, 0.08, 0.23, 0.30])
    vals = sorted(cost_own.items(), key=lambda p: -p[1])
    ax.pie([v for _, v in vals], labels=[k for k, _ in vals],
           colors=COLORS, autopct="%1.0f%%", wedgeprops=dict(width=0.45),
           textprops=dict(fontsize=9, color=INK))
    style_ax(ax, "Cost by Payer Ownership")
    ax.grid(False)
    save(fig, "executive.png")

    # Utilization
    by_class = Counter(r["encounter_class"] for r in enc)
    by_city = Counter(patients.get(r["patient_id"], {}).get(
        "city", "Unknown") for r in enc)
    years = sorted({r["encounter_date"][:4] for r in enc})
    classes = sorted({r["encounter_class"] for r in enc})
    matrix = {(c, y): 0 for c in classes for y in years}
    for r in enc:
        matrix[(r["encounter_class"], r["encounter_date"][:4])] += 1
    fig = page_fig("Utilization", "Who is using care, where, and how often")
    cards(fig, [("Encounters per Patient",
                 f"{total_enc / total_patients:.2f}"),
                ("Total Encounters", f"{total_enc:,}"),
                ("Total Patients", f"{total_patients:,}"),
                ("Providers", f"{len(providers):,}")])
    ax = fig.add_axes([0.16, 0.10, 0.36, 0.66])
    barh(ax, by_class.most_common(10), "Encounters by Encounter Class",
         color=COLORS[1])
    ax = fig.add_axes([0.62, 0.47, 0.33, 0.29])
    barh(ax, by_city.most_common(8), "Encounters by Patient City",
         color=COLORS[1])
    ax = fig.add_axes([0.60, 0.08, 0.36, 0.30])
    ax.axis("off")
    rows = [[f"{matrix[(c, y)]:,}" for y in years] for c in classes]
    table = ax.table(cellText=rows, rowLabels=classes, colLabels=years,
                     loc="center", cellLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 1.25)
    ax.set_title("Encounters by Class and Year", loc="left", fontsize=13,
                 fontweight="bold", color=COLORS[0])
    save(fig, "utilization.png")

    # Cost & Coverage
    payer_cost = defaultdict(float)
    payer_cov = defaultdict(float)
    for r in enc:
        payer_cost[r["payer_name"]] += float(r["total_claim_cost"])
        payer_cov[r["payer_name"]] += float(r["payer_coverage"])
    rates = sorted(((k, payer_cov[k] / v) for k, v in payer_cost.items()
                    if v > 0), key=lambda p: -p[1])
    fig = page_fig("Cost & Coverage",
                   "What care costs, who pays, and what is still outstanding")
    cards(fig, [("Avg Cost per Encounter", money(total_cost / total_enc)),
                ("Patient Responsibility", money(patient_resp)),
                ("Outstanding Amount", money(outstanding)),
                ("Payer Coverage Rate", f"{coverage_rate:.1%}")])
    ax = fig.add_axes([0.17, 0.10, 0.34, 0.66])
    barh(ax, rates, "Coverage Rate by Payer", lambda v: f"{v:.0%}",
         color=COLORS[2])
    ax.set_xlim(0, 1.15)
    ax = fig.add_axes([0.585, 0.47, 0.37, 0.29])
    x = range(len(months))
    ax.bar([i - 0.2 for i in x], [cost_month[m] for m in months],
           width=0.4, color=COLORS[0], label="Cost")
    ax.bar([i + 0.2 for i in x], [cov_month[m] for m in months],
           width=0.4, color=COLORS[1], label="Coverage")
    ax.set_xticks(list(x)[::12])
    ax.set_xticklabels(months[::12], rotation=30, ha="left")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v/1e3:.0f}k"))
    ax.legend(frameon=False, fontsize=9)
    style_ax(ax, "Cost vs Coverage by Month")
    ax = fig.add_axes([0.63, 0.08, 0.27, 0.30])
    vals = sorted(cov_own.items(), key=lambda p: -p[1])
    ax.pie([v for _, v in vals], labels=[k for k, _ in vals],
           colors=COLORS[1:], autopct="%1.0f%%",
           wedgeprops=dict(width=0.45),
           textprops=dict(fontsize=9, color=INK))
    style_ax(ax, "Payer Coverage by Ownership")
    ax.grid(False)
    save(fig, "cost-coverage.png")

    # Conditions
    top = sorted(conditions,
                 key=lambda r: -int(r["condition_records"]))[:12]
    fig = page_fig("Conditions",
                   "Most recorded conditions and the patients behind them")
    cards(fig, [("Condition Records",
                 f"{sum(int(r['condition_records']) for r in conditions):,}"),
                ("Distinct Conditions", f"{len(conditions):,}"),
                ("Total Patients", f"{total_patients:,}"),
                ("Total Encounters", f"{total_enc:,}")])
    ax = fig.add_axes([0.30, 0.10, 0.30, 0.66])
    barh(ax, [(r["condition_description"].split(" (")[0][:42],
               int(r["condition_records"])) for r in top],
         "Top Conditions by Records", color=COLORS[6])
    ax = fig.add_axes([0.66, 0.10, 0.30, 0.66])
    ax.axis("off")
    rows = [[r["condition_description"].split(" (")[0][:30],
             f"{int(r['condition_records']):,}",
             f"{int(r['patients']):,}"] for r in top]
    table = ax.table(cellText=rows,
                     colLabels=["Condition", "Records", "Patients"],
                     loc="center", cellLoc="left")
    table.auto_set_font_size(False)
    table.set_fontsize(8.5)
    table.scale(1, 1.5)
    ax.set_title("Condition Prevalence", loc="left", fontsize=13,
                 fontweight="bold", color=COLORS[0])
    save(fig, "conditions.png")

    n = write_visuals()
    print(f"wrote {n} PBIR visuals and 4 preview PNGs to {PREVIEW}")


if __name__ == "__main__":
    main()
