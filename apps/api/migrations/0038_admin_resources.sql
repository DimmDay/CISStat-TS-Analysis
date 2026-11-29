-- Additive tables: old auth_accounts SELECT* readers remain compatible.
CREATE TABLE auth_account_resource_limits (
 account_id uuid PRIMARY KEY REFERENCES auth_accounts,
 limits jsonb NOT NULL CHECK(jsonb_typeof(limits)='object' AND
  limits-ARRAY['max_dataset_rows','max_api_calls_per_month','max_analyses_total']='{}'::jsonb),
 changed_by uuid NOT NULL REFERENCES auth_identities,
 updated_at timestamptz NOT NULL
);
CREATE TABLE auth_resource_commands (
 command_id uuid PRIMARY KEY,
 account_id uuid NOT NULL REFERENCES auth_accounts,
 actor_id uuid NOT NULL REFERENCES auth_identities,
 key_digest text NOT NULL CHECK(key_digest ~ '^[a-f0-9]{64}$'),
 payload_digest text NOT NULL CHECK(payload_digest ~ '^[a-f0-9]{64}$'),
 response jsonb NOT NULL CHECK(jsonb_typeof(response)='object'),
 created_at timestamptz NOT NULL,
 UNIQUE(account_id,actor_id,key_digest)
);
CREATE TRIGGER admin_resource_commands_immutable BEFORE UPDATE OR DELETE ON auth_resource_commands
FOR EACH ROW EXECUTE FUNCTION auth12_immutable();
