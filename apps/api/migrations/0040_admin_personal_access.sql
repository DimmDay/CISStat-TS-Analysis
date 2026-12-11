-- ARP-04 additive period authority. Legacy grants, dates, lots and postings retained.
-- Change only the two old kind checks; retain every other check/index/trigger.
DO $$ DECLARE r record; n int:=0; BEGIN
 FOR r IN SELECT conname,pg_get_constraintdef(oid) AS def FROM pg_constraint
   WHERE conrelid='auth_budget_scopes'::regclass AND contype='c' LOOP
  IF r.conname='auth_budget_scopes_kind_check' OR
    (r.def LIKE '%account_id IS NOT NULL%' AND r.def LIKE '%kind%') THEN
   EXECUTE format('ALTER TABLE auth_budget_scopes DROP CONSTRAINT %I',r.conname); n:=n+1;
  END IF;
 END LOOP;
 IF n<>2 THEN RAISE EXCEPTION 'expected legacy kind checks'; END IF;
END $$;
ALTER TABLE auth_budget_scopes ADD CONSTRAINT auth40_scope_kind
 CHECK(kind IN ('sponsor','campaign','account','grant','access_period'));
ALTER TABLE auth_budget_scopes ADD CONSTRAINT auth40_scope_account
 CHECK((kind IN ('account','grant','access_period'))=(account_id IS NOT NULL));
ALTER TABLE auth_budget_scopes ADD CONSTRAINT auth40_period_scope
 CHECK(kind<>'access_period' OR (scope_id<>account_id AND ends_at IS NOT NULL));
CREATE OR REPLACE FUNCTION auth12_scope_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE p auth_budget_scopes%ROWTYPE;
BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'scope retained' USING ERRCODE='23514'; END IF;
 IF TG_OP='UPDATE' AND ((to_jsonb(OLD)-ARRAY['status','version']) IS DISTINCT FROM
    (to_jsonb(NEW)-ARRAY['status','version']) OR NEW.version<>OLD.version+1 OR OLD.status='closed') THEN
  RAISE EXCEPTION 'immutable scope binding' USING ERRCODE='23514'; END IF;
 IF NEW.parent_id IS NOT NULL THEN SELECT * INTO p FROM auth_budget_scopes WHERE scope_id=NEW.parent_id; END IF;
 IF NOT COALESCE(((NEW.kind='sponsor' AND NEW.parent_id IS NULL) OR
  (NEW.kind='campaign' AND p.kind='sponsor') OR
  (NEW.kind='account' AND (NEW.parent_id IS NULL OR p.kind IN ('sponsor','campaign'))) OR
  (NEW.kind='grant' AND p.kind='account' AND p.account_id=NEW.account_id) OR
  (NEW.kind='access_period' AND p.kind='sponsor' AND p.parent_id IS NULL)),FALSE) THEN
  RAISE EXCEPTION 'invalid budget hierarchy' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;

CREATE FUNCTION auth40_count(v jsonb,lo bigint,hi bigint) RETURNS boolean LANGUAGE sql IMMUTABLE AS $$
 SELECT COALESCE(jsonb_typeof(v)='number' AND v::text ~ '^[0-9]+$' AND (v::text)::numeric BETWEEN lo AND hi,false)
$$;
CREATE FUNCTION auth40_policy(v jsonb) RETURNS boolean LANGUAGE sql IMMUTABLE AS $$
 SELECT COALESCE(jsonb_typeof(v)='object' AND v ?& ARRAY['plan','limits','concurrency'] AND
 v-ARRAY['plan','limits','concurrency']='{}'::jsonb AND v->>'plan' IN ('starter','professional','enterprise') AND
 auth40_count(v->'concurrency',1,32) AND jsonb_typeof(v->'limits')='object' AND
 v->'limits' ?& ARRAY['max_dataset_rows','max_api_calls_per_month','max_analyses_total'] AND
 (v->'limits')-ARRAY['max_dataset_rows','max_api_calls_per_month','max_analyses_total']='{}'::jsonb AND
 (v->'limits'->'max_dataset_rows'='null' OR auth40_count(v->'limits'->'max_dataset_rows',1,1000000000)) AND
 (v->'limits'->'max_api_calls_per_month'='null' OR auth40_count(v->'limits'->'max_api_calls_per_month',0,1000000000)) AND
 (v->'limits'->'max_analyses_total'='null' OR auth40_count(v->'limits'->'max_analyses_total',0,1000000000)),false)
$$;
CREATE FUNCTION auth40_envelope(v jsonb) RETURNS boolean LANGUAGE sql IMMUTABLE AS $$
 SELECT COALESCE(jsonb_typeof(v)='object' AND v ?& ARRAY['analyses','api_calls_per_month','concurrency','cu_micro'] AND
 v-ARRAY['analyses','api_calls_per_month','concurrency','cu_micro']='{}'::jsonb AND
 auth40_count(v->'analyses',0,1000000000) AND auth40_count(v->'api_calls_per_month',0,1000000000) AND
 auth40_count(v->'concurrency',1,32) AND auth40_count(v->'cu_micro',0,1000000000000),false)
$$;
CREATE TABLE auth_personal_access_commands (
 command_id uuid PRIMARY KEY,account_id uuid NOT NULL REFERENCES auth_accounts,
 actor_id uuid NOT NULL REFERENCES auth_identities,operation text NOT NULL CHECK(operation IN ('edit_policy','issue_access')),
 key_digest text NOT NULL CHECK(key_digest ~ '^[a-f0-9]{64}$'),payload_digest text NOT NULL CHECK(payload_digest ~ '^[a-f0-9]{64}$'),
 response jsonb NOT NULL CHECK(jsonb_typeof(response)='object'),created_at timestamptz NOT NULL,
 UNIQUE(account_id,actor_id,operation,key_digest)
);
CREATE TABLE auth_personal_profile_revisions (
 account_id uuid NOT NULL REFERENCES auth_accounts,version bigint NOT NULL CHECK(version>0),
 policy jsonb NOT NULL CHECK(auth40_policy(policy)),actor_id uuid NOT NULL REFERENCES auth_identities,
 command_id uuid NOT NULL UNIQUE REFERENCES auth_personal_access_commands DEFERRABLE INITIALLY DEFERRED,
 created_at timestamptz NOT NULL,PRIMARY KEY(account_id,version)
);
CREATE TABLE auth_personal_profile_heads (
 account_id uuid PRIMARY KEY REFERENCES auth_accounts,version bigint NOT NULL CHECK(version>0),
 FOREIGN KEY(account_id,version) REFERENCES auth_personal_profile_revisions DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE auth_admin_access_funding_sources (
 scope_id uuid PRIMARY KEY REFERENCES auth_budget_scopes,status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','closed')),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),actor text NOT NULL CHECK(length(btrim(actor)) BETWEEN 1 AND 128),
 reason text NOT NULL CHECK(length(btrim(reason)) BETWEEN 1 AND 256),created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE auth_personal_access_runtime (
 slot boolean PRIMARY KEY DEFAULT true CHECK(slot),contract text NOT NULL CHECK(contract='arp.personal_access/1'),
 compatible_images jsonb NOT NULL CHECK(jsonb_typeof(compatible_images)='array' AND jsonb_array_length(compatible_images)>0),
 actor text NOT NULL,reason text NOT NULL CHECK(length(btrim(reason)) BETWEEN 1 AND 256),created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE auth_account_access_periods (
 period_id uuid PRIMARY KEY,account_id uuid NOT NULL REFERENCES auth_accounts,
 profile_version bigint NOT NULL,scope_id uuid NOT NULL UNIQUE REFERENCES auth_budget_scopes,
 funding_scope_id uuid NOT NULL REFERENCES auth_admin_access_funding_sources,
 starts_at timestamptz NOT NULL,ends_at timestamptz NOT NULL CHECK(ends_at>starts_at AND ends_at<=starts_at+interval '366 days'),
 envelope jsonb NOT NULL CHECK(auth40_envelope(envelope)),funding_snapshot jsonb NOT NULL CHECK(jsonb_typeof(funding_snapshot)='object'),previous_period_id uuid,
 command_id uuid NOT NULL UNIQUE REFERENCES auth_personal_access_commands DEFERRABLE INITIALLY DEFERRED,
 credit_lot_id uuid UNIQUE REFERENCES auth_wallet_lots,credit_micro_cu bigint NOT NULL CHECK(credit_micro_cu BETWEEN 0 AND 1000000000000),
 UNIQUE(account_id,period_id),FOREIGN KEY(account_id,profile_version) REFERENCES auth_personal_profile_revisions,
 FOREIGN KEY(account_id,previous_period_id) REFERENCES auth_account_access_periods(account_id,period_id),
 CHECK((credit_micro_cu=0)=(credit_lot_id IS NULL)),CHECK(credit_micro_cu<=(envelope->>'cu_micro')::bigint)
);
CREATE TABLE auth_account_access_heads (
 account_id uuid PRIMARY KEY REFERENCES auth_accounts,version bigint NOT NULL CHECK(version>0),
 period_id uuid NOT NULL,FOREIGN KEY(account_id,period_id) REFERENCES auth_account_access_periods(account_id,period_id)
);
CREATE TABLE auth_account_access_events (
 account_id uuid NOT NULL,version bigint NOT NULL,period_id uuid NOT NULL UNIQUE,previous_period_id uuid,
 command_id uuid NOT NULL UNIQUE REFERENCES auth_personal_access_commands DEFERRABLE INITIALLY DEFERRED,
 actor_id uuid NOT NULL REFERENCES auth_identities,created_at timestamptz NOT NULL,
 PRIMARY KEY(account_id,version),FOREIGN KEY(account_id,period_id) REFERENCES auth_account_access_periods(account_id,period_id)
);
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['auth_personal_access_commands','auth_personal_profile_revisions','auth_account_access_periods','auth_account_access_events','auth_personal_access_runtime'] LOOP
  EXECUTE format('CREATE TRIGGER auth40_immutable BEFORE UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION auth12_immutable()',t);
 END LOOP;
END $$;
CREATE FUNCTION auth40_head_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE prev uuid;
BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'head retained' USING ERRCODE='23514'; END IF;
 IF TG_OP='INSERT' AND NEW.version<>1 OR TG_OP='UPDATE' AND (NEW.account_id<>OLD.account_id OR NEW.version<>OLD.version+1) THEN
  RAISE EXCEPTION 'head CAS' USING ERRCODE='23514'; END IF;
 IF TG_TABLE_NAME='auth_account_access_heads' THEN
  SELECT previous_period_id INTO prev FROM auth_account_access_periods WHERE period_id=NEW.period_id AND account_id=NEW.account_id;
  IF TG_OP='INSERT' AND prev IS NOT NULL OR TG_OP='UPDATE' AND (NEW.period_id=OLD.period_id OR prev IS DISTINCT FROM OLD.period_id) THEN
   RAISE EXCEPTION 'no period rewind' USING ERRCODE='23514'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER auth40_profile_head BEFORE INSERT OR UPDATE OR DELETE ON auth_personal_profile_heads FOR EACH ROW EXECUTE FUNCTION auth40_head_guard();
CREATE TRIGGER auth40_access_head BEFORE INSERT OR UPDATE OR DELETE ON auth_account_access_heads FOR EACH ROW EXECUTE FUNCTION auth40_head_guard();
CREATE FUNCTION auth40_funding_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='DELETE' OR TG_OP='UPDATE' AND (NEW.scope_id<>OLD.scope_id OR NEW.version<>OLD.version+1 OR OLD.status='closed') THEN
  RAISE EXCEPTION 'funding CAS/terminal' USING ERRCODE='23514'; END IF;
 PERFORM 1 FROM auth_budget_scopes WHERE scope_id=NEW.scope_id FOR UPDATE;
 IF NOT EXISTS(SELECT 1 FROM auth_budget_scopes WHERE scope_id=NEW.scope_id AND kind='sponsor' AND parent_id IS NULL) THEN
  RAISE EXCEPTION 'root sponsor required' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER auth40_funding BEFORE INSERT OR UPDATE OR DELETE ON auth_admin_access_funding_sources FOR EACH ROW EXECUTE FUNCTION auth40_funding_guard();
CREATE FUNCTION auth40_period_budget_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF EXISTS(SELECT 1 FROM auth_budget_scopes WHERE scope_id=NEW.scope_id AND kind='access_period') THEN
  IF NEW.limit_units IS NULL OR TG_OP='UPDATE' AND NEW.limit_units IS DISTINCT FROM OLD.limit_units THEN
   RAISE EXCEPTION 'immutable finite period ceiling' USING ERRCODE='23514'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER auth40_period_budget BEFORE INSERT OR UPDATE ON auth_resource_budgets FOR EACH ROW EXECUTE FUNCTION auth40_period_budget_guard();

-- Composite FK + deferred cross-table consistency: no foreign head/profile/lot,
-- fake mirror or orphan period. Status suspensions/close remain possible.
CREATE FUNCTION auth40_binding_check() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE aid uuid; h auth_account_access_heads%ROWTYPE; p auth_account_access_periods%ROWTYPE;
 a auth_accounts%ROWTYPE; pol jsonb; s auth_budget_scopes%ROWTYPE; l auth_wallet_lots%ROWTYPE; limits jsonb; n int;
BEGIN
 aid:=NEW.account_id;
 SELECT * INTO h FROM auth_account_access_heads WHERE account_id=aid;
 IF NOT FOUND THEN
  IF TG_TABLE_NAME='auth_account_access_periods' THEN RAISE EXCEPTION 'orphan period' USING ERRCODE='23514'; END IF;
  RETURN NULL;
 END IF;
 SELECT * INTO p FROM auth_account_access_periods WHERE period_id=h.period_id AND account_id=aid;
 SELECT * INTO a FROM auth_accounts WHERE account_id=aid;
 SELECT policy INTO pol FROM auth_personal_profile_revisions WHERE account_id=aid AND version=p.profile_version;
 SELECT * INTO s FROM auth_budget_scopes WHERE scope_id=p.scope_id;
 SELECT r.limits INTO limits FROM auth_account_resource_limits r WHERE r.account_id=aid;
 IF NOT EXISTS(SELECT 1 FROM auth_personal_access_runtime WHERE slot AND contract='arp.personal_access/1') OR
    a.plan IS DISTINCT FROM pol->>'plan' OR a.plan_expires_at IS DISTINCT FROM p.ends_at OR limits IS DISTINCT FROM pol->'limits' OR
    s.kind IS DISTINCT FROM 'access_period' OR s.account_id IS DISTINCT FROM aid OR s.parent_id IS DISTINCT FROM p.funding_scope_id OR
    s.starts_at IS DISTINCT FROM p.starts_at OR s.ends_at IS DISTINCT FROM p.ends_at OR
    NOT EXISTS(SELECT 1 FROM auth_account_access_events e WHERE e.account_id=aid AND e.version=h.version AND e.period_id=p.period_id AND e.command_id=p.command_id) OR
    NOT EXISTS(SELECT 1 FROM auth_personal_access_commands c WHERE c.command_id=p.command_id AND c.account_id=aid AND c.operation='issue_access') THEN
  RAISE EXCEPTION 'period binding/mirror' USING ERRCODE='23514'; END IF;
 IF p.credit_lot_id IS NOT NULL THEN
  SELECT * INTO l FROM auth_wallet_lots WHERE lot_id=p.credit_lot_id;
  IF l.account_id IS DISTINCT FROM aid OR l.source IS DISTINCT FROM 'promotional' OR l.issued<>p.credit_micro_cu OR
     l.expires_at IS DISTINCT FROM p.ends_at OR l.origin_ref IS DISTINCT FROM 'arp-access:'||p.command_id::text THEN
   RAISE EXCEPTION 'period credit binding' USING ERRCODE='23514'; END IF;
 END IF;
 SELECT count(*) INTO n FROM auth_resource_budgets b WHERE b.scope_id=p.scope_id AND (
  b.metric='analysis' AND b.period='lifetime' AND b.limit_units=(p.envelope->>'analyses')::bigint OR
  b.metric='cu' AND b.period='lifetime' AND b.limit_units=(p.envelope->>'cu_micro')::bigint OR
  b.metric='concurrency' AND b.period='lifetime' AND b.limit_units=(p.envelope->>'concurrency')::bigint OR
  b.metric='api' AND b.period IN (SELECT to_char(x,'YYYY-MM') FROM generate_series(date_trunc('month',p.starts_at),date_trunc('month',p.ends_at-interval '1 microsecond'),interval '1 month') x) AND b.limit_units=(p.envelope->>'api_calls_per_month')::bigint);
 IF n<>3+(SELECT count(*) FROM generate_series(date_trunc('month',p.starts_at),date_trunc('month',p.ends_at-interval '1 microsecond'),interval '1 month')) THEN
  RAISE EXCEPTION 'period budgets incomplete' USING ERRCODE='23514'; END IF;
 RETURN NULL;
END $$;
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['auth_account_access_periods','auth_account_access_heads','auth_accounts','auth_account_resource_limits'] LOOP
  EXECUTE format('CREATE CONSTRAINT TRIGGER auth40_binding AFTER INSERT OR UPDATE ON %I DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION auth40_binding_check()',t);
 END LOOP;
END $$;
CREATE FUNCTION auth40_reservation_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE p auth_account_access_periods%ROWTYPE; s auth_budget_scopes%ROWTYPE; f auth_budget_scopes%ROWTYPE;
BEGIN
 SELECT x.* INTO p FROM auth_account_access_heads h JOIN auth_account_access_periods x USING(account_id,period_id) WHERE h.account_id=NEW.account_id;
 IF NOT FOUND OR NEW.state IN ('settled','released') THEN RETURN NEW; END IF;
 SELECT * INTO s FROM auth_budget_scopes WHERE scope_id=p.scope_id;
 SELECT * INTO f FROM auth_budget_scopes WHERE scope_id=p.funding_scope_id;
 IF NEW.admission->>'access_period_id' IS DISTINCT FROM p.period_id::text OR s.status<>'active' OR f.status<>'active' OR
   clock_timestamp()<p.starts_at OR clock_timestamp()>=p.ends_at OR clock_timestamp()<f.starts_at OR f.ends_at IS NOT NULL AND clock_timestamp()>=f.ends_at OR
   NOT EXISTS(SELECT 1 FROM auth_admin_access_funding_sources WHERE scope_id=f.scope_id AND status='active') THEN
  RAISE EXCEPTION 'current funded period required' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER auth40_reservation BEFORE INSERT OR UPDATE ON auth_reservations FOR EACH ROW EXECUTE FUNCTION auth40_reservation_guard();
-- A period/event is created only by the same committed head transition.
CREATE FUNCTION auth40_event_check() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE h auth_account_access_heads%ROWTYPE; p auth_account_access_periods%ROWTYPE;
BEGIN
 SELECT * INTO h FROM auth_account_access_heads WHERE account_id=NEW.account_id;
 SELECT * INTO p FROM auth_account_access_periods WHERE period_id=NEW.period_id AND account_id=NEW.account_id;
 IF h.version IS DISTINCT FROM NEW.version OR h.period_id IS DISTINCT FROM NEW.period_id OR
    NEW.previous_period_id IS DISTINCT FROM p.previous_period_id OR NEW.command_id IS DISTINCT FROM p.command_id OR
    NEW.version=1 AND NEW.previous_period_id IS NOT NULL OR NEW.version>1 AND NOT EXISTS(
      SELECT 1 FROM auth_account_access_events WHERE account_id=NEW.account_id AND version=NEW.version-1 AND period_id=NEW.previous_period_id) THEN
  RAISE EXCEPTION 'event requires new current head' USING ERRCODE='23514'; END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER auth40_event AFTER INSERT ON auth_account_access_events DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION auth40_event_check();
CREATE FUNCTION auth40_period_event_check() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM auth_account_access_events WHERE account_id=NEW.account_id AND period_id=NEW.period_id AND command_id=NEW.command_id) THEN
  RAISE EXCEPTION 'orphan period' USING ERRCODE='23514'; END IF; RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER auth40_period_event AFTER INSERT ON auth_account_access_periods DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION auth40_period_event_check();
-- Positive-cost and slot allocations must use period+funding and the retained
-- global counter, never the legacy Account CU ceiling. Terminal settlement
-- continues to use its immutable allocations after expiry/suspend.
CREATE FUNCTION auth40_allocation_check() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE rid uuid; r auth_reservations%ROWTYPE; p auth_account_access_periods%ROWTYPE; sid uuid; n int;
BEGIN
 rid:=NEW.reservation_id;
 SELECT * INTO r FROM auth_reservations WHERE reservation_id=rid;
 IF r.state IN ('settled','released') THEN RETURN NULL; END IF;
 SELECT x.* INTO p FROM auth_account_access_heads h JOIN auth_account_access_periods x USING(account_id,period_id) WHERE h.account_id=r.account_id;
 IF NOT FOUND THEN RETURN NULL; END IF;
 FOREACH sid IN ARRAY ARRAY[p.scope_id,p.funding_scope_id,r.account_id] LOOP
  IF NOT EXISTS(SELECT 1 FROM auth_reservation_allocations a JOIN auth_resource_budgets b USING(budget_id)
    WHERE a.reservation_id=rid AND b.scope_id=sid AND b.metric='concurrency' AND a.units=(r.admission->>'slots')::bigint) THEN
   RAISE EXCEPTION 'period concurrency allocations required' USING ERRCODE='23514'; END IF;
 END LOOP;
 IF r.held_cu>0 THEN
  SELECT count(*) INTO n FROM auth_reservation_allocations a JOIN auth_resource_budgets b USING(budget_id)
    WHERE a.reservation_id=rid AND b.metric='cu' AND b.scope_id IN(p.scope_id,p.funding_scope_id) AND a.units=r.held_cu;
  IF n<>2 OR EXISTS(SELECT 1 FROM auth_reservation_allocations a JOIN auth_resource_budgets b USING(budget_id)
    WHERE a.reservation_id=rid AND b.metric='cu' AND b.scope_id=r.account_id) THEN
   RAISE EXCEPTION 'period monetary allocations required' USING ERRCODE='23514'; END IF;
 END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER auth40_allocations AFTER INSERT OR UPDATE ON auth_reservation_allocations DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION auth40_allocation_check();
CREATE CONSTRAINT TRIGGER auth40_reserved_allocations AFTER INSERT OR UPDATE ON auth_reservations DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION auth40_allocation_check();

-- Immutable command receipts must name the actual committed effect, and a
-- prepared revision must belong to its own edit command/Account, not a foreign one.
CREATE FUNCTION auth40_profile_command_check() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM auth_personal_access_commands c WHERE c.command_id=NEW.command_id AND c.account_id=NEW.account_id AND c.actor_id=NEW.actor_id AND c.operation='edit_policy') OR
    NOT EXISTS(SELECT 1 FROM auth_personal_profile_heads h WHERE h.account_id=NEW.account_id AND h.version=NEW.version) THEN
  RAISE EXCEPTION 'profile command/head binding' USING ERRCODE='23514'; END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER auth40_profile_command AFTER INSERT ON auth_personal_profile_revisions DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION auth40_profile_command_check();
CREATE FUNCTION auth40_command_effect_check() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
 IF NEW.response->>'command_id' IS DISTINCT FROM NEW.command_id::text OR NEW.response->>'account_id' IS DISTINCT FROM NEW.account_id::text OR NEW.response->>'operation' IS DISTINCT FROM NEW.operation THEN
  RAISE EXCEPTION 'receipt binding' USING ERRCODE='23514'; END IF;
 IF NEW.operation='edit_policy' THEN
  IF NOT EXISTS(SELECT 1 FROM auth_personal_profile_revisions r WHERE r.command_id=NEW.command_id AND r.account_id=NEW.account_id AND r.version::text=NEW.response->>'profile_version') OR
     NEW.response->'resource_period_issued' IS DISTINCT FROM 'false'::jsonb THEN
   RAISE EXCEPTION 'prepared receipt effect' USING ERRCODE='23514'; END IF;
 ELSE
  IF NOT EXISTS(SELECT 1 FROM auth_account_access_periods p JOIN auth_account_access_events e USING(account_id,period_id) WHERE p.command_id=NEW.command_id AND p.account_id=NEW.account_id AND p.period_id::text=NEW.response->>'period_id' AND e.version::text=NEW.response->>'access_version') OR
     NEW.response->'resource_period_issued' IS DISTINCT FROM 'true'::jsonb THEN
   RAISE EXCEPTION 'issued receipt effect' USING ERRCODE='23514'; END IF;
 END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER auth40_command_effect AFTER INSERT ON auth_personal_access_commands DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION auth40_command_effect_check();
