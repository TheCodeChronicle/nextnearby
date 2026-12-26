"""Generate device-local saved developments page."""
from pathlib import Path
from publish_regions import page
ROOT=Path(__file__).resolve().parent
def generate(root=ROOT):
    folder=root/"docs"/"saved"
    folder.mkdir(parents=True,exist_ok=True)
    body="""<nav class="saved-links" aria-label="Saved shortcuts"><a href="#followed-towns">My Towns</a><a href="../map/?saved=1">Map saved projects</a><a href="../search/?openings=1">Opening reports</a><a href="../search/#watches">Search alerts</a></nav>
<details class="intel" id="update-inbox"><summary>My updates<span id="update-total"></span></summary>
<p>Each project appears once. Review affects only the selected source. Choose “All updates” to review every matching source. Manage <a href="../search/#town-updates">My Towns</a> or <a href="../search/#watches">search alerts</a>.</p>
<label for="update-filter">Update source</label><select id="update-filter"><option value="all">All updates</option><option value="saved">Saved projects</option><option value="town">My Towns</option><option value="alert">Search alerts</option></select>
<button type="button" id="review-visible" hidden>Review shown</button>
<p role="status" id="review-note"></p><button type="button" id="undo-review" hidden>Undo last review</button>
<div id="update-feed" role="status">Checking this device…</div><button id="update-next" type="button" hidden>Show more updates</button></details>
<details class="intel" id="transfer"><summary>Move saved items between devices</summary>
<p>Download your saved projects, followed towns and search alerts. The file contains private search terms in plain text. Keep it private. Review history and town snapshots stay here.</p>
<button type="button" id="export-list">Download backup</button>
<label for="backup-file">Preview a NextNearby backup</label>
<input type="file" id="backup-file" accept=".json,application/json">
<p id="transfer-status" role="status"></p>
<button type="button" id="merge-list" hidden>Merge and reload</button>
</details>
<section id="watchboard"><h2>Saved projects</h2>
<p>Changes since your last review appear first. New saves track changes immediately. Older and imported projects start tracking on your first visit here. Saved projects and reviews stay in this browser.</p>
<label for="saved-query">Search saved projects</label><input type="search" id="saved-query" placeholder="Project or town">
<div class="saved-tools"><label for="saved-view">Show</label><select id="saved-view">
<option value="all">All projects</option><option value="changed">Changes</option><option value="opening">Opening reports</option><option value="missing">Missing from index</option></select>
<button id="mark-reviewed" type="button" disabled>Mark shown as reviewed</button></div>
<p id="saved-count" role="status">Loading saved developments…</p>
<div id="saved-results" class="grid"></div><button id="saved-more" type="button" hidden>Show more saved projects</button>
<p><a href="../search/">Find developments to save</a></p></section>
<section id="followed-towns"><h2>My Towns</h2><p>Your personal community dashboard. Follow towns to keep their development records within reach. Your choices stay in this browser.</p>
<div id="nn-followed-summary" class="nn-followed-summary" role="status"></div>
<div class="nn-followed-actions"><a href="../#areas">+ Add towns</a><a href="../search/?following=1">Explore my town records</a></div>
<div class="nn-followed-tools" hidden><label for="nn-followed-query">Find a followed town</label><input id="nn-followed-query" type="search" placeholder="Town name" autocomplete="off"></div>
<div id="followed-list" class="grid"></div><p id="follow-feedback" role="status"></p><noscript><p>Enable JavaScript to manage followed towns on this device.</p></noscript></section>
<script src="../my-towns.js" defer></script><script src="../favorites.js" defer></script><script src="../update-summary.js" defer></script><script src="saved.js" defer></script><script src="transfer.js" defer></script>"""
    (folder/"index.html").write_text(page("Saved developments",body,"../"),encoding="utf-8")
if __name__=="__main__":
    generate()
