from backend_utils.db_utils import get_pool

async def get_user_info_if_user_is_authed_properly(session_token):
    if not session_token:
        return None
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT "user".uuid, "user".email, "user".created_at, session.expires_at
            FROM sessions AS session
            JOIN users AS "user" ON "user".uuid = session.user_uuid
            WHERE session.token = $1
              AND session.expires_at > NOW()
            """,
            session_token,
        )
    if row is None:
        return None
    row_as_dict = dict(row)
    print(row_as_dict)
    return {
        key: (
            str(value)
            if isinstance(value, uuid.UUID)
            else value.isoformat() if isinstance(value, datetime.datetime) else value
        )
        for key, value in row_as_dict.items()
    }
