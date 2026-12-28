-- PA-07: explicit durable workspace and non-destructive research deletion.
CREATE TABLE IF NOT EXISTS research_run_workspaces (
 run_id TEXT PRIMARY KEY REFERENCES research_runs(run_id) ON DELETE RESTRICT,
 payload JSONB,
 saved_at TIMESTAMPTZ,
 deleted_at TIMESTAMPTZ,
 deleted_by TEXT,
 CHECK ((deleted_at IS NULL AND payload IS NOT NULL AND saved_at IS NOT NULL)
     OR (deleted_at IS NOT NULL AND payload IS NULL AND deleted_by IS NOT NULL))
);
CREATE OR REPLACE FUNCTION research_workspace_no_resurrection() RETURNS trigger
LANGUAGE plpgsql AS $$ BEGIN
 IF EXISTS (SELECT 1 FROM research_run_workspaces WHERE run_id=NEW.run_id AND deleted_at IS NOT NULL) THEN
  RAISE EXCEPTION 'research deleted' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS research_workspace_no_resurrection ON research_runs;
CREATE TRIGGER research_workspace_no_resurrection BEFORE INSERT OR UPDATE ON research_runs
 FOR EACH ROW EXECUTE FUNCTION research_workspace_no_resurrection();
CREATE OR REPLACE FUNCTION research_workspace_tombstone_guard() RETURNS trigger
LANGUAGE plpgsql AS $$ BEGIN
 IF OLD.deleted_at IS NOT NULL THEN
  RAISE EXCEPTION 'immutable research deletion receipt' USING ERRCODE='23514';
 END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF;
 RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS research_workspace_tombstone_guard ON research_run_workspaces;
CREATE TRIGGER research_workspace_tombstone_guard BEFORE UPDATE OR DELETE ON research_run_workspaces
 FOR EACH ROW EXECUTE FUNCTION research_workspace_tombstone_guard();
