import asyncio
import datetime
import json
import uuid

from backend_utils.db_utils import register_user_in_db, get_user_by_email, create_session, get_user_by_session_token, delete_session
from backend_utils.post_requests_utils import (
    hash_password, verify_password
)

from termcolor import colored


def break_down_incoming(incoming_as_str):
    first_line, _, rest = incoming_as_str.partition("\r\n")
    headers_part, has_body, body_part = rest.partition("\r\n\r\n")
    body = body_part if has_body else None
	#If no first line then it's a weird ping of some sort
	#Return None so that parse_incoming_then_respond can drop the connection
    if not first_line:
        return

    session_token = None
    for line in headers_part.splitlines():
        if line.lower().startswith("cookie:"):
            for pair in line.split(":", 1)[1].split(";"):
                key, _, value = pair.strip().partition("=")
                if key.strip() == "session_token":
                    session_token = value.strip()
                    break


    
    first_line_into_list = first_line.split()
    method_type = first_line_into_list[0].lower()
    uri = first_line_into_list[1]

    type_of_static_file = None
    static_file = None

    to_be_returned = None

    if method_type == "get":
        if uri == "/":
            type_of_static_file = "html"
            static_file = "index.html"

        elif uri and ("js" in uri or "html" in uri or "css" in uri):
            path_into_its_parts = uri.strip("/").split("/", 1)
            type_of_static_file = path_into_its_parts[0]
            static_file = (
                path_into_its_parts[1] if len(path_into_its_parts) > 1 else None
            )

        to_be_returned = {
            "method_type": method_type,
            "uri": uri,
            "type_of_static_file": type_of_static_file,
            "static_file": static_file,
            "session_token": session_token,
        }

    elif method_type == "post":
        to_be_returned = {
            "method_type": method_type,
            "uri": uri,
            "body": body if body is not None else "",
            "session_token": session_token,
        }
    
    return to_be_returned

import secrets


STATUS_PHRASES = {
    200: "OK",
    400: "Bad Request",
    401: "Unauthorized",
    404: "Not Found",
    409: "Conflict",
}


def build_response(status, body=None, headers=None):
    body_bytes = b"" if body is None else json.dumps(body).encode("utf-8")
    lines = [
        f"HTTP/1.1 {status} {STATUS_PHRASES[status]}",
        f"Content-Length: {len(body_bytes)}",
        "Connection: close",
    ]
    if body is not None:
        lines.append("Content-Type: application/json; charset=utf-8")
    if headers:
        lines.extend(headers)
    return ("\r\n".join(lines) + "\r\n\r\n").encode("utf-8") + body_bytes
    
def serialize_row(row):
    return {
        k: (
            str(v)
            if isinstance(v, uuid.UUID)
            else v.isoformat() if isinstance(v, datetime.datetime) else v
        )
        for k, v in dict(row).items()
    }

async def process_post_request(incoming_broken_as_dict):
    uri = incoming_broken_as_dict.get("uri")
    body = incoming_broken_as_dict.get("body", "")

    match uri:
        case "/register":
            try:
                body_as_a_dict = json.loads(body)
            except json.JSONDecodeError:
                return build_response(200, {"Type": "error", "message": "Invalid JSON body"})
                

            hashed_payload = await asyncio.to_thread(hash_password, body_as_a_dict)

            user_email = hashed_payload["user_email"].strip().lower()
            user_password_hash = hashed_payload["password"]

            row = await register_user_in_db(user_email, user_password_hash)
            if row is None:
                return build_response(200, {"Type": "error", "message": "email already exists"})
            row_dict = dict(row)
            serialized_body = {
                    k: (
                        str(v)
                        if isinstance(v, uuid.UUID)
                        else v.isoformat() if isinstance(v, datetime.datetime) else v
                    )
                    for k, v in row_dict.items()
                }
            return build_response(200, serialized_body)

        case "/login":
            try:
                body_as_a_dict = json.loads(body)
            except json.JSONDecodeError:
                return build_response(200, {"status": "error", "message": "Invalid JSON body"})

            user_email = body_as_a_dict["user_email"].strip().lower()
            user_password = body_as_a_dict["user_password"]

            user = await get_user_by_email(user_email)
            if not user:
                return build_response(200, {"status": "error", "message": "User not found"})

            password_ok = await asyncio.to_thread(
            verify_password, user_password, user["user_password_hash"]
            )
            if not password_ok:
                return build_response(200, {"status": "error", "message": "Password incorrect"})

            session_token = secrets.token_urlsafe(32)
            expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=7)
            await create_session(session_token, user["user_uuid"], expires_at)

            created_at = user["user_account_created_at"]
            serialized_user = {
              "status": "ok",
              "user": {
              "uuid": str(user["user_uuid"]),
              "email": user["user_email"],
              "created_at": created_at.isoformat()
            if isinstance(created_at, datetime.datetime)
            else created_at,
                },
            "message": "You have been authed",
             }
            cookie_header = (
        f"Set-Cookie: session_token={session_token}; HttpOnly; Path=/; SameSite=Lax"
               )
            return build_response(200, serialized_user, headers=[cookie_header])

        case "/logout":
            session_token = incoming_broken_as_dict.get("session_token")
            if session_token:
                await delete_session(session_token)

            cookie_header = (
                "Set-Cookie: session_token=; HttpOnly; Path=/; SameSite=Lax; Max-Age=0"
            )
            return build_response(
                200,
                {"status": "ok", "message": "Logged out"},
                headers=[cookie_header],
            )
        case _:
            return build_response(404)


from backend_utils.protected_get_routes_utils import get_user_info_if_user_is_authed_properly


async def protected_routes_routing(uri, session_token):
    user = await get_user_by_session_token(session_token)
    if user is None:
        return build_response(401, {"status": "error", "message": "Not authenticated"})

    match uri:
        case "/protected/get_user_info":
            return build_response(200, serialize_row(user))
        case _:
            return build_response(404)

