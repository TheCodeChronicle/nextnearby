# NN-PRIVACY-02 — Global consent-only analytics

All optional application analytics, including page counts, require affirmative, unexpired consent in all regions. Fresh, declined, expired, GPC/DNT and storage-unavailable browsers do not send analytics requests. Sponsor analytics retain their separate opt-in. The server discards valid legacy aggregate requests without recording them, even if NN_BASIC_ANALYTICS_COUNTRY=US or a matching country header is supplied. Consent-based historical client requests with afterBasic are accepted normally. Historical records are preserved.

Country headers are not used to decide eligibility. Approximate network country on consented events remains an unverified network signal, not a verified physical location. This policy is a conservative engineering choice, not a certification of legal compliance. Review retention and public disclosures separately. Hosting access logs and essential requests are distinct from application analytics.

Tests: node test_traffic.mjs and infrastructure-readiness.test.mjs cover consent, refusal, browser signals, legacy clients and ignored configuration. Verify public disclosures and deployed behavior before final acceptance.
