# Hospital Readmissions Scorecard

**Live case study:** https://pandaandi.github.io/hospital-readmissions-scorecard/

An interactive quality-reporting case study built on Medicare's Hospital Readmissions Reduction Program (HRRP), FY 2025: 3,085 hospitals, six conditions, discharges from July 2020 to June 2023.

- **Scorecard:** pick any hospital to see its excess readmission ratio for each condition, where it falls among all hospitals, and estimated excess readmissions.
- **Where the excess is:** heart failure and pneumonia account for 73.9% of estimated excess readmissions nationally.
- **Systemic or condition-specific:** ratios are only weakly correlated across conditions (0.04–0.38), but 36 hospitals are above expected on all six, 3.9 times what chance would produce.
- **Volume and precision:** CMS's model pulls small hospitals toward 1.00, so ranking them on raw ratios misleads.

## Reproduce

```bash
pip install pandas numpy
python analysis.py data/FY_2025_Hospital_Readmissions_Reduction_Program_Hospital.csv out
```

To update to a newer program year, download the latest "Hospital Readmissions Reduction Program – Hospital" file from the [CMS Provider Data Catalog](https://data.cms.gov/provider-data/) and rerun.

## Methods

- Excess readmissions per hospital and condition = discharges × (predicted rate − expected rate) / 100. CMS suppresses counts when readmissions are under 11, so those rows have no estimate.
- Chance comparison: Poisson-binomial distribution using each condition's share of hospitals above 1.00, among hospitals scored on all six conditions.
- Reference line is 1.00. Actual HRRP penalties compare hospitals within peer groups by dual-eligible share, which this file does not include.

## Data and license

CMS Provider Data Catalog, "FY 2025 Hospital Readmissions Reduction Program – Hospital" (U.S. government work, public domain), included in `data/`. d3 is under its own license (LICENSE-d3.txt).

---
Andi W. · Healthcare data analyst · Also see [Medicaid expansion](https://pandaandi.github.io/medicaid-did-case-study/) and [clinic no-shows](https://pandaandi.github.io/clinic-no-show-analysis/)
