"""Summarise one R01 CSV per device, using only the Python standard library."""
import argparse
import csv
import math
from pathlib import Path

def p95(values):
    return sorted(values)[math.ceil(len(values)*0.95)-1] if values else '未测'

def describe(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    if not rows or any(None in row or None in row.values() for row in rows):
        raise ValueError(f'{path} 空数据或列数不匹配')
    keys={(r['run_id'],r['方案'],r['终端']) for r in rows}
    if len(keys)!=1:
        raise ValueError('每份 CSV 仅支持一个试验和终端')
    starts=[r for r in rows if r['类型']=='start']
    ok=[float(r['首帧ms']) for r in starts if r['成功']=='1']
    lat=[float(r['延迟ms']) for r in rows if r['类型']=='latency']
    recover=[r for r in rows if r['类型']=='recovery']
    playing=[r for r in rows if r['类型']=='steady']
    watch=sum(float(r['应播秒']) for r in playing)
    stall=sum(float(r['卡顿秒']) for r in playing)
    payload=[int(r['出站字节']) for r in rows if r['类型']=='gateway']
    print(' / '.join(next(iter(keys))))
    print(f'起播 {len(ok)}/{len(starts)}，首帧 P95 {p95(ok)} ms，手测延迟 P95 {p95(lat)} ms')
    print(f'恢复记录 {len(recover)}，15 秒内 {sum(r["成功"]=="1" for r in recover)} 次')
    if watch:
        print(f'前台观察 {watch:.1f} s，卡顿占比 {100*stall/watch:.2f}%')
    if payload:
        print(f'网关全端合计 {sum(payload)/1e9:.4f} GB（不可跨设备相加）')
    if len(starts)!=20 or len(recover)!=3 or not lat or watch<1800:
        print('样本不完整，禁止据此选型')
    print('须另核对稳态连续性、停播、录像和故障日志。')
    return next(iter(keys))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files',type=Path,nargs='+')
    for path in parser.parse_args().files:
        describe(path)
