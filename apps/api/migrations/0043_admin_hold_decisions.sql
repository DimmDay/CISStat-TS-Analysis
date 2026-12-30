-- Explicit administrative acceptance of execution/cost uncertainty, not stop proof.
CREATE TABLE auth_worker_hold_decisions (
 worker_id uuid PRIMARY KEY REFERENCES auth_worker_operation_deletions(worker_id) ON DELETE RESTRICT,
 account_id uuid NOT NULL REFERENCES auth_accounts(account_id) ON DELETE RESTRICT,
 reservation_id uuid NOT NULL UNIQUE REFERENCES auth_reservations(reservation_id) ON DELETE RESTRICT,
 command_id uuid NOT NULL UNIQUE REFERENCES auth_resource_commands(command_id) ON DELETE RESTRICT,
 decided_by uuid NOT NULL REFERENCES auth_identities(subject_id) ON DELETE RESTRICT,
 closed_at timestamptz NOT NULL,
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 256 AND reason ~ '[^[:space:]]'),
 decision text NOT NULL CHECK(decision IN ('release','charge')),
 risk_accepted boolean NOT NULL CHECK(risk_accepted),
 fence_before bigint NOT NULL CHECK(fence_before>0),
 fence_after bigint NOT NULL CHECK(fence_after=fence_before+1),
 reservation_version_before bigint NOT NULL CHECK(reservation_version_before>0),
 held_micro_cu bigint NOT NULL CHECK(held_micro_cu>=0),
 charged_micro_cu bigint NOT NULL CHECK(charged_micro_cu BETWEEN 0 AND held_micro_cu),
 released_slots bigint NOT NULL CHECK(released_slots>=0),
 CHECK(decision<>'charge' OR charged_micro_cu=held_micro_cu)
);
CREATE INDEX admin_hold_decisions_account ON auth_worker_hold_decisions(account_id,closed_at,worker_id);
CREATE FUNCTION auth_worker_hold_decision_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE job auth_worker_jobs%ROWTYPE; reservation auth_reservations%ROWTYPE;
BEGIN
 IF TG_OP<>'INSERT' THEN
  RAISE EXCEPTION 'immutable administrative hold decision' USING ERRCODE='23514';
 END IF;
 SELECT * INTO job FROM auth_worker_jobs WHERE worker_id=NEW.worker_id FOR SHARE;
 SELECT * INTO reservation FROM auth_reservations WHERE reservation_id=NEW.reservation_id FOR SHARE;
 IF job.account_id IS DISTINCT FROM NEW.account_id OR reservation.account_id IS DISTINCT FROM NEW.account_id
    OR reservation.tenant_id IS DISTINCT FROM job.tenant_id OR reservation.subject_id IS DISTINCT FROM job.subject_id
    OR job.tenant_id IS DISTINCT FROM (SELECT tenant_id FROM auth_accounts WHERE account_id=NEW.account_id)
    OR job.reservation_id IS DISTINCT FROM NEW.reservation_id OR job.kind NOT IN ('modeling','render')
    OR job.state<>'cancelled' OR job.error_code<>'admin_hold_closed' OR job.fence<>NEW.fence_after
    OR reservation.state NOT IN ('settled','released')
    OR reservation.version<>NEW.reservation_version_before+1
    OR reservation.held_cu<>NEW.held_micro_cu
    OR COALESCE(reservation.actual_cu,0)<>NEW.charged_micro_cu
    OR (NEW.decision='release' AND NEW.charged_micro_cu<>job.accrued_cu)
    OR NEW.released_slots<>(SELECT COALESCE(max(units),0) FROM auth_reservation_allocations WHERE reservation_id=NEW.reservation_id AND metric='concurrency')
    OR NOT EXISTS(SELECT 1 FROM auth_resource_commands WHERE command_id=NEW.command_id AND account_id=NEW.account_id AND actor_id=NEW.decided_by) THEN
  RAISE EXCEPTION 'hold decision must fence and settle its own reservation' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER auth_worker_hold_decision_guard BEFORE INSERT OR UPDATE OR DELETE
 ON auth_worker_hold_decisions FOR EACH ROW EXECUTE FUNCTION auth_worker_hold_decision_guard();
