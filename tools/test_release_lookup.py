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
        unstable=[[self.rel(1),self.rel(2)],[self.rel(2)]]
        with patch.object(p,"api",side_effect=unstable*4) as request, patch.object(p.time,"sleep") as sleep:
            with self.assertRaisesRegex(ValueError,"unstable release inventory"):
                p.pages(self.url)
        self.assertEqual(request.call_count,8)
        self.assertEqual(sleep.call_count,3)
        self.assertTrue(all(call.args[0]=="GET" for call in request.call_args_list))

    def test_unstable_scan_restarts_completely_and_keeps_managed_draft(self):
        draft=self.rel(3,self.tag)
        unstable=[[self.rel(1),self.rel(2)],[self.rel(2)]]
        stable=[[draft,self.rel(1)],[self.rel(2)]]
        rows=unstable+stable
        with patch.object(p,"api",side_effect=rows) as request, patch.object(p.time,"sleep"):
            self.assertEqual(s.draft(self.spec,"ot",None,p.pages,p.BASE),draft)
        self.assertEqual([urllib.parse.parse_qs(urllib.parse.urlsplit(call.args[1]).query)["page"][0]
                          for call in request.call_args_list],["1","2","1","2"])
        self.assertTrue(all(call.args[0]=="GET" for call in request.call_args_list))

    def test_publish_preflights_both_parts_in_one_inventory_and_reuses_ot(self):
        ot=self.rel(505237196,self.tag)
        nt=self.rel(505237197,s.tag(self.spec,"nt"))
        def api(method,url,payload=None):
            if method=="POST":
                self.assertEqual(url,self.url)
                self.assertEqual(payload["tag_name"],nt["tag_name"])
                self.assertTrue(payload["draft"])
                return nt
            self.assertEqual(method,"PATCH")
            self.assertIn(url,[self.url+f"/{ot['id']}",self.url+f"/{nt['id']}"])
            return {**(ot if url.endswith(str(ot["id"])) else nt),"draft":False}
        with patch.dict("os.environ",{"GITHUB_REPOSITORY":p.REPO,"GITHUB_REF":"refs/heads/main",
                                     "GITHUB_SHA":"unit-test"}), \
             patch.object(p,"api",side_effect=api) as request, \
             patch.object(p,"pages",side_effect=[[self.rel(20),ot]]) as listing, \
             patch.object(p,"upload_reconciled",side_effect=lambda section,release,*a,**k:release) as upload, \
             patch.object(p,"refresh_managed_release",side_effect=lambda release,*a:release):
            s.publish(self.spec,None,{"ot":[],"nt":[]})
        self.assertEqual(listing.call_count,1)
        self.assertEqual([call.args[1]["id"] for call in upload.call_args_list],[ot["id"],nt["id"]])
        self.assertEqual([call.args[0] for call in request.call_args_list],["POST","PATCH","PATCH"])

    def test_duplicate_nt_rejected_before_any_draft_creation(self):
        nt=s.tag(self.spec,"nt")
        with patch.dict("os.environ",{"GITHUB_REPOSITORY":p.REPO,"GITHUB_REF":"refs/heads/main",
                                     "GITHUB_SHA":"unit-test"}), \
             patch.object(p,"pages",return_value=[self.rel(1,nt),self.rel(2,nt)]), \
             patch.object(p,"api") as request:
            with self.assertRaisesRegex(ValueError,"duplicate release tag"):
                s.publish(self.spec,None,{"ot":[],"nt":[]})
        request.assert_not_called()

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
