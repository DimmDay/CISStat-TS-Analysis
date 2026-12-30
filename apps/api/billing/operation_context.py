"""Bounded, account-bound metadata; never read scientific payloads or raw descriptors."""
from functools import lru_cache
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
STAGES={'upload':'Загрузка','validation':'Проверка данных','preprocessing':'Подготовка данных','eda':'Анализ данных','modeling':'Моделирование','forecasting':'Прогнозирование','navigator':'Навигатор','tasks':'Задачи'}


def present(c,table):
    return bool(c.execute('SELECT to_regclass(%s) AS relation',(table,)).fetchone()['relation'])


@lru_cache(maxsize=1)
def visual_sites():
    return {s['view_id']:s for s in json.loads((ROOT/'config/visual_registry.json').read_text(encoding='utf-8'))['sites']}


@lru_cache(maxsize=1)
def model_names():
    import yaml
    return {m['id']:m['name'] for m in yaml.safe_load((ROOT/'config/models/ts_models_catalog.yaml').read_text(encoding='utf-8'))['models']}


def text(value,limit=256):
    return value[:limit] if isinstance(value,str) else None


def context(c,job):
    descriptor=job['descriptor'] if isinstance(job['descriptor'],dict) else {}
    op={'title':{'render':'Формирование документа','modeling':'Расчёт модели','delivery':'Служебная доставка событий и аудита'}.get(job['kind'],'Операция'),
        'format':None,'model_id':None,'view_id':None,'stage':None,'profile':None,'document_version':None}
    if job['kind']=='modeling':
        model=text(descriptor.get('model_id'),128);op['model_id']=model;op['stage']='Моделирование'
        op['title']=('Подбор параметров' if descriptor.get('family')=='tuning_jobs' else 'Расчёт модели')+((' · '+model_names().get(model,model)) if model else '')
    elif job['kind']=='render':
        fmt=text(descriptor.get('format'),16)
        op['format']=fmt if fmt in ('png','svg','pdf','pdfa','docx','xlsx','csv','html','md','json','jsonl','parquet','zip') else None
        if op['format']:op['title']+=' '+op['format'].upper()
    research=None;deleted=False
    if present(c,'research_runs'):
        row=c.execute('SELECT run_id,dataset_name,target_column,status,created_at FROM research_runs WHERE run_id=%s AND owner_account_id=%s AND tenant_id=%s',(job['run_id'],job['account_id'],str(job['tenant_id']))).fetchone()
        if row:
            research={k:v.isoformat() if hasattr(v,'isoformat') else text(v,512) for k,v in row.items()}
            if present(c,'research_run_workspaces'):
                deleted=bool(c.execute('SELECT 1 FROM research_run_workspaces WHERE run_id=%s AND deleted_at IS NOT NULL',(job['run_id'],)).fetchone())
            research['deleted']=deleted
    # Cross-account or orphan rows never borrow a dataset/title from another run.
    if research and job['kind']=='render' and present(c,'document_jobs'):
        d=c.execute('SELECT basis_artifact_id,print_revision_id FROM document_jobs WHERE job_id=%s AND run_id=%s',(job['external_id'],job['run_id'])).fetchone()
        if d:
            if d['print_revision_id'] and present(c,'document_print_revisions'):
                rev=c.execute('SELECT print_kind,profile_id,version_no FROM document_print_revisions WHERE print_revision_id=%s AND run_id=%s',(d['print_revision_id'],job['run_id'])).fetchone()
                if rev:
                    op['profile']=text(rev['profile_id'],128);op['document_version']=rev['version_no']
            if d['basis_artifact_id'] and present(c,'research_artifacts'):
                artifact=c.execute('SELECT producer_key FROM research_artifacts WHERE artifact_id=%s AND run_id=%s',(d['basis_artifact_id'],job['run_id'])).fetchone()
                if artifact:
                    parts=artifact['producer_key'].split(':')
                    if parts[0] in ('pgv.print_snapshot','pgv.visual_result') and len(parts)>1:
                        view=parts[2] if parts[1]=='v2' and len(parts)>2 else parts[1]
                        site=visual_sites().get(view)
                        if site:
                            op['view_id']=view;op['stage']=STAGES.get(site['module_id'],site['module_id'])
                            op['title']+=' · '+site.get('notes',view)[:256]
    return {'operation':op,'research':research,'context_available':research is not None,
            'blocks_research_deletion':bool(research and not deleted and job['kind']!='delivery' and job['state'] in ('queued','running','uncertain'))}
