"""Restore exact course media during a Sphinx build and use Backblaze URLs in HTML."""
import hashlib,json,os,posixpath,re,subprocess,sys
from pathlib import Path
from urllib.parse import quote,unquote,urlsplit
here=Path(__file__).resolve().parent
root=here.parent
def activate(app):
    registries=[here/'photos.json']
    for sub in ('eos240-public','eos408-public','eos423-public'):
        for parent in [root/'source',root]:
            p=parent/sub/'.photo-archive/photos.json'
            if p.is_file():registries.append(p)
    records={}
    for p in registries:
        rows=json.loads(p.read_bytes())
        if rows:subprocess.run([sys.executable,str(p.with_name('restore.py'))],check=True)
        for r in rows:
            if r.get('url'):records[r['sha256']]=r
    def finish(app,exception):
        if exception or app.builder.name not in ('html','dirhtml','singlehtml'):return
        dest=Path(app.outdir).resolve()
        possible={r['bytes']for r in records.values()};targets={}
        for path in dest.rglob('*'):
            if not path.is_file()or path.suffix.lower()not in ('.png','.jpg','.jpeg','.webp','.tif','.tiff')or path.stat().st_size not in possible:continue
            r=records.get(hashlib.sha256(path.read_bytes()).hexdigest())
            if r:targets[path.relative_to(dest).as_posix()]=r['url']
        pattern=re.compile(r'''(?P<q>["'])(?P<u>[^"'<>\\\n]{1,260}\.(?:jpe?g|png|webp|tiff?))(?P=q)''',re.I)
        css=re.compile(r'''url\(\s*(?P<q>["']?)(?P<u>[^'"()\n]{1,260}\.(?:jpe?g|png|webp|tiff?))(?P=q)\s*\)''',re.I)
        count=0
        for p in dest.rglob('*'):
            if p.suffix.lower()not in ('.html','.htm','.css','.js')or not p.is_file():continue
            s=p.read_text(encoding='utf8',errors='strict')
            if not any(e in s.lower() for e in ('.jpg','.jpeg','.webp','.png','.tif')):continue
            def url(u):
                if u.startswith(('http:','https:','//','data:','#')):return None
                k=posixpath.normpath(posixpath.join(p.parent.relative_to(dest).as_posix(),unquote(u)))
                return targets.get(k)
            def repl(m):
                to=url(m['u'])
                return m[0].replace(m['u'],to) if to else m[0]
            v=css.sub(repl,pattern.sub(repl,s))
            if v!=s:p.write_text(v,encoding='utf8');count+=1
        print('Backblaze photographic routes',len(targets),'updated documents',count)
    app.connect('build-finished',finish)

