import asyncpg

_pool: asyncpg.Pool | None = None


async def create_db_pool() -> asyncpg.Pool:
    return await asyncpg.create_pool(
        user="u0_a54",
        password="abcd+123456789",
        database="mfhm",
        host="127.0.0.1",
        port=5432,
        min_size=1,
        max_size=5,
    )


async def init_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        _pool = await create_db_pool()
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Database pool has not been initialized. Call await init_pool() first.")
    return _pool

async def session_token_is_valid(session_token: str | None) -> bool:
    if session_token is None:
        return False
    pool = get_pool()
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            "SELECT 1 FROM sessions WHERE token = $1",
            session_token,
        )
    return row is not None

    
async def register_user_in_db(user_email, user_password_hash):
            async with get_pool().acquire() as conn:
                try:
                    row = await conn.fetchrow(
                        """
                        INSERT INTO users (user_email, user_password_hash)
                        VALUES ($1, $2)
                        RETURNING user_uuid, user_email, user_account_created_at
                        """,
                        user_email,
                        user_password_hash,
                    )
                except asyncpg.exceptions.UniqueViolationError:
                        return None
                return row
        

async def get_user_by_email(user_email):
    async with get_pool().acquire() as conn:
        return await conn.fetchrow(
            """
            SELECT user_uuid, user_email, user_password_hash, user_account_created_at
            FROM users
            WHERE user_email = $1
            """,
            user_email,
        )


async def create_session(session_token, user_uuid, expires_at):
    async with get_pool().acquire() as conn:
        await conn.execute(
            """
            INSERT INTO sessions (token, user_uuid, expires_at)
            VALUES ($1, $2, $3)
            """,
            session_token,
            user_uuid,
            expires_at,
        )
        
async def delete_session(session_token):
    async with get_pool().acquire() as conn:
        await conn.execute(
            """
            DELETE FROM sessions
            WHERE token = $1
            """,
            session_token,
        )
        
async def get_user_by_session_token(session_token):
    if not session_token:
        return None
    async with get_pool().acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT u.user_uuid, u.user_email, u.user_account_created_at, s.expires_at
            FROM sessions AS s
            JOIN users AS u ON u.user_uuid = s.user_uuid
            WHERE s.token = $1
              AND s.expires_at > NOW()
            """,
            session_token,
        )
    return dict(row) if row else None
