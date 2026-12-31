"""Release lookup is complete, bounded and safe across interrupted GETs."""
import http.client
import json
import urllib.error
import urllib.parse
import unittest
from unittest.mock import patch, MagicMock

import publish as p
import scripture_text as s


class ReleaseLookupTests(unittest.TestCase):
    def setUp(self):
        self.spec=s.load_spec("vie-cadman1923-1925-20251212")
        self.tag=s.tag(self.spec,"ot")
        self.marker=f"Managed by tools/scripture_text.py; edition {self.spec['id']}; schema 1."
        self.url=p.BASE+"/releases"

    def rel(self,n,tag=None,body=None,draft=True):
        return {"id":n,"tag_name":tag or f"other-{n}","body":self.marker if body is None else body,
                "draft":draft,"assets":[{"id":n*1000+i} for i in range(930)]}

    def response(self,rows):
        response=MagicMock()
        response.__enter__.return_value.read.return_value=json.dumps(rows).encode()
        return response

    def test_bounded_release_pages_retry_truncated_get_and_find_late_draft(self):
        draft=self.rel(3,self.tag)
        calls=[]
        failed=False
        def server(req,timeout):
            nonlocal failed
            self.assertEqual(req.get_method(),"GET")
            self.assertEqual(urllib.parse.urlsplit(req.full_url).path,
                             urllib.parse.urlsplit(self.url).path)
            q=urllib.parse.parse_qs(urllib.parse.urlsplit(req.full_url).query)
            size=int(q["per_page"][0]); page=int(q["page"][0]);calls.append((size,page))
            # The old 100-release response is truncated before a usable JSON page.
            if size>2:
                raise http.client.IncompleteRead(b'[{"tag_name":',1000000)
            if page==2 and not failed:
                failed=True
                response=MagicMock()
                response.__enter__.return_value.read.side_effect=http.client.IncompleteRead(b'[{',5000)
                return response
            all_rows=[self.rel(1),self.rel(2),draft]
            return self.response(all_rows[(page-1)*size:page*size])
        with patch.dict("os.environ",{"GH_TOKEN":"unit-test"}), \
             patch.object(p.urllib.request,"urlopen",side_effect=server), patch.object(p.time,"sleep"):
            self.assertEqual(s.draft(self.spec,"ot",None,p.pages,p.BASE),draft)
        self.assertEqual(calls,[(2,1),(2,2),(2,2)])

    def test_duplicate_tag_on_separate_pages_refused_before_post(self):
        rows=[self.rel(1,self.tag),self.rel(2),self.rel(3,self.tag,draft=False)]
        def api(method,url,*args):
            self.assertEqual(method,"GET")
            q=urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
            size,page=int(q["per_page"][0]),int(q["page"][0])
            self.assertEqual(size,2)
            return rows[(page-1)*size:page*size]
        with patch.object(p,"api",side_effect=api):
            with self.assertRaisesRegex(ValueError,"duplicate release tag"):
                s.draft(self.spec,"ot",None,p.pages,p.BASE)

    def test_repeated_release_id_rejects_unstable_inventory(self):
        with patch.object(p,"api",side_effect=[[self.rel(1),self.rel(2)],[self.rel(2)]]):
            with self.assertRaisesRegex(ValueError,"unstable release inventory"):
                p.pages(self.url)

    def test_incomplete_release_lookup_is_not_absence(self):
        error=http.client.IncompleteRead(b'[',20)
        with patch.dict("os.environ",{"GH_TOKEN":"unit-test"}), \
             patch.object(p.urllib.request,"urlopen",side_effect=error) as request, patch.object(p.time,"sleep"):
            with self.assertRaises(http.client.IncompleteRead):
                s.draft(self.spec,"ot",None,p.pages,p.BASE)
        self.assertEqual(request.call_count,4)
        self.assertTrue(all(call.args[0].get_method()=="GET" for call in request.call_args_list))

    def test_release_creation_ambiguous_post_not_retried(self):
        for error in (http.client.IncompleteRead(b'{',20), urllib.error.HTTPError(self.url,503,"unavailable",{},None)):
            with self.subTest(error=type(error).__name__), patch.dict("os.environ",{"GH_TOKEN":"unit-test"}), \
                 patch.object(p.urllib.request,"urlopen",side_effect=error) as request, patch.object(p.time,"sleep"):
                with self.assertRaises(type(error)):
                    p.api("POST",self.url,{"tag_name":self.tag})
                self.assertEqual(request.call_count,1)

    def test_asset_page_size_unchanged(self):
        records=[{"name":str(n)} for n in range(101)]
        url=self.url+"/1/assets"
        def api(method,url,*args):
            self.assertEqual(method,"GET")
            q=urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
            size,page=int(q["per_page"][0]),int(q["page"][0])
            self.assertEqual(size,100)
            return records[(page-1)*size:page*size]
        with patch.object(p,"api",side_effect=api):
            self.assertEqual(p.pages(url),records)


if __name__=="__main__":
    unittest.main()
