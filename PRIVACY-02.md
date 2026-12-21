# NN-PRIVACY-02 — Basic aggregate analytics

Basic counts are distinct from permission-based engagement analytics. A fresh browser may send a public page slug only, without cookies, identifiers, referrer, screen dimensions or location in its payload. The server records only an hourly count with geography unknown. Existing refusals, expired choices, unavailable preference storage, GPC and DNT suppress collection. Optional engagement and sponsor analytics remain opt-in.

The server requires NN_BASIC_ANALYTICS_COUNTRY=US before recording basic counts. Leave unset until the applicable statistical-measurement rules and the hosting edge's country-header provenance are confirmed for this deployment. Do not rely on the visitor's locale, timezone, GPS, client-provided country, or an unverified proxy header to establish eligibility. Unknown or unmatched network country is discarded. The setting is a deployment kill switch, not consent or a legal conclusion. No consent is automatically written.

Tests: node test_traffic.mjs exercises the browser path and isolated server; CI must pass before release acceptance. Live eligibility is not established by synthetic headers. Existing analytics archives and databases are unchanged.
