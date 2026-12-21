"""Offline screen of R01 multi-batch exports. CSV alone never opens R02."""
import argparse
import csv
from datetime import datetime
import json
import math
from pathlib import Path


def require(value, reason):
    if not value:
        raise ValueError(reason)


def number(row, key):
    x=float(row[key])
    require(math.isfinite(x) and x>=0, key)
    return x


def quantile(xs, p):
    return sorted(xs)[math.ceil(len(xs)*p)-1] if xs else None


def screen(folder, device):
    batches={}
    identity=set()
    for name in ('start','steady','recovery'):
        with (folder/device/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        require(rows and all(None not in r and None not in r.values() for r in rows),'empty/ragged CSV')
        for r in rows:
            require(r['协议']=='HLS' and r['终端']==device and r['版本']=='R01','unexpected CSV source')
            identity.add((r['run_id'], r['方案']))
        batch=[r for r in rows if r['类型']==name]
        require([int(r['序号']) for r in batch]==list(range(1,len(batch)+1)),name+' sequence')
        batches[name]=batch
        if name=='steady':
            latency=[number(r,'延迟ms') for r in rows if r['类型']=='latency']
            meter=[r for r in rows if r['类型']=='gateway']
    require(len(identity)==1,'mixed runs')
    run,engine=identity.pop()
    require(engine in ('srs','zlm') and run.endswith('-'+engine),'wrong engine')
    datetime.strptime(run.rsplit('-',1)[0],'%Y%m%d-%H%M%S-%f')
    starts=batches['start']
    require(len(starts)==20 and all(r['成功'] in ('0','1') for r in starts),'20 attempts required')
    timestamps=[datetime.fromisoformat(r['起始UTC'].replace('Z','+00:00')) for r in starts]
    require(len(set(timestamps))==20 and timestamps==sorted(timestamps),'duplicate or unordered starts')
    ok=[number(r,'首帧ms') for r in starts if r['成功']=='1']
    require(all(0<t<20000 for t in ok),'bad first frame')
    require(len(batches['steady'])==1,'one continuous window required')
    steady=batches['steady'][0]
    duration=number(steady,'应播秒')
    stall=number(steady,'卡顿秒')
    require(duration>=1800 and stall<=duration,'incomplete or invalid steady window')
    require(latency and min(latency)>0,'missing timecode measurements in steady CSV')
    require(len(meter)==int(device=='电脑'),'count combined traffic once on desktop')
    traffic=None
    if meter:
        seconds=number(meter[0],'应播秒')
        size=int(meter[0]['出站字节'])
        require(seconds>=1800 and size>0,'bad gateway window')
        traffic=dict(bytes=size,seconds=seconds,vsTargetPct=round(100*(size/(500000*seconds)-1),3))
    recover=batches['recovery']
    require(len(recover)==3 and all(r['成功'] in ('0','1') for r in recover),'three recoveries required')
    delays=[number(r,'恢复秒') for r in recover]
    functional=len(ok)>=19 and all(r['成功']=='1' and 0<t<=15 for r,t in zip(recover,delays))
    quality=bool(ok) and quantile(ok,.95)<=2000 and quantile(latency,.95)<=5000 and stall/duration<=.02
    return dict(run=run,engine=engine,device=device,starts=len(ok),firstP50=quantile(ok,.5),
                firstP95=quantile(ok,.95),recoverySec=delays,seconds=duration,stallPct=100*stall/duration,
                latencyCount=len(latency),latencyP95=quantile(latency,.95),traffic=traffic,
                functional=functional,quality=quality)


def audit(root):
    result={'R02':'HOLD','csv':'INCOMPLETE','screens':[],'errors':[]}
    runs=[]
    engines=[]
    for i in range(1,5):
        pair=[]
        for device in ['电脑','手机']:
            try:
                row=screen(root/str(i),device)
                pair.append(row)
                result['screens'].append(row)
            except (KeyError,ValueError,TypeError,OverflowError,OSError,csv.Error) as e:
                result['errors'].append(f'{i}/{device}: {e}')
        if len(pair)==2:
            if pair[0]['run']!=pair[1]['run']:
                result['errors'].append(f'{i}: device run mismatch')
            runs.append(pair[0]['run'])
            engines.append(pair[0]['engine'])
    if result['errors']:
        return result
    if len(set(runs))!=4 or sorted(runs)!=runs or engines not in (['srs','zlm','zlm','srs'],['zlm','srs','srs','zlm']):
        result['errors'].append('need distinct chronological runs in counterbalanced order')
        return result
    result['csv']='PASS' if all(r['functional'] and r['quality'] for r in result['screens']) else 'FAIL'
    result['manualReview']=['physical devices and same source','continuous foreground and no crash',
                            'fresh picture after each 10s outage','stream expiry','resource logs','selection']
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    output=audit(parser.parse_args().root)
    print(json.dumps(output,ensure_ascii=False,indent=2))
    raise SystemExit(0 if output['csv']=='PASS' else 1)
