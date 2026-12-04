-- Explicit account quota only; no rewriting usage, holds, jobs or old receipts.
ALTER TABLE auth_resource_budgets DROP CONSTRAINT auth_resource_budgets_check;
ALTER TABLE auth_resource_budgets ADD CONSTRAINT auth39_cu_finite
 CHECK(metric<>'cu' OR limit_units IS NOT NULL);

CREATE FUNCTION auth39_concurrency_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.metric='concurrency' AND NEW.limit_units IS NULL AND NOT EXISTS (
  SELECT 1 FROM auth_budget_scopes s JOIN auth_accounts a USING(account_id)
  WHERE s.scope_id=NEW.scope_id AND s.kind='account' AND s.parent_id IS NULL
   AND s.scope_id=a.account_id AND a.plan='internal'
 ) THEN
  RAISE EXCEPTION 'unlimited concurrency requires internal root account' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER auth39_concurrency_guard
 BEFORE INSERT OR UPDATE OF limit_units,scope_id,metric ON auth_resource_budgets
 FOR EACH ROW EXECUTE FUNCTION auth39_concurrency_guard_fn();

-- Protect downgrades even if an operator later rolls back to an older image.
-- Suspending/closing an Account remains possible without releasing its holds.
CREATE FUNCTION auth39_plan_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.plan<>'internal' AND EXISTS (
  SELECT 1 FROM auth_resource_budgets b JOIN auth_budget_scopes s USING(scope_id)
  WHERE s.account_id=NEW.account_id AND b.metric='concurrency' AND b.limit_units IS NULL
 ) THEN
  RAISE EXCEPTION 'set finite concurrency before plan downgrade' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER auth39_plan_guard BEFORE UPDATE OF plan ON auth_accounts
 FOR EACH ROW EXECUTE FUNCTION auth39_plan_guard_fn();
