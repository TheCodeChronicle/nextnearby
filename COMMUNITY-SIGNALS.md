# Community signals review

This branch is a preview. Production, billing, Google authorization and delivery settings stay unchanged.

## Review the build

Run `node build-static.mjs` in a clean checkout. Review these routes on a static server serving the generated docs directory.

- /businesses/ shows three recently source-checked open locations. These are editorial selections by check date. No payment buys a status or a verification. An opening date cannot be inferred from a check date.
- /businesses/nova-vita-aberdeen/ includes the badge embed and private observation controls. Business IDs distinguish different addresses. The embed points to the production traffic service and needs that service release before it can load. For isolated testing, use the mocked registry in traffic/signals.test.mjs.
- /project/72cef54617858c324c21f013430453d3/ leads with a reviewed description of the permit request on page 7 of the December 7 Wilson’s Mills planning packet.
- /saved/ shows the last seven Eastern calendar dates ending on the build day. Follow a town first. The weekly list includes tracker observations. The Pro preview filters newly tracked records by topic keywords. These are leads and can predate discovery. No guarantee of immediate detection or advance notice.
- /updates/town-signals.json is a public feed of observations with no subscribers or delivery addresses. Email, SMS and webhook preferences stay in local storage. No delivery provider, subscription server, webhook destination, checkout or charge is enabled. Future activation requires separate verified enrollment, opt-out handling, endpoint validation and paid entitlement checks.

## Evidence and moderation

The existing private queue accepts unverified reports for manual review. The submitted URL identifies the listing, not independent evidence. Review and rejection never publish a change. Same-day repeated votes for one listing, area and outcome deduplicate. Existing origin restrictions mean a localhost preview cannot submit to the production queue. Use mocked requests in tests.

Photos default off. Before activation, apply traffic/observation.sql to the existing service-only tips table and set NN_TIP_PHOTOS=1 on both the traffic service and static build. Test these together in staging. The browser sends a 160 × 120 RGB thumbnail. No file or EXIF metadata is uploaded. Moderation clears pixels on decision while enabled. Pending previews remain until reviewed. Set a retention policy and confirm privacy disclosures before enabling.

The badge service reads only the public registry, caches it for two minutes and permits two minutes of client caching. A check older than 90 days loses the current open claim. An origin-hosted badge cannot prevent a third party from copying or editing an image. Verify the linked listing and location.

Municipal status_history uses recorded tracker events. Registry publication compares stable IDs with the previous registry and appends observed changes. Keep the registry between publications. Empty history means no archived transition. Dormancy uses the latest observation or end of a documented milestone month. It does not imply withdrawal. Missing dates and conflicting dates are excluded. Review the broad 180-day flag before release because older records may have sparse evidence.

## Optional AI drafts

Run `python3 tools/agenda_draft.py PROJECT_ID LOCAL_PACKET.pdf --model LOCAL_MODEL` with a local Ollama model, Poppler and Tesseract for scans. Use a trusted local copy of the cited municipal packet. The tool reads the cited page and prints an unapproved draft with a supporting quote. It cannot publish. Check the case, page, facts and decision stage before entering an approved sentence in signal-review.json. Without a matching approval the detail page can use an existing description excerpt. Model generation was not run in this workspace.

## Checks

Run `node --test traffic/*.test.mjs`, `python3 -m unittest test_signal_history test_business_registry test_monetization`, `node test_traffic.mjs`, `node test_owner_intelligence.cjs` and, after the static build, `python3 verify_discovery.py`.
