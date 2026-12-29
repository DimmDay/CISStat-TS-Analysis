-- Administrative removal is separate from signed proof of execution stopping.
-- Worker rows, reservations, usage postings and signed evidence remain intact.
CREATE TABLE auth_worker_operation_deletions (
 worker_id uuid PRIMARY KEY REFERENCES auth_worker_jobs(worker_id) ON DELETE RESTRICT,
 account_id uuid NOT NULL REFERENCES auth_accounts(account_id) ON DELETE RESTRICT,
 command_id uuid NOT NULL UNIQUE REFERENCES auth_resource_commands(command_id) ON DELETE RESTRICT,
 deleted_by uuid NOT NULL REFERENCES auth_identities(subject_id) ON DELETE RESTRICT,
 deleted_at timestamptz NOT NULL,
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 256 AND reason ~ '[^[:space:]]'),
 prior_state text NOT NULL CHECK(prior_state IN ('queued','running','uncertain')),
 fence_before bigint NOT NULL CHECK(fence_before>0),
 fence_after bigint NOT NULL CHECK(fence_after=fence_before+1),
 hold_retained boolean NOT NULL,
 retained_micro_cu bigint NOT NULL CHECK(retained_micro_cu>=0)
);
CREATE INDEX admin_worker_deletions_account ON auth_worker_operation_deletions(account_id,deleted_at,worker_id);
CREATE FUNCTION auth_worker_operation_deletion_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE job auth_worker_jobs%ROWTYPE;
BEGIN
 IF TG_OP<>'INSERT' THEN
  RAISE EXCEPTION 'immutable administrative worker deletion' USING ERRCODE='23514';
 END IF;
 SELECT * INTO job FROM auth_worker_jobs WHERE worker_id=NEW.worker_id FOR SHARE;
 IF job.account_id IS DISTINCT FROM NEW.account_id OR job.kind NOT IN ('modeling','render')
    OR job.fence<>NEW.fence_after
    OR (NEW.prior_state='queued' AND job.state<>'cancelled')
    OR (NEW.prior_state IN ('running','uncertain') AND job.state<>'uncertain') THEN
  RAISE EXCEPTION 'administrative worker deletion must fence its own computation' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER auth_worker_operation_deletion_guard BEFORE INSERT OR UPDATE OR DELETE
 ON auth_worker_operation_deletions FOR EACH ROW EXECUTE FUNCTION auth_worker_operation_deletion_guard();
