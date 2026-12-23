"""Local publication preflight. Logs only paths and totals, never matching values."""
import re,subprocess,sys
from pathlib import Path
from dotenv import dotenv_values
def git(*args):return subprocess.check_output(["git",*args])
values=[v.encode() for k,v in dotenv_values(".env").items() if v and len(v)>=12 and any(t in k for t in ("SECRET","PASSWORD","TOKEN","API_KEY","DATABASE_URL"))]
pattern=re.compile(rb"AIza[0-9A-Za-z_-]{35}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[a-zA-Z0-9_]{50,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|postgres(?:ql)?(?:\+psycopg)?://[^/\s:]+:[A-Za-z0-9._~-]{8,}@|eyJ[A-Za-z0-9_-]{12,}\.eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{16,}")
bad=set()
def check(name,data):
    if pattern.search(data) or any(v in data for v in values):bad.add(name)
    if re.search(r"(^|/)(\.env|\.local-tools|data/official|evals/official)(/|$)|\.(db|key|sqlite|pem|log)$",name):bad.add(name)
objects=git("rev-list","--objects","--all").splitlines()
proc=subprocess.Popen(["git","cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
count=0
for obj in objects:
    oid,_,path=obj.partition(b" ")
    proc.stdin.write(oid+b"\n")
    proc.stdin.flush()
    _,kind,length=proc.stdout.readline().split()
    raw=proc.stdout.read(int(length))
    proc.stdout.read(1)
    if kind in (b"blob",b"commit",b"tag"):
        check(path.decode(errors="replace") or oid[:10].decode(),raw)
        count+=1
proc.stdin.close()
assert proc.wait()==0
files=git("ls-files","-z").decode().split("\0")
for f in files:
    if f and Path(f).is_file():check(f,Path(f).read_bytes())
print(f"Scanned {count} historical blobs/commits/tags and {len(files)-1} tracked paths. Flags: {len(bad)}")
for path in sorted(bad):print(path)
sys.exit(int(bool(bad)))
