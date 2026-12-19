# NextNearby traffic

[Private report](https://nextnearby-traffic.onrender.com/) · [Render service](https://dashboard.render.com/web/srv-dcjdfnq9lscs73ahppc0)

Open Environment in Render and copy REPORT_KEY to the report login. Never put the key in a URL or the public site. Rotate through Render if exposed.

The report starts at the current process launch. Free instances sleep and restart. To review earlier events, filter Render logs for NN_TRAFFIC and paste matching messages once into the dashboard's log reader. This only covers the selected logs. Export the totals before the workspace retention limit.

Page views count public document loads and browser history restorations. Entries are non-internal referrals or direct loads. Browsers can suppress referrers. Outbound clicks count link activations by destination hostname, not confirmed arrivals. Departures describe visible time on a page, not a session exit. No visitor IDs are generated. Hosting providers still process network requests. Browser privacy choices, bot traffic and cold starts affect counts.

Run `node test_traffic.mjs` at repository root. For new public routes, update the allowlists in docs/traffic.js and traffic/pages.json together. Exclude private views. The collector deploys from traffic/ on Render.

## Detailed reports

The dashboard now groups hourly data in Eastern time. Use date, screen width and page filters. The page filter refers to the page where an event occurred. Percentages use the matching events in each panel. Import old daily JSON with UTC dates or paste log messages. Imported reports replace the visible data without writing to the server. Export JSON saves only filtered rows.

For new business IDs, refresh traffic/listings.json from the public business registry. Unrecognized IDs are discarded without losing destination counts. Town selections reflect changes on map, directory and search dropdowns. Screen widths represent viewport ranges, not device models.

## Consent and archives

Analytics now requires explicit opt-in on each origin. Permission expires after 90 days. Global Privacy Control and Do Not Track override it. Reports after this release cover consenting browsers only. A last-seen date estimates first and returning browsers per Eastern day. Never sum browser-days as unique people. Hosting network country codes are optional and unauthenticated. The dashboard can read multiple non-overlapping daily JSON reports. The private daily task archives the preceding Eastern day at 7 am, subject to log availability. Review stored history regularly and delete unneeded backups.
