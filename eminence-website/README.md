# Eminence Microfinance Bank — Website

A static, multi-page website: plain HTML, CSS and JavaScript with no build step. To preview it, open `index.html` in a browser, or serve the folder with a local web server:

```bash
cd eminence-website && python3 -m http.server 8080
```

## Pages

| File | Page |
|---|---|
| `index.html` | Home / Landing |
| `personal.html` | Personal Banking |
| `business.html` | Business Banking |
| `about.html` | About Us |
| `open-account.html` | Digital account opening: Individual path (Eminence Mobile Banking app) and Business path (Eminence Business app), plus secure web applications |
| `financing.html` | Non-interest financing: Murabaha, Ijarah, Mudarabah, Trade, Working Capital (under review), future products, and the online application |
| `services.html` | Our Services: Digital Banking, Buy Now Pay Later, Ethical Banking, Business Banking, Cards |
| `contact.html` | Contact Us & Support: online support request, FAQs, and branch visits (last resort) |
| `privacy.html` | Privacy Policy |
| `terms.html` | Terms and Conditions (marked as a draft for review) |
| `cookies.html` | Cookies Policy |
| `offline.html` | Shown when a visitor is offline and the page they want isn't saved |
| `404.html` | Branded "Page not found" page for any missing address |

`assets/js/main.js` injects the header, navigation and footer into every page, so all pages share one design.

## Configuration: edit before launch

All bank-specific details live in one object at the top of `assets/js/main.js` (`EMINENCE_CONFIG`):

| Key | Purpose |
|---|---|
| `phone`, `altPhone`, `email`, `supportEmail`, `address`, `hours` | Contact details shown in the footer, contact page and legal pages |
| `internetBankingUrl` | Verified Internet Banking link. While empty, the button shows a "coming soon" notice. |
| `formEndpoint` | The script that emails the forms: `api/submit.php` (leave as is). Where PHP isn't available, forms show an "email us" notice instead. See *Form email* below. |
| `individualRegistrationUrl`, `businessRegistrationUrl` | Web registration pages for the two apps, if the app provider supplies them. While empty, "Open Individual/Business Account" opens the right app store on phones and the account-opening page on computers. |
| `financingStatus` | Per-product status on `financing.html`: `available`, `review` (interest only) or `planned`. Mark a product `available` only after Shariah and Bank approval. |
| `appStoreUrl`, `playStoreUrl` | Store links for the **Eminence Mobile Banking** (individual) app. |
| `bizAppStoreUrl`, `bizPlayStoreUrl` | Store links for the **Eminence Business** app. |
| `socials` | Official social media links |
| `showUnverifiedStats` | Set this to `false` to hide the 175K+/24+/98%/40M+ figures until they are verified |

## Images

- The logo and icon (`eminence-logo.png`, `eminence-icon.webp`) are the original files, unmodified.
- All 20 photos were generated with Higgsfield (Soul 2.0): 6 page heroes plus card and section photos. Each shows a woman in a hijab, in the site's navy, teal and white colours.
- The photos are stored in `assets/img/` as optimised JPEGs (heroes 1920 px wide, cards 900–1200 px), so the site doesn't depend on Higgsfield. Stray AI-generated lettering in the backgrounds was blurred out.
- To replace a photo later, put the new file in `assets/img/` under the same name.
- `eminence-icon-transparent.png` is the original icon with its white background removed (colours unchanged). `preloader-navy.png` and `preloader-teal.png` are its two colour layers, used by the loading screen.

## Loading screen

Every page opens with a loading screen: the Eminence icon draws itself (navy hexagon, then the teal panel), with a teal loading bar. It stays for at least one full build (about 1.5 seconds), fades out once the page has loaded, and always closes within 5 seconds. Visitors who prefer reduced motion see a still logo for a moment instead. Visitors with JavaScript turned off never see it. The styles are under "Preloader" in `assets/css/styles.css`, and the timing is in the `PRELOADER` block of `assets/js/main.js`.

## Cookies

- **Consent banner:** first-time visitors see a banner with *Accept all*, *Reject non-essential* and *Manage preferences*. The choice is saved in the `emfb_consent` cookie for 6 months. Visitors can reopen the settings from **Cookie Settings** in every footer.
- **Categories:** strictly necessary (always on), functional, analytics and marketing. The embedded Google map on the Contact page is functional: it loads only after consent, or when the visitor clicks **Show map**.
- **Adding analytics or other tracking later:** add the script so it runs only after consent, then list its cookies in `cookies.html`:
  ```html
  <script type="text/plain" data-consent="analytics" data-src="https://example.com/analytics.js"></script>
  ```

## Caching and offline support

- **`sw.js` (service worker):** saves the pages, styles, scripts and images on the visitor's device, so repeat visits load almost instantly and saved pages still open without a connection. Pages always check the network first, so visitors see updates. If a page isn't saved and there's no connection, `offline.html` is shown. It runs only on HTTPS (or `localhost`).
- **Server caching:** `.htaccess` (Apache/cPanel hosting) and `_headers` (Netlify/Cloudflare Pages) tell browsers to keep CSS and JS for a year, images for 30 days, and to always re-check HTML and `sw.js`.
- **When you change the CSS or JS:** change the version tag `?v=20261201` in every page **and** `VERSION` in `sw.js` to the same new value (for example today's date). Otherwise returning visitors keep the old files.

## 404 page

`404.html` is shown for any address that doesn't exist. On Apache/cPanel hosting, the `ErrorDocument 404 /404.html` line in `.htaccess` turns it on. Netlify and Cloudflare Pages use a `404.html` file automatically. The page uses `<base href="/">` so it works at any depth (for example `/old/deep/page`). This assumes the site sits at the root of its domain; if it's in a subfolder, change that line to the folder, such as `<base href="/eminence/">`, and update the `.htaccess` line to match.

## Pre-publication checklist

Taken from the content document. Confirm each item before launch:

1. Legal name, registered address and official contact details
2. Licensing and regulatory statements, plus NDIC wording and limits
3. Account types, features, fees, rates and limits
4. Availability of Internet Banking, mobile banking, cards, POS and agency banking
5. Whether Buy Now, Pay Later is approved. It is currently labelled "Proposed — subject to approval".
6. Evidence for the statistics
7. Privacy Policy details: effective dates and the data-protection contact
8. Legal review of the Terms and Conditions
9. Testing of every form on cPanel (see the go-live test below) and all links

## Form email (cPanel)

The account, financing and support forms are emailed to Bank inboxes by `api/submit.php`. Nothing is stored on the website and nothing connects to the core banking application.

| Form | Inbox (settings key) |
|---|---|
| Individual account application | personal-account@eminencemfb.com (`personal_account`) |
| Business account application | business-account@eminencemfb.com (`business_account`) |
| Financing application, and financing enquiries | finance@eminencemfb.com (`financing`) |
| Other support requests | info@eminencemfb.com (`default`), or `complaints`, `cards`, `digital_banking`, `customer_support`, `account_opening` if set |

### Setup

1. **Mailboxes:** in cPanel > Email Accounts, create the three inboxes above (if they don't exist) and one mailbox for the website to send from, e.g. `website@eminencemfb.com`.
2. **Mail server details:** in Email Accounts, choose *Connect Devices* for the sending mailbox and note the outgoing server, port (465 = SSL) and username.
3. **Settings file:** in File Manager, copy `public_html/api/config.sample.php` to your **home folder** (one level above `public_html`) and rename it `eminence-mail-config.php`. Edit it: fill in `from_email`, the `smtp` host, port, username and password, and check the inboxes. Remove every `CHANGE-ME`: while any remains, the forms show the "email us" notice. Never upload this file to GitHub.
   *If you can't save files outside `public_html`, save it as `public_html/api/config.php` instead; `api/.htaccess` blocks it from the web.*
4. **Upload limits:** `api/.user.ini` sets them (6 MB per file, 48 MB per submission). If uploads over 2 MB fail, set `upload_max_filesize = 6M`, `post_max_size = 48M` and `max_file_uploads = 10` in cPanel > MultiPHP INI Editor. PHP 7.4 or newer is required (cPanel > MultiPHP Manager).
5. **Hidden files:** when uploading, make sure `api/.htaccess` and `api/.user.ini` are there (File Manager > Settings > Show Hidden Files).

### Go-live test

Use your own email address as the customer, and small real PDF/JPG files. Tick each item:

| # | Test | Expected result |
|---|---|---|
| 1 | Open Account > Individual form, with ID (PDF) and passport photo (JPG) | Success message with a reference starting `EMF-ACC-I-`. **personal-account@** gets the details with 2 attachments; you get a confirmation with the same reference and no BVN/NIN. |
| 2 | Open Account > Business form, with the 5 required documents | Reference `EMF-ACC-B-`. **business-account@** gets the email with 5 attachments; you get a confirmation. |
| 3 | Financing > Apply (any product), with 2 documents | Reference `EMF-FIN-`. **finance@** gets the email with the product in the subject and 2 attachments; you get a confirmation. |
| 4 | Contact > request type "Complaint" | Reference `EMF-SUP-`. The complaints inbox (or **info@**) gets it; you get a confirmation. |
| 5 | Contact > request type "Financing enquiry" | **finance@** gets it. |
| 6 | Reply to one staff email | The reply goes to the customer's address. |
| 7 | Attach a 3–5 MB file to any form | Sent successfully (if not, fix the upload limits in step 4). |
| 8 | Rename a .txt file to .pdf and attach it | The form shows "please upload a PDF, JPG or PNG file" and nothing is sent. |
| 9 | Open `https://<your-domain>/api/config.sample.php` and `/api/lib/PHPMailer/PHPMailer.php` in a browser | Both show **403 Forbidden**. |
| 10 | Check each inbox's spam folder | The emails arrive in the inbox, not spam. If they land in spam, turn on SPF/DKIM in cPanel > Email Deliverability. |

If a form says "We couldn't send this right now", check the mail server details in the settings file and the PHP error log (cPanel > Errors, or `error_log` in `public_html/api`), which shows the reason after `[eminence-forms]`.

## December 2026 update

See `../docs/implementation-report.md` for what changed, how it was tested, and what still needs the Bank's information or approval. The working-capital review for the Shariah committee is in `../docs/working-capital-shariah-review.md`.
