import unittest,datetime,json
from research_review import review
from json_recovery import recover_items,audit_items
D=datetime.date(2026,11,29)
class Recovery(unittest.TestCase):
    def test_truncated_array(self):
        t='{"items":[{"id":"x","year":2020},{"id":"y","year":2021},{"id":"z"'
        p=recover_items(t);self.assertEqual(len(p['items']),2)
    def test_do_not_skip_invalid_gap(self):
        self.assertEqual(len(recover_items('{"items":[{"id":"x"},oops,{"id":"y"}')['items']),1)
    def test_no_nested_items(self):
        self.assertIsNone(recover_items('{"meta":{"items":[{}]},"other":'))
    def test_duplicate_top_key_rejected(self):
        self.assertIsNone(recover_items('{"a":0,"a":1,"items":[{}'))
    def test_duplicate_record_key_rejected(self):
        self.assertEqual(recover_items('{"items":[{"id":"x","id":"y"},{}')['items'],[])
    def test_both_duplicate_records_flagged(self):
        a=audit_items([{'id':'x','year':2020},{'id':'x','year':2030}],D)
        self.assertTrue(all('duplicate_id' in x['flags'] for x in a));self.assertIn('year_review',a[1]['flags'])
    def test_no_raw_recovered_values(self):
        r=review('x.json',b'{"items":[{"id":"private-value","year":2020},',D)
        self.assertEqual(r['recovery']['recovered_count'],1);self.assertNotIn('private-value',json.dumps(r))
    def test_invalid_delimiter_not_recovered(self):
        self.assertEqual(recover_items('{"items":[{"id":"x"}oops')['items'],[])
if __name__=='__main__':unittest.main()
