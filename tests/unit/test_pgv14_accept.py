"""Every-page review and transport controls; no browser/VM success claim."""
import copy,io,json,tempfile,unittest,urllib.error,zipfile
from pathlib import Path
from unittest.mock import patch
from scripts.pgv13accept import oracles as O
from scripts.pgv14.pages import review_template


class ScienceGapTests(unittest.TestCase):
    def payload(self, case_id):
        status = 'missing_artifact' if case_id == 'p01-missing' else 'corrupt'
        reason = ('missing_snapshot_record' if status == 'missing_artifact' else
                  'content_key_mismatch: Байты объекта расходятся с content-key -- чтение '
                  'отклонено (T8, целостность)')
        return {'snapshot': {'print': {'layout_version': 'pgv.science_sheet/1'}},
                'sections': [
                    {'kind': 'passport_record', 'record': {'content_status': 'present', 'passport': {'basic_stats': {'n': 37}}}},
                    {'kind': 'passport_record', 'record': {'content_status': status,
                     'content_gap_reason': reason, 'passport': None}}]}

    def test_science_gap_has_visible_explanation_and_exact_machine_reason_in_metadata(self):
        from scripts.pgv14.client import CASES, GROUPS, expected_case
        from scripts.pgv14.pages import validate_gap_content
        for case in (c for c in CASES if c['id'] in ('p01-missing', 'p01-corrupt')):
            with self.subTest(case=case['id']):
                text, numbers, counts = expected_case(case)
                self.assertIn('Содержимое сохранённого паспорта недоступно', text)
                self.assertIn('Значения не подменены текущими данными', text)
                self.assertTrue(set(GROUPS) <= set(text))
                self.assertEqual(numbers, ['37'])
                self.assertEqual(counts, {'БЕРЁЗА': 1})
                validate_gap_content(case, self.payload(case['id']))

    def test_science_gap_rejects_wrong_missing_fabricated_or_unbound_reason(self):
        from scripts.pgv14.pages import validate_gap_content
        for case_id in ('p01-missing', 'p01-corrupt'):
            for mutation in ('status', 'reason', 'no_reason', 'fabricated', 'removed', 'extra', 'layout', 'kind'):
                payload = self.payload(case_id)
                record = payload['sections'][1]['record']
                if mutation == 'status': record['content_status'] = 'present'
                if mutation == 'reason': record['content_gap_reason'] = 'unrelated_failure'
                if mutation == 'no_reason': record.pop('content_gap_reason')
                if mutation == 'fabricated': record['passport'] = {'basic_stats': {'n': 0}}
                if mutation == 'removed': payload['sections'].pop()
                if mutation == 'extra': payload['sections'].append(copy.deepcopy(payload['sections'][1]))
                if mutation == 'layout': payload['snapshot']['print']['layout_version'] = 'legacy'
                if mutation == 'kind': payload['sections'][1]['kind'] = 'passport_comparison'
                with self.subTest(case=case_id, mutation=mutation), self.assertRaises(ValueError):
                    validate_gap_content({'id': case_id}, payload)

    def test_gap_metadata_is_checked_during_unpack_and_saved_case_revalidation(self):
        from scripts.pgv14 import pages
        import base64
        for case_id in ('p01-missing', 'p01-corrupt'):
            payload = self.payload(case_id)
            metadata = json.dumps({'source_payload': payload}).encode()
            case = {'id': case_id, 'delivery_format': 'zip',
                    'metadata_base64': base64.b64encode(metadata).decode()}
            with patch.object(pages, 'validate_gap_content', side_effect=ValueError('gap sentinel')) as check:
                with self.assertRaisesRegex(ValueError, 'gap sentinel'):
                    pages.unpack(case, b'not used before semantic check', payload)
                check.assert_called_once_with(case, payload)

    def test_saved_gap_reason_is_rechecked_even_if_payload_and_metadata_hashes_are_rebound(self):
        from scripts.pgv14 import pages
        from scripts.pgv14.test_page_sets import package
        from tests.unit.test_pgv13_accept import tsv
        import base64
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);payload=self.payload('p01-missing')
            payload['request_id']='pgv:gap-recheck'
            payload['snapshot']['print']['profile_id']='a4-portrait'
            for i,section in enumerate(payload['sections']):section['record']['snapshot_ref']='rs-unit-'+str(i)
            def bind(manifest,members):
                for i,page in enumerate(manifest['pages']):
                    page.update(section_index=i,source_refs=['rs-unit-'+str(i)],unit_ids=[f'{i}:0'])
                meta=json.loads(members['metadata.json']);meta['pages']=copy.deepcopy(manifest['pages'])
                members['metadata.json']=json.dumps(meta).encode()
                manifest['metadata'].update(size_bytes=len(members['metadata.json']),sha256=O.sha(members['metadata.json']))
            from scripts.pgv14 import test_page_sets as P
            from PIL import Image,ImageDraw
            def png(width,height):
                image=Image.new('RGB',(width,height),'white')
                ImageDraw.Draw(image).rectangle((100,100,900,180),fill='black')
                out=io.BytesIO();image.save(out,format='PNG',dpi=(300,300));return out.getvalue()
            with patch.object(P,'png',png):raw=package(payload,2,mutate=bind)
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:metadata=archive.read('metadata.json')
            case={'id':'p01-missing','profile':'a4-portrait','delivery_format':'zip',
                  'download_base64':base64.b64encode(raw).decode(),'payload':payload,
                  'metadata_base64':base64.b64encode(metadata).decode(),
                  'expected_text':['Паспорт'],'expected_numbers':['37']}
            # Controlled OCR only; real PNG/package validation stays enabled.
            with patch.object(O,'capture',return_value=tsv(['Паспорт','Источник','Стр','1','2','37'])):
                pages.process_case(case,root,'tesseract')
                pages.validate_saved_case(case,root)
                payload['sections'][1]['record']['content_gap_reason']='wrong_reason'
                meta=json.loads(metadata);meta['source_payload']=payload
                for suffix,value,key in [('.payload.json',payload,'payload_sha256'),('.metadata.json',meta,'metadata_sha256')]:
                    data=json.dumps(value).encode();(root/(case['id']+suffix)).write_bytes(data);case[key]=O.sha(data)
                with self.assertRaisesRegex(ValueError,'status/reason'):
                    pages.validate_saved_case(case,root)

def page_native_double():
    # Controlled host orchestration fixture; real AuthSession/PG is test_native.py.
    import base64,zipfile
    from unittest.mock import patch
    from tests.unit.test_pgv13_accept import native_double
    from scripts.pgv14 import test_page_sets as P
    from PIL import Image,ImageDraw
    def png(w,h):
        image=Image.new('RGB',(w,h),'white');ImageDraw.Draw(image).rectangle((100,100,900,180),fill='black')
        out=io.BytesIO();image.save(out,format='PNG',dpi=(300,300));return out.getvalue()
    report=native_double()
    for case in report['cases']:
        payload={'request_id':'pgv:'+case['id'],'snapshot':{'print':{'profile_id':case['profile']}},'sections':[{'kind':'passport_record','record':{'snapshot_ref':'rs-unit'}}]}
        if case['id'] in ('p01-missing','p01-corrupt'):
            gap=ScienceGapTests().payload(case['id'])
            payload['snapshot']['print'].update(gap['snapshot']['print'])
            payload['sections']=gap['sections']
            for index,section in enumerate(payload['sections']):section['record']['snapshot_ref']='rs-unit-'+str(index)
        def gap_pages(manifest,members):
            if case['id'] not in ('p01-missing','p01-corrupt'):return
            for i,page in enumerate(manifest['pages']):
                page.update(section_index=i,source_refs=[payload['sections'][i]['record']['snapshot_ref']],unit_ids=[f'{i}:0'])
            meta=json.loads(members['metadata.json']);meta['pages']=copy.deepcopy(manifest['pages'])
            members['metadata.json']=json.dumps(meta,ensure_ascii=False).encode()
            manifest['metadata'].update(size_bytes=len(members['metadata.json']),sha256=O.sha(members['metadata.json']))
        with patch.object(P,'png',png):raw=P.package(payload,2,mutate=gap_pages)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:metadata=z.read('metadata.json')
        case.pop('png_base64');case.update(payload=payload,delivery_format='zip',download_base64=base64.b64encode(raw).decode(),metadata_base64=base64.b64encode(metadata).decode())
    return report


class EveryPageTests(unittest.TestCase):
    def test_all_eleven_page_sets_run_and_finalize_with_exact_page_review(self):
        from tests.unit.test_pgv13_accept import RunnerTests
        runner=RunnerTests();runner.setUp()
        result=runner.run_pipeline(page_sets=True,finalize=True)
        self.assertEqual(len(result['cases']),11)
        self.assertTrue(all(len(c['pages'])==2 for c in result['cases']))

    def test_review_requires_all_pages_and_hashes_including_last_page(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);pages=[]
            for i in range(3):
                p=root/f'page-{i+1:03}.png';p.write_bytes(b'controlled review bytes'+bytes([i]))
                pages.append({'png':p.name,'png_sha256':O.sha(p.read_bytes())})
            report={'schema_version':'pgv13.documents/2','automated_passed':True,'cases':[{'id':'case','pages':pages}]}
            path=root/'report.json';path.write_text(json.dumps(report), encoding='utf-8')
            review=review_template(report);review.update(report_sha256=O.sha(path.read_bytes()),reviewer='unit operator',reviewed_at='2026-11-23T12:00:00+03:00')
            for flags in review['cases']['case']['pages'].values():flags.update(dict.fromkeys(O.REVIEW_CHECKS,True))
            self.assertTrue(O.validate_review(path,review)['p01_p02_accepted'])
            for mutation in ('missing','pending','extra'):
                bad=copy.deepcopy(review);flags=bad['cases']['case']['pages']
                if mutation=='missing':flags.pop('page-003.png')
                if mutation=='pending':flags['page-003.png']['no_clipping']=False
                if mutation=='extra':flags['extra.png']=dict.fromkeys(O.REVIEW_CHECKS,True)
                with self.subTest(mutation=mutation),self.assertRaises(ValueError):O.validate_review(path,bad)
            (root/'page-003.png').write_bytes(b'changed last page')
            with self.assertRaisesRegex(ValueError,'changed'):O.validate_review(path,review)

    def test_renderer_limit_codes_remain_terminal_after_transport(self):
        from apps.api.png_renderer_client import PngRendererClient,RendererPageSetRefused
        from apps.api.document_render_worker import DocumentRenderWorker,TRANSIENT_ERROR_CODES
        for code in ('export_too_large','render_content_overflow'):
            error=urllib.error.HTTPError('http://127.0.0.1/v1/render',413,'refused',{},io.BytesIO(json.dumps({'error':{'code':code,'retryable':False}}).encode()))
            with patch('urllib.request.urlopen',side_effect=error),self.assertRaises(RendererPageSetRefused) as caught:
                PngRendererClient(base_url='http://127.0.0.1:8000',ipc_socket='').render_page({'options':{'page_set':True}})
            self.assertEqual(DocumentRenderWorker()._error_code(caught.exception),code)
            self.assertNotIn(code,TRANSIENT_ERROR_CODES)

    def test_new_vm_runner_cannot_use_legacy_single_page_mode(self):
        from scripts.pgv13accept import verify_vm
        with patch.object(verify_vm,'run',return_value=0) as run:
            self.assertEqual(verify_vm.main(['run','--bundle','x','--renderer-project','candidate','--postgres-image','sha256:'+'a'*64,'--out','out'],page_sets=True),0)
            self.assertTrue(run.call_args.kwargs['page_sets'])
