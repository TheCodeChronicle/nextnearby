# Town sponsor pilot

Render builds the public site with node build-static.mjs. The source directory on its own is not the built site. Never commit applications, email addresses of applicants, access tokens or payment details.

Review the business using independently published contact information. Verify claim authority and sources before any correction. Keep claims free. Do not accept age-restricted promotions. Sponsors cannot change editorial rankings or project status.

Use traffic/partners.json for approved public inventory only. Add a permanent public slug to founders for each of the first 25 accepted founding partners. Retain slugs after expiry. After agreement and explicit launch approval, add one placements entry per town with id (unique campaign slug, never reuse), town (town key), name (public brand) and url (clean HTTPS). Remove the placement at the end of its term. Dates, agreements, renewal, roster and reviews are manual. No automatic activation or renewal. Proposed $79 monthly for twelve months then a new agreement at the standard $99 rate.

In owner reports, select the period and clear screen and country filters. Only send the individual campaign JSON to its verified partner after checking coverage. Never share owner exports. Campaign reporting is voluntary and can undercount activity. The partner opens the file locally at /advertise/#reports.

For owner-only one-time sandbox testing, configure STRIPE_TEST_SECRET on the traffic service using a test secret. Sign in to owner reports and select test checkout. A return URL does not prove payment. Verify in the Stripe test dashboard. No live keys, subscriptions, webhooks or activation are supported.
