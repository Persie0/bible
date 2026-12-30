import json,pathlib,random,unittest,hashlib
from crosscheck import support_matches,lcs_count,flat_whisper,consensus,CHAPTERS,ROOT
from pilot_align import canonical,norm
def word(t,start,end):return {'text':t,'candidate':{'start':start,'end':end}}
def asr(t,start,end,prob=.9):return {'text':t,'start':start,'end':end,'probability':prob,'single_word':True}
class Test(unittest.TestCase):
 def test_time_gate_rejects_repeated_wrong_occurrence(self):
  self.assertEqual(support_matches([word('I',1,1.1)],[asr('I',7,7.2)]),{})
 def test_single_use_and_monotonic(self):
  words=[word('the',1,1.1),word('the',1.22,1.35),word('the',2,2.1)]
  result=support_matches(words,[asr('the',.9,1.1),asr('the',1.9,2.1)])
  self.assertEqual(result,{0:0,2:1})
 def test_reject_low_probability_or_multiword_time(self):
  w=[word('the',1,1.1)]
  self.assertEqual(support_matches(w,[asr('the',.9,1.1,.01)]),{})
  self.assertEqual(support_matches(w,flat_whisper([asr('the word',.9,1.1)])),{})
 def test_lcs_matches_independent_quadratic_algorithm(self):
  r=random.Random(42)
  for _ in range(50):
   a=[r.randrange(3) for i in range(r.randrange(20))];b=[r.randrange(3) for i in range(r.randrange(20))]
   prev=[0]*(len(b)+1)
   for x in a:
    cur=[0]
    for j,y in enumerate(b):cur.append(prev[j]+1 if x==y else max(prev[j+1],cur[-1]))
    prev=cur
   self.assertEqual(lcs_count(a,b),prev[-1])
 def test_pilot_actual_outputs(self):
  ref=ROOT/'inputs/bsb.txt'
  for stem,(book,name,chapter) in CHAPTERS.items():
   d=json.loads((ROOT/'pilot'/(stem+'_words_v2.json')).read_text());v,expected=canonical(ref,name,chapter)
   self.assertEqual(list(d['verses']),list(v));self.assertEqual(d['verse_text'],{k:z['text'] for k,z in v.items()})
   words=[w for z in d['verses'].values() for w in z]
   self.assertEqual([w['text'] for w in words],[w['text'] for w in expected])
   self.assertEqual(len(words),d['quality']['canonical_words']);self.assertEqual(sum(d['quality']['status_counts'].values()),len(words))
   last=0
   for word in words:
    if word['status']=='aligned':
     self.assertTrue(last<=word['start']<word['end']<=d['decoded_audio_seconds']);last=word['end']
     self.assertIn('whisper_candidate',word)
    else:self.assertIsNone(word['start']);self.assertIsNone(word['end'])
   self.assertGreater(sum(w['status']=='aligned' for w in words)/len(words),.90)
 def test_report_hashes_match_individual_files(self):
  d=json.loads((ROOT/'pilot/pilot-report.json').read_text())
  for r in d['chapters']:
   p=ROOT/'pilot'/r['file']
   self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),r['sha256'])
   self.assertEqual(p.stat().st_size,r['bytes'])
  self.assertEqual(sum(r['canonical_words'] for r in d['chapters']),4969)
  self.assertEqual(sum(r['status_counts']['aligned'] for r in d['chapters']),4748)
 def test_matthew_canonical_no_shift(self):
  d=json.loads((ROOT/'pilot/BSB_40_Mat_025_H_words_v2.json').read_text())
  self.assertEqual(len(d['verses']),46)
  self.assertTrue(d['verse_text']['2'].startswith('Five of them'))
  self.assertIn('talents',d['verse_text']['15'])
  self.assertTrue(d['verse_text']['17'].startswith('Likewise'))
  self.assertTrue(all(w['status']=='aligned' for w in d['verses']['2']))
if __name__=='__main__':unittest.main()
