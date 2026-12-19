# NextNearby traffic

[Private report](https://nextnearby-traffic.onrender.com/) · [Render service](https://dashboard.render.com/web/srv-dcjdfnq9lscs73ahppc0)

Open Environment in Render and copy REPORT_KEY to the report login. Never put the key in a URL or the public site. Rotate through Render if exposed.

The report starts at the current process launch. Free instances sleep and restart. To review earlier events, filter Render logs for NN_TRAFFIC and paste matching messages once into the dashboard's log reader. This only covers the selected logs. Export the totals before the workspace retention limit.

Page views count public document loads and browser history restorations. Entries are non-internal referrals or direct loads. Browsers can suppress referrers. Outbound clicks count link activations by destination hostname, not confirmed arrivals. Departures describe visible time on a page, not a session exit. No visitor IDs are generated. Hosting providers still process network requests. Browser privacy choices, bot traffic and cold starts affect counts.

Run `node test_traffic.mjs` at repository root. For new public routes, update the allowlists in docs/traffic.js and traffic/pages.json together. Exclude private views. The collector deploys from traffic/ on Render.
