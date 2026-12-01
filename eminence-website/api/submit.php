<?php
/**
 * Eminence Microfinance Bank: website form mailer.
 *
 * Receives the website's account, financing and support forms and emails each one
 * (with any uploaded documents attached) to the right Bank inbox. Nothing is stored
 * on the web server and nothing connects to the core banking application.
 *
 *   POST api/submit.php?form=account    Account application (individual / business)
 *   POST api/submit.php?form=financing  Financing application
 *   POST api/submit.php?form=support    Online support request
 *
 * Replies with JSON: {ok, reference, message} or {ok:false, error, fields}.
 * Settings: see config.sample.php.
 */
declare(strict_types=1);

require __DIR__ . '/lib/PHPMailer/Exception.php';
require __DIR__ . '/lib/PHPMailer/PHPMailer.php';
require __DIR__ . '/lib/PHPMailer/SMTP.php';

use PHPMailer\PHPMailer\PHPMailer;

header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');
header('Referrer-Policy: no-referrer');

function reply(int $code, array $body): void
{
    http_response_code($code);
    echo json_encode($body, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    reply(405, ['ok' => false, 'error' => 'Method not allowed.']);
}

// Only accept submissions from this website (browsers send Origin on POST).
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '') {
    $originHost = strtolower((string) parse_url($origin, PHP_URL_HOST));
    $thisHost = strtolower((string) preg_replace('/:\d+$/', '', $_SERVER['HTTP_HOST'] ?? ''));
    if ($originHost === '' || $originHost !== $thisHost) {
        reply(403, ['ok' => false, 'error' => 'Submissions are only accepted from the Eminence website.']);
    }
}

// PHP drops the whole body when it is bigger than post_max_size.
if ((int) ($_SERVER['CONTENT_LENGTH'] ?? 0) > 0 && empty($_POST) && empty($_FILES)) {
    reply(413, ['ok' => false, 'error' => 'The upload is too large. Please attach smaller files (under 5 MB each).']);
}

// ---------------------------------------------------------------------------
// Settings: outside the web root if possible (/home/<user>/eminence-mail-config.php),
// otherwise api/config.php (blocked from the web by api/.htaccess).
// ---------------------------------------------------------------------------
$config = null;
foreach ([dirname(__DIR__, 2) . '/eminence-mail-config.php', __DIR__ . '/config.php'] as $path) {
    if (is_file($path)) {
        $config = require $path;
        break;
    }
}
if (!is_array($config) || empty($config['inboxes']['default']) || empty($config['from_email'])
    || strpos(json_encode($config), 'CHANGE-ME') !== false) {
    reply(503, ['ok' => false, 'error' => 'Online forms are not set up yet.']);
}

const MAX_FILE_BYTES = 5 * 1024 * 1024;
$maxTotalBytes = (int) (($config['max_total_mb'] ?? 20) * 1024 * 1024);

// ---------------------------------------------------------------------------
// Rate limit: a few submissions per connection every 10 minutes.
// Only a hashed, short-lived counter is kept in the server's temp folder.
// ---------------------------------------------------------------------------
function rate_limited(int $max, int $window): bool
{
    $ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
    $file = sys_get_temp_dir() . '/emfb-rl-' . hash('sha256', $ip . '|' . __FILE__);
    $fh = @fopen($file, 'c+');
    if (!$fh) {
        return false;
    }
    flock($fh, LOCK_EX);
    $times = json_decode((string) stream_get_contents($fh), true) ?: [];
    $now = time();
    $times = array_values(array_filter($times, function ($t) use ($now, $window) { return $t > $now - $window; }));
    $limited = count($times) >= $max;
    if (!$limited) {
        $times[] = $now;
    }
    ftruncate($fh, 0);
    rewind($fh);
    fwrite($fh, json_encode($times));
    flock($fh, LOCK_UN);
    fclose($fh);
    return $limited;
}

if (rate_limited((int) ($config['submissions_per_10_min'] ?? 5), 600)) {
    reply(429, ['ok' => false, 'error' => 'Too many submissions from your connection. Please wait a few minutes and try again.']);
}

// ---------------------------------------------------------------------------
// Validation helpers
// ---------------------------------------------------------------------------
$errors = [];
const RE_EMAIL = '/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/';
const RE_PHONE = '/^\+?[\d\s()-]{7,20}$/';
const RE_ELEVEN = '/^\d{11}$/';

function text(string $name, string $label, bool $required = true, int $maxLen = 300, ?string $pattern = null, string $patternMsg = ''): string
{
    global $errors;
    $v = isset($_POST[$name]) && is_string($_POST[$name]) ? trim(str_replace("\0", '', $_POST[$name])) : '';
    if ($v === '') {
        if ($required) {
            $errors[$name] = "$label is required.";
        }
        return '';
    }
    if (mb_strlen($v) > $maxLen) {
        $errors[$name] = "$label is too long (max $maxLen characters).";
    } elseif ($pattern !== null && !preg_match($pattern, $v)) {
        $errors[$name] = $patternMsg !== '' ? $patternMsg : 'Please enter a valid ' . strtolower($label) . '.';
    }
    return $v;
}

function choice(string $name, array $options, string $label): string
{
    global $errors;
    $v = isset($_POST[$name]) && is_string($_POST[$name]) ? trim($_POST[$name]) : '';
    if (!array_key_exists($v, $options)) {
        $errors[$name] = 'Please choose a valid ' . strtolower($label) . '.';
    }
    return $v;
}

function sniff(string $content): ?string
{
    if (strncmp($content, '%PDF-', 5) === 0) {
        return 'application/pdf';
    }
    if (strncmp($content, "\xFF\xD8\xFF", 3) === 0) {
        return 'image/jpeg';
    }
    if (strncmp($content, "\x89PNG\r\n\x1A\n", 8) === 0) {
        return 'image/png';
    }
    return null;
}

/** Normalise $_FILES[$name] (single, or name[] multiple) into a list of uploads. */
function uploads(string $name): array
{
    if (empty($_FILES[$name])) {
        return [];
    }
    $f = $_FILES[$name];
    if (!is_array($f['name'])) {
        return [$f];
    }
    $list = [];
    foreach ($f['name'] as $i => $n) {
        $list[] = ['name' => $n, 'tmp_name' => $f['tmp_name'][$i], 'error' => $f['error'][$i], 'size' => $f['size'][$i]];
    }
    return $list;
}

/**
 * $spec: list of [field, label, required]. $extraField: a multi-file input (name="x[]") for optional documents.
 * Returns a list of ['label', 'filename', 'mime', 'content'].
 */
function collect_files(array $spec, string $extraField = '', int $extraMax = 0): array
{
    global $errors;
    $docs = [];
    $take = function (array $u, string $field, string $label) use (&$docs, &$errors): bool {
        if (($u['error'] ?? UPLOAD_ERR_NO_FILE) === UPLOAD_ERR_NO_FILE || ($u['name'] ?? '') === '') {
            return false;
        }
        if (in_array($u['error'], [UPLOAD_ERR_INI_SIZE, UPLOAD_ERR_FORM_SIZE], true) || $u['size'] > MAX_FILE_BYTES) {
            $errors[$field] = "$label: each file must be under 5 MB.";
            return true;
        }
        if ($u['error'] !== UPLOAD_ERR_OK || !is_uploaded_file($u['tmp_name'])) {
            $errors[$field] = "$label: the upload failed. Please try again.";
            return true;
        }
        $content = (string) file_get_contents($u['tmp_name']);
        $mime = sniff($content);
        if ($mime === null) {
            $errors[$field] = "$label: please upload a PDF, JPG or PNG file.";
            return true;
        }
        $safe = substr((string) preg_replace('/[^A-Za-z0-9._ -]/', '_', basename((string) $u['name'])), -120);
        $docs[] = ['label' => $label, 'filename' => $safe, 'mime' => $mime, 'content' => $content];
        return true;
    };
    foreach ($spec as [$field, $label, $required]) {
        $list = uploads($field);
        $got = $list ? $take($list[0], $field, $label) : false;
        if ($required && !$got && !isset($errors[$field])) {
            $errors[$field] = "$label is required.";
        }
    }
    if ($extraField !== '') {
        $list = array_filter(uploads($extraField), function ($u) { return ($u['name'] ?? '') !== ''; });
        $key = $extraField . '[]';
        if (count($list) > $extraMax) {
            $errors[$key] = "Please attach no more than $extraMax supporting documents.";
        } else {
            foreach ($list as $u) {
                $take($u, $key, 'Supporting document');
            }
        }
    }
    return $docs;
}

function new_ref(string $prefix): string
{
    $alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; // no look-alikes (0/O, 1/I)
    $code = '';
    for ($i = 0; $i < 8; $i++) {
        $code .= $alphabet[random_int(0, strlen($alphabet) - 1)];
    }
    return 'EMF-' . $prefix . '-' . gmdate('y') . $code;
}

// ---------------------------------------------------------------------------
// Options (keep in step with the website forms)
// ---------------------------------------------------------------------------
$ACCOUNT_TYPES = ['individual' => 'Individual account', 'business' => 'Business account'];
$INDIVIDUAL_PRODUCTS = [
    'qard_savings' => 'Savings Account (Qard)',
    'mudarabah_savings' => 'Savings Account (Mudarabah)',
    'qard_current' => 'Current Account (Qard)',
];
$BUSINESS_PRODUCTS = ['business_current' => 'Business Current Account', 'business_savings' => 'Business Savings Account'];
$BUSINESS_TYPES = [
    'business_name' => 'Business name (sole proprietor / partnership)',
    'limited_company' => 'Limited liability company',
    'other' => 'Other registered entity',
];
$FINANCING_PRODUCTS = [
    'murabaha' => 'Asset Financing: Murabaha (cost-plus sale)',
    'ijarah' => 'Asset Financing: Ijarah (lease)',
    'mudarabah' => 'Business Partnership: Mudarabah',
    'trade' => 'Trade Financing',
    'working_capital' => 'Working Capital Financing (under Shariah review)',
    'other' => 'Other / not sure',
];
// category => [label, team]
$SUPPORT_CATEGORIES = [
    'account_opening' => ['Account opening help', 'account_opening'],
    'financing' => ['Financing enquiry', 'financing'],
    'digital_banking' => ['Internet / mobile banking support', 'digital_banking'],
    'cards' => ['Card services or lost / stolen card', 'cards'],
    'complaint' => ['Complaint', 'complaints'],
    'account_service' => ['Account service request (statement, update details, etc.)', 'customer_support'],
    'general' => ['General enquiry', 'customer_support'],
];
$TEAMS = [
    'account_opening' => 'Account Opening',
    'financing' => 'Financing',
    'customer_support' => 'Customer Support',
    'complaints' => 'Complaints',
    'cards' => 'Cards',
    'digital_banking' => 'Digital Banking',
];

// ---------------------------------------------------------------------------
// Read the submission
// ---------------------------------------------------------------------------
$form = isset($_GET['form']) && is_string($_GET['form']) ? $_GET['form'] : '';
if (!in_array($_POST['consent'] ?? '', ['on', 'true', 'yes', '1'], true)) {
    $errors['consent'] = 'Please confirm you have read the privacy notice.';
}
$isBot = trim((string) ($_POST['website'] ?? '')) !== ''; // hidden honeypot field
$name = '';
$rows = []; // [label, value] pairs for the staff email
$docs = [];

if ($form === 'account') {
    $applicant = choice('applicant_type', $ACCOUNT_TYPES, 'Account type');
    $email = text('email', 'Email address', true, 254, RE_EMAIL);
    $phone = text('phone', 'Phone number', true, 20, RE_PHONE);
    if ($applicant === 'business') {
        $product = choice('account_product', $BUSINESS_PRODUCTS, 'Account');
        $name = text('business_name', 'Registered business name', true, 160);
        $rows = [
            ['Account', $BUSINESS_PRODUCTS[$product] ?? ''],
            ['Registered business name', $name],
            ['Business type', $BUSINESS_TYPES[choice('business_type', $BUSINESS_TYPES, 'Business type')] ?? ''],
            ['CAC number (RC/BN)', text('rc_number', 'CAC registration number (RC/BN)', true, 20, '/^(RC|BN|IT|LP|LLP)?\s?-?\d{3,9}$/i', 'Enter the CAC number, e.g. RC 1234567 or BN 2345678.')],
            ['Date of registration', text('date_of_registration', 'Date of registration', false, 10)],
            ['TIN', text('tin', 'Tax Identification Number (TIN)', true, 20, '/^[\d-]{8,15}$/')],
            ['Nature of business', text('nature_of_business', 'Nature of business', true, 200)],
            ['Business address', text('business_address', 'Business address', true, 300)],
            ['Signatory name', text('signatory_name', "Signatory's full name", true, 120)],
            ['Signatory role', text('signatory_role', "Signatory's role", true, 80)],
            ['Signatory BVN', text('signatory_bvn', "Signatory's BVN", true, 11, RE_ELEVEN, 'BVN must be 11 digits.')],
            ['Signatory NIN', text('signatory_nin', "Signatory's NIN", true, 11, RE_ELEVEN, 'NIN must be 11 digits.')],
            ['Email', $email],
            ['Phone', $phone],
        ];
        $docs = collect_files([
            ['cac_certificate', 'CAC certificate of registration', true],
            ['cac_status_report', 'CAC status report / particulars of directors or proprietors', true],
            ['signatory_id', "Signatory's valid ID", true],
            ['signatory_photo', "Signatory's passport photograph", true],
            ['proof_of_address', 'Proof of business address (utility bill)', true],
            ['board_resolution', 'Board resolution to open the account', false],
            ['tin_certificate', 'TIN certificate', false],
        ]);
        $ref = new_ref('ACC-B');
        $title = 'Account application – Business';
    } else {
        $product = choice('account_product', $INDIVIDUAL_PRODUCTS, 'Account');
        $name = text('full_name', 'Full name (as on your ID)', true, 120);
        $rows = [
            ['Account', $INDIVIDUAL_PRODUCTS[$product] ?? ''],
            ['Full name', $name],
            ['Date of birth', text('date_of_birth', 'Date of birth', true, 10, '/^\d{4}-\d{2}-\d{2}$/')],
            ['Residential address', text('residential_address', 'Residential address', true, 300)],
            ['State of residence', text('state_of_residence', 'State of residence', true, 40)],
            ['Occupation', text('occupation', 'Occupation', true, 80)],
            ['BVN', text('bvn', 'BVN', true, 11, RE_ELEVEN, 'BVN must be 11 digits.')],
            ['NIN', text('nin', 'NIN', true, 11, RE_ELEVEN, 'NIN must be 11 digits.')],
            ['Email', $email],
            ['Phone', $phone],
        ];
        $docs = collect_files([
            ['id_document', 'Valid government-issued ID', true],
            ['passport_photo', 'Passport photograph', true],
            ['proof_of_address', 'Proof of address (utility bill)', false],
        ]);
        $ref = new_ref('ACC-I');
        $title = 'Account application – Individual';
    }
    $team = 'account_opening';
    $inboxKey = $applicant === 'business' ? 'business_account' : 'personal_account';
    $customerMessage = 'Your application has been received. Our Account Opening team will verify your details and documents and contact you. '
        . 'Your account is only activated after the Bank approves it.';
} elseif ($form === 'financing') {
    $product = choice('product', $FINANCING_PRODUCTS, 'Financing product');
    $applicant = choice('applicant_type', $ACCOUNT_TYPES, 'Applicant type');
    $email = text('email', 'Email address', true, 254, RE_EMAIL);
    $name = text('full_name', 'Full name', true, 120);
    $business = text('business_name', 'Business name', $applicant === 'business', 160);
    $rows = [
        ['Product', $FINANCING_PRODUCTS[$product] ?? ''],
        ['Applicant type', $ACCOUNT_TYPES[$applicant] ?? ''],
        ['Full name', $name],
        ['Email', $email],
        ['Phone', text('phone', 'Phone number', true, 20, RE_PHONE)],
        ['Business name', $business],
        ['CAC number', text('rc_number', 'CAC number', false, 20)],
        ['Eminence account number', text('eminence_account', 'Eminence account number', false, 10, '/^\d{10}$/', 'Account numbers are 10 digits.')],
        ['Amount needed (₦)', text('amount', 'Amount needed', false, 20, '/^[\d,]+(\.\d{1,2})?$/', 'Enter the amount in naira, numbers only.')],
        ['Preferred tenor (months)', text('tenor_months', 'Preferred tenor', false, 3, '/^\d{1,3}$/')],
        ['Years in business', text('years_in_business', 'Years in business', false, 3)],
        ['Purpose', text('purpose', 'Purpose of the financing', true, 2000)],
        ['Asset, supplier or trade details', text('asset_or_trade_details', 'Asset, supplier or trade details', false, 2000)],
    ];
    $docs = collect_files([], 'documents', 5);
    $ref = new_ref('FIN');
    $team = 'financing';
    $title = 'Financing application – ' . ($FINANCING_PRODUCTS[$product] ?? 'Financing');
    $customerMessage = 'Your financing application has been received. Our Financing team will review it, explain the contract structure '
        . 'and total cost, and contact you. Nothing is approved until the Bank confirms it in writing.';
} elseif ($form === 'support') {
    $category = choice('category', $SUPPORT_CATEGORIES, 'Request type');
    $email = text('email', 'Email address', true, 254, RE_EMAIL);
    $name = text('name', 'Full name', true, 120);
    $message = text('message', 'Message', true, 4000);
    if ($message !== '' && mb_strlen($message) < 10 && !isset($errors['message'])) {
        $errors['message'] = 'Please enter a message of at least 10 characters.';
    }
    $rows = [
        ['Request type', $SUPPORT_CATEGORIES[$category][0] ?? ''],
        ['Full name', $name],
        ['Email', $email],
        ['Phone', text('phone', 'Phone number', false, 20, RE_PHONE)],
        ['Account number', text('account_number', 'Account number', false, 10, '/^\d{10}$/', 'Account numbers are 10 digits.')],
        ['Earlier reference', text('reference', 'Existing reference', false, 30)],
        ['Preferred contact', text('preferred_channel', 'Preferred contact', false, 20)],
        ['Subject', text('subject', 'Subject', false, 160)],
        ['Message', $message],
    ];
    $docs = collect_files([], 'documents', 3);
    $ref = new_ref('SUP');
    $team = $SUPPORT_CATEGORIES[$category][1] ?? 'customer_support';
    $title = 'Support request – ' . ($SUPPORT_CATEGORIES[$category][0] ?? 'General');
    $customerMessage = 'Thank you. Your request has been sent to our ' . $TEAMS[$team] . ' team. They will reply by email or phone.';
} else {
    reply(400, ['ok' => false, 'error' => 'Unknown form.']);
}

$total = array_sum(array_map(function ($d) { return strlen($d['content']); }, $docs));
if ($total > $maxTotalBytes) {
    $errors['files'] = 'Your documents are too large to send together (max ' . (int) ($maxTotalBytes / 1048576) . ' MB in total). Please attach smaller files.';
}
if ($errors) {
    reply(422, ['ok' => false, 'error' => $errors['files'] ?? 'Please correct the highlighted fields.', 'fields' => $errors]);
}
if ($isBot) {
    reply(201, ['ok' => true, 'reference' => $ref, 'message' => 'Received.']);
}

// ---------------------------------------------------------------------------
// Email it
// ---------------------------------------------------------------------------
function mailer(array $config): PHPMailer
{
    $m = new PHPMailer(true);
    $m->CharSet = PHPMailer::CHARSET_UTF8;
    $smtp = $config['smtp'] ?? [];
    if (!empty($smtp['host'])) {
        $m->isSMTP();
        $m->Host = $smtp['host'];
        $m->Port = (int) ($smtp['port'] ?? 465);
        $m->SMTPSecure = ($smtp['secure'] ?? 'ssl') === 'tls' ? PHPMailer::ENCRYPTION_STARTTLS : PHPMailer::ENCRYPTION_SMTPS;
        $m->SMTPAuth = ($smtp['username'] ?? '') !== '';
        $m->Username = $smtp['username'] ?? '';
        $m->Password = $smtp['password'] ?? '';
        $m->Timeout = 20;
    } else {
        $m->isMail(); // the server's own mail service
    }
    $m->setFrom($config['from_email'], $config['from_name'] ?? 'Eminence MFB Website');
    return $m;
}

$h = function (string $s): string { return htmlspecialchars($s, ENT_QUOTES, 'UTF-8'); };
$when = (new DateTime('now', new DateTimeZone('Africa/Lagos')))->format('j M Y, H:i') . ' (WAT)';
$rows = array_values(array_filter($rows, function ($r) { return $r[1] !== ''; }));

$html = '<div style="font-family:Arial,sans-serif;font-size:14px;color:#1b2a3a">'
    . '<h2 style="margin:0 0 4px">' . $h($title) . '</h2>'
    . '<p style="margin:0 0 16px;color:#555">Reference <b>' . $h($ref) . '</b> · ' . $h($when) . ' · from the website, for the ' . $h($TEAMS[$team]) . ' team</p>'
    . '<table cellpadding="8" style="border-collapse:collapse;width:100%;max-width:720px">';
$plain = "$title\nReference: $ref\nSubmitted: $when\nTeam: {$TEAMS[$team]}\n\n";
foreach ($rows as [$label, $value]) {
    $html .= '<tr><td style="border:1px solid #dde3ea;background:#f5f7fa;width:34%;vertical-align:top"><b>' . $h($label) . '</b></td>'
        . '<td style="border:1px solid #dde3ea;white-space:pre-wrap">' . $h($value) . '</td></tr>';
    $plain .= "$label: $value\n";
}
$html .= '</table>';
if ($docs) {
    $html .= '<p><b>Attached documents:</b></p><ul>';
    $plain .= "\nAttached documents:\n";
    foreach ($docs as $d) {
        $html .= '<li>' . $h($d['label']) . ' – ' . $h($d['filename']) . '</li>';
        $plain .= "- {$d['label']} – {$d['filename']}\n";
    }
    $html .= '</ul>';
}
$notice = 'This email contains personal and identity information. Nothing has been approved or activated. '
    . 'Verify the details, capture them in the core banking application, then handle or delete this email in line with '
    . "the Bank's data protection policy. Reply to this email to contact the customer.";
$html .= '<p style="margin-top:16px;color:#6b4e00;background:#fff7e0;padding:10px;border-radius:6px">' . $h($notice) . '</p></div>';
$plain .= "\n$notice\n";

// Account applications go to the personal or business inbox; everything else to its team's inbox.
$inbox = $config['inboxes'][$inboxKey ?? $team] ?? $config['inboxes'][$team] ?? $config['inboxes']['default'];

try {
    $m = mailer($config);
    foreach (array_map('trim', explode(',', $inbox)) as $to) {
        if ($to !== '') {
            $m->addAddress($to);
        }
    }
    $m->addReplyTo($email, $name !== '' ? $name : $email);
    $m->Subject = "[$ref] $title – " . ($name !== '' ? $name : $email);
    $m->isHTML(true);
    $m->Body = $html;
    $m->AltBody = $plain;
    foreach ($docs as $d) {
        $m->addStringAttachment($d['content'], $d['label'] . ' - ' . $d['filename'], PHPMailer::ENCODING_BASE64, $d['mime']);
    }
    $m->send();
} catch (Throwable $e) {
    error_log('[eminence-forms] staff email failed for ' . $ref . ': ' . $e->getMessage());
    reply(502, ['ok' => false, 'error' => "We couldn't send this right now."]);
}

// Confirmation to the customer, without repeating any personal details.
// A failure here doesn't fail the submission: the Bank already has it.
if (($config['send_customer_confirmation'] ?? true) === true) {
    try {
        $c = mailer($config);
        $c->addAddress($email, $name);
        if (!empty($config['customer_reply_to'])) {
            $c->addReplyTo($config['customer_reply_to']);
        }
        $c->Subject = "We've received your request – $ref";
        $c->isHTML(true);
        $c->Body = '<div style="font-family:Arial,sans-serif;font-size:14px;color:#1b2a3a">'
            . '<p>' . ($name !== '' ? 'Dear ' . $h($name) . ',' : 'Hello,') . '</p><p>' . $h($customerMessage) . '</p>'
            . '<p>Your reference is <b>' . $h($ref) . '</b>. Please quote it whenever you contact us about this.</p>'
            . '<p style="color:#6b4e00">Eminence will never ask for your PIN, password or OTP.</p>'
            . '<p>Eminence Microfinance Bank Limited</p></div>';
        $c->AltBody = ($name !== '' ? "Dear $name,\n\n" : "Hello,\n\n") . "$customerMessage\n\nYour reference is $ref. "
            . "Please quote it whenever you contact us about this.\n\nEminence will never ask for your PIN, password or OTP.\n\nEminence Microfinance Bank Limited";
        $c->send();
    } catch (Throwable $e) {
        error_log('[eminence-forms] confirmation email failed for ' . $ref . ': ' . $e->getMessage());
    }
}

reply(201, ['ok' => true, 'reference' => $ref, 'message' => $customerMessage]);
