"""Exercise the shared text publication path with a stateful in-memory GitHub API."""
import hashlib
import http.client
import pathlib
import ssl
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

import publish as p
import scripture_text as s


class TextTransportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work=pathlib.Path(self.temp.name)
        self.spec=s.load_spec('ita-riveduta1927-20191217')
        self.marker=f"Managed by tools/scripture_text.py; edition {self.spec['id']}; schema 1."
        self.releases={part:{'id':n,'tag_name':s.tag(self.spec,part),'body':self.marker,
                        'upload_url':f'https://uploads.github.com/repos/{p.REPO}/releases/{n}/assets{{?name,label}}',
                        'draft':True} for part,n in [('ot',101),('nt',102)]}
        self.remote={part:dict(r) for part,r in self.releases.items()}
        self.assets={part:[] for part in self.releases}
        self.posts=[];self.deletes=[];self.patches=[];self.refreshes=[];self.listings=[]
        self.results={part:[] for part in self.releases}
        for part,count in [('ot',2),('nt',1)]: self.generate(part,count)
        self.failure=None
        self.always=False
        self.next_id=5000

    def generate(self,part,count):
        folder=self.work/part;folder.mkdir(exist_ok=True)
        self.results[part]=[]
        for n in range(count):
            name=f'{part}-{n:04}.json';raw=f'{{"chapter":{n}}}'.encode();(folder/name).write_bytes(raw)
            self.results[part].append({'name':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})

    def good(self,part,name):
        rec=next(r for r in self.results[part] if r['name']==name)
        self.next_id+=1
        return {'id':self.next_id,'name':name,'size':rec['bytes'],'digest':'sha256:'+rec['sha256'],'state':'uploaded'}

    def commit(self,part,name):
        asset=self.good(part,name);self.assets[part].append(asset);return asset

    def part(self,url):
        return 'ot' if '/101' in url else 'nt'

    def pages(self,url):
        if url==p.BASE+'/releases':
            return [dict(r) for r in self.remote.values()]
        part=self.part(url);self.listings.append(part)
        return [dict(a) for a in self.assets[part]]

    def api(self,method,url,payload=None,ctype=None):
        if method=='GET':
            part=self.part(url);self.refreshes.append(part);return dict(self.remote[part])
        if method=='DELETE':
            ident=int(url.rsplit('/',1)[1]);self.deletes.append(ident)
            for assets in self.assets.values(): assets[:]=[a for a in assets if a['id']!=ident]
            return None
        if method=='PATCH':
            part=self.part(url);self.patches.append(part)
            self.assertTrue(self.remote[part]['draft'],'must not mutate a public release')
            self.remote[part]['draft']=False;return dict(self.remote[part])
        self.assertEqual(method,'POST');part=self.part(url);name=urllib.parse.parse_qs(urllib.parse.urlparse(url).query)['name'][0]
        self.assertTrue(self.remote[part]['draft'],'must not upload to public release')
        self.assertEqual(payload,(self.work/part/name).read_bytes());self.posts.append((part,name))
        if part=='ot' and self.failure:
            fail=self.failure
            if not self.always:self.failure=None
            fail(part,name)
        self.assertFalse(any(a['name']==name for a in self.assets[part]),'must reconcile before repost')
        return self.commit(part,name)

    def run_publish(self):
        with patch.dict('os.environ',{'GITHUB_REPOSITORY':p.REPO,'GITHUB_REF':'refs/heads/main'}), \
             patch.object(s,'draft',side_effect=lambda spec,part,*args:dict(self.releases[part])), \
             patch.object(p,'api',side_effect=self.api),patch.object(p,'pages',side_effect=self.pages),patch('time.sleep'):
            s.publish(self.spec,self.work,self.results)

    def interrupt(self,action=lambda part,name:None,error=None):
        def fail(part,name):
            action(part,name)
            raise error if error is not None else http.client.RemoteDisconnected('lost response')
        self.failure=fail

    def test_partial_930_asset_draft_committed_post_is_not_resent(self):
        self.generate('ot',930)
        for rec in self.results['ot'][:775]:self.commit('ot',rec['name'])
        self.interrupt(self.commit)
        self.run_publish()
        self.assertEqual(len([v for v in self.posts if v[0]=='ot']),155)
        self.assertEqual(self.posts.count(('ot','ot-0775.json')),1)
        self.assertEqual(len(self.assets['ot']),930);self.assertEqual(self.deletes,[])
        self.assertEqual(self.patches,['ot','nt']);self.assertGreaterEqual(self.listings.count('ot'),3)

    def test_absent_post_retries_after_identity_and_inventory_refresh(self):
        self.interrupt(error=urllib.error.URLError(ConnectionResetError('reset')))
        self.run_publish();self.assertEqual(self.posts.count(('ot','ot-0000.json')),2)
        self.assertEqual(self.deletes,[]);self.assertGreaterEqual(self.refreshes.count('ot'),2)

    def test_exact_zero_byte_starter_removed_only_after_reconciliation(self):
        def starter(part,name): self.assets[part].append({'id':5,'name':name,'state':'starter','size':0})
        self.interrupt(starter);self.run_publish();self.assertEqual(self.deletes,[5]);self.assertEqual(self.posts.count(('ot','ot-0000.json')),2)

    def test_conflicting_uploaded_asset_refused(self):
        def conflict(part,name): self.commit(part,name)['digest']='sha256:'+'0'*64
        self.interrupt(conflict)
        with self.assertRaisesRegex(ValueError,'preexisting asset differs'):self.run_publish()
        self.assertEqual(len(self.posts),1);self.assertEqual(self.deletes,[]);self.assertEqual(self.patches,[])

    def test_starter_without_proven_zero_size_refused(self):
        def conflict(part,name): self.assets[part].append({'id':5,'name':name,'state':'starter'})
        self.interrupt(conflict)
        with self.assertRaises(ValueError):self.run_publish()
        self.assertEqual(self.deletes,[]);self.assertEqual(self.patches,[])

    def test_unexpected_or_ambiguous_starter_identity_refused(self):
        def conflict(part,name): self.assets[part].append({'id':"other/resource",'name':name,'state':'starter','size':0})
        self.interrupt(conflict)
        with self.assertRaisesRegex(ValueError,'unverified starter identity'):self.run_publish()
        self.assertEqual(self.deletes,[]);self.assertEqual(self.patches,[])

    def test_unrelated_asset_refused_without_mutation(self):
        self.assets['ot'].append({'id':4,'name':'unrelated.json','state':'starter','size':0})
        with self.assertRaisesRegex(ValueError,'unexpected pre-existing release assets'):self.run_publish()
        self.assertEqual(self.posts,[]);self.assertEqual(self.deletes,[]);self.assertEqual(self.patches,[])

    def test_later_conflicting_asset_refused_before_any_upload(self):
        self.commit('ot',self.results['ot'][1]['name'])['size']+=1
        with self.assertRaisesRegex(ValueError,'preexisting asset differs'):self.run_publish()
        self.assertEqual(self.posts,[]);self.assertEqual(self.deletes,[])

    def test_local_asset_must_be_verified_before_starter_cleanup(self):
        name=self.results['ot'][0]['name'];self.assets['ot'].append({'id':5,'name':name,'state':'starter','size':0})
        (self.work/'ot'/name).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'local file changed'):self.run_publish()
        self.assertEqual(self.posts,[]);self.assertEqual(self.deletes,[])

    def test_nontransport_validation_error_fails_without_retry(self):
        self.interrupt(error=ValueError('bad payload'))
        with self.assertRaisesRegex(ValueError,'bad payload'):self.run_publish()
        self.assertEqual(len(self.posts),1);self.assertEqual(self.patches,[])

    def test_public_release_cannot_receive_missing_or_starter_asset(self):
        def public(part,name):
            self.remote[part]['draft']=False;self.assets[part].append({'id':5,'name':name,'state':'starter','size':0})
        self.interrupt(public)
        with self.assertRaisesRegex(ValueError,'published release does not match'):self.run_publish()
        self.assertEqual(len(self.posts),1);self.assertEqual(self.deletes,[]);self.assertEqual(self.patches,[])

    def test_public_exact_release_verified_without_mutation(self):
        self.generate('ot',1)
        def public(part,name):self.commit(part,name);self.remote[part]['draft']=False
        self.interrupt(public);self.run_publish()
        self.assertEqual(self.posts.count(('ot','ot-0000.json')),1);self.assertEqual(self.deletes,[]);self.assertEqual(self.patches,['nt'])

    def test_changed_release_identity_fails_closed(self):
        def replaced(part,name):self.remote[part]['body']='unrelated'
        self.interrupt(replaced)
        with self.assertRaisesRegex(ValueError,'release identity changed'):self.run_publish()
        self.assertEqual(len(self.posts),1);self.assertEqual(self.deletes,[]);self.assertEqual(self.patches,[])

    def test_duplicate_or_unexpected_existing_asset_refused(self):
        rec=self.results['ot'][0];self.commit('ot',rec['name']);self.commit('ot',rec['name'])
        with self.assertRaises(ValueError):self.run_publish()
        self.assertEqual(self.posts,[]);self.assertEqual(self.deletes,[])

    def test_nontransport_http_conflict_and_tls_failure_are_not_retried(self):
        for err in (urllib.error.HTTPError('https://example.invalid',422,'conflict',{},None),urllib.error.URLError(ssl.SSLCertVerificationError('certificate'))):
            with self.subTest(err=type(err).__name__):
                self.posts.clear();self.interrupt(error=err)
                with self.assertRaises(type(err)):self.run_publish()
                self.assertEqual(len(self.posts),1);self.assertEqual(self.patches,[])

    def test_repeated_transport_failure_bounded(self):
        self.always=True;self.interrupt()
        with self.assertRaises(http.client.RemoteDisconnected):self.run_publish()
        self.assertEqual(len(self.posts),4);self.assertEqual(self.deletes,[]);self.assertEqual(self.patches,[])

if __name__=='__main__':unittest.main()
