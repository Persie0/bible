import copy
import json
from unittest.mock import patch
import unittest
import scripture_text as s

EDITION='gaz-nocv2022-20250502'

class OromoRangeTests(unittest.TestCase):
    def setUp(self):
        self.spec=s.load_spec(EDITION)
    def test_strict_metadata(self):
        for k in (*s.SHAREALIKE_METADATA,'name','language','sourceUrl','licenseUrl','license','sourceSha256','sourceArchiveSha256','sourceNoticeSha256','sourceXmlSha256','sourceBytes','sourceArchiveBytes','sourceRowSha256','expectedVerses','blankVerses','translator','contributor','sourceRange','sourceRangeUrl','sourceRangeArchiveBytes','sourceRangeArchiveSha256','sourceRangeMember','sourceRangeMemberBytes','sourceRangeMemberSha256'):
            with self.subTest(key=k),self.assertRaises(ValueError):
                s.sharealike_metadata({**self.spec,k:'unreviewed'})
        with self.assertRaises(ValueError):
            s.sharealike_metadata({**self.spec,'id':'other-edition'})
    def test_exactRangeValidation(self):
        rows=[{'verse':v,'text':'test'} for v in range(1,24) if v!=6]
        rows[4]['verseEnd']=6
        s.validate_oromo_range_inventory({('MAT',2):rows})
        for change in ['missing','extra','range','duplicate','other']:
            bad=copy.deepcopy(rows)
            if change=='missing':bad.pop(4)
            elif change=='extra':bad.insert(5,{'verse':6,'text':'invented'})
            elif change=='range':bad[4]['verseEnd']=7
            elif change=='duplicate':bad.insert(5,copy.deepcopy(bad[4]))
            elif change=='other':bad[0]['verseEnd']=2
            with self.subTest(change=change),self.assertRaises(ValueError):
                s.validate_oromo_range_inventory({('MAT',2):bad})
    def test_range_rejected_for_other_editions(self):
        with self.assertRaises(ValueError):
            s._validate_vpl_omission({'id':'other-edition','sourceRange':self.spec['sourceRange']})
    def test_xml_and_usfx_markers(self):
        rows={('MAT',2):[{'verse':v,'text':'test',**({'verseEnd':6} if v==5 else {})} for v in range(1,24) if v!=6]}
        expected=s.oromo_markers(rows)
        self.assertIn(('MAT',2,'5-6'),expected)
        self.assertNotIn(('MAT',2,'6'),expected)
        xml='<root>'+''.join(f'<v b="{b}" c="{c}" v="{v}">test</v>' for b,c,v in expected)+'</root>'
        s.validate_oromo_xml(xml.encode(),rows)
        for bad in [xml.replace('v="5-6"','v="5"'),xml.replace('v="5-6"','v="5-7"'),xml.replace('v="1"','v="1-2"'),xml.replace('>test</v>','>changed</v>')]:
            with self.assertRaises(ValueError):s.validate_oromo_xml(bad.encode(),rows)

    def test_exact_vpl_range_record_parsed_once_and_other_changes_rejected(self):
        # A small deterministic fixture exercises the exact parser path;
        # production source/content hashes are independently allowlisted.
        content='combined source text'
        rows=[('MAT',1,1,'first')]+[('MAT',2,v,content if v==5 else f'row {v}') for v in range(1,24) if v!=6]
        raw=('\n'.join(f'{b} {c}:{v} {t}' for b,c,v,t in rows)+'\n').encode()
        row_hash=s.sha(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode())
        spec={**self.spec,'expectedVerses':len(rows),'sourceRowSha256':row_hash,
              'sourceRange':{**self.spec['sourceRange'],'textSha256':s.sha(content.encode())}}
        with patch.object(s,'_validate_vpl_omission',return_value=False):
            chapters=s.parse_vpl(raw,spec,canon=(('MAT',2),))
            self.assertEqual(chapters[('MAT',2)][4],{'verse':5,'text':content,'verseEnd':6})
            self.assertEqual(chapters[('MAT',2)][5]['verse'],7)
            for bad in [raw.replace(b'MAT 2:7',b'MAT 2:6'),raw.replace(b'MAT 2:5 ',b'MAT 2:5-6 '),
                        raw.replace(b'combined source text',b'changed'),raw.replace(b'MAT 2:23 row 23\n',b''),
                        raw.replace(b'MAT 1:1',b'MAT 1:2')]:
                with self.assertRaises(ValueError):s.parse_vpl(bad,spec,canon=(('MAT',2),))
    def test_usfx_exact_range_inventory(self):
        rows={('MAT',2):[{'verse':v,'text':'test',**({'verseEnd':6} if v==5 else {})} for v in range(1,24) if v!=6]}
        markers=s.oromo_markers(rows)
        xml='<usfx><book id="MAT">'+''.join(f'<v bcv="{b}.{c}.{v.split("-")[0]}" id="{v}"/>' for b,c,v in markers)+'</book></usfx>'
        with patch.object(s,'USFM_IDS',{'MAT':'MAT'}):
            s.validate_oromo_usfx(xml.encode(),rows)
            for bad in [xml.replace('id="5-6"','id="5"'),xml.replace('id="5-6"','id="5-7"'),xml.replace('id="1"','id="1-2"'),xml.replace('bcv="MAT.2.5"','bcv="MAT.2.6"')]:
                with self.assertRaises(ValueError):s.validate_oromo_usfx(bad.encode(),rows)

if __name__=='__main__':unittest.main()
