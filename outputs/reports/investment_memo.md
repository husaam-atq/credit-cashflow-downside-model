# Investment Memo: Credit Cashflow, LBO Returns & Downside Case Model

**Synthetic-data disclaimer:** This project uses synthetic illustrative financials for a fictional leveraged company. It is designed to demonstrate private credit, restructuring and PE investment analytics workflows, not to provide investment advice or analyse a real borrower. Private credit facility, covenant and portfolio company data is often confidential, so synthetic data is used to demonstrate modelling logic and credit judgement.

## 1. Executive Summary
The model assesses a hypothetical sponsor acquisition of Northstar Services Group Ltd, a fictional software-enabled B2B services platform. The base case is credit-supportive: net leverage deleverages from 4.0x to 1.7x, interest coverage improves from 2.8x to 4.9x and no covenant breach is flagged. The downside case creates a realistic lender monitoring issue, with net leverage moving from 4.9x to 3.9x, minimum covenant headroom of -4.3% and breaches in FY2026, FY2027. The stress case causes liquidity exhaustion, covenant breaches in FY2025, FY2026, FY2027, FY2028, FY2029, impaired lender recovery of 54% to 98% and sponsor equity impairment.

## 2. Company Overview
Northstar Services Group Ltd is a fictional mid-market services business with FY2024 revenue of GBP 205.0m and EBITDA of GBP 34.0m. The case study assumes a sponsor-backed acquisition funded with senior secured debt, minimum cash and an undrawn revolving credit facility. The lender underwrites downside protection; the sponsor assesses exit value, deleveraging and operating value creation.

## 3. Historical Performance
Historical revenue increased from GBP 172.0m to GBP 205.0m, with EBITDA margin improving to 16.6%. The historical profile supports a cash-generative credit story, but opening leverage of 4.8x means covenant headroom and liquidity remain important lender controls.

## 4. Base Case Forecast
The base case assumes modest revenue growth, stable to improving margins and cash sweep-led debt reduction. Net leverage trajectory is 4.0x -> 3.4x -> 2.8x -> 2.2x -> 1.7x; minimum covenant headroom remains positive at 13.9%; minimum liquidity is GBP 42.1m. This supports a lendable base case with improving debt capacity rather than a static high-leverage capital structure.

## 5. Downside and Stress Case Risks
The downside case is a pressure case rather than a collapse case. Net leverage trajectory is 4.9x -> 5.1x -> 4.8x -> 4.4x -> 3.9x; interest coverage moves from 2.1x to 2.6x; covenant breaches occur in FY2026, FY2027 before recovery in later years. The stress case assumes a commercially plausible operating shock: lower revenue, EBITDA margin compression, working capital pressure and higher debt cost. Net leverage trajectory is 6.8x -> 8.5x -> 8.5x -> 7.6x -> 6.8x; stress interest coverage troughs at 1.0x; liquidity shortfall peaks at GBP 18.6m.

## 6. Debt Capacity and Credit Metrics
Opening senior secured debt is GBP 165.0m, equal to 4.8x gross leverage on entry EBITDA. In the base case, free cash flow supports amortisation and optional cash sweep. In the downside case, thinner EBITDA and working capital drag reduce debt-service capacity. In stress, the RCF is drawn and the company cannot maintain minimum liquidity without stakeholder action.

## 7. Covenant Analysis
The covenant package tests maximum net leverage, minimum interest coverage, minimum liquidity and fixed charge coverage. Base case breach years: None. Downside breach years: FY2026, FY2027. Stress breach years: FY2025, FY2026, FY2027, FY2028, FY2029. The downside case is useful for lender monitoring because it shows near-term covenant pressure without immediately destroying enterprise value.

## 8. Liquidity and Debt-Service Capacity
Liquidity includes cash plus undrawn RCF availability. Minimum liquidity by scenario is GBP 42.1m in base, GBP 38.3m in downside and GBP 0.0m in stress. Stress liquidity falls to zero, making the case a restructuring trigger rather than a simple covenant waiver.

## 9. Recovery Analysis
Using trough EBITDA and 5.0x to 9.0x EV/EBITDA multiples, lender recovery ranges are 100% to 100% in base, 89% to 100% in downside and 54% to 98% in stress. The stress case shows why lender downside analysis cannot stop at covenant compliance: valuation multiple compression and lower trough EBITDA can impair recovery even before considering process costs.

## 10. Restructuring Options
The restructuring module compares no action, PIK interest deferral, sponsor equity injection, debt haircut, asset sale, cost savings / capex reduction and a combined package. The top-ranked option is Combined Restructuring Package (GBP 69.5m ending liquidity, 2.8x net leverage, PASS). The package works because it shares the burden across liquidity support, balance sheet repair and operational improvement. PIK-only is weaker at PIK Interest / Deferral (6.8x net leverage, 80.5% lender recovery, BREACH) because it preserves cash short term but increases debt claims and does not fix leverage.

## 11. Lender Perspective
The lender focus is downside protection: leverage, cash interest coverage, fixed charge coverage, minimum liquidity, RCF availability and recovery under low valuation multiples. The base case supports repayment capacity. The downside case would likely require heightened reporting, amendment economics or a covenant reset. The stress case would require a funded solution, asset sale, sponsor support or liability management plan.

## 12. Sponsor Perspective
The sponsor focus is entry valuation, exit optionality, EBITDA growth, margin improvement and deleveraging. Sponsor equity contribution is GBP 162.2m against entry enterprise value of GBP 306.3m. Base returns are 1.9x / 14.0%. Downside returns fall to 0.7x / -6.0%. Stress returns fall to 0.0x / -100.0%, which is mathematically consistent with exit enterprise value being insufficient to cover net debt.

## 13. LBO Returns Analysis
The entry valuation is GBP 306.3m at 9.0x EBITDA, funded with sponsor equity of GBP 162.2m and senior secured debt. The base exit case generates enterprise value of GBP 389.0m, exit equity value of GBP 312.4m and sponsor returns of 1.9x / 14.0%.

## 14. Value Creation Plan
The value creation case layers in revenue growth improvement, EBITDA margin expansion, cost savings, working capital improvement and capex discipline. It improves sponsor returns to 3.1x / 25.1%, an uplift of 1.1x MOIC and 11.1% IRR versus base. Main value drivers are operational / margin improvement of GBP 112.2m, EBITDA growth of GBP 105.6m, debt paydown of GBP 102.9m and cash accumulation of GBP 25.0m.

## 15. Sponsor Equity Returns
Downside returns fall materially because lower EBITDA and exit multiple assumptions leave less equity value after debt repayment. Stress wipes out sponsor equity in the model because exit enterprise value is below net debt. The value creation case exit enterprise value is GBP 524.1m, and exit equity value is GBP 497.0m.

## 16. Investment Committee Recommendation
Under base case assumptions, the credit is supportable with covenant monitoring, liquidity discipline and cash sweep protection. Under downside and stress cases, the lender should require early reporting triggers, amendment economics and a credible contingency plan. From the sponsor perspective, the investment case is investable only if operational improvements convert into EBITDA growth, cash generation and deleveraging. The committee recommendation would be to underwrite the base case, size debt to the downside case and pre-negotiate restructuring levers for stress.

## 17. Key Limitations
The dataset is synthetic and illustrative. The model is simplified versus a full lender or sponsor workbook and excludes monthly cash flows, tax structuring, intercreditor waterfalls, legal documentation review, process costs, management adjustments, diligence findings and third-party valuation evidence.
