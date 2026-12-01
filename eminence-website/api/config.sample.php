<?php
/**
 * Website form mailer settings.
 *
 * 1. Copy this file and name the copy  eminence-mail-config.php
 * 2. Put it in your cPanel HOME folder, one level ABOVE public_html
 *    (e.g. /home/youruser/eminence-mail-config.php), so it can never be opened from the web.
 *    If you can't, name it config.php and keep it in this api/ folder (api/.htaccess blocks it).
 * 3. Fill in the values below. Never commit the real file to GitHub.
 */
return [
    // Mailbox the website sends FROM. Create it in cPanel > Email Accounts.
    'from_email' => 'CHANGE-ME@eminencemfb.com',
    'from_name'  => 'Eminence MFB Website',

    // Outgoing mail server. Values are shown in cPanel > Email Accounts > Connect Devices.
    // Leave 'host' empty to use the server's built-in mail service instead.
    'smtp' => [
        'host'     => 'CHANGE-ME (e.g. mail.eminencemfb.com)',
        'port'     => 465,       // 465 with 'ssl', or 587 with 'tls'
        'secure'   => 'ssl',
        'username' => 'CHANGE-ME@eminencemfb.com',
        'password' => 'CHANGE-ME',
    ],

    // Where each team's forms go. Separate several addresses with commas.
    // Any team left out uses 'default'.
    'inboxes' => [
        'default'          => 'info@eminencemfb.com',
        'personal_account' => 'personal-account@eminencemfb.com', // individual account applications
        'business_account' => 'business-account@eminencemfb.com', // business account applications
        'financing'        => 'finance@eminencemfb.com',          // Financing page applications and financing enquiries
        // 'account_opening'  => '',  // "Account opening help" support requests
        // 'complaints'       => '',
        // 'customer_support' => '',
        // 'cards'            => '',
        // 'digital_banking'  => '',
    ],

    // Email the customer a confirmation with their reference number.
    'send_customer_confirmation' => true,
    // Where customer replies to that confirmation go (optional).
    'customer_reply_to' => 'info@eminencemfb.com',

    // Attachments are sent by email, so keep the total under your mail server's limit.
    'max_total_mb' => 20,
    'submissions_per_10_min' => 5,
];
