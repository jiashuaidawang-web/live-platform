"""Recheck R01 JSONL measurements directly in an Actions or local ZIP. No extraction."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from zipfile import ZipFile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def q(xs,p=.95):
    return sorted(xs)[math.ceil(len(xs)*p)-1] if xs else None


def load(rows):
    settings,*stages=rows
    require([s['result']['viewers'] for s in stages]==[1,5,10,30], 'missing load tier')
    results=[]
    for stage in stages:
        b,a=stage['before'],stage['after']
        r=stage['result']
        require(b['engine']==a['engine'] and a['run']==b['run'] and b['boot']==a['boot'],'session changed')
        require(r['valid'] and b['state']==a['state']=='LIVE','invalid run')
        require(a['bytes']-b['bytes']==r['bytes']>0,'byte mismatch')
        require(a['segments']-b['segments']==r['segments']==len(stage['timesMs']),'segment mismatch')
        require(round(q(stage['timesMs']),2)==r['tsP95ms'],'segment P95 mismatch')
        require(abs(r['bytes']*8e-6/r['seconds']-r['mbps'])<.01,'rate mismatch')
        for role in ['watch','origin']:
            samples=[s for s in stage['samples'] if role in s['name']]
            require(samples and abs(sum(s['cpu'] for s in samples)/len(samples)-r[role+'CpuMean'])<.0051,'CPU mismatch')
            r[role+'LastMemory']=samples[-1]['memory'].split(' / ')[0]
        results.append(r)
    return dict(type='load',engine=a['engine'],long=all(r['seconds']>=600 for r in results),results=results)


def browser(rows):
    def batch(name):
        return [r for r in rows if r['type']==name]
    summary,=batch('starts')
    steady,=batch('steady')
    verdict,=batch('verdict')
    recovery=batch('recovery')
    samples=batch('sample')
    require([s['i'] for s in recovery]==[1,2,3],'missing outage')
    require(steady['bytes']>0 and steady['bytes']>=samples[-1]['bytes'],'bad payload')
    devices=[]
    for j,mobile in enumerate([False,True]):
        starts=[r for r in batch('start') if r['mobile']==mobile]
        require([s['i'] for s in starts]==list(range(1,21)),'bad start coverage')
        first=[s['ms'] for s in starts if s['ms'] is not None]
        require(summary['summary'][j]==dict(ok=len(first),p50=q(first,.5),p95=q(first)),'start mismatch')
        lat=[s['screens'][j]['delay'] for s in samples if s['screens'][j]['delay'] is not None]
        quality=steady['quality'][j]
        require(len(lat)==quality['samples'] and q(lat)==quality['syntheticP95'],'latency mismatch')
        devices.append(dict(mobile=mobile,ok=len(first),p50=q(first,.5),p95=q(first),
                            latencyP95=q(lat),samples=len(lat),stallPct=quality['stallPct'],
                            gaps=quality['gaps'],recover=[s['times'][j] for s in recovery]))
    return dict(type='browser',long=steady['elapsed']>=1800000,seconds=round(steady['elapsed']/1000,2),
                bytes=steady['bytes'],devices=devices,functional=verdict['functional'],quality=verdict['qualityOK'])


def check(path):
    entries={}
    with ZipFile(path) as z:
        for name in z.namelist():
            if name.endswith('.jsonl'):
                data=z.read(name)
                items=[json.loads(line) for line in data.splitlines()]
                result=browser(items) if name.endswith('events.jsonl') else load(items)
                entries[name]=dict(sha256=sha256(data).hexdigest(),**result)
    require(entries,'no evidence')
    return entries


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',nargs='+',type=Path)
    args=parser.parse_args()
    print(json.dumps({p.name:check(p) for p in args.archives},indent=2))
