"""Two deterministic real-renderer refusal controls, run in pinned API image."""
import copy
import json
import urllib.error

CURRENT_CASE='setup'

class AcceptanceFailure(ValueError):pass

def require(ok,message):
    if not ok:raise AcceptanceFailure(message)


def build_control_payload(original,name):
    """Build a new synthetic frozen input through the pinned product builders.

    Copying renderer sections alone breaks v2 snapshot/spec coverage. These
    are transport refusal controls, not persisted scientific snapshots/jobs.
    """
    from apps.api.passport_documents import build_passport_print_snapshot
    from apps.api.print_render_payload import build_render_payload
    require(name in ('page_cap','oversized_atom'),'Unknown page limit control')
    require(original['sections'][0]['kind']=='passport_record','P01 control input required')
    record=copy.deepcopy(original['sections'][0]['record'])
    if name=='page_cap':
        records=[copy.deepcopy(record) for _ in range(21)]
    else:
        record['passport']['cert_indivisible']={'text':'длинный неделимый абзац '*10000}
        records=[record]
    frozen=original['snapshot']
    snapshot=build_passport_print_snapshot(
        frozen['refs']['run_id'],records,mode='set' if name=='page_cap' else 'single',
        profile_id=frozen['print']['profile_id'],
        render_requested_at=frozen['times']['render_requested_at'])
    content={section['section_id']:{'record':section['record']}
             for section in snapshot['display']['sections']}
    payload=build_render_payload(snapshot,content,request_id='pgv1314-limit-'+name)
    payload['options']={'page_set':True,'timeout_s':60}
    return payload


def run(config):
    global CURRENT_CASE
    CURRENT_CASE='setup'
    from apps.api.png_renderer_client import PngRendererClient, MAX_PNG_BYTES
    original=config['payload']
    require(original['sections'][0]['kind']=='passport_record','P01 control input required')
    client=PngRendererClient(ipc_socket=config['socket'],base_url='',timeout_s=65)
    checks={}
    for name in ('page_cap','oversized_atom'):
        CURRENT_CASE=name
        p=build_control_payload(original,name)
        body=json.dumps(p,ensure_ascii=False,allow_nan=False).encode('utf-8')
        require(len(body)<8*1024*1024,'Control exceeded request cap instead of page cap')
        try:client._unix_request('POST','/v1/render',body,65,MAX_PNG_BYTES,None)
        except urllib.error.HTTPError as e:
            error=json.loads(e.read())['error']
            expected='export_too_large' if name=='page_cap' else 'render_content_overflow'
            require(e.code==413 and error['code']==expected and error['retryable'] is False and e.headers.get('X-Render-Retryable')=='false','Wrong native HTTP/error/retryability response')
            checks[name]={'passed':True,'code':error['code'],'retryable':error['retryable'],'http_status':e.code,'retryable_header':e.headers.get('X-Render-Retryable')}
        else:raise AcceptanceFailure('Page budget control incorrectly returned output')
    return {'passed':True,'checks':checks}
