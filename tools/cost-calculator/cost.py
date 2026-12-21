"""Python 3. 同一日型重复若干天。仅估算中国内地标准直播下行。"""
import argparse, math

def calc(avg,peak,hours,days,mbps,share):
    if not (0 <= avg <= peak and 0<hours<=24 and 0<days<=31 and days==int(days) and mbps>0 and 0<=share<=1 and all(map(math.isfinite,[avg,peak,hours,days,mbps,share]))):
        raise ValueError('检查平均与峰值人数、小时、天数、总码率及分担比例')
    g=avg*hours*mbps*.45*(1-share)
    p=peak*mbps*(1-share)
    price=max((t,v) for t,v in [(0,.26),(2000,.25),(10000,.24),(50000,.22),(100000,.19),(1000000,.16)] if g>=t)[1]
    bw=max((t,v) for t,v in [(0,.65),(500,.63),(5000,.61),(20000,.58)] if p>=t)[1]
    a=g*days*1e9/(200*2**40)
    return dict(月下行GB=g*days,腾讯流量元=g*price*days,腾讯日峰元=p*bw*days,腾讯200TB摊销元=g*days/200000*35500,阿里200TB摊销元=a*29600,仅买阿里200TB包覆盖用量的付款元=math.ceil(a)*29600)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key,value in dict(avg=1000,peak=1000,hours=6,days=30,mbps=2,share=0).items():
        parser.add_argument('--'+key,type=float,default=value)
    for k,v in calc(**vars(parser.parse_args())).items():
        print(k,round(v,3))
