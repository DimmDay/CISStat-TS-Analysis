"""ARP-06 private projection after proof. A reason is never authorization.

Call only on an already denied personal entry after live proof/identity checks.
Read no foreign-account facts: an explicit UUID must join the verified subject's
membership. No budget/scope/wallet reads, writes or entitlement fallback.
"""

CODES = frozenset(
    {
        "account_expired",
        "account_suspended",
        "account_closed",
        "login_membership_revoked",
        "account_access_denied",
    }
)


def login_denial_code(c, subject_id, now, account_id=None):
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("aware login clock required")
    query = """SELECT DISTINCT CASE
        WHEN m.status='revoked' THEN 'login_membership_revoked'
        WHEN m.status='active' AND a.status='closed' THEN 'account_closed'
        WHEN m.status='active' AND a.status='suspended' THEN 'account_suspended'
        WHEN m.status='active' AND a.status='active' AND a.plan_expires_at<=%s
            THEN 'account_expired'
        ELSE 'account_access_denied'
        END AS code
        FROM auth_memberships m JOIN auth_accounts a USING(account_id)
        WHERE m.subject_id=%s"""
    args = (now, subject_id)
    if account_id is not None:
        query += " AND m.account_id=%s"
        args += (account_id,)
    codes = {r["code"] for r in c.execute(query, args).fetchall()}
    if not codes:
        return (
            "login_account_missing" if account_id is None else "account_access_denied"
        )
    if not codes <= CODES:
        return "account_access_denied"
    return next(iter(codes)) if len(codes) == 1 else "login_accounts_unavailable"
