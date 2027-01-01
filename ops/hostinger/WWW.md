# Hostinger public www release

The active public site uses the original static assets in public_html plus NNwww32 for HTML, desktop-www.css, robots.txt, sitemap.xml and seo-health.json. Keep both until superseded. The owner subdomain runs separately. Do not redeploy a repository checkout into the web root.

To reproduce, use the validated NextNearby-public-00556370.zip as input to www_release.py with output NNwww32.zip. The tested archive SHA256 is 7ed5c925e2a3b560d5b5dd6ef9a2dff4784c5f5b4be3c5b8a77f7797e3778495. The earlier Hostinger ZIP predates the three town link fixes. Use NNwww32-repaired.zip for recovery. For future builds use a fresh release directory, update www-rules.txt accordingly and verify permissions and CSS before switching. Stage with 302 before 301. Run python ops/hostinger/www_check.py PATH_TO_ZIP 301 after cutover.

The original apex sitemap and specific JSON reports remain accessible for compatibility with older clients. The public www robots file lists the www sitemap. Update the backend and Search Console sitemap selection together before retiring compatibility feeds. Browser local storage is origin-specific.

Rollback by restoring the prior .htaccess from the sibling public_html copy. The previous public files remain in place. During rollback first serve both hosts without opposing redirects until previous 301 caches expire. Confirm both hosts and the owner health endpoint before restoring any reverse redirect.

Run python ops/hostinger/restore_public.py NextNearby-public-00556370.zip NNwww32-repaired.zip in private storage. The base SHA256 is 94e157b8394fe2988667bd649476ef475f82883148b1138a6a1daf488fa74b8b. Compare both hashes with trusted records before using these files. This drill checks file recovery and reproducibility. Test www-rules.txt separately on the host.

### Current homepage release

The December 31 coverage refresh and responsive homepage supersede the original pair above. Restore NextNearby-base31.zip (SHA256 68eff2c25176f830c408cdae9c5d7539e53bc366eefff174c9c991d05d8a83ce) and NextNearby-ui31.zip (SHA256 763e54cc18d85d6b08ad1a0623330421ab3cb403fdf4b6b4b5f2a5bdc814c214). Run check_home_layout.py with these ZIPs in order using Python Playwright and system Chromium. For a stylesheet-only rollback use desktop-www.css from NextNearby-www31.zip in NNwww32.

The mobile navigation release replaces NextNearby-ui31.zip with NextNearby-nav.zip (SHA256 fe656e1710603edbc0c82266b498b917954eb4e1e4e817cba407d6c404f96551). Use the same base31 package. Restore desktop-www.css from NextNearby-ui31.zip to reverse this change.
