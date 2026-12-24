"""Offline scoreboard tests. No participant execution or stored benchmark records."""
import unittest
import scores


class Coverage(unittest.TestCase):
    def setUp(self):
        self.cells = {(m,a):dict(state='Pass',submit=True,input_tokens=10,peak=0.25,
                                  seconds=1,hidden='7/7',faults='3/4')
                      for m in scores.MISSIONS for a in scores.ARMS}

    def result(self):
        group = scores.make_group(self.cells,list(scores.MISSIONS))
        return group,{r['arm']:r for r in group['rows']}

    def test_missing_submission(self):
        self.cells['F04','A']=dict(state='Fail',submit=False,input_tokens=4,peak=0.1)
        group,rows=self.result()
        self.assertTrue(group['final'])
        self.assertEqual(rows['B']['input'],30)
        self.assertEqual(rows['B']['score'],100)
        self.assertIsNone(rows['A']['score'])
        self.assertEqual(rows['A']['won'],2)
        self.assertEqual(rows['A']['submitted'],2)
        self.assertEqual(rows['A']['hidden'],[14,14])

    def test_matching_during_incomplete_mission(self):
        self.cells['F04','A']={'state':'Queued'}
        group,rows=self.result()
        self.assertFalse(group['final'])
        self.assertEqual(rows['C']['input'],20)
        self.assertEqual(rows['C']['team'],30)

    def test_failed_smallest_window(self):
        for m in scores.MISSIONS:self.cells[m,'D'].update(peak=0.1)
        self.cells['F05','D']['state']='Fail'
        _,rows=self.result()
        self.assertIsNone(rows['D']['score'])
        self.assertEqual(rows['X']['rank'],1)
        self.assertEqual(rows['X']['score'],100)
