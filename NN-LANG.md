# NextNearby bilingual development ledger

Baseline main 1cce768. Implementation 790ef2a in PR #54 applies to rows 01–06 and 08–11. Commit d123dd8 adds saved-search alerts and draft emails for 07, 08 and 11. Release tracked under 12. No build has full acceptance.

|NN-LANG|Status|Changed files|Evidence and remaining acceptance work|
|---|---|---|---|
|01|Partial|bilingual.mjs, language.js, es-ui.json, es-stages.json, build-static.mjs, install-design.mjs|Catalog compiled. Move remaining hardcoded UI and messages into explicit keys.|
|02|Partial|language.js, install-design.mjs|English on first visit with es-MX, saved ES and live switching tested. Check every template and navigation between paired and unpaired pages.|
|03|Partial|es-ui.json, language.js|201 interface entries. Remaining dynamic UI, maps, secondary pages and legacy templates need translation and accessibility review.|
|04|Partial|es-stages.json, bilingual.mjs|All 67 current stage strings checked. Untranslated prose flagged collectively. Business and project narratives need record-level translation and verification.|
|05|Partial|docs/search/search.js, language.js|Spanish restaurant query with business filter retained 40 visible IDs. Expand synonyms and test all discovery surfaces, alerts and map filters.|
|06|Partial|build-static.mjs, bilingual.mjs|64 index pairs with reciprocal alternates, canonical checks and matching source IDs. Extend coverage beyond locations eligible for project indexes, including future counties and Wilson.|
|07|Partial|docs/advertise/partners.js, es-ui.json, language.js|Tested saved-search feedback and sponsorship drafts without sending email. Check remaining notices, correction drafts and external account templates.|
|08|Partial|es-ui.json, language.js|Advertising form labels added. Sponsorship, membership and promotional content still require coverage.|
|09|Partial|es-ui.json, language.js|FAQ and contact strings added. Review in context and translate legal, privacy and help text in full.|
|10|Partial|bilingual.test.mjs, .github/workflows/seo-metadata.yml|16 combined Node tests passed. Add full page coverage, placeholder and text checks.|
|11|Partial|qa_language.py|Chromium at 320, 390, 1280 and 1440 px across light and dark modes. Expand to all pages, browsers and authenticated journeys.|
|12|Partial|Release record below|Initial release verified. Additional changes require a new production check.|

## Local evidence

Built an isolated checkout with node build-static.mjs. Audit reported 2,209 sitemap targets, zero issues and zero duplicate title groups. Run node --test bilingual.test.mjs after building. Serve docs and run python qa_language.py with the server origin. Tests use system Chromium.

PR #53 reconciles #49. Both had merge refs at inspection. Neither was modified. Render uses automatic deploys from main. No infrastructure or account settings changed.

## Release history

PR #54 merged as 6936da4 with all five GitHub checks green, including Chromium and WebKit. Render deploy dep-dco5jlp5efls73eg1k5g went live. Independent HTTP requests confirmed the deployed script bytes, homepage, search script, FAQ, advertising, privacy, Apex canonical and alternate links, and 64 Spanish sitemap entries.

Follow-up d123dd8 passed all 16 local tests and four Chromium viewport runs including draft switching, URL query removal and saved-search feedback. No mail sent.

## County, policy and record expansion

This increment builds on 121b5d5. Release commit is the commit introducing this section, retrievable with git log -1 -S "County, policy and record expansion" -- NN-LANG.md. All rows remain partial pending full acceptance.

|NN-LANG|Files and change|Validation and outstanding work|
|---|---|---|
|01–03|language.js, install-design.mjs, bilingual.mjs, locale-patterns.mjs, es-ui.json|Expanded runtime text, attributes, dynamic labels and legacy templates. Some long-tail and third-party text remains in English.|
|04|build-static.mjs, docs/search/search.js, locale-patterns.mjs|635 description matches in the current index. Mark remaining free-form descriptions in English. Additional translation and editorial checks needed.|
|05–06|docs/map/map.js, docs/premium-explore.js, spanish-pages.mjs, build-static.mjs|Accent-insensitive directory search and paired pages for all 100 counties, the directory, 247 businesses, 144 eligible projects and eight information pages. Unpaired detail pages and municipal guides remain.|
|07–09|es-ui.json, language.js, spanish-pages.mjs|Expanded alert, consent, advertising, contact, privacy, FAQ, accessibility, editorial and terms text. No payment or consent behavior changes intended. Legal and delivery reviews pending.|
|10–11|bilingual.test.mjs, qa_language.py, .github/workflows/seo-metadata.yml|19 combined tests plus Chromium desktop and mobile checks including filter retention, consent text and county navigation. Have not exercised all signed-in workflows.|
|12|Release via main|Production details recorded separately after deployment.|
