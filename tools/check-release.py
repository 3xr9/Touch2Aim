"""Check the source tree and Git index. Optionally export exactly the approved files."""
import argparse, hashlib, re, subprocess, zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--zip",type=Path)
args = parser.parse_args()
listed = (root/"tools/release-files.txt").read_text().splitlines()
allow = set(listed)
if not allow or len(allow)!=len(listed):
    raise SystemExit("Invalid allowlist")
# Only these two reviewed comics may bypass the UTF-8 source policy.
comics = {
    "docs/images/introduction_2x2.png": "e35f056b9779dbf142a3da674e31736caa3610fa00a9cb6ab0ad1790e682b1ab",
    "docs/images/install_2x2.png": "4159954030ca325090196931f7d424c2cc0ca96ea5e9a287f29994d160fbe17e",
}
data = {}
def fail(msg):
    raise SystemExit("Blocked: "+str(msg))
def visit(folder):
    for path in folder.iterdir():
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            fail(name)
        if name==".git" and path.is_dir():
            continue
        if path.is_dir():
            if not any(item.startswith(name+"/") for item in allow):
                fail(name)
            visit(path)
            continue
        if name not in allow or not path.is_file():
            fail(name)
        if name in comics:
            if path.stat().st_size > 3*1024*1024:
                fail(name)
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != comics[name]:
                fail("Review changed comic: "+name)
            data[name] = raw
            continue
        if path.stat().st_size>256*1024:
            fail(name)
        if name not in (".gitignore",".gitattributes","LICENSE") and path.suffix not in {".bat",".cs",".json",".md",".py",".sh",".sha256",".txt"}:
            fail(name)
        raw=path.read_bytes()
        text=raw.decode("utf-8")
        if any(ord(c)<32 and c not in "\r\n\t" for c in text):
            fail(name)
        if re.search(r"(?i)(/h[o]me/[^/\s]+/|[a-z]:[\\/]Users[\\/]|/U[s]ers/[^/\s]+/|-----BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[a-z0-9]{24,}|github_pat_[a-z0-9_]{30,}|sk-[a-z0-9_-]{24,}|(?:password|api_key|secret|access_token)\s*[:=]\s*['\"][^'\"]{8,}['\"])",text):
            fail(name)
        data[name]=raw
visit(root)
# Keep a fresh Git checkout and the source ZIP on the same allowlist.
if (root/".gitignore").read_text().splitlines() != ["*", "!*/", *("!/"+name for name in listed)]:
    fail("Align .gitignore with tools/release-files.txt")
if allow!=data.keys():
    fail(sorted(allow-data.keys()))
if (root/".git").is_dir():
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args])
    for record in git("ls-files","-s","-z").split(b"\0"):
        if not record:continue
        meta,name=record.decode().split("\t",1)
        mode,oid,stage=meta.split()
        if name not in allow or stage!="0" or mode not in ("100644","100755") or git("cat-file","blob",oid)!=data[name]:
            fail("Review indexed file "+name)
print("Checked",len(data),"files. Review content, history and licensing separately.")
if args.zip:
    dest=args.zip.absolute()
    if dest.parent.resolve().is_relative_to(root):
        fail("Export outside the repository")
    with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
        for name in listed:
            info=zipfile.ZipInfo("Touch2Aim/"+name)
            info.create_system=3
            info.external_attr=(0o100755 if name.endswith(".sh") else 0o100644)<<16
            z.writestr(info,data[name],compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as z:
        if z.testzip() or any(z.read("Touch2Aim/"+n)!=data[n] for n in listed):
            fail("ZIP verification")
    print(hashlib.sha256(dest.read_bytes()).hexdigest(),dest.name)
