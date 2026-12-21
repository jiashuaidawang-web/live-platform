"""Run from the repository root with Python 3.11+."""
from pathlib import Path
import xml.etree.ElementTree as ET
import runpy, json, csv, math

roots = [p for folder in ('services','apps','media','intelligence')
         for p in Path(folder).glob('live-*') if p.is_dir()]
assert len(roots)==12 and all((p/'README.md').is_file() for p in roots)
projects = json.loads(Path('management/projects.json').read_text(encoding='utf8'))
assert {str(p) for p in roots} == {v["path"] for v in projects.values()}
for project in projects.values():
    for name in project["modules"]:
        module_path = Path(project["path"]) / name
        assert module_path.is_dir(), module_path
poms = list(Path('services').rglob('pom.xml'))
for p in [Path('pom.xml')]+poms:
    tree = ET.parse(p)
    for module in tree.findall('.//{*}module'):
        assert (p.parent/module.text/'pom.xml').is_file(), module.text
    if tree.findtext('{*}parent/{*}groupId')=='dev.live':
        parent=ET.parse(p.parent.parent/'pom.xml')
        assert parent.findtext('{*}artifactId')==tree.findtext('{*}parent/{*}artifactId'), p
for p in Path('contracts').rglob('*.json'):
    json.loads(p.read_text(encoding='utf8'))
base = Path('tools/cost-calculator')
calc = runpy.run_path(str(base/'cost.py'))['calc']
with (base/'scenarios.csv').open(encoding='utf-8-sig') as f:
    rows = list(csv.reader(f))[1:]
assert len(rows)==81
for row in rows:
    n,b,s = map(float,row[:3])
    got=calc(n,n,6,30,b,s)
    assert all(math.isclose(x,float(y),abs_tol=.006) for x,y in zip(got.values(),row[3:],strict=True)), row
minute=runpy.run_path('intelligence/live-ai/asr/timeline.py')['minute']
assert [minute(t) for t in (0,59999,60000)]==[0,0,1]
latest=runpy.run_path('intelligence/live-recommend/serving/baseline.py')['latest']
assert [r['room_id'] for r in latest([dict(room_id=x,state=y,started_ms=i)
    for i,(x,y) in enumerate([('a','LIVE'),('b','ENDED'),('c','LIVE')])])]==['c','a']
print(len(roots),'projects,',len(poms),'Maven POMs,',len(rows),'cost cases, timeline and ranking OK')
