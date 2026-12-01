# Website Update: Implementation Report

**Eminence Microfinance Bank: digital Islamic microfinance update** · 1 December 2026 (updated: forms now delivered by email)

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
- An online financing application records the chosen product and lets the customer upload up to 5 documents. It is emailed to finance@eminencemfb.com.

### Digital-first support
- The Contact page now leads with the **online request** (routed by category) and the 6-step service journey from the brief. A "What happens next" box explains that the customer gets a confirmation email with a reference number and a reply by email or phone.
- **Branch visits moved to the end**, with the exact conditions for when a visit is needed. The address, phone, hours and map are kept.
- Navigation and footer gained *Online Support Request*. **Track a Request was removed** when the forms moved to email delivery (there is no database to look statuses up in). The Home quick link is "Find a Branch" again.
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
  - New **§12 Online Applications and Requests**: a reference number by email, and the confirmation email is not an approval; nothing is activated or approved automatically; the Bank may ask for more documents or a branch visit; false information has consequences.
  - Old §11–26 are now §13–28. §3 says "Shariah-compliant financing" instead of "credit services". §14 Fees explains how the Bank earns from financing, and that any other financing charge must reflect actual cost.
- **Privacy Policy:**
  - New **§2.3 Financing Application Information** (income, statements, quotations, CAC/TIN, guarantors, credit bureau reports) and **§2.7 Online Applications and Uploaded Documents** (IP address used only against form abuse, not stored with the application).
  - Additions on use (assessment and routing; decisions made by staff, not solely by automated means), sharing (credit bureaus, suppliers and takaful operators, the Shariah committee), security and retention. Following the move to email delivery, it now says submissions are emailed to the relevant team over encrypted connections, are not stored on the website, and are not connected directly to core banking; staff enter verified details themselves.
- **Cookies Policy:** states that the online forms set no cookies and that details are emailed securely to the Bank.
- The financing form's consent checkbox now links to the financing terms.

### Form delivery by email (`api/submit.php`)
The Bank decided the website should only send forms to company email, with **no database, no staff dashboard and no direct connection to the core banking application**. The FastAPI backend built earlier (`eminence-backend/`, with its database, dashboard and request tracking) was therefore replaced by a small PHP script that runs on the same cPanel hosting as the website. The backend code is still in the repository but is **not used or deployed**.

- **What it does:** checks each form (required fields, BVN/NIN format, CAC and TIN format, file type by content, 5 MB per file, 20 MB per submission), then emails it with the uploaded documents attached. The customer receives a confirmation email with a reference number (for example `EMF-FIN-26ABCD2345`), without their BVN, NIN or documents.
- **Where forms go:**

  | Form | Inbox |
  |---|---|
  | Individual (personal) account application | personal-account@eminencemfb.com |
  | Business account application | business-account@eminencemfb.com |
  | Financing application, and financing enquiries from the Contact page | finance@eminencemfb.com |
  | All other support requests (complaints, cards, digital banking, general) | info@eminencemfb.com, until other addresses are given |

  Each inbox is one line in the settings file and can hold several addresses.
- **Staff email:** the subject shows the reference, form type, product and name. Replying goes straight to the customer. A notice reminds staff that nothing has been approved and that the email should be handled under the Bank's data protection policy once the details are in core banking.
- **Safeguards:** nothing is stored on the web server; mail is sent through the Bank's own mail server over an encrypted connection; only `submit.php` can be reached from the web (`api/.htaccess`); the settings file, which holds the mailbox password, sits outside `public_html` and is excluded from Git; spam trap, same-site check and a limit of 5 submissions per connection every 10 minutes.
- **Where PHP isn't available** (for example the Vercel preview), forms show an "email us" notice instead of failing.
- Uses PHPMailer 6.9.3, a widely used open-source email library, included in `api/lib/`.

## 3. Testing

| Test | Result |
|---|---|
| Form email script (`api/submit.php`), run with PHP 8.3 and every email captured instead of sent | **All 29 checks pass.** |
| — Delivery and routing | Individual → personal-account@ only, business → business-account@ only, financing → finance@ only, complaint → the complaints inbox; 4 staff emails and 4 customer confirmations, nothing else. |
| — Content | Subjects show reference, form type, product and name; staff emails include all fields (including BVN/NIN) and the right attachments (2, 5 and 2 files); replies go to the customer; confirmations contain no BVN, NIN or attachments. |
| — Protection | A fake PDF is rejected by the server and shown on the upload field; server-side field errors map back to the form; spam-trap submissions send nothing; a submission from another website is refused (403); the rate limit works (429); a settings file still containing `CHANGE-ME` is treated as not set up; GET requests are refused. |
| — Fallback | On a host without PHP (locally and on the live Vercel site), forms show the "email us" notice. |
| — Bug found and fixed | The phone-number rule on the forms was written in a way current Chrome rejects, so Chrome skipped that check and logged an error. Fixed on all forms; the server always checked phone numbers. |
| Go-live test on cPanel | **To do after setup:** a 10-step checklist (one of each form, inbox routing, replies, a large file, a fake file, blocked settings files, spam folders) is in the website README under *Form email (cPanel)*. |
| Forms on a host without PHP (locally and on the live Vercel site) | The "email us" notice appears; no errors. |
| All 12 pages after the email change (360 and 1280 px) | No console errors, no overflow, no broken anchors; no "Track a Request" links remain. |
| *Earlier database backend (superseded)* | *9 automated and 18 end-to-end checks passed before it was replaced; no longer relevant to the live site.* |
| App buttons | iPhone: Individual → App Store (Eminence Mobile Banking). Android: Business → Google Play (Eminence Business). All account buttons on Personal and Business go to the right path. |
| Site-wide sweep (13 pages × 5 widths, 360–1920 px) | No console errors, no 404s; 575 internal links and anchors checked, none broken. Two small mobile overflows were found and fixed. |
| Legal pages (Terms, Privacy, Cookies, Financing at 360 and 1280 px) | No console errors, no overflow, no broken in-page or cross-page anchors. Verified live after deployment. |
| Wording scan | No maintenance-fee charge remains anywhere. Branch-visit wording only appears in the conditional "when needed" sections. |

## 4. Still needed from the Bank

**Before go-live (blocking)**
1. **Set up form email on cPanel:**
   - Create the inboxes personal-account@, business-account@ and finance@eminencemfb.com, and a mailbox for the website to send from (for example website@eminencemfb.com).
   - Copy `api/config.sample.php` to `/home/<cpanel-user>/eminence-mail-config.php` (one level above `public_html`) and fill in the sending mailbox, its password and the mail server.
   - Run the go-live test in the website README (*Form email (cPanel)*). Until setup is done, forms show the "email us" notice.
   - Decide the inboxes for complaints, cards, digital banking and general support, if they should not go to info@.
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
- Data protection: application emails contain BVN, NIN and ID documents. Agree who can access each inbox, keep the mailboxes protected (strong passwords, two-step login where available), and set how long these emails are kept before deletion. The Privacy Policy still has a placeholder for the retention period of declined, withdrawn or unfinished applications, and needs the Data Protection Officer's contact details.
- Legal review: the new Terms §11–12 and Privacy additions are drafts for the Bank's legal and compliance team. Fill in the effective and last-updated dates on the Privacy and Cookies pages.
- Approved financing charges (Terms §14 has a placeholder) and the late-payment charity undertaking wording, once the Shariah committee decides.
- New photography for the Open Account and Financing heroes. They currently reuse the Home and Business hero images.
