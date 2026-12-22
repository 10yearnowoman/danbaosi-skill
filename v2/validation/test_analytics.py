import csv
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from analyze_account_data import aggregate, REQUIRED, EVENTS

class AccountAnalyticsTest(unittest.TestCase):
    def sample(self, rows):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path=Path(tmp.name)/'fixture.csv'
        fields=list(dict.fromkeys([*REQUIRED,*EVENTS]))
        with path.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
        return path
    def row(self, id,views,completion,comment):
        return {'视频ID':id,'发布时间':'2026-01-01','播放量':str(views),'完播率':completion,'平均播放时长':'5秒','评论量':comment,'分享量':'2','转发聊天和朋友圈':'2'}
    def test_missing_is_not_zero(self):
        a=aggregate(self.sample([self.row('1',100,'20%','1'), self.row('2',300,'','')]))
        self.assertEqual(a['views_total'],400)
        self.assertEqual(a['completion_percent']['known_rows'],1)
        self.assertEqual(a['completion_percent']['view_weighted_proxy'],20)
        self.assertIsNone(a['events']['企微链接点击次数']['observed_total'])
        self.assertIsNone(a['events']['评论量']['per_1000_plays'])
        self.assertEqual(a['events']['评论量']['observed_total'],1)
        self.assertTrue(a['share_equals_chat_forward_all'])
        self.assertEqual(a['events']['分享量']['observed_total'],4)
    def test_weight_and_complete_coverage(self):
        a=aggregate(self.sample([self.row('1',100,'10%','1'),self.row('2',300,'30%','3')]))
        self.assertEqual(a['completion_percent']['simple_mean'],20)
        self.assertEqual(a['completion_percent']['view_weighted_proxy'],25)
        self.assertEqual(a['events']['评论量']['per_1000_plays'],10)
    def test_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):
            aggregate(self.sample([self.row('1',100,'20%','0'),self.row('1',100,'20%','0')]))
    def test_missing_views_rejected(self):
        with self.assertRaisesRegex(ValueError,'missing views'):
            aggregate(self.sample([self.row('1','','20%','0')]))
    def test_impossible_completion_rejected(self):
        with self.assertRaisesRegex(ValueError,'completion'):
            aggregate(self.sample([self.row('1',100,'101%','0')]))
if __name__=='__main__': unittest.main()
