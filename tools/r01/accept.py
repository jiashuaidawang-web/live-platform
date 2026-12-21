"""One-command R01 regression. Requires only Python 3.9+, Docker Desktop Linux mode and Compose."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess as sp
import sys
import tempfile
import time
import uuid
import http.client

import bench


def call(*cmd, **options):
    print('+', *cmd, flush=True)
    return sp.run(cmd, check=True, timeout=options.pop('timeout', 1200), **options)


def available():
    for port in [1935, 8088]:
        with socket.socket() as s:
            s.bind(('127.0.0.1', port))
    if Path('runs/R01/current.json').exists():
        raise RuntimeError('R01 lab already running')
    host = os.environ.get('DOCKER_HOST') or bench.output(
        'docker','context','inspect','--format','{{.Endpoints.docker.Host}}')
    if not host.startswith(('npipe:','unix:')):
        raise RuntimeError('local Docker only')
    if bench.output('docker','info','--format','{{.OSType}}') != 'linux':
        raise RuntimeError('switch to Linux containers')


def build():
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copyfile('tests/r01/endurance.mjs',Path(tmp)/'endurance.mjs')
        shutil.copyfile('tests/r01/Browser.Dockerfile',Path(tmp)/'Dockerfile')
        call('docker','build','-t','live-r01-browser:local',tmp)


def playback(engine, seconds, out):
    name = 'verify'+uuid.uuid4().hex[:10]
    env = dict(os.environ, ENGINE=engine, LAB_IP='127.0.0.1',
               RUN_ID=name, ORIGIN_IMAGE=bench.IMAGES[engine])
    dc = ['docker','compose','-p',name,'-f','infra/r01/compose.yaml']
    if engine == 'srs':
        dc += ['-f','infra/r01/srs.yaml']
    out.mkdir()
    created = False
    try:
        call(*dc,'up','-d','--build',env=env)
        for _ in range(60):
            try:
                if bench.Viewer().info()['run']==name:
                    break
            except (OSError,http.client.HTTPException):
                pass
            time.sleep(1)
        else:
            raise RuntimeError('gateway unavailable')
        call('docker','create','--name',name,'--network',name+'_default',
             '--shm-size=1g','--cap-drop=ALL','--security-opt=no-new-privileges',
             '-e','ENGINE='+engine,'-e','SOAK_SECONDS='+str(seconds),'live-r01-browser:local')
        created=True
        call('docker','start','-a',name,timeout=seconds+1150)
        if bench.output('docker','inspect','--format','{{.State.ExitCode}}',name)!='0':
            raise RuntimeError('browser test exited unsuccessfully')
    finally:
        try:
            if created:
                try:
                    call('docker','cp',name+':/lab/runs/R01/soak/.',str(out))
                finally:
                    call('docker','rm','-f',name)
        finally:
            call(*dc,'down',env=env)
    events = [json.loads(x) for x in (out/'events.jsonl').read_text().splitlines()]
    last = events[-1]
    if last.get('type')!='verdict' or not last['functional'] or not last['qualityOK']:
        raise RuntimeError('browser verdict incomplete or failed')


def run(args):
    available()
    out=Path('runs/R01')/time.strftime('accept-%Y%m%d-%H%M%S')
    out.mkdir(parents=True)
    print('Evidence',out.resolve(),flush=True)
    status={'quick':args.quick,'physicalDevices':'NOT_RUN','R02':'HOLD','results':{}}
    try:
        info = bench.output('docker','info','--format','{{.ServerVersion}} {{.OSType}} CPUs={{.NCPU}} RAM={{.MemTotal}}')
        status['environment'] = info+' '+bench.output('docker','compose','version')
        status['gatewaySha256']=hashlib.sha256(Path('infra/r01/gateway.mjs').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        build()
        engines=['srs','zlm'] if args.engine=='both' else [args.engine]
        for row in [engines] if args.quick or len(engines)==1 else [engines,engines[::-1]]:
            for engine in row:
                label=str(len(status['results'])+1)+'-'+engine
                d=out/label
                d.mkdir()
                status['results'][label]='NOT_RUN'
                try:
                    if not any(k.endswith(engine) and k!=label for k in status['results']):
                        call(sys.executable,'tools/r01/bench.py','--engine',engine,'--docker-source',
                             '--seconds','20' if args.quick else '600',timeout=3600)
                    playback(engine,30 if args.quick else 1800,d/'browser')
                    status['results'][label]='PASS'
                except (RuntimeError,sp.SubprocessError,OSError,ValueError) as error:
                    print('FAIL',label,error,flush=True)
                    status['results'][label]='FAIL'
                    # Do not continue to higher tiers after a load failure.
                    if not (d/'browser').exists():
                        raise
                finally:
                    (out/'status.json').write_text(json.dumps(status,indent=2),encoding='utf8')
        if set(status['results'].values())!={'PASS'}:
            raise RuntimeError('Incomplete or failed checks')
    finally:
        (out/'status.json').write_text(json.dumps(status,indent=2),encoding='utf8')
        print(json.dumps(status,indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--quick',action='store_true')
    p.add_argument('--engine',choices=['srs','zlm','both'],default='both')
    os.chdir(Path(__file__).resolve().parents[2])
    run(p.parse_args())
