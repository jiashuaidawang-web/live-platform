"""Bounded loopback-only RTMP -> HLS load test. Python 3.9+, Docker Compose v2."""
import argparse
import concurrent.futures as futures
import http.client
import json
import math
import os
from pathlib import Path
import shutil
import subprocess as sp
import time
from urllib.parse import urljoin, urlsplit
import uuid

clock = time.monotonic
BASE = 'http://127.0.0.1:8088'
IMAGES = {'srs': 'ossrs/srs:6', 'zlm': 'zlmediakit/zlmediakit:master'}
SOURCE = ('-nostdin -hide_banner -loglevel warning -re -f lavfi -i testsrc2=size=1280x720:rate=30 '
          '-f lavfi -i sine=frequency=440:sample_rate=48000 -c:v libx264 -preset ultrafast '
          '-pix_fmt yuv420p -g 60 -sc_threshold 0 -b:v 1872k -c:a aac -b:a 128k -f flv').split()


class Viewer:
    def __init__(self, playlist='/api/lab'):
        self.url = BASE + playlist
        self.conn = http.client.HTTPConnection('127.0.0.1', 8088, timeout=5)
        self.cookie = ''
        self.last = None
        self.progress = clock()

    def get(self, url):
        u = urlsplit(url)
        if u.scheme != 'http' or u.netloc != '127.0.0.1:8088' or not (
                u.path == '/api/lab' or u.path.startswith('/live/')):
            raise ValueError('unexpected media URI')
        self.conn.request('GET', u.path + ('?' + u.query if u.query else ''),
                          headers={'Cookie': self.cookie} if self.cookie else {})
        r = self.conn.getresponse()
        data = r.read()
        if r.status != 200:
            raise ValueError(f'{u.path} HTTP {r.status}')
        if r.getheader('Set-Cookie'):
            self.cookie = r.getheader('Set-Cookie').split(';')[0]
        return data

    def info(self):
        # Between stages the monitoring socket outlives Node's keep-alive timeout.
        self.conn.close()
        return json.loads(self.get(BASE + '/api/lab'))

    def poll(self):
        for _ in range(2):
            body = self.get(self.url).decode()
            urls = [urljoin(self.url, s) for s in body.splitlines() if s and not s.startswith('#')]
            if not body.startswith('#EXTM3U') or not urls:
                raise ValueError('invalid playlist')
            if '#EXT-X-STREAM-INF' not in body:
                break
            self.url = urls[0]
        paths = [urlsplit(u).path for u in urls]
        if self.last and self.last not in paths:
            raise ValueError('fell behind playlist')
        start = paths.index(self.last)+1 if self.last else len(paths)-1
        results = []
        for url in urls[start:]:
            t = clock()
            data = self.get(url)
            if len(data) < 188 or data[0] != 0x47 or len(data) % 188:
                raise ValueError('invalid MPEG-TS')
            self.last = urlsplit(url).path
            self.progress = clock()
            results.append((len(data), (clock()-t)*1000))
        if clock()-self.progress > 12:
            raise ValueError('no new segment for 12 seconds')
        return results

    def measure(self, end):
        rows = []
        try:
            while clock() < end:
                rows.extend(self.poll())
                time.sleep(max(0, min(1, end-clock())))
            if not rows:
                raise ValueError('zero completed segments')
            return rows
        finally:
            self.conn.close()


def output(*args):
    return sp.check_output(args, text=True, timeout=30).strip()


def stage(n, seconds, lab, ids, log):
    clients = [Viewer(lab.info()['playlist']) for _ in range(n)]
    samples = []
    with futures.ThreadPoolExecutor(max_workers=n) as pool:
        list(pool.map(Viewer.poll, clients))  # exclude simultaneous startup burst
        before = lab.info()
        start = clock()
        jobs = [pool.submit(c.measure, start+seconds) for c in clients]
        while clock() < start+seconds-2:
            for job in jobs:
                if job.done():
                    job.result()
            raw = output('docker','stats','--no-stream','--format','{{json .}}',*ids)
            for line in raw.splitlines():
                s = json.loads(line)
                samples.append(dict(name=s['Name'], cpu=float(s['CPUPerc'].rstrip('%')),
                                    memory=s['MemUsage'], net=s['NetIO'], at=round(clock()-start,2)))
            time.sleep(max(0,min(2,start+seconds-clock()-2)))
        rows = [r for job in jobs for r in job.result()]
    elapsed = clock()-start
    after = lab.info()
    times = sorted(r[1] for r in rows)
    size = sum(r[0] for r in rows)
    valid = (after['state']=='LIVE' and after['boot']==before['boot'] and
             after['bytes']-before['bytes']==size and after['segments']-before['segments']==len(rows)
             and len(set(s['name'] for s in samples))==2)
    result = dict(viewers=n, seconds=round(elapsed,3), segments=len(rows), bytes=size,
                  mbps=round(size*8/elapsed/1e6,3), tsP95ms=round(times[math.ceil(len(times)*.95)-1],2),
                  valid=valid)
    for role in ['origin','watch']:
        values = [s['cpu'] for s in samples if role in s['name']]
        result[role+'CpuMean'] = round(sum(values)/len(values),2) if values else None
    print('RESULT',json.dumps(result),flush=True)
    print(json.dumps(dict(result=result, samples=samples, before=before, after=after, timesMs=times)),file=log,flush=True)
    if not valid:
        raise RuntimeError('invalid stage; check counters, extra viewers and container status')


def run(engine, seconds, folder):
    name = 'bench'+uuid.uuid4().hex[:10]
    env = dict(os.environ, ENGINE=engine, LAB_IP='127.0.0.1', RUN_ID=name, ORIGIN_IMAGE=IMAGES[engine])
    compose = ['docker','compose','-p',name,'-f','infra/r01/compose.yaml']
    if engine=='srs':
        compose.extend(['-f','infra/r01/srs.yaml'])
    def dc(*args, **kw):
        return sp.run(compose+list(args), env=env, timeout=600, **kw)
    lab = Viewer()
    pub = None
    src = name+'-src'
    native = shutil.which('ffmpeg') if not args.docker_source else None
    with (folder/(engine+'.jsonl')).open('w', encoding='utf8') as log, (folder/(engine+'-source.log')).open('wb') as err:
        try:
            dc('up','-d','--build',check=True)
            ids = dc('ps','-q',capture_output=True,text=True,check=True).stdout.split()
            if len(ids)!=2:
                raise RuntimeError('expected two containers')
            digest = output('docker','image','inspect',IMAGES[engine],'--format','{{json .RepoDigests}}')
            print(digest, flush=True)
            print(json.dumps(dict(image=digest, source=native or 'mwader/static-ffmpeg:7.1', args=SOURCE)), file=log,flush=True)
            for _ in range(30):
                try:
                    if lab.info()['run']==name:
                        break
                except (OSError,http.client.HTTPException):
                    lab.conn.close()
                time.sleep(1)
            else:
                raise RuntimeError('gateway unavailable or busy')
            if native:
                cmd = [native]+SOURCE+['rtmp://127.0.0.1:1935/live/r01']
            else:
                cmd = ['docker','run','--rm','--name',src,'--network',name+'_default',
                       '--entrypoint','/ffmpeg','mwader/static-ffmpeg:7.1']+SOURCE+['rtmp://origin:1935/live/r01']
            pub = sp.Popen(cmd,stderr=err,stdout=err)
            for _ in range(120):
                if pub.poll() is not None:
                    raise RuntimeError('publisher stopped; see source.log')
                if lab.info()['state']=='LIVE':
                    break
                time.sleep(1)
            else:
                raise RuntimeError('HLS startup timeout')
            for n in [1,5,10,30]:
                stage(n, seconds, lab, ids, log)
                if pub.poll() is not None:
                    raise RuntimeError('source exited')
        finally:
            lab.conn.close()
            if not native:
                sp.run(['docker','rm','-f',src], timeout=20)
            if pub and pub.poll() is None:
                pub.kill()
                pub.wait()
            dc('down',check=True)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--engine', choices=['srs','zlm','both'], default='both')
    p.add_argument('--seconds', type=int, default=20)
    p.add_argument('--docker-source',action='store_true')
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    args = p.parse_args()
    if not 15 <= args.seconds <= 600:
        p.error('15..600 seconds per stage')
    os.chdir(args.root.resolve())
    if not Path('infra/r01/compose.yaml').is_file():
        p.error('R01 project not found')
    if Path('runs/R01/current.json').exists():
        p.error('lab active; finish it first')
    folder = Path('runs/R01')/time.strftime('bench-%Y%m%d-%H%M%S')
    context = os.environ.get('DOCKER_HOST') or output('docker','context','inspect','--format','{{.Endpoints.docker.Host}}')
    if not context.startswith(('npipe:','unix:')):
        p.error('local Docker Desktop or local Docker Engine required')
    folder.mkdir(parents=True)
    (folder/'environment.txt').write_text(output('docker','info','--format','{{.ServerVersion}} {{.OSType}} CPUs={{.NCPU}} RAM={{.MemTotal}}')+'\n'+output('docker','compose','version'),encoding='utf8')
    print('Results:',folder.resolve(),flush=True)
    for engine in (IMAGES if args.engine=='both' else [args.engine]):
        print('Testing',engine,flush=True)
        run(engine,args.seconds,folder)
