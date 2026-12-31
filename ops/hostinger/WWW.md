# Hostinger public www release

The active public site uses the original static assets in public_html plus NNwww32 for HTML, desktop-www.css, robots.txt, sitemap.xml and seo-health.json. Keep both until superseded. The owner subdomain runs separately. Do not redeploy a repository checkout into the web root.

To reproduce, use the validated NextNearby-public-00556370.zip as input to www_release.py with output NNwww32.zip. The tested archive SHA256 is ea2113db85d8af4f36d4c1158fe50dabc78fe5def5bd367d12710d307e54f41c. Hostinger stores the ZIP in nextnearby-private-backup. For future builds use a fresh release directory, update www-rules.txt accordingly and verify permissions and CSS before switching. Stage with 302 before 301. Run python ops/hostinger/www_check.py PATH_TO_ZIP 301 after cutover.

The original apex sitemap and specific JSON reports remain accessible because the current owner worker requires the apex origin and refuses redirects. The public www robots file lists the www sitemap. Update the backend and Search Console sitemap selection together before retiring compatibility feeds. Browser local storage is origin-specific.

Rollback by restoring the prior .htaccess from the sibling public_html copy. The previous public files remain in place. During rollback first serve both hosts without opposing redirects until previous 301 caches expire. Confirm both hosts and the owner health endpoint before restoring any reverse redirect.
