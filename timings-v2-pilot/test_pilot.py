import unittest,tempfile,pathlib
import numpy as np
from pilot_align import ctc_path,greedy,softmax,force_gap,validate,canonical,align
V={'<pad>':0,'|':1,'A':2,'B':3,"'":4}
class Test(unittest.TestCase):
 def p(self,ids):
  p=np.full((len(ids),len(V)),.0025,dtype=np.float32);p[np.arange(len(ids)),ids]=.99;return p
 def test_repeated_char_needs_blank(self):
  p=self.p([0,2,0,2,0]);path,_=ctc_path(p,[2,2]);self.assertEqual([(x[0],x[1]) for x in path],[(1,2),(3,4)])
  self.assertEqual(ctc_path(self.p([2,2]),[2,2]),(None,None))
 def test_greedy_keeps_repeated_chars(self):
  g=greedy(self.p([0,2,0,2,1,3,3,0]),V);self.assertEqual([x['text'] for x in g],['AA','B']);self.assertEqual((g[1]['lo'],g[1]['hi']),(5,7))
 def test_gap_requires_bounds_and_support(self):
  p=self.p([0,2,1,3,0]);self.assertIsNone(force_gap(p,3,3,[{'text':'B'}],V))
  c=force_gap(p,0,5,[{'text':'A'},{'text':'B'}],V);self.assertEqual([(x['lo'],x['hi']) for x in c],[(1,2),(3,4)])
 def test_canonical_num_and_punctuation(self):
  with tempfile.TemporaryDirectory() as d:
   f=pathlib.Path(d)/'r.txt'; f.write_text('a\nb\nc\nPsalm 1:1\tGod’s word—good.\nPsalm 1:3\tAnd more.\n')
   v,w=canonical(f,'Psalm',1);self.assertEqual(list(v),['1','3']);self.assertEqual([x['text'] for x in w],['God’s','word','good','And','more'])
 def test_missing_word_not_fabricated(self):
  words=[{'text':x,'verse':'1','index':i} for i,x in enumerate(['A','B','B','A','B'])]
  out,_,_=align(self.p([2,1,3,1,2,1,3]),words,V,7*320+400)
  self.assertTrue(any(x['start'] is None for x in out))
 def test_softmax(self):np.testing.assert_allclose(softmax(np.array([[1000,1001]] )).sum(1),[1])
if __name__=='__main__':unittest.main()
