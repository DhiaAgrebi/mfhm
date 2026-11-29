lan_ip_address = None
ip_constant = "127.0.0.1"

from logging_utils.logging_script import logger

logger.info("server is about to start")

from socket import socket, AF_INET, SOCK_DGRAM
try:
    device_socket = socket(AF_INET, SOCK_DGRAM)
    device_socket.connect(("192.168.1.1", 80))

    lan_ip_address = device_socket.getsockname()[0]
    ip_constant = "0.0.0.0"

    device_socket.close()
except OSError:
    lan_ip_address = "N/A"

server_port = 8080

from asyncio import start_server, run
from backend_utils.db_utils import init_pool, close_pool
from parsing_and_routing_functions import parse_incoming_then_respond
from en import en_print_dict


from termcolor import colored

async def init_server():
    await init_pool()
    try:
        server = await start_server(parse_incoming_then_respond, ip_constant, server_port)

        print(colored(en_print_dict['server_is_operating'], "green") )
        print(colored(en_print_dict['lan_ip_of_server'], "blue"), f"{lan_ip_address}:{server_port}")

        async with server:
            await server.serve_forever()
    finally:
        await close_pool()


if __name__ == "__main__":
    run(init_server())


from disk_to_ram_operations.prepare_html_files_for_service import (
    index_html,
    login_html,
    not_available,
    ping_response,
    register_html,
)
from disk_to_ram_operations.prepare_js_files_for_service import (
    datetime_js,
    ping_js,
    register_js,
    login_js,
)

from disk_to_ram_operations.prepare_css_files_for_service import (
    style_css,
)

from backend_utils.db_utils import session_token_is_valid
from http_requests_functions import break_down_incoming, process_post_request
from termcolor import colored


async def parse_incoming_then_respond(stream_reader, stream_writer):
    header_bytes = await stream_reader.readuntil(b"\r\n\r\n")
    headers_text = header_bytes.decode("utf-8")

    content_length = 0
    for line in headers_text.split("\r\n")[1:]:
        if line.lower().startswith("content-length:"):
            try:
                content_length = int(line.split(":", 1)[1].strip())
            except ValueError:
                content_length = 0
            break

    body_bytes = await stream_reader.readexactly(content_length) if content_length > 0 else b""

    incoming_as_str = headers_text + body_bytes.decode("utf-8")

    incoming_broken_as_dict = break_down_incoming(incoming_as_str)
    print('! ! '* 5)
    print('line 44 from parsing_and_routing_functions.')
    print('incoming_as_str sent to break_down_incoming.')
    print('! ! '* 5)

    if incoming_broken_as_dict is None:
        print('! ! '* 5)
        print('from line 50 in parsing_and_routing_functions')
        print('method type is None droppinh down function')
        print('! ! '* 5)
        stream_writer.close()
        await stream_writer.wait_closed()
        return

    method_type = incoming_broken_as_dict["method_type"]
    session_token = incoming_broken_as_dict.get("session_token")
    user_is_authed = await session_token_is_valid(session_token)
    print("! ! "* 5)
    print("from parsing and routing line 54.\nsession_token", session_token)
    print("from parsing and routing line 55.\nUser is authed", user_is_authed)
    print('! ! '* 5)
    response = None
    if method_type == "get":
        type_of_static_file = incoming_broken_as_dict["type_of_static_file"]
        static_file = incoming_broken_as_dict["static_file"]
        response = return_file_if_found(type_of_static_file, static_file)
    elif method_type == "post":
        response = await process_post_request(incoming_broken_as_dict)
        print('! ! '* 5)
        print('line 72 from parsing_and_routing functions')
        print('incoming_broken_as_dict is now response from process_post_request')
        print('! ! '* 5)
    else:
        response = not_available

    if isinstance(response, str):
        response = response.encode("utf-8")

    stream_writer.write(response)
    await stream_writer.drain()

    stream_writer.close()
    await stream_writer.wait_closed()
    print('! ! '* 5)
    print('line 88 from parsing_and_routing_functions')
    print('response sent back to client, stream_writer closed')
    print('! !  '* 5)


def return_file_if_found(type_of_static_file, static_file):
    file_types_dict = {
        "html": {
            "index.html": index_html,
            "login.html": login_html,
            "register.html": register_html,
        },
        "js": {
            "ping.js": ping_js,
            "datetime.js": datetime_js,
            "register.js": register_js,
            "login.js": login_js,
        },
        "css": {
            "style.css": style_css,
        },
    }

    if type_of_static_file is None:
        to_be_returned = not_available
    else:
        appropriate_dict_of_static_files = file_types_dict.get(type_of_static_file)
        if appropriate_dict_of_static_files is None:
            to_be_returned = not_available
        else:
            to_be_returned = appropriate_dict_of_static_files.get(
                static_file, not_available
            )

    return to_be_returned

import asyncio
import datetime
import json
import uuid

from backend_utils.db_utils import get_pool
from backend_utils.post_requests_utils import (
    append_header_to_body_then_return_post_response,
    hash_password, verify_password
)

from termcolor import colored


def break_down_incoming(incoming_as_str):
    first_line, _, rest = incoming_as_str.partition("\r\n")
    headers_part, has_body, body_part = rest.partition("\r\n\r\n")
    body = body_part if has_body else None
    print('#'*5, "line 19 in http_requests_functions (break_down_incoming)")
    print("method, uri, as first line :", first_line)
    if not first_line:
        return

    session_token = None
    for line in headers_part.splitlines():
        if line.lower().startswith("cookie:"):
            print("cookie line found\ncookie line:", line)
            for pair in line.split(":", 1)[1].split(";"):
                key, _, value = pair.strip().partition("=")
                if key.strip() == "session_token":
                    session_token = value.strip()
                    break
        print("Cookie line not found")


    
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
        if not body:
            print("WARNING! INSIDE ELIF POST BUT NO BODY.")
        parts = incoming_as_str.split("\r\n\r\n", 1)
        body = parts[1] if len(parts) > 1 else ""
        print("second elif_post_body:", body)
        to_be_returned = {
            "method_type": method_type,
            "uri": uri,
            "body": body,
            "session_token": session_token,
        }
    print("break_down_incoming about to return")
    
    return to_be_returned

import asyncpg
import secrets

async def process_post_request(incoming_broken_as_dict):
    uri = incoming_broken_as_dict.get("uri")
    body = incoming_broken_as_dict.get("body", "")

    match uri:
        case "/register":
            try:
                body_as_a_dict = json.loads(body)
            except json.JSONDecodeError:
                return await asyncio.to_thread(
                    append_header_to_body_then_return_post_response,
                    {"Type": "error", "message": "Invalid JSON body"},
                )

            hashed_payload = await asyncio.to_thread(hash_password, body_as_a_dict)

            email = hashed_payload["user_email"].strip().lower()
            password_hash = hashed_payload["password"]

            async with get_pool().acquire() as conn:
                try:
                    row = await conn.fetchrow(
                        """
                        INSERT INTO users (email, password_hash)
                        VALUES ($1, $2)
                        RETURNING uuid, email, created_at
                        """,
                        email,
                        password_hash,
                    )
                except asyncpg.exceptions.UniqueViolationError:
                    return await asyncio.to_thread(
                        append_header_to_body_then_return_post_response,
                        {"Type": "error", "message": "email already exists"},
                    )

                row_dict = dict(row)
                serialized_body = {
                    k: (
                        str(v)
                        if isinstance(v, uuid.UUID)
                        else v.isoformat() if isinstance(v, datetime.datetime) else v
                    )
                    for k, v in row_dict.items()
                }
                return await asyncio.to_thread(
                    append_header_to_body_then_return_post_response,
                    serialized_body,
                )

        case "/login":
            try:
                body_as_a_dict = json.loads(body)
            except json.JSONDecodeError:
                return await asyncio.to_thread(
                    append_header_to_body_then_return_post_response,
                    {"status": "error", "message": "Invalid JSON body"},
                )

            user_email = body_as_a_dict["user_email"]
            user_password = body_as_a_dict["user_password"]

            async with get_pool().acquire() as conn:
                user = await conn.fetchrow(
                    """
                    SELECT uuid, email, password_hash, created_at
                    FROM users
                    WHERE email = $1
                    """,
                    user_email,
                )

                if not user:
                    return await asyncio.to_thread(
                        append_header_to_body_then_return_post_response,
                        {"status": "error", "message": "User not found"},
                    )

                password_ok = await asyncio.to_thread(
                    verify_password,
                    user_password,
                    user["password_hash"],
                )

                if not password_ok:
                    return await asyncio.to_thread(
                        append_header_to_body_then_return_post_response,
                        {"status": "error", "message": "Password incorrect"},
                    )

                session_token = secrets.token_urlsafe(32)
                expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=7)

                await conn.execute(
                    """
                    INSERT INTO sessions (token, user_uuid, expires_at)
                    VALUES ($1, $2, $3)
                    """,
                    session_token,
                    user["uuid"],
                    expires_at,
                )

            serialized_user = {
                "status": "ok",
                "user": {
                    "uuid": str(user["uuid"]),
                    "email": user["email"],
                    "created_at": user["created_at"].isoformat()
                    if isinstance(user["created_at"], datetime.datetime)
                    else user["created_at"],
                },
                    "message":"You have been authed",
            }
            cookie_header = f"Set-Cookie: session_token={session_token}; HttpOnly; Path=/; SameSite=Lax"
            return await asyncio.to_thread(
                append_header_to_body_then_return_post_response,
                serialized_user, special_headers=[cookie_header]
            )

        case _:
            return await asyncio.to_thread(
                append_header_to_body_then_return_post_response,
                {"Type": "error", "message": f"Unknown POST endpoint: {uri}"},
            )

import bcrypt

def hash_password(body_as_a_dict):
    """Hashes the 'password' field of a dict using bcrypt."""
    password = body_as_a_dict["password"]
    
    # bcrypt requires bytes
    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    
    # Store the hash as a string (common practice)
    user_email_and_hashed_password_dict = dict()
    user_email_and_hashed_password_dict["user_email"] = body_as_a_dict["user_email"]
    user_email_and_hashed_password_dict["password"] = password_hash.decode("utf-8")
    
    return user_email_and_hashed_password_dict
    
import json

def append_header_to_body_then_return_post_response(body, special_headers=None):
    body_bytes = json.dumps(body).encode("utf-8")

    # Build the header block WITHOUT the blank line first
    header_lines = [
        "HTTP/1.1 200 OK",
        "Content-Type: application/json; charset=utf-8",
        f"Content-Length: {len(body_bytes)}",
    ]

    # Add each special header as its own line, WITHOUT its own \r\n
    if special_headers:
        for h in special_headers:
            # Strip any stray trailing CRLF so we control it here
            header_lines.append(h.rstrip("\r\n"))

    # Join with CRLF, then the blank line that terminates the header block
    header_block = "\r\n".join(header_lines) + "\r\n\r\n"

    return header_block.encode("utf-8") + body_bytes
    
def verify_password(plain_password, stored_hash):
   print("÷"*20)
   print("from backed_utils.post_resquests_utils, line 40") 
   verdict = bcrypt.checkpw(
        plain_password.encode("utf-8"),
        stored_hash.encode("utf-8"))
   print('plain==hash:', verdict)
   print('÷'*20)
    
   return verdict

