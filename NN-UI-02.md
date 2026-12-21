# NN-UI-02 · Unified business cards

Production changes landed in 3b0dc1e1, 812e653a and 5180488e. The shared renderer and CSS live in docs/business-cards.js and docs/business-cards.css. The static build supplies the same checked card data to Saved and Coming Around Me. Municipal publication regenerates the category index. Unclassified records use a storefront icon.

## Release checks · December 20, 2026 ET

- Browser run [50702388793](https://github.com/TheCodeChronicle/nextnearby/actions/runs/50702388793) passed in Chromium and WebKit against both a fresh build and Render. Checks cover 13 routes at 320, 390, 768 and 1440 CSS pixels, the bookmark and removal flow, details, navigation, light and dark themes, directory filtering and town snapshots. WebKit is automated browser coverage. Physical iOS Safari was not tested.
- Security run 50702388583 passed 93 checks. The generated SEO audit covered 2,088 sitemap targets with zero issues or duplicate title groups. Internal link audit 50702388575 and performance baseline 50702388725 passed.
- Local checks passed 99 Node tests and nine registry tests. An isolated publication retained 247 business IDs and their statuses. The original preview comparison matched 253 placements and retained the full directory’s source links.
- The snapshot contained 167 open, 15 coming soon, 39 announced, 14 proposed, nine under review and three approved. The calendar contained 54 announced or coming soon records. No record qualified for Recently Opened. Automated fixtures exercise confirmed dates, absent evidence and past targets. Never use a source-check date as an opening date.
- Stale refresh 50701726685 stopped at the branch guard without publishing. Replacement [50702388659](https://github.com/TheCodeChronicle/nextnearby/actions/runs/50702388659) passed and Render deployed 7cc4eb32. Municipal source availability remains separate from card rendering.

For future acceptance, include the literal marker [verify-cards] in a main-branch release commit that triggers the browser workflow. The additional production tests only read public resources and use isolated browser storage. No owner credentials are needed.
