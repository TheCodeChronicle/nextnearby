"""Run against a disposable local Apache fixture with the public package installed."""
import argparse
import http.client
import subprocess
import zipfile
from urllib.parse import quote

DOMAIN = "explorenextnearby.com"


def run(port, package, revision):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
    def expect(path, status, target=None, www=False, content=None):
        conn.request("GET", path, headers={"Host": ("www." if www else "") + DOMAIN})
        response = conn.getresponse()
        body = response.read()
        location = response.getheader("Location")
        if response.status != status or location != target or (content is not None and content != body):
            raise AssertionError((path, response.status, location))

    with zipfile.ZipFile(package) as archive:
        for name in archive.namelist():
            path = "/" + quote(name.removesuffix("index.html") if name.endswith("/index.html") or name=="index.html" else name)
            expect(path, 200, content=archive.read(name))
        print(len(archive.namelist()), "public files served unchanged")
    names = subprocess.check_output(["git","ls-tree","--name-only",revision],text=True).splitlines()
    for item in names + [".git","PublicSite","Restore","PublicSite.zip"]:
        if item != "docs":
            expect("/"+quote(item),403)
    for path in ["/docs","/docs/","/docs/index.html","/docs/apex/","/docs/apex/index.html","/docs/es/apex/","/docs/sitemap.xml","/docs/robots.txt"]:
        dest = path[5:].removesuffix("index.html") or "/"
        expect(path,301,"https://"+DOMAIN+dest)
    expect("/docs/no-such-town/",403)
    expect("/traffic/check.txt",403)
    expect("/.well-known/example",200)
    for path in ["/","/apex/?x=1&y=2","/es/apex/","/sitemap.xml"]:
        expect(path,301,"https://"+DOMAIN+path,www=True)
    conn.close()
    print("Repository restrictions and redirects passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port",type=int)
    parser.add_argument("package")
    parser.add_argument("revision")
    args = parser.parse_args()
    run(args.port,args.package,args.revision)
