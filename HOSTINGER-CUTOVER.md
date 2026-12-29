# NextNearby domain cutover

Keep the public site and owner service separate. Keep the old Render services running. Save the current owner revision and environment privately before deploying. Never copy credentials into the repository or the public ZIP.

1. On the existing Hostinger owner Node app, preserve the Supabase, Google, encryption, session, recovery and scheduler secrets. Set NN_PUBLIC_ORIGIN to https://explorenextnearby.com and NN_OWNER_ORIGIN to https://early-olivedrab-koala-24.hostingersite.com. Leave NN_SEARCH_PROPERTY unchanged until Google verification. Deploy the reviewed branch from the repository root with Node 22 or newer and npm start. Confirm /health and sign in using the existing owner account.
2. Run the connection check below. Both hosts must return 204 with a matching origin. Check a real consenting visit in the owner dashboard separately. The check records no visit.
3. Back up public_html outside the web root. Deploy only the contents of the reviewed public ZIP. Check the homepage, a town, a business, a project, the sitemap, robots.txt and both health reports. Remove any public ZIP after verification.
4. Verify the URL-prefix property https://explorenextnearby.com/ in Google Search Console with the owner's Google account. Submit https://explorenextnearby.com/sitemap.xml there. Confirm the connected account can read the property before setting NN_SEARCH_PROPERTY to https://explorenextnearby.com on the owner service. Preserve the old property and OAuth grant. Verify the new property in the dashboard before relying on its reports.
5. Use one active scheduler. Check existing jobs before moving the scheduler key. Only after verifying the owner service and matching protected key, set the GitHub Actions variable NN_AUTOCARE_OWNER to hostinger. Keep NN_MUNICIPAL_SCHEDULER_ENABLED and the owner NN_MUNICIPAL_SCHEDULER gate. For Node-only maintenance, explicitly set NN_AUTOCARE_NODE_SCHEDULER to enabled on the owner. This does not enable imports. Check a saved or already_checked result and the last successful run. A read-only report alone does not confirm repairs.
6. After migration checks pass, add a permanent redirect on the Render public static site only, from /* to https://explorenextnearby.com/* using Render's wildcard forwarding syntax. Verify the homepage and nested paths, including query strings, without loops. Do not redirect the owner service. Remove the rule to roll back. Restore the saved owner release and settings and the public backup if needed.

```sh
node --input-type=module -e "import {checkAnalytics} from './tools/check-analytics.mjs'; await checkAnalytics('https://early-olivedrab-koala-24.hostingersite.com')"
```
