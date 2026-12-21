"""Synthetic unit fixtures only. No performance evidence is produced."""
import csv
from pathlib import Path
import tempfile
import unittest
from audit import audit


class Checks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for i,engine in enumerate(['srs','zlm','zlm','srs'],1):
            for device in ['电脑','手机']:
                folder=self.root/str(i)/device
                folder.mkdir(parents=True)
                common=[f'20261221-0{i}0000-001-'+engine,engine,'R01',device,'HLS']
                for name,n in [('start',20),('steady',1),('recovery',3)]:
                    with (folder/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
                        writer=csv.writer(f)
                        writer.writerow('run_id 方案 版本 终端 协议 类型 序号 起始UTC 成功 首帧ms 延迟ms 卡顿秒 应播秒 恢复秒 出站字节'.split())
                        for k in range(1,n+1):
                            writer.writerow(common+[name,k,f'2026-12-21T00:00:{k:02d}Z',1,400,0,36,1800,15,0])
                        if name=='steady':
                            writer.writerow(common+['latency',1,'','','',5000,'','','',''])
                            if device=='电脑':
                                writer.writerow(common+['gateway',1,'','','','','',1800,'',900000000])

    def change(self,filename,old,new):
        f=self.root/'1'/'手机'/(filename+'.csv')
        s=f.read_text(encoding='utf-8-sig')
        self.assertIn(old,s)
        f.write_text(s.replace(old,new),encoding='utf-8-sig')

    def test_limits_and_hold(self):
        report=audit(self.root)
        self.assertEqual(report['csv'],'PASS',report)
        self.assertEqual(report['R02'],'HOLD')

    def test_false_success(self):
        self.change('recovery',',15,0',',16,0')
        self.assertEqual(audit(self.root)['csv'],'FAIL')

    def test_incomplete(self):
        self.change('steady',',36,1800',',36,1799')
        self.assertEqual(audit(self.root)['csv'],'INCOMPLETE')

    def test_duplicate(self):
        self.change('start',':02Z',':01Z')
        self.assertEqual(audit(self.root)['csv'],'INCOMPLETE')

    def test_quality(self):
        self.change('steady',',5000,',',5001,')
        self.assertEqual(audit(self.root)['csv'],'FAIL')
        self.change('steady',',5001,',',NaN,')
        self.assertEqual(audit(self.root)['csv'],'INCOMPLETE')

    def test_missing(self):
        (self.root/'4'/'手机'/'start.csv').unlink()
        self.assertEqual(audit(self.root)['csv'],'INCOMPLETE')


if __name__=='__main__':
    unittest.main()
