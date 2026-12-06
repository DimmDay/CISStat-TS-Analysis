"""Real Python builder -> compiled validator controls; not native VM proof."""
import copy
import io
import json
from pathlib import Path
import subprocess
import urllib.error

import pytest

from scripts.pgv1314cert import extra_client as E

ROOT = Path(__file__).resolve().parents[2]


def source_payload():
    from apps.api.passport_documents import build_passport_print_snapshot
    from apps.api.print_render_payload import build_render_payload
    record = {
        'schema_version': 'pgv.passport_history/1',
        'snapshot_ref': 'rs-'+'a'*32, 'stage': 'start',
        'content_status': 'present', 'content_gap_reason': None,
        'passport_schema_version': 'passport/1.2',
        'passport': {'basic_stats': {'n': 37, 'mean': 0},
                     'certificate_tail': {'marker': 'БЕРЁЗА'}},
    }
    snapshot = build_passport_print_snapshot(
        'RUN-LIMIT-CONTROL', [record], mode='single', profile_id='figure-landscape',
        render_requested_at='2026-12-06T12:00:00Z')
    content = {s['section_id']: {'record': s['record']}
               for s in snapshot['display']['sections']}
    # Native bootstrap crosses JSON: it cannot retain Python object aliases
    # between the snapshot record and the composed renderer section.
    return json.loads(json.dumps(build_render_payload(snapshot, content, request_id='pgv-limit-source')))


def compiled_validation(payload):
    code = """
const fs=require('node:fs');
const r=require('./apps/print-renderer/dist/apps/print-renderer/src/rendererCore');
const p=JSON.parse(fs.readFileSync(0,'utf8'));
const v=r.validateRenderPayload(p);
console.log(JSON.stringify({accepted:v.payload!==null,violations:v.violations}));
"""
    return json.loads(subprocess.check_output(
        ['node', '-e', code], input=json.dumps(payload, ensure_ascii=False),
        cwd=ROOT, text=True, encoding='utf-8', timeout=30))


def refusal(payload):
    code = 'export_too_large' if len(payload['sections']) == 21 else 'render_content_overflow'
    return urllib.error.HTTPError(
        'http://private/v1/render', 413, 'refused', {'X-Render-Retryable': 'false'},
        io.BytesIO(json.dumps({'error': {'code': code, 'retryable': False}}).encode()))


def test_run_sends_controls_accepted_by_actual_compiled_v2_validator(monkeypatch):
    from apps.api.png_renderer_client import PngRendererClient
    original = source_payload(); before = copy.deepcopy(original); seen = []
    assert original['schema_version'] == 'pgv.render_payload/2'
    assert compiled_validation(original)['violations'] == []

    def request(self, method, target, body, timeout, limit, cancel):
        payload = json.loads(body)
        validation = compiled_validation(payload)
        assert validation['violations'] == []
        assert validation['accepted'] is True
        seen.append(payload)
        raise refusal(payload)

    monkeypatch.setattr(PngRendererClient, '_unix_request', request)
    assert E.run({'payload': original, 'socket': '/private'})['passed'] is True
    assert original == before
    assert [len(p['sections']) for p in seen] == [21, 1]
    for payload in seen:
        frozen = payload['snapshot']['display']['sections']
        assert len(frozen) == len(payload['sections'])
        assert len({s['section_id'] for s in frozen}) == len(frozen)
        for meta, section in zip(frozen, payload['sections']):
            assert meta['section_id'] == section['section_id'] == section['spec']['section_id']
            assert meta['record'] == section['record']
        assert payload['schema_version'] == 'pgv.render_payload/2'
        assert payload['snapshot']['print']['layout_version'] == 'pgv.science_sheet/1'
        assert payload['options']['page_set'] is True
    assert len(seen[1]['sections'][0]['record']['passport']['cert_indivisible']['text']) > 100_000


def test_oversized_control_freezes_the_same_large_record_that_renderer_receives(monkeypatch):
    from apps.api.png_renderer_client import PngRendererClient
    def request(self, method, target, body, timeout, limit, cancel):
        payload = json.loads(body)
        if len(payload['sections']) == 1:
            record = payload['sections'][0]['record']
            assert record['passport']['cert_indivisible']['text']
            assert payload['snapshot']['display']['sections'][0]['record'] == record
        raise refusal(payload)
    monkeypatch.setattr(PngRendererClient, '_unix_request', request)
    assert E.run({'payload': source_payload(), 'socket': '/private'})['passed'] is True


@pytest.mark.parametrize('mutation', ['coverage', 'spec', 'wire'])
def test_actual_validator_still_rejects_inconsistent_control_input(mutation):
    payload = source_payload()
    if mutation == 'coverage': payload['snapshot']['display']['sections'] = []
    if mutation == 'spec': payload['sections'][0]['spec']['section_id'] = 'foreign-section'
    if mutation == 'wire': payload['schema_version'] = 'pgv.render_payload/1'
    assert compiled_validation(payload)['violations']
