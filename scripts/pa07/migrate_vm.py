"""Apply only additive workspace DDL using the captured/new image configuration.

Operator runs this after drain + stop, before regular apply. No secret output.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',required=True,type=Path)
    args = parser.parse_args()
    from scripts.pgv13release.release import bundle_load, load_baseline, compose, command
    bundle, manifest = bundle_load(args.bundle)
    old = load_baseline(bundle)
    code = """import json
from pathlib import Path
from apps.api.authentication.storage import PostgresAccessStore
with PostgresAccessStore.from_env().transaction() as tx:
 c=tx.connection
 c.execute(Path('apps/api/migrations/0041_research_workspaces.sql').read_text(encoding='utf-8'),prepare=False)
 c.execute('SELECT run_id,payload,saved_at,deleted_at,deleted_by FROM research_run_workspaces LIMIT 0')
print(json.dumps({'workspace_schema_ready':True,'contract':'research.workspace/1'}))
"""
    configuration = compose(old['stack_project'],old['stack_files']+[str(bundle/'stack.json')])
    # The normal release config pins the exact immutable new API image and
    # preserves the captured environment/UDS topology. Do not query container Env.
    raw = command(configuration+['run','--rm','--no-deps','--pull','never','-T','--entrypoint','python','api','-c',code])
    result = json.loads(raw)
    if result.get('workspace_schema_ready') is not True: raise ValueError('Workspace migration incomplete')
    print(json.dumps(result))
    return 0

if __name__ == '__main__': raise SystemExit(main())
