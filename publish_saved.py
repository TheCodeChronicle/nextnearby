"""Generate device-local saved developments page."""
from pathlib import Path
from publish_regions import page
ROOT=Path(__file__).resolve().parent
def generate(root=ROOT):
    folder=root/"docs"/"saved"
    folder.mkdir(parents=True,exist_ok=True)
    body="""<p>Your saved developments are stored only in this browser. No account is needed. Clearing browser data may remove them.</p><p><a href="../search/">Find developments to save</a></p><p id="saved-count" role="status">Loading saved developments…</p><div id="saved-results" class="grid"></div><script src="../favorites.js" defer></script><script src="saved.js" defer></script>"""
    (folder/"index.html").write_text(page("Saved developments",body,"../"),encoding="utf-8")
if __name__=="__main__":
    generate()
