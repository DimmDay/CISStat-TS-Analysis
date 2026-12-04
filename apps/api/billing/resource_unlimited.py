"""An explicit INTERNAL Account quota, never an identity-role bypass."""


def internal_root_scope(plan, account_id, scope):
    return (
        plan == "internal"
        and scope["kind"] == "account"
        and scope["parent_id"] is None
        and str(scope["scope_id"]) == str(account_id)
        and str(scope["account_id"]) == str(account_id)
    )
