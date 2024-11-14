"""Restore the exact photographs referenced by this branch. Existing edits are preserved."""
import os,sys,json,hashlib,subprocess,concurrent.futures,time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen,Request
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
HOST="earth-history-uvic.s3.us-west-004.backblazeb2.com"
def restore(r):
    p=ROOT/r["path"]
    if p.resolve()!=p or not p.is_relative_to(ROOT) or ".." in Path(r["path"]).parts:raise ValueError(r["path"])
    def ok(b):return len(b)==r["bytes"] and hashlib.sha256(b).hexdigest()==r["sha256"]
    if p.exists():
        if not p.is_file() or not ok(p.read_bytes()):raise ValueError("Preserving edited image at "+str(p))
        return
    for i in range(4):
        try:
            if r.get("url"):
                u=urlsplit(r["url"])
                if u.scheme!="https" or u.netloc!=HOST:raise ValueError("Unexpected photo host")
                with urlopen(Request(r["url"],headers={"User-Agent":"Static-Photo-Restore/1"}),timeout=60)as f:
                    if f.geturl()!=r["url"]:raise ValueError("Unverified redirect")
                    b=f.read(r["bytes"]+1)
            else:
                if not r["private_key"].startswith("static-sites/photo-history/v1/sha256/"):raise ValueError("Unexpected private photo key")
                try:b=subprocess.check_output(["rclone","cat","b2:earth-history-uvic-backup/"+r["private_key"]],stderr=subprocess.PIPE)
                except subprocess.CalledProcessError:
                    import configparser
                    cfg=configparser.ConfigParser(interpolation=None)
                    cfg.read(Path.home()/".config/rclone/rclone.conf")
                    if not cfg.has_section("b2") or cfg["b2"].get("type")!="b2":raise RuntimeError("A private Backblaze remote is required") from None
                    env=dict(os.environ,AWS_ACCESS_KEY_ID=cfg["b2"]["account"],AWS_SECRET_ACCESS_KEY=cfg["b2"]["key"])
                    remote=":s3,provider=Other,env_auth=true,endpoint=s3.us-west-004.backblazeb2.com,region=us-west-004:earth-history-uvic-backup/"
                    b=subprocess.check_output(["rclone","cat",remote+r["private_key"]],env=env,stderr=subprocess.PIPE)
            break
        except OSError:
            if i==3:raise
            time.sleep(2**i)
    if not ok(b):raise ValueError("Photograph checksum mismatch at "+str(p))
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name("."+p.name+".b2-download")
    with tmp.open("xb")as f:f.write(b)
    try:os.link(tmp,p)
    finally:tmp.unlink()
if __name__=="__main__":
    rows=json.loads((HERE/"photos.json").read_bytes())
    with concurrent.futures.ThreadPoolExecutor(max_workers=6)as e:list(e.map(restore,rows))
    print("Verified photographic inputs",len(rows))

