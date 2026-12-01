# Website Update: Implementation Report

**Eminence Microfinance Bank: digital Islamic microfinance update** · 1 December 2026

## 1. What existed before

| Area | Finding |
|---|---|
| Website | Static site (Apache/cPanel). Header, navigation and footer come from `assets/js/main.js`. |
| Account opening | Every "Open an Account" button went to the **enquiry form** (`accountOpeningUrl` was empty). The "Ways to apply" sections listed **visiting the Kubwa office** as a main option. |
| Apps | Real store links for two separate apps: **Eminence Mobile Banking** (individual) and **Eminence Business**. No web registration URLs. |
| Backend | **None for the website.** `formEndpoint` was empty, so the contact form only told visitors to email. The bank's only server code was the chatbot (FastAPI on cPanel). |
| Financing | One generic "Business Financing" card and one "Personal Financing" card, both pointing to the enquiry form. No products or requirements were described. |
| Fees | A vague FAQ ("fees depend on the account"), and Terms §10 still referred to "interest". No tariff or fee schedule existed on the site. |
| Support | Branch visit was given equal weight with online channels. The Contact page form went nowhere. |

## 2. What changed

### Account opening: two separate digital paths
- New page **`open-account.html`**. Every "Open an Account" button on the site now leads here, never to an enquiry form.
  - **Open Individual Account** goes to the Eminence Mobile Banking app.
  - **Open Business Account** goes to the Eminence Business app.
  - On a phone, each button opens the correct app store for that device. On a computer it shows the store badges and a web application form.
- **Web applications** (for customers without the app): separate Individual and Business forms.
  - Individual: personal details, BVN, NIN, ID and photograph.
  - Business: CAC number, TIN, company details, and the signatory's BVN, NIN and ID. Required uploads are the CAC certificate, CAC status report, the signatory's ID and photograph, and proof of address. A board resolution and TIN certificate are optional.
- The process states clearly that nothing is activated automatically: **Register → Submit → Bank verification → Bank approval → Activation.**
- On Personal and Business pages, account buttons go to the right path, and "Visit our office" was replaced by app / web / online-help options.

### Financing: new page `financing.html`
- **Murabaha, Ijarah, Mudarabah, Trade Financing, Working Capital, Other products.** Each has its contract structure explained, plus purpose & benefits, eligibility, documents, how to apply, FAQs, and an Apply / Ask button.
- Contract mechanics are explained, not just named:
  - Murabaha: the bank owns the asset before selling it, and the price is fixed once signed.
  - Ijarah: the bank owns the asset and carries ownership risks and takaful.
  - Mudarabah: the roles of Rabb-ul-Mal and Mudarib; profit shared by an agreed ratio of **actual** profit; capital loss borne by the bank unless caused by the mudarib's negligence or misconduct.
- **Working Capital** is shown as *under Shariah & regulatory review, not yet offered*, with "Register your interest" only. See `working-capital-shariah-review.md`.
- **Other products** (Musharakah, Diminishing Musharakah, Istisna'a) are labelled *Planned, not yet offered*.
- Each product's status comes from one setting (`financingStatus` in `main.js`), so the Bank can switch a product on or off without editing pages.
- An online financing application records the chosen product and lets the customer upload up to 5 documents.

### Digital-first support
- The Contact page now leads with the **online request** (routed by category), **request tracking**, and the 6-step service journey from the brief.
- **Branch visits moved to the end**, with the exact conditions for when a visit is needed. The address, phone, hours and map are kept.
- Navigation and footer gained *Online Support Request* and *Track a Request*. The Home quick links now show "Track a Request" instead of "Find a Branch".
- All old `?subject=` links still work and pre-select the right team.

### Fees (Islamic banking requirement)
- New **Account Charges** tables on Personal and Business pages.
  - **No account maintenance fee** on Qard savings, Qard current and Mudarabah savings accounts. No interest.
  - Other charges are split into *Law/regulator*, *CBN limits* and *Bank, within CBN rules* (optional services), so regulatory charges are clearly separate from bank fees.
- FAQs on Personal and Open Account, Terms §10 (no interest; how Qard and Mudarabah savings work) and Terms §14 Fees (charge categories; financing charges; no charge amounting to interest) were updated.
- **No figures were invented.** Amounts are deferred to the Bank's approved tariff.
- **Removed:** the only fee-related statement found was the vague FAQ. No prohibited maintenance fee was displayed anywhere, and none remains.

### Legal pages (Terms, Privacy, Cookies)
- **Terms and Conditions:**
  - New **§11 Financing Products**: how Murabaha, Ijarah, Mudarabah and trade financing work (matching the Financing page); only products shown as available are offered, and registering interest is not an application; an application is not an offer, and financing starts only when the contract is signed, after the key terms are given in writing; security for Mudarabah can be used only for negligence, misconduct or breach; the amount owed never increases for late payment, and any late-payment undertaking needs Shariah committee approval and goes to charity; the Shariah Advisory Committee oversees products, and a signed contract overrides the Terms.
  - New **§12 Online Applications and Requests**: reference numbers and tracking; nothing is activated or approved automatically; the Bank may ask for more documents or a branch visit; false information has consequences.
  - Old §11–26 are now §13–28. §3 says "Shariah-compliant financing" instead of "credit services". §14 Fees explains how the Bank earns from financing, and that any other financing charge must reflect actual cost.
- **Privacy Policy:**
  - New **§2.3 Financing Application Information** (income, statements, quotations, CAC/TIN, guarantors, credit bureau reports) and **§2.7 Online Applications and Uploaded Documents** (IP address used only against form abuse, not stored with the application).
  - Additions on use (assessment and routing; decisions made by staff, not solely by automated means), sharing (credit bureaus, suppliers and takaful operators, the Shariah committee), security (encrypted transfer and storage, department-only access, logged document access) and retention (approved vs declined applications).
- **Cookies Policy:** states that the online forms set no cookies.
- The financing form's consent checkbox now links to the financing terms.

### Backend and admin dashboard (new: `eminence-backend/`)
- FastAPI app on the same cPanel/Passenger setup as the chatbot. Deployment steps are in its README.
- **Submissions** are typed and routed:
  - `account_application` (individual / business) → Account Opening
  - `financing_application` (per product) → Financing
  - `support_request` (per category) → Account Opening, Financing, Digital Banking, Cards, Complaints or Customer Support
- **Security:**
  - BVN, NIN and documents are encrypted at rest; documents are stored outside the web root.
  - Department-scoped staff logins; CSRF protection; secure cookies; rate limiting; file-content checks; CORS limited to the website.
- **Approval control:** only `approver` staff can approve or decline. Approval records the decision and never activates an account.
- **Statuses:** customer-visible messages, a full history (including document downloads), and optional email alerts to department inboxes and customers.

## 3. Testing

| Test | Result |
|---|---|
| Backend automated tests (`pytest`, 9 tests) | Covered: encryption at rest, the individual and business paths, CAC documents required, product recorded, department routing, honeypot, department scoping, approver-only approval, CSRF, logged downloads, CORS. **All 9 pass.** |
| End-to-end in Chrome against the running backend (18 checks) | **All 18 pass.** |
| — Account applications | Individual and business web applications reach the backend with separate references; the empty business form is blocked (19 fields flagged). |
| — Financing | The Apply button pre-selects the product; business fields appear for businesses; the application reaches the backend. |
| — Support | A complaint reaches the backend; old links still pre-select the right team. |
| — Staff dashboard | The Account Opening reviewer sees only account applications and cannot approve; the approver approves; decrypted document download works. |
| — Tracking and fallback | The customer sees the status and staff message; with no backend configured, forms show a safe email fallback. |
| — App buttons | iPhone: Individual → App Store (Eminence Mobile Banking). Android: Business → Google Play (Eminence Business). All account buttons on Personal and Business go to the right path. |
| Site-wide sweep (13 pages × 5 widths, 360–1920 px) | No console errors, no 404s; 575 internal links and anchors checked, none broken. Two small mobile overflows were found and fixed. |
| Legal pages (Terms, Privacy, Cookies, Financing at 360 and 1280 px) | No console errors, no overflow, no broken in-page or cross-page anchors. Verified live after deployment. |
| Wording scan | No maintenance-fee charge remains anywhere. Branch-visit wording only appears in the conditional "when needed" sections. |

## 4. Still needed from the Bank

**Before go-live (blocking)**
1. **Deploy the backend** and set `apiBase` in `main.js`. Until then, forms show an email fallback (safe, but not connected). Create staff logins and decide who holds the **approver** role.
2. **App onboarding confirmation:** confirm that both apps let customers register themselves, collect KYC, and send applications to the Bank for approval (not automatic activation). If the Eminence Business app only works *after* an account is opened, the website business application is the digital path; the page wording should then be adjusted. These apps are run by the app provider, so this website cannot change how they onboard.
3. **Web registration URLs** for the two apps, if the provider has them (`individualRegistrationUrl`, `businessRegistrationUrl`).
4. **Product approval:** Murabaha, Ijarah, Mudarabah and Trade are set to *Available* because the brief describes them as offered. **Confirm each is approved by the Shariah committee and the Bank**, or set it to `review` in `financingStatus`. Confirm eligibility criteria, documents, and any minimum or maximum amounts and terms.
5. **Business account structures:** confirm whether Business Current and Savings accounts are Qard or Mudarabah. The site currently says "no maintenance fee on accounts structured under Qard or Mudarabah".
6. **Approved tariff schedule** (CBN Guide to Charges), to publish actual amounts for transfer charges and optional services.

**For the Shariah committee** (see `working-capital-shariah-review.md`)
- Working capital structure (Qard Hasan suitability, fees, funding).
- Murabaha undertaking, agency and late-payment wording.
- Ijarah takaful and maintenance; Mudarabah profit calculation.
- The Mudarabah savings ratio and loss disclosure.

**Other**
- Youth and Women's accounts: their structures (Qard or Mudarabah) are not specified. Their buttons go to the online account-opening help.
- Live chat channel, support email and service response times, once available.
- Data protection: the Privacy Policy now describes the backend's processing. Still needed: the retention period for declined, withdrawn or unfinished applications (a placeholder is on the page), a matching deletion schedule for `DATA_DIR`, and the Data Protection Officer's contact details.
- Legal review: the new Terms §11–12 and Privacy additions are drafts for the Bank's legal and compliance team. Fill in the effective and last-updated dates on the Privacy and Cookies pages.
- Approved financing charges (Terms §14 has a placeholder) and the late-payment charity undertaking wording, once the Shariah committee decides.
- New photography for the Open Account and Financing heroes. They currently reuse the Home and Business hero images.
