# AI Usage and Analytical Judgment

## 1. How AI Was Used

AI was used to assist with Python scripting, SQL query development, statistical analysis, dashboard design and business interpretation.

## 2. Identification of an AI Limitation

An AI-generated dashboard calculated contribution margin directly from delivered-order records. This approach can omit fixed operating costs associated with store-nights that receive no orders.

Such an omission could overestimate the profitability of night delivery.

## 3. Verification and Handling

The unit economics analysis explicitly constructed all eligible store-night combinations, including potential zero-order nights.

The following results were obtained:

- Night-enabled stores: 16
- Total store-nights: 896
- Zero-order store-nights: 0
- Total night store operating cost: ₹20,60,800
- Night contribution margin per order: −₹21.52

Although the current dataset contains no empty store-nights, this validation identified an important limitation that must be considered when applying the dashboard to future datasets.

## 4. Statistical Judgment

The experiment analysis included all 42,000 assigned customers, including customers who placed zero orders.

Free delivery increased order frequency by 14.85%, but reduced contribution margin per assigned user by ₹19.17. Therefore, higher demand alone was not considered sufficient evidence of business success.

## 5. Responsible AI Usage

AI-generated outputs were checked against executed scripts, SQL results and statistical confidence intervals. Recommendations were based on financial performance and customer behaviour rather than relying solely on AI-generated conclusions.

## 6. Actual AI Error and Correction

During dashboard planning, the AI-generated preview incorrectly reported total net GMV as ₹9.05 crore.

The executed dashboard reported ₹95,121,024.41 (approximately ₹9.51 crore). This was independently cross-checked by adding the four city-level net GMV values from the SQL business question results.

An additional verification compared contribution margins across the entire dataset and the post-launch period. The daytime margin changed from ₹97.33 to ₹97.17, confirming the importance of applying the correct time-period filter.

These checks demonstrate why AI-generated numerical summaries should be validated against actual analytical outputs before being included in business reports.

## Conclusion

AI accelerated the analytical workflow, but data validation, statistical interpretation and business judgment remained essential for producing reliable recommendations.