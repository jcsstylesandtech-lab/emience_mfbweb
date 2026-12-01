# Working Capital Financing: Structure Review

**For:** Advisory Committee of Experts (Shariah), Compliance, Legal and Financing
**Prepared for:** Eminence Microfinance Bank Limited
**Status:** Discussion paper for committee decision. It is not a fatwa or legal opinion.
**Website position until decided:** Working Capital is shown as *"Under Shariah & regulatory review — not yet offered"*. Customers can only register interest (`financingStatus.working_capital = "review"` in `assets/js/main.js`).

---

## 1. The question

Can business working capital be offered through **Qard (Qard Hasan)** instead of a conventional interest-bearing loan? If not for every case, which approved Islamic structures fit better?

## 2. Qard Hasan: what it is

A benevolent loan. The borrower repays only the principal. Any increase that is stipulated or customary in exchange for time is riba and is prohibited.

| Point to decide | Analysis | Recommendation |
|---|---|---|
| **Is it interest-free and repayable?** | Yes, by definition. The bank can require repayment of principal on agreed dates and take security or a guarantor. | Suitable as a repayable facility. |
| **Can the bank charge an administrative or service fee?** | The prevailing position (e.g. AAOIFI Shariah Standard on Qard) permits recovering the **actual direct cost** of granting and servicing the loan. The charge must **not** be linked to the amount or tenor, and must not exceed actual cost. A percentage fee, or one that rises with time, would be riba in disguise. | **Committee to rule.** If allowed, use a fixed, cost-based amount, documented and reviewed periodically. |
| **Is it suitable for the microfinance model?** | It fits small, short-term, inclusion-focused needs (e.g. micro-traders bridging a few weeks). It does not fit larger or recurring needs. | Limited use only. |
| **Is it financially sustainable?** | The bank earns **no return**, yet carries funding cost, operating cost and credit loss. At scale it erodes capital. Funding must also be considered: using Qard current-account deposits to make Qard loans needs committee review of liquidity risk and of whether depositors' funds may be used this way. | Fund from a **defined, capped pool** (e.g. a portion of equity or a designated benevolent fund). Do not make it the default working-capital product. |
| **Late payment** | No penalty may accrue to the bank as income. A pre-agreed charity undertaking, if approved, goes to charity. | Committee to approve wording. |

**Conclusion on Qard Hasan:** suitable **only** as a small, capped, short-tenor facility for inclusion purposes, with any fee limited to actual cost. It should **not** be the bank's main working-capital product.

## 3. Alternatives that suit most working-capital needs

| Need | Suggested structure | How the bank earns | Main controls |
|---|---|---|---|
| Buying stock or raw materials | **Murabaha** (incl. a revolving Murabaha line, each draw a separate sale) | Disclosed profit on each sale | Bank must own (actual or constructive possession) before sale; agency documents kept separate |
| Producers needing cash before delivery (e.g. agriculture) | **Salam**, often with a parallel Salam/sale | Price difference on goods | Full price paid upfront; goods specified exactly; delivery risk |
| Goods made to order | **Istisna'a** (with parallel Istisna'a) | Price difference | Specifications and stage payments |
| Ongoing operating cycle of an established SME | **Running Musharakah** or **Mudarabah** on the business cycle | Share of actual profit | Reliable books and reporting; profit calculation method approved by the committee |
| Short, small bridging needs | **Qard Hasan** (capped pool) | None (cost recovery only, if approved) | Pool limit, borrower limit, tenor limit |

## 4. Regulatory points for Compliance

- Confirm that each structure is permitted for a **non-interest microfinance bank** under the CBN framework and guidelines for non-interest financial institutions, and under the bank's licence.
- Confirm any required CBN or FRACE notification for new products.
- Confirm the **single-obligor limits** and **prudential guidelines** that apply to these exposures. Check how Murabaha receivables, Ijarah assets and Musharakah/Mudarabah investments are classified and provisioned.
- Confirm that **tariff disclosure** under the CBN Guide to Charges applies to any Qard cost-recovery fee.
- Confirm consumer-protection disclosure (total cost, profit rate, schedule) for each product.

## 5. Items flagged for the Shariah committee

1. Qard Hasan: whether a cost-recovery fee is allowed and how it is calculated; the funding source and pool cap.
2. Whether depositors' Qard current-account funds may fund Qard Hasan or other financing.
3. Murabaha: the wording of the purchase undertaking (wa'd), the agency arrangement, and treatment of early-settlement rebates (ibra').
4. Murabaha/Ijarah: late-payment charity undertaking (whether to allow it, and its wording).
5. Ijarah: who carries takaful and major maintenance costs and how they enter the rental; the promise to transfer ownership in Ijarah Muntahia Bittamleek.
6. Mudarabah: profit calculation, reporting frequency, and when security can be called (negligence, misconduct or breach only).
7. Trade financing: which of Murabaha, Salam, Istisna'a and Musharakah are approved for launch.
8. Mudarabah **savings** accounts: the profit-sharing ratio, pool accounting, and the loss disclosure shown to depositors.

## 6. Decision requested

1. Approve, amend or reject Qard Hasan as a capped micro working-capital facility.
2. Approve the structures in section 3 for working capital, in order of priority.
3. When approved, change `financingStatus.working_capital` to `"available"` and update the Working Capital section on `financing.html` with the approved terms, eligibility and documents.
