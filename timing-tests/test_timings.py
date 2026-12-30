import unittest
import numpy as np
import timings

class TimingTests(unittest.TestCase):
    def test_book_mapping(self):
        self.assertEqual(timings.source_words_path('BSB_56_Tts_001_H.mp3'),'TIT/TIT_001_words.json')
        self.assertEqual(timings.source_words_path('BSB_01_Gen_001_H.mp3'),'GEN/GEN_001_words.json')
    def test_audio_offset_and_no_match(self):
        rng=np.random.default_rng(42); src=rng.normal(size=8000*12).astype('float32');offset=465
        dst=np.concatenate([np.zeros(offset,dtype='float32'),src,np.zeros(10,dtype='float32')]);r=timings.match(src,dst)
        self.assertAlmostEqual(r['offset_seconds'],offset/8000,places=4)
        self.assertGreater(r['min_correlation'],.99)
        with self.assertRaises(ValueError):timings.match(src,rng.normal(size=len(dst)).astype('float32'))
    def test_adjustment_and_invalid_range(self):
        obj={'book':'GEN','chapter':'001','verses':{'1':[{'text':'In','start':.1,'end':.2,'score':.3}]}}
        out=timings.shift_words(obj,.058125,1.0)
        self.assertAlmostEqual(out['verses']['1'][0]['start'],.158125,places=5)
        self.assertEqual(out['verses']['1'][0]['score'],.3)
        self.assertEqual(out['quality']['low_score_words'],1)
        with self.assertRaises(ValueError):timings.shift_words(obj,4,1.0)

if __name__=='__main__':unittest.main()
