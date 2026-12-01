/* ==========================================================================
   Eminence Microfinance Bank — Site script
   Shared header/footer, smooth scrolling, scroll reveal, currency calculator,
   search, FAQ, contact form and legal-page table of contents.
   ========================================================================== */

/* --------------------------------------------------------------------------
   SITE CONFIGURATION
   Replace the bracketed values with verified details before launch. Empty
   URLs keep the related button in a safe "not yet available" state.
   -------------------------------------------------------------------------- */
window.EMINENCE_CONFIG = Object.assign({
  phone: "+234 (0) 916 910 4520",
  phoneHref: "+2349169104520",
  altPhone: "",
  email: "info@eminencemfb.com",
  supportEmail: "",
  branchName: "Kubwa",
  address: "Plot 009, Accolade Plaza, Gado Nasko Road, Kubwa",
  location: "Abuja, Nigeria",
  hours: "Mon – Fri: 9:00 AM – 5:00 PM",
  internetBankingUrl: "",            // verified secure Internet Banking platform
  // Backend that receives applications and support requests (the eminence-backend app), e.g.
  // "https://api.eminencemfb.com". While empty, forms show the email fallback instead of submitting.
  apiBase: "",
  // Web registration pages of the two official apps, if the app provider supplies them.
  // While empty, "Open Individual/Business Account" sends phones to the right app store.
  individualRegistrationUrl: "",
  businessRegistrationUrl: "",
  // Financing products shown on financing.html: "available", "review" (under Shariah/regulatory
  // review, interest only) or "planned" (not yet offered). Only mark "available" once approved.
  financingStatus: {
    murabaha: "available", ijarah: "available", mudarabah: "available", trade: "available",
    working_capital: "review", musharakah: "planned", diminishing_musharakah: "planned", istisna: "planned",
  },
  mapQuery: "Accolade Plaza, Gado Nasko Road, Kubwa, Abuja, Nigeria", // used for the map and "Get Directions"
  appStoreUrl: "https://apps.apple.com/app/eminence-mobile-banking/id6767839310",
  playStoreUrl: "https://play.google.com/store/apps/details?id=com.eminence_mobile",
  bizAppStoreUrl: "https://apps.apple.com/app/eminence-business/id6777817889",
  bizPlayStoreUrl: "https://play.google.com/store/apps/details?id=com.eminence.biz",
  socials: { facebook: "", linkedin: "", x: "", instagram: "", youtube: "" },
  showUnverifiedStats: true,         // statistics are shown with a "pending verification" note
  year: new Date().getFullYear()
}, window.EMINENCE_CONFIG || {});

(function () {
  "use strict";
  const C = window.EMINENCE_CONFIG;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.documentElement.classList.remove("no-js");

  /* ------------------------------------------------------------------------
     PRELOADER: show at least one full logo build (~1.5s), at most 5s
     ------------------------------------------------------------------------ */
  (function preloader() {
    const el = document.getElementById("preloader");
    if (!el) return;
    const root = document.documentElement;
    const started = (window.performance && performance.now()) || 0;
    const minShow = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 300 : 1500;
    let done = false;
    root.classList.add("is-loading");
    const finish = () => {
      if (done) return;
      done = true;
      el.classList.add("is-done");
      root.classList.remove("is-loading");
      setTimeout(() => el.remove(), 700);
    };
    const onLoad = () => setTimeout(finish, Math.max(0, minShow - (performance.now() - started)));
    if (document.readyState === "complete") onLoad();
    else window.addEventListener("load", onLoad, { once: true });
    setTimeout(finish, 5000);
    // Returning with the browser back button should never show the loader again
    window.addEventListener("pageshow", (e) => { if (e.persisted) finish(); });
  })();

  // Account opening is digital-first: every "Open an Account" button leads to the two
  // registration paths (Individual app / Business app), never to an enquiry form.
  const openAccountHref = "open-account.html";

  /* ------------------------------------------------------------------------
     HEADER
     ------------------------------------------------------------------------ */
  const NAV = [
    { id: "home", label: "Home", href: "index.html" },
    { id: "personal", label: "Personal", href: "personal.html", children: [
      ["piggy-bank", "Savings Accounts", "personal.html#accounts"],
      ["wallet", "Current Accounts", "personal.html#accounts"],
      ["graduation-cap", "Youth Accounts", "personal.html#accounts"],
      ["heart-handshake", "Women's Banking", "personal.html#accounts"],
      ["smartphone", "Digital Banking", "personal.html#digital"],
      ["receipt", "Account Charges", "personal.html#charges"],
      ["user-plus", "Open an Individual Account", "open-account.html#individual"],
    ]},
    { id: "business", label: "Business", href: "business.html", children: [
      ["briefcase-business", "Business Current Account", "business.html#solutions"],
      ["database", "Business Savings Account", "business.html#solutions"],
      ["calculator", "Merchant & POS Services", "business.html#solutions"],
      ["monitor-smartphone", "Digital Tools for Business", "business.html#digital"],
      ["receipt", "Account Charges", "business.html#charges"],
      ["user-plus", "Open a Business Account", "open-account.html#business"],
    ]},
    { id: "financing", label: "Financing", href: "financing.html", children: [
      ["shopping-cart", "Murabaha (asset purchase)", "financing.html#murabaha"],
      ["key-round", "Ijarah (lease)", "financing.html#ijarah"],
      ["handshake", "Mudarabah (partnership)", "financing.html#mudarabah"],
      ["truck", "Trade Financing", "financing.html#trade"],
      ["wallet", "Working Capital", "financing.html#working-capital"],
      ["send", "Apply Online", "financing.html#apply"],
    ]},
    { id: "about", label: "About Us", href: "about.html", children: [
      ["target", "Purpose, Vision & Mission", "about.html#pvm-title"],
      ["handshake", "Our Values", "about.html#values-title"],
    ]},
    { id: "services", label: "Our Services", href: "services.html" },
    { id: "contact", label: "Contact Us", href: "contact.html", children: [
      ["message-circle", "Online Support Request", "contact.html#message"],
      ["search-check", "Track a Request", "contact.html#track"],
      ["circle-help", "FAQs", "contact.html#faqs"],
      ["map-pin", "Branch Visits", "contact.html#branches"],
    ]},
  ];

  const page = document.body.dataset.page || "";

  function headerHTML() {
    const items = NAV.map((n) => {
      const active = n.id === page ? " is-active" : "";
      const current = n.id === page ? ' aria-current="page"' : "";
      if (!n.children) return `<li><a class="nav-link${active}" href="${n.href}"${current}>${n.label}</a></li>`;
      const sub = [[`arrow-right`, n.id === "about" ? "About Eminence" : `${n.label} Banking overview`, n.href]].concat(n.children)
        .map(([ic, t, h]) => `<li><a href="${h}"><i data-lucide="${ic}"></i>${t}</a></li>`).join("");
      return `<li class="has-dropdown">
        <button class="nav-link${active}" type="button" aria-expanded="false" aria-haspopup="true"${current}>${n.label}<i data-lucide="chevron-down"></i></button>
        <ul class="dropdown">${sub}</ul></li>`;
    }).join("");
    return `
    <div class="container nav">
      <a class="brand" href="index.html" aria-label="Eminence Microfinance Bank — Home">
        <img src="assets/img/eminence-logo.png" alt="Eminence Microfinance Bank" width="166" height="46">
      </a>
      <ul class="nav-menu" id="nav-menu">${items}
        <li class="mobile-only"><div class="btn-row">
          <a class="btn btn--outline btn--block" href="#" data-link="internetBanking"><i data-lucide="lock"></i>Internet Banking</a>
          <a class="btn btn--primary btn--block" href="${openAccountHref}"><i data-lucide="user"></i>Open an Account</a>
        </div></li>
      </ul>
      <div class="nav-actions">
        <button class="icon-btn" type="button" data-search-open aria-label="Search the website"><i data-lucide="search"></i></button>
        <span class="nav-divider" aria-hidden="true"></span>
        <a class="btn btn-ib" href="#" data-link="internetBanking" title="Internet Banking" aria-label="Internet Banking"><i data-lucide="lock"></i>Internet Banking</a>
        <a class="btn btn--primary btn-open" href="${openAccountHref}"><i data-lucide="user"></i><span>Open an Account</span></a>
        <button class="icon-btn nav-toggle" type="button" aria-controls="nav-menu" aria-expanded="false" aria-label="Open menu"><i data-lucide="menu"></i></button>
      </div>
    </div>`;
  }

  /* ------------------------------------------------------------------------
     FOOTER
     ------------------------------------------------------------------------ */
  function footerHTML() {
    const biz = page === "business";
    const appName = biz ? "Eminence Business" : "Eminence Mobile Banking";
    const s = C.socials;
    const soc = [["facebook", "Facebook", s.facebook], ["linkedin", "LinkedIn", s.linkedin], ["twitter", "X", s.x], ["instagram", "Instagram", s.instagram], ["youtube", "YouTube", s.youtube]]
      .map(([ic, name, url]) => url
        ? `<li><a href="${url}" target="_blank" rel="noopener" aria-label="Eminence on ${name}"><i data-lucide="${ic}"></i></a></li>`
        : `<li><a href="#" aria-disabled="true" data-soon="Our verified ${name} page will be linked here soon." aria-label="${name} (coming soon)"><i data-lucide="${ic}"></i></a></li>`).join("");
    const tel = C.phoneHref ? `<a href="tel:${C.phoneHref}">${C.phone}</a>` : C.phone;
    return `
    <div class="container footer-top">
      <div class="footer-brand">
        <a class="logo-plate" href="index.html" aria-label="Eminence Microfinance Bank — Home"><img src="assets/img/eminence-logo.png" alt="Eminence Microfinance Bank" width="160" height="44"></a>
        <p>Secure Banking. Smart Solutions. Sustainable Growth.</p>
        <ul class="socials">${soc}</ul>
        <p class="footer-app-title">${biz ? "Download the Eminence Business app" : "Download our mobile app"}</p>
        <div class="store-badges store-badges--footer">
          <a class="store-badge" href="#" data-store="${biz ? "biz-google" : "google"}" aria-label="Get the ${appName} app on Google Play"><i data-lucide="play"></i><span>Get it on<b>Google Play</b></span></a>
          <a class="store-badge" href="#" data-store="${biz ? "biz-apple" : "apple"}" aria-label="Download the ${appName} app on the App Store"><i data-lucide="apple"></i><span>Download on the<b>App Store</b></span></a>
        </div>
      </div>
      <div class="footer-col"><h3>Quick Links</h3><ul>
        <li><a href="index.html">Home</a></li><li><a href="personal.html">Personal Banking</a></li>
        <li><a href="business.html">Business Banking</a></li><li><a href="about.html">About Us</a></li>
        <li><a href="services.html">Our Services</a></li>
        <li><a href="contact.html">Contact Us</a></li></ul></div>
      <div class="footer-col"><h3>Our Services</h3><ul>
        <li><a href="open-account.html">Open an Account</a></li>
        <li><a href="financing.html">Non-Interest Financing</a></li>
        <li><a href="services.html#digital">Digital Banking</a></li>
        <li><a href="services.html#bnpl">Buy Now, Pay Later <small>(if approved)</small></a></li>
        <li><a href="services.html#ethical">Ethical Banking</a></li>
        <li><a href="services.html#business">Business Banking</a></li><li><a href="services.html#cards">Debit &amp; Virtual Card Services</a></li></ul></div>
      <div class="footer-col"><h3>Support</h3><ul>
        <li><a href="contact.html#message">Online Support Request</a></li><li><a href="contact.html#track">Track a Request</a></li>
        <li><a href="contact.html#faqs">FAQs</a></li><li><a href="contact.html?category=complaint#message">Complaints</a></li>
        <li><a href="contact.html?category=cards#message">Report a Lost or Stolen Card</a></li>
        <li><a href="contact.html#branches">Branch Visits</a></li></ul></div>
      <div class="footer-col"><h3>Legal</h3><ul>
        <li><a href="privacy.html">Privacy Policy</a></li><li><a href="terms.html">Terms and Conditions</a></li>
        <li><a href="cookies.html">Cookies Policy</a></li>
        <li><a href="#" data-cookie-settings>Cookie Settings</a></li></ul></div>
      <div class="footer-col"><h3>Contact Us</h3><ul class="footer-contact" style="gap:12px">
        <li><i data-lucide="map-pin"></i><span><strong style="color:#fff;font-weight:600">${C.branchName}</strong><br>${C.address}, ${C.location}</span></li>
        <li><i data-lucide="mail"></i><a href="mailto:${C.email}">${C.email}</a></li>
        <li><i data-lucide="phone"></i><span>${tel}</span></li>
        <li><i data-lucide="clock"></i><span>${C.hours}</span></li></ul></div>
    </div>
    <div class="footer-bottom"><div class="container">
      <span>&copy; ${C.year} Eminence Microfinance Bank Limited. All rights reserved.</span>
      <span>Banking with integrity. Serving our communities.</span>
    </div></div>`;
  }

  const header = $("#site-header");
  const footer = $("#site-footer");
  if (header) {
    const tel = C.phoneHref ? `<a href="tel:${C.phoneHref}">${C.phone}</a>` : `<span>${C.phone}</span>`;
    header.insertAdjacentHTML("beforebegin", `
    <div class="topbar" role="region" aria-label="Contact details">
      <div class="container topbar__inner">
        <div class="topbar__contact">
          <span class="topbar__item"><i data-lucide="phone"></i>${tel}</span>
          <a class="topbar__item topbar__email" href="mailto:${C.email}"><i data-lucide="mail"></i><span>${C.email}</span></a>
          <span class="topbar__item topbar__hours"><i data-lucide="clock"></i><span>${C.hours}</span></span>
        </div>
        <div class="topbar__right">
          <a class="topbar__item topbar__link" href="contact.html#branches"><i data-lucide="map-pin"></i><span>Kubwa, Abuja</span></a>
          <span class="topbar__nifi" title="Non-Interest Financial Institution">
            <img src="assets/img/nifi-logo.png" alt="NIFI: Non-Interest Financial Institution" width="240" height="155">
            <span class="topbar__nifi-text">Non-Interest<br>Financial Institution</span>
          </span>
        </div>
      </div>
    </div>`);
  }
  if (header) { header.className = "site-header"; header.innerHTML = headerHTML(); }
  if (footer) { footer.className = "site-footer"; footer.innerHTML = footerHTML(); }

  // CBN licence + NDIC insurance badges, side by side at the base of every page's hero
  const heroSlot = $(".hero .hero__content") || $(".legal-hero .container") || $(".nf .nf__text");
  if (heroSlot) heroSlot.insertAdjacentHTML("beforeend", `
    <div class="reg-badges">
      <div class="cbn-badge">
        <img src="assets/img/cbn-logo.png" alt="Central Bank of Nigeria" width="220" height="183">
        <span><small>Licensed by the</small>Central Bank of Nigeria</span>
      </div>
      <div class="cbn-badge cbn-badge--ndic">
        <img src="assets/img/ndic-logo.png" alt="NDIC: Nigeria Deposit Insurance Corporation" width="600" height="253">
        <span><small>Insured by the</small>NDIC</span>
      </div>
    </div>`);

  // Search overlay + back-to-top + toast
  document.body.insertAdjacentHTML("beforeend", `
    <div class="search-panel" role="dialog" aria-modal="true" aria-label="Search the website" data-lenis-prevent>
      <div class="search-box">
        <form role="search" onsubmit="return false"><i data-lucide="search"></i>
          <input type="search" placeholder="Search accounts, services, financing…" aria-label="Search" autocomplete="off">
          <button class="icon-btn" type="button" data-search-close aria-label="Close search"><i data-lucide="x"></i></button></form>
        <ul class="search-results" aria-live="polite"></ul>
      </div>
    </div>
    <button class="back-top" type="button" aria-label="Back to top"><i data-lucide="arrow-up"></i></button>
    <div class="toast" role="status" aria-live="polite" style="position:fixed;left:50%;bottom:24px;transform:translate(-50%,30px);background:#022244;color:#fff;padding:12px 18px;border-radius:10px;font-size:14px;box-shadow:0 12px 30px rgba(0,0,0,.25);opacity:0;pointer-events:none;transition:opacity .3s,transform .3s;z-index:300;max-width:calc(100% - 32px)"></div>`);

  /* ------------------------------------------------------------------------
     COOKIE CONSENT: stored state (the banner UI is built further down)
     Categories: necessary (always on), functional, analytics, marketing.
     ------------------------------------------------------------------------ */
  const CONSENT_COOKIE = "emfb_consent";
  const CONSENT_VERSION = 1;
  const CONSENT_DAYS = 180;
  function readConsent() {
    const m = document.cookie.match(new RegExp("(?:^|; )" + CONSENT_COOKIE + "=([^;]*)"));
    if (!m) return null;
    try {
      const c = JSON.parse(decodeURIComponent(m[1]));
      return c && c.v === CONSENT_VERSION ? c : null;
    } catch (_) { return null; }
  }
  function writeConsent(choice) {
    const c = { v: CONSENT_VERSION, necessary: true, functional: !!choice.functional, analytics: !!choice.analytics, marketing: !!choice.marketing, date: new Date().toISOString() };
    const secure = location.protocol === "https:" ? "; Secure" : "";
    document.cookie = `${CONSENT_COOKIE}=${encodeURIComponent(JSON.stringify(c))}; Max-Age=${CONSENT_DAYS * 86400}; Path=/; SameSite=Lax${secure}`;
    return c;
  }
  let consent = readConsent();
  const allowed = (cat) => cat === "necessary" || !!(consent && consent[cat]);

  // Config-driven text
  const mapsLink = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(C.mapQuery)}`;
  $$("[data-config]").forEach((el) => {
    const key = el.dataset.config, v = C[key];
    if (v == null) return;
    if (v === "") { el.hidden = true; return; }
    if (key === "phone" && C.phoneHref) el.innerHTML = `<a href="tel:${C.phoneHref}">${v}</a>`;
    else el.textContent = v;
  });
  $$("[data-directions]").forEach((a) => { a.href = mapsLink; a.target = "_blank"; a.rel = "noopener"; });
  function loadMap(box) {
    box.innerHTML = `<iframe title="Map of Eminence Microfinance Bank, ${C.branchName}" src="https://maps.google.com/maps?q=${encodeURIComponent(C.mapQuery)}&z=14&output=embed" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe>`;
    box.dataset.loaded = "true";
  }
  function initMaps() {
    $$("[data-map]").forEach((box) => {
      if (box.dataset.loaded) return;
      if (allowed("functional")) return loadMap(box);
      if (box.dataset.gated) return;
      box.dataset.gated = "true";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn--primary btn--sm";
      btn.style.marginTop = "14px";
      btn.textContent = "Show map";
      btn.addEventListener("click", () => loadMap(box));
      const note = document.createElement("p");
      note.style.cssText = "margin:10px 0 0;font-size:12.5px;color:var(--muted)";
      note.innerHTML = 'The map is provided by Google, which may set cookies. <a href="cookies.html">Learn more</a>';
      const inner = box.firstElementChild || box;
      inner.append(btn, note);
    });
  }
  initMaps();
  // data-open-account="individual" | "business" | "" (chooser)
  $$("[data-open-account]").forEach((a) => {
    const v = a.dataset.openAccount;
    a.setAttribute("href", openAccountHref + (v === "individual" || v === "business" ? "#" + v : ""));
  });

  /* ------------------------------------------------------------------------
     ICONS
     ------------------------------------------------------------------------ */
  function icons() { if (window.lucide) window.lucide.createIcons({ attrs: { "aria-hidden": "true" } }); }
  icons();

  /* ------------------------------------------------------------------------
     TOAST + "not yet available" links
     ------------------------------------------------------------------------ */
  const toastEl = $(".toast");
  let toastTimer;
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.style.opacity = "1"; toastEl.style.transform = "translate(-50%,0)";
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toastEl.style.opacity = "0"; toastEl.style.transform = "translate(-50%,30px)"; }, 4200);
  }
  $$('[data-link="internetBanking"]').forEach((a) => {
    if (C.internetBankingUrl) { a.href = C.internetBankingUrl; a.target = "_blank"; a.rel = "noopener"; }
    else a.addEventListener("click", (e) => { e.preventDefault(); toast("Our verified Internet Banking platform link will be published here soon. Never enter your details on unofficial sites."); });
  });
  $$('[data-store]').forEach((a) => {
    const url = { "google": C.playStoreUrl, "apple": C.appStoreUrl, "biz-google": C.bizPlayStoreUrl, "biz-apple": C.bizAppStoreUrl }[a.dataset.store];
    if (url) { a.href = url; a.target = "_blank"; a.rel = "noopener"; a.querySelector(".soon")?.remove(); }
    else { a.setAttribute("aria-disabled", "true"); a.addEventListener("click", (e) => { e.preventDefault(); toast("Our official mobile app links will be published once available."); }); }
  });
  $$("[data-soon]").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); toast(a.dataset.soon); }));

  /* ------------------------------------------------------------------------
     SMOOTH SCROLL (Lenis) + anchor handling
     ------------------------------------------------------------------------ */
  let lenis = null;
  const headerOffset = () => -((header?.offsetHeight || 72) + (document.querySelector(".svc-nav")?.offsetHeight || 0) + 14);
  if (window.Lenis && !reduceMotion) {
    lenis = new window.Lenis({ duration: 1.15, easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)), smoothWheel: true });
    const raf = (time) => { lenis.raf(time); requestAnimationFrame(raf); };
    requestAnimationFrame(raf);
  }
  function scrollToTarget(target) {
    if (lenis) lenis.scrollTo(target, { offset: headerOffset() });
    else if (typeof target === "number") window.scrollTo({ top: target, behavior: reduceMotion ? "auto" : "smooth" });
    else target.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
  }
  document.addEventListener("click", (e) => {
    const a = e.target.closest('a[href*="#"]');
    if (!a || a.dataset.link || a.hasAttribute("data-soon")) return;
    const url = new URL(a.getAttribute("href"), location.href);
    if (url.pathname !== location.pathname || !url.hash || url.hash === "#") return;
    const target = document.getElementById(decodeURIComponent(url.hash.slice(1)));
    if (!target) return;
    e.preventDefault();
    closeMenu();
    scrollToTarget(target);
    history.pushState(null, "", url.hash);
  });
  // Arriving from another page with a hash
  if (location.hash) {
    const t = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (t) window.addEventListener("load", () => setTimeout(() => scrollToTarget(t), 80));
  }

  /* ------------------------------------------------------------------------
     NAV behaviour
     ------------------------------------------------------------------------ */
  const menu = $("#nav-menu");
  const toggle = $(".nav-toggle");
  function closeMenu() {
    if (!menu?.classList.contains("is-open")) return;
    menu.classList.remove("is-open");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-label", "Open menu");
    toggle.innerHTML = '<i data-lucide="menu"></i>'; icons();
    lenis?.start(); document.body.style.overflow = "";
  }
  toggle?.addEventListener("click", () => {
    if (menu.classList.contains("is-open")) return closeMenu();
    menu.style.top = `${Math.round(header.getBoundingClientRect().bottom)}px`;
    menu.classList.add("is-open");
    toggle.setAttribute("aria-expanded", "true");
    toggle.setAttribute("aria-label", "Close menu");
    toggle.innerHTML = '<i data-lucide="x"></i>'; icons();
    lenis?.stop(); document.body.style.overflow = "hidden";
  });
  menu?.setAttribute("data-lenis-prevent", "");
  $$(".has-dropdown > button").forEach((btn) => btn.addEventListener("click", () => {
    const li = btn.parentElement;
    const open = !li.classList.contains("is-open");
    $$(".has-dropdown.is-open").forEach((o) => { o.classList.remove("is-open"); o.firstElementChild.setAttribute("aria-expanded", "false"); });
    li.classList.toggle("is-open", open);
    btn.setAttribute("aria-expanded", String(open));
  }));
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".has-dropdown")) $$(".has-dropdown.is-open").forEach((o) => { o.classList.remove("is-open"); o.firstElementChild.setAttribute("aria-expanded", "false"); });
  });
  window.addEventListener("resize", () => { if (window.innerWidth > 1180) closeMenu(); });

  const backTop = $(".back-top");
  const onScroll = () => {
    const y = window.scrollY;
    header?.classList.toggle("is-scrolled", y > 8);
    backTop.classList.toggle("is-visible", y > 600);
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  backTop.addEventListener("click", () => scrollToTarget(0));

  /* ------------------------------------------------------------------------
     SCROLL REVEAL
     ------------------------------------------------------------------------ */
  const revealEls = $$(".reveal");
  if ("IntersectionObserver" in window && !reduceMotion) {
    const io = new IntersectionObserver((entries) => entries.forEach((en) => {
      if (en.isIntersecting) { en.target.classList.add("is-in"); io.unobserve(en.target); }
    }), { threshold: 0, rootMargin: "0px 0px -60px 0px" });
    revealEls.forEach((el) => io.observe(el));
  } else revealEls.forEach((el) => el.classList.add("is-in"));
  // Stagger children
  $$("[data-stagger]").forEach((wrap) => Array.from(wrap.children).forEach((c, i) => c.style.setProperty("--d", `${i * 0.08}s`)));

  /* ------------------------------------------------------------------------
     SEARCH
     ------------------------------------------------------------------------ */
  const INDEX = [
    ["Open an Account", "Start your banking journey", openAccountHref],
    ["Personal Banking", "Savings, current, youth and women's accounts", "personal.html"],
    ["Savings Account", "Save for a brighter future", "personal.html#accounts"],
    ["Current Account", "For your everyday transactions", "personal.html#accounts"],
    ["Youth Account", "Build a strong financial future", "personal.html#accounts"],
    ["Women's Banking", "Financial solutions for your ambitions", "personal.html#accounts"],
    ["Digital Banking", "Bank anytime, anywhere", "services.html#digital"],
    ["Personal Financing", "Murabaha and Ijarah for personal assets", "financing.html"],
    ["Personal Banking FAQs", "Account opening, documents, PIN reset", "personal.html#faqs"],
    ["Open an Individual Account", "Register on the Eminence Mobile Banking app", "open-account.html#individual"],
    ["Open a Business Account", "Register on the Eminence Business app: CAC, TIN, BVN", "open-account.html#business"],
    ["Apply for an Account Online", "Individual or business application on the website", "open-account.html#apply"],
    ["Account Charges", "No account maintenance fees on Qard and Mudarabah accounts", "personal.html#charges"],
    ["Non-Interest Financing", "Murabaha, Ijarah, Mudarabah and trade financing", "financing.html"],
    ["Murabaha", "Asset financing by cost-plus-profit sale", "financing.html#murabaha"],
    ["Ijarah", "Asset financing by lease", "financing.html#ijarah"],
    ["Mudarabah", "Profit-sharing business partnership", "financing.html#mudarabah"],
    ["Trade Financing", "Stock, supply and distribution deals", "financing.html#trade"],
    ["Working Capital", "Under Shariah review: register interest", "financing.html#working-capital"],
    ["Apply for Financing", "Online financing application", "financing.html#apply"],
    ["Online Support Request", "Send a request to the right team", "contact.html#message"],
    ["Track a Request", "Check an application or request with your reference", "contact.html#track"],
    ["Business Banking", "Your business is our business", "business.html"],
    ["Business Current Account", "Everyday business transactions", "business.html#solutions"],
    ["Business Savings Account", "Organise funds and plan ahead", "business.html#solutions"],
    ["Business Financing", "Murabaha, Ijarah, Mudarabah and trade financing", "financing.html"],
    ["Merchant & POS Services", "Accept customer payments", "business.html#solutions"],
    ["Bulk Payments & Payroll", "Digital tools for a smarter business", "business.html#digital"],
    ["Ethical Banking", "Responsible finance, clearer choices", "services.html#ethical"],
    ["Debit & Virtual Cards", "Convenient payments, greater flexibility", "services.html#cards"],
    ["Buy Now, Pay Later", "Proposed service — subject to approval", "services.html#bnpl"],
    ["About Eminence", "Vision, mission and values", "about.html"],
    ["Support", "Online requests, email and phone support", "contact.html"],
    ["Report a Lost or Stolen Card", "Emergency card support", "contact.html?category=cards#message"],
    ["Complaints and Feedback", "Submit a complaint online", "contact.html?category=complaint#message"],
    ["Branch Visits", "When an in-person visit is needed", "contact.html#branches"],
    ["Privacy Policy", "How we protect your information", "privacy.html"],
    ["Cookies Policy", "How we use cookies and how to manage them", "cookies.html"],
    ["Terms and Conditions", "Account terms and conditions", "terms.html"],
  ];
  const panel = $(".search-panel");
  const sInput = $("input", panel);
  const sResults = $(".search-results", panel);
  function renderSearch(q) {
    q = q.trim().toLowerCase();
    const list = q ? INDEX.filter(([t, d]) => (t + " " + d).toLowerCase().includes(q)) : INDEX.slice(0, 7);
    sResults.innerHTML = list.length
      ? list.map(([t, d, h]) => `<li><a href="${h}">${t}<small>${d}</small></a></li>`).join("")
      : `<li class="search-empty">No results for “${q.replace(/[<>&"]/g, "")}”. Try “savings”, “POS” or “financing”.</li>`;
  }
  function openSearch() { panel.classList.add("is-open"); renderSearch(""); lenis?.stop(); setTimeout(() => sInput.focus(), 50); }
  function closeSearch() { panel.classList.remove("is-open"); lenis?.start(); sInput.value = ""; }
  $$("[data-search-open]").forEach((b) => b.addEventListener("click", openSearch));
  $("[data-search-close]", panel).addEventListener("click", closeSearch);
  panel.addEventListener("click", (e) => { if (e.target === panel) closeSearch(); if (e.target.closest(".search-results a")) closeSearch(); });
  sInput.addEventListener("input", () => renderSearch(sInput.value));
  sInput.addEventListener("keydown", (e) => { if (e.key === "Enter") { const f = $(".search-results a", panel); if (f) f.click(); } });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { closeSearch(); closeMenu(); }
    if (e.key === "/" && !/input|textarea|select/i.test(document.activeElement.tagName)) { e.preventDefault(); openSearch(); }
  });

  /* ------------------------------------------------------------------------
     DIGITAL APPLICATIONS + SUPPORT: forms that submit to the Eminence backend
     <form class="api-form" data-api="account|financing|support"> posts multipart data to
     C.apiBase. Each submission is stored and routed to the right team, and the customer
     gets a reference number they can track with <form data-api="track">.
     ------------------------------------------------------------------------ */
  const API_PATHS = { account: "/api/applications/account", financing: "/api/applications/financing", support: "/api/support" };
  const MAX_FILE_BYTES = 5 * 1024 * 1024;
  const apiBase = (C.apiBase || "").replace(/\/+$/, "");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function fieldError(el, msg) {
    const field = el.closest(".field");
    if (!field) return;
    field.classList.toggle("has-error", !!msg);
    el.setAttribute("aria-invalid", msg ? "true" : "false");
    const e = field.querySelector(".err"); if (e) e.textContent = msg || "";
  }
  function labelOf(el) {
    const l = el.id && document.querySelector(`label[for="${el.id}"]`);
    return l ? l.textContent.replace("*", "").trim() : "This field";
  }
  function checkField(el) {
    if (el.closest("[hidden]") || el.type === "hidden" || el.closest(".hp")) return true;
    let msg = "";
    if (el.type === "file") {
      const files = Array.from(el.files || []);
      const max = Number(el.dataset.maxFiles || 1);
      if (el.required && !files.length) msg = `${labelOf(el)} is required.`;
      else if (files.length > max) msg = `Please choose no more than ${max} files.`;
      else if (files.some((f) => f.size > MAX_FILE_BYTES)) msg = "Each file must be under 5 MB.";
      else if (files.some((f) => !/\.(pdf|jpe?g|png)$/i.test(f.name))) msg = "Please upload PDF, JPG or PNG files.";
    } else if (el.type === "checkbox") {
      if (el.required && !el.checked) msg = el.dataset.msg || "Please tick this box to continue.";
    } else if (!el.validity.valid) {
      if (el.validity.valueMissing) msg = `${labelOf(el)} is required.`;
      else if (el.validity.typeMismatch && el.type === "email") msg = "Please enter a valid email address.";
      else msg = el.dataset.msg || `Please check ${labelOf(el).toLowerCase()}.`;
    }
    fieldError(el, msg);
    return !msg;
  }
  function trackLink(ref, email) {
    return `contact.html?ref=${encodeURIComponent(ref)}${email ? "&email=" + encodeURIComponent(email) : ""}#track`;
  }

  $$("form.api-form").forEach((form) => {
    const kind = form.dataset.api;
    const controls = () => $$("input, select, textarea", form).filter((el) => el.name);
    controls().forEach((el) => {
      el.addEventListener("blur", () => { if (el.type !== "file") checkField(el); });
      el.addEventListener("change", () => checkField(el));
      el.addEventListener("input", () => { if (el.getAttribute("aria-invalid") === "true") checkField(el); });
    });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const status = $(".form-status", form);
      const bad = controls().filter((el) => !checkField(el));
      if (bad.length) { bad[0].focus(); status.innerHTML = `<div class="notice"><i data-lucide="triangle-alert"></i><span>Please correct the highlighted fields.</span></div>`; icons(); return; }
      const data = new FormData(form);
      $$("[data-show-if]", form).forEach((wrap) => { if (wrap.hidden) $$("[name]", wrap).forEach((el) => data.delete(el.name)); });
      if (!apiBase) {
        const subject = kind === "account" ? "Account application" : kind === "financing" ? "Financing application" : (data.get("subject") || "Support request");
        status.innerHTML = `<div class="notice notice--info"><i data-lucide="info"></i><span>Online submission is being connected. In the meantime, email <a href="mailto:${esc(C.email)}?subject=${encodeURIComponent(subject)}">${esc(C.email)}</a>${kind === "account" ? ", or register on the official app above" : ""}. Never send your PIN, password or OTP.</span></div>`;
        icons(); return;
      }
      const btn = form.querySelector('button[type="submit"]');
      const btnHTML = btn.innerHTML;
      btn.disabled = true; btn.textContent = "Sending securely…";
      try {
        const r = await fetch(apiBase + API_PATHS[kind], { method: "POST", body: data });
        const j = await r.json().catch(() => ({}));
        if (r.status === 422 && j.fields) {
          let first = null;
          Object.entries(j.fields).forEach(([name, msg]) => {
            const el = form.elements[name] instanceof RadioNodeList ? form.elements[name][0] : form.elements[name];
            if (el) { fieldError(el, msg); first = first || el; }
          });
          if (first) first.focus();
          status.innerHTML = `<div class="notice"><i data-lucide="triangle-alert"></i><span>${esc(j.error || "Please correct the highlighted fields.")}</span></div>`;
          return;
        }
        if (!r.ok || !j.ok) throw new Error(j.error || r.status);
        const email = String(data.get("email") || "");
        form.reset();
        $$("[data-show-if]", form).forEach((w) => (w.hidden = true));
        status.innerHTML = `<div class="submit-ok" tabindex="-1"><i data-lucide="circle-check"></i><div>
          <h3>Received. Your reference is <span class="ref">${esc(j.reference)}</span></h3>
          <p>${esc(j.message)}</p>
          <p>Keep this reference. You can <a href="${trackLink(j.reference, email)}">track progress online</a> with it and your email address.</p></div></div>`;
        icons(); $(".submit-ok", status).focus();
      } catch (err) {
        status.innerHTML = `<div class="notice"><i data-lucide="triangle-alert"></i><span>${esc(err && err.message && isNaN(err.message) ? err.message : "We couldn't send this right now.")} Please try again, or email <a href="mailto:${esc(C.email)}">${esc(C.email)}</a>.</span></div>`;
      } finally { btn.disabled = false; btn.innerHTML = btnHTML; icons(); }
    });
  });

  // Track a request
  $$("form[data-api=track]").forEach((form) => {
    const out = $(".track-result", form.parentElement) || $(".form-status", form);
    const q = new URLSearchParams(location.search);
    if (q.get("ref")) form.elements.ref.value = q.get("ref");
    if (q.get("email")) form.elements.email.value = q.get("email");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const ok = ["ref", "email"].map((n) => checkField(form.elements[n])).every(Boolean);
      if (!ok) return;
      if (!apiBase) { out.innerHTML = `<div class="notice notice--info"><i data-lucide="info"></i><span>Online tracking is being connected. Email <a href="mailto:${esc(C.email)}">${esc(C.email)}</a> with your reference for an update.</span></div>`; icons(); return; }
      out.innerHTML = `<p class="track-loading">Checking…</p>`;
      try {
        const r = await fetch(`${apiBase}/api/track?${new URLSearchParams({ ref: form.elements.ref.value.trim(), email: form.elements.email.value.trim() })}`);
        const j = await r.json().catch(() => ({}));
        if (!r.ok || !j.ok) throw new Error(j.error || "We couldn't find that reference.");
        const when = (iso) => new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
        out.innerHTML = `<div class="track-card"><div class="track-card__head"><div><small>${esc(j.type)}</small><strong>${esc(j.reference)}</strong></div>
          <span class="track-pill track-pill--${esc(j.status)}">${esc(j.status_label)}</span></div>
          <p class="track-card__meta">Submitted ${esc(when(j.submitted_at))} · Last updated ${esc(when(j.updated_at))}</p>
          <ol class="track-timeline">${j.messages.map((m) => `<li><time>${esc(when(m.at))}</time><p>${esc(m.message)}</p></li>`).join("")}</ol></div>`;
      } catch (err) {
        out.innerHTML = `<div class="notice"><i data-lucide="triangle-alert"></i><span>${esc(err.message)}</span></div>`;
      }
      icons();
    });
    if (q.get("ref") && q.get("email") && apiBase) form.requestSubmit();
  });

  // Show/hide fields that only apply to some answers: data-show-if="name=value"
  $$("[data-show-if]").forEach((wrap) => {
    const [name, value] = wrap.dataset.showIf.split("=");
    const form = wrap.closest("form");
    const src = form && form.elements[name];
    if (!src) return;
    const inputs = $$("[name]", wrap);
    const sync = () => {
      const on = src.value === value;
      wrap.hidden = !on;
      inputs.forEach((el) => { if (el.dataset.req === undefined) el.dataset.req = el.required || el.closest(".field").querySelector(".req") ? "1" : "0"; el.required = on && el.dataset.req === "1"; });
    };
    src.addEventListener("change", sync);
    sync();
  });

  // Tabs ([data-tabs]); a #panel-id or data-tab-link="panel-id" selects a tab
  function selectTab(id, focus) {
    const tab = document.querySelector(`[role="tab"][aria-controls="${id}"]`);
    if (!tab) return false;
    const list = tab.closest('[role="tablist"]');
    $$('[role="tab"]', list).forEach((t) => {
      const on = t === tab;
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      const p = document.getElementById(t.getAttribute("aria-controls")); if (p) p.hidden = !on;
    });
    if (focus) tab.focus();
    return true;
  }
  $$('[data-tabs] [role="tab"]').forEach((t) => {
    t.addEventListener("click", () => selectTab(t.getAttribute("aria-controls")));
    t.addEventListener("keydown", (e) => {
      if (!["ArrowLeft", "ArrowRight"].includes(e.key)) return;
      const tabs = $$('[role="tab"]', t.closest('[role="tablist"]'));
      const i = (tabs.indexOf(t) + (e.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length;
      selectTab(tabs[i].getAttribute("aria-controls"), true);
    });
  });
  $$("[data-tab-link]").forEach((a) => a.addEventListener("click", () => selectTab(a.dataset.tabLink)));
  if (location.hash) selectTab(location.hash.slice(1));

  // Prefill a support category (?category=...) and keep old ?subject= links working
  const supportForm = $("#support-form");
  if (supportForm) {
    const q = new URLSearchParams(location.search);
    const legacy = { "Open an Account": "account_opening", "Complaint or feedback": "complaint", "Internet / Mobile Banking support": "digital_banking", "Card Services enquiry": "cards" };
    const cat = q.get("category") || legacy[q.get("subject")] || (q.get("subject") ? "general" : "");
    if (cat && [...supportForm.elements.category.options].some((o) => o.value === cat)) supportForm.elements.category.value = cat;
    if (q.get("subject") && supportForm.elements.subject) supportForm.elements.subject.value = q.get("subject");
  }

  // Financing: "Apply" buttons preselect the product; status badges come from the config
  $$("[data-apply]").forEach((a) => a.addEventListener("click", () => {
    const sel = $("#financing-form select[name=product]");
    if (sel) { sel.value = a.dataset.apply; checkField(sel); }
  }));
  const STATUS_TEXT = {
    available: ["Available", "Subject to eligibility, approval and the Bank's Shariah-approved terms"],
    review: ["Under Shariah & regulatory review", "Not yet offered. You can register your interest."],
    planned: ["Planned", "Not yet offered"],
  };
  $$("[data-product-status]").forEach((el) => {
    const st = (C.financingStatus || {})[el.dataset.productStatus] || "planned";
    const [label, note] = STATUS_TEXT[st] || STATUS_TEXT.planned;
    el.innerHTML = `<span class="prod-badge prod-badge--${st}">${label}</span> <small>${note}</small>`;
    if (st !== "available") {
      $$(`[data-apply="${el.dataset.productStatus}"]`).forEach((b) => { b.firstChild.textContent = "Register Your Interest "; });
    }
  });

  // "Open Individual / Business Account": web registration page if supplied, else the right
  // app store on phones; on computers, stay on the page (store badges + web application).
  $$("[data-app-open]").forEach((a) => a.addEventListener("click", (e) => {
    const biz = a.dataset.appOpen === "business";
    const ua = navigator.userAgent;
    const ios = /iPhone|iPad|iPod/i.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    const android = /Android/i.test(ua);
    const url = (biz ? C.businessRegistrationUrl : C.individualRegistrationUrl)
      || (ios ? (biz ? C.bizAppStoreUrl : C.appStoreUrl) : android ? (biz ? C.bizPlayStoreUrl : C.playStoreUrl) : "");
    if (url) { e.preventDefault(); window.open(url, "_blank", "noopener"); return; }
    const target = document.getElementById(biz ? "business" : "individual");
    if (!target) return; // other pages follow the link to open-account.html#individual / #business
    e.preventDefault();
    scrollToTarget(target);
    target.classList.add("is-flash"); setTimeout(() => target.classList.remove("is-flash"), 1600);
  }));

  /* ------------------------------------------------------------------------
     LEGAL TOC scroll-spy
     ------------------------------------------------------------------------ */
  const tocLinks = $$(".toc a");
  if (tocLinks.length && "IntersectionObserver" in window) {
    const map = new Map(tocLinks.map((a) => [a.getAttribute("href").slice(1), a]));
    const spy = new IntersectionObserver((entries) => entries.forEach((en) => {
      if (en.isIntersecting) { tocLinks.forEach((a) => a.classList.remove("is-active")); map.get(en.target.id)?.classList.add("is-active"); }
    }), { rootMargin: "-20% 0px -70% 0px" });
    map.forEach((_, id) => { const s = document.getElementById(id); if (s) spy.observe(s); });
  }

  /* ------------------------------------------------------------------------
     COOKIE CONSENT: banner + preferences dialog
     Scripts that need consent are added as
       <script type="text/plain" data-consent="analytics" data-src="..."></script>
     and only run once that category is accepted.
     ------------------------------------------------------------------------ */
  const CATS = [
    ["necessary", "Strictly necessary", "Keep the site secure and working, and remember your cookie choices. These are always on."],
    ["functional", "Functional", "Enable extra features, such as the Google map on our Contact page."],
    ["analytics", "Analytics", "Help us understand how visitors use the site so we can improve it."],
    ["marketing", "Marketing", "Used to show relevant Eminence messages on other websites."],
  ];
  function runConsentedScripts() {
    $$('script[type="text/plain"][data-consent]').forEach((old) => {
      if (!allowed(old.dataset.consent)) return;
      const sc = document.createElement("script");
      [...old.attributes].forEach((a) => { if (!["type", "data-consent", "data-src"].includes(a.name)) sc.setAttribute(a.name, a.value); });
      if (old.dataset.src) sc.src = old.dataset.src; else sc.text = old.text;
      old.replaceWith(sc);
    });
  }
  function applyConsent(choice) {
    consent = writeConsent(choice);
    runConsentedScripts();
    initMaps();
    document.dispatchEvent(new CustomEvent("emfb:consent", { detail: consent }));
    hideBanner();
    closePrefs();
    toast("Your cookie preferences have been saved.");
  }
  document.body.insertAdjacentHTML("beforeend", `
    <section class="cookie-banner" role="region" aria-label="Cookie consent" hidden>
      <div class="cookie-banner__text">
        <h2><i data-lucide="cookie"></i>We value your privacy</h2>
        <p>We use necessary cookies to keep this site working. With your permission, we'd also like to use optional cookies for extra features such as maps, and to understand how the site is used. You can change your choice at any time. <a href="cookies.html">Cookies Policy</a></p>
      </div>
      <div class="cookie-banner__actions">
        <button type="button" class="btn btn--primary btn--sm" data-cc="accept">Accept all</button>
        <button type="button" class="btn btn--outline btn--sm" data-cc="reject">Reject non-essential</button>
        <button type="button" class="cookie-link" data-cc="manage">Manage preferences</button>
      </div>
    </section>
    <div class="cookie-modal" hidden>
      <div class="cookie-modal__box" role="dialog" aria-modal="true" aria-labelledby="cc-title" data-lenis-prevent>
        <div class="cookie-modal__head"><h2 id="cc-title">Cookie preferences</h2>
          <button type="button" class="icon-btn" data-cc="close" aria-label="Close cookie preferences"><i data-lucide="x"></i></button></div>
        <p class="cookie-modal__intro">Choose which cookies we can use. Strictly necessary cookies are always on because the site can't work properly without them. <a href="cookies.html">Read our Cookies Policy</a>.</p>
        <ul class="cookie-cats">${CATS.map(([id, name, desc]) => `
          <li><label class="cookie-cat">
            <span><strong>${name}</strong><small>${desc}</small></span>
            <span class="switch"><input type="checkbox" data-cat="${id}" ${id === "necessary" ? "checked disabled" : ""}><span class="switch__ui" aria-hidden="true"></span></span>
          </label></li>`).join("")}
        </ul>
        <div class="cookie-modal__actions">
          <button type="button" class="btn btn--outline btn--sm" data-cc="reject">Reject non-essential</button>
          <button type="button" class="btn btn--navy btn--sm" data-cc="save">Save my choices</button>
          <button type="button" class="btn btn--primary btn--sm" data-cc="accept">Accept all</button>
        </div>
      </div>
    </div>`);
  const banner = $(".cookie-banner");
  const modal = $(".cookie-modal");
  let lastFocus = null;
  function showBanner() { banner.hidden = false; requestAnimationFrame(() => banner.classList.add("is-visible")); }
  function hideBanner() { banner.classList.remove("is-visible"); setTimeout(() => { banner.hidden = true; }, 350); }
  function openPrefs() {
    lastFocus = document.activeElement;
    $$("input[data-cat]", modal).forEach((cb) => { if (!cb.disabled) cb.checked = allowed(cb.dataset.cat); });
    modal.hidden = false;
    requestAnimationFrame(() => modal.classList.add("is-open"));
    lenis?.stop();
    setTimeout(() => $("[data-cc=close]", modal).focus(), 50);
  }
  function closePrefs() {
    if (modal.hidden) return;
    modal.classList.remove("is-open");
    setTimeout(() => { modal.hidden = true; }, 250);
    lenis?.start();
    if (lastFocus) lastFocus.focus();
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-cc], [data-cookie-settings]");
    if (!b) return;
    if (b.hasAttribute("data-cookie-settings")) { e.preventDefault(); return openPrefs(); }
    const act = b.dataset.cc;
    if (act === "accept") applyConsent({ functional: true, analytics: true, marketing: true });
    else if (act === "reject") applyConsent({});
    else if (act === "manage") openPrefs();
    else if (act === "close") closePrefs();
    else if (act === "save") {
      const pick = {};
      $$("input[data-cat]", modal).forEach((cb) => { pick[cb.dataset.cat] = cb.checked; });
      applyConsent(pick);
    }
  });
  modal.addEventListener("click", (e) => { if (e.target === modal) closePrefs(); });
  modal.addEventListener("keydown", (e) => {
    if (e.key === "Escape") return closePrefs();
    if (e.key !== "Tab") return;
    const f = $$("button, input:not([disabled]), a[href]", modal);
    if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
    else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
  });
  window.EminenceConsent = { get: () => consent, has: allowed, open: openPrefs };
  icons();
  if (consent) runConsentedScripts();
  else {
    // wait for the loading screen so the banner doesn't appear underneath it
    const pre = document.getElementById("preloader");
    if (!pre) showBanner();
    else {
      const t = setInterval(() => { if (!document.getElementById("preloader") || pre.classList.contains("is-done")) { clearInterval(t); setTimeout(showBanner, 400); } }, 200);
    }
  }

  /* ------------------------------------------------------------------------
     OFFLINE SUPPORT: service worker (HTTPS or localhost only)
     ------------------------------------------------------------------------ */
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
    window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
  }

  // Unverified statistics
  $$("[data-unverified-stats]").forEach((el) => { if (!C.showUnverifiedStats) el.remove(); });

  // FAQ: only one open per group
  $$(".faq[data-single]").forEach((g) => $$("details", g).forEach((d) => d.addEventListener("toggle", () => {
    if (d.open) $$("details", g).forEach((o) => o !== d && (o.open = false));
  })));
})();
