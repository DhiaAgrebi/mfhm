from backend_utils.db_utils import get_pool
import uuid
import datetime
import json

async def get_user_info_if_user_is_authed_properly(session_token):
    if not session_token:
        return None
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT "user".user_uuid, "user".user_email, "user".user_account_created_at, session.expires_at
            FROM sessions AS session
            JOIN users AS "user" ON "user".user_uuid = session.user_uuid
            WHERE session.token = $1
              AND session.expires_at > NOW()
            """,
            session_token,
        )

    if row is None:
        return None

    row_as_dict = dict(row)

    serialized_data = {
        key: (
            str(value)
            if isinstance(value, uuid.UUID)
            else value.isoformat() if isinstance(value, datetime.datetime) else value
        )
        for key, value in row_as_dict.items()
    }

    body_bytes = json.dumps(serialized_data).encode("utf-8")

    headers = (
             "HTTP/1.1 200 OK\r\n"
             "Content-Type: application/json; charset=utf-8\r\n"
             f"Content-Length: {len(body_bytes)}\r\n"
             "Connection: close\r\n"
             "\r\n").encode("utf-8")
    return headers + body_bytes
