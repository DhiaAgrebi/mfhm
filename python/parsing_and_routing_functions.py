from disk_to_ram_operations.prepare_html_files_for_service import (
    index_html,
    login_html,
    not_available,
    unauthorized,
    register_html,
    dashboard_html
)
from disk_to_ram_operations.prepare_js_files_for_service import (
    datetime_js,
    ping_js,
    register_js,
    login_js,
    dashboard_js,
)

from disk_to_ram_operations.prepare_css_files_for_service import (
    style_css,
    dashboard_css,
    login_css,
    register_css,
)

from backend_utils.db_utils import session_token_is_valid
from backend_utils.protected_get_routes_utils import get_user_info_if_user_is_authed_properly
from http_requests_functions import break_down_incoming, process_post_request, protected_routes_routing
from termcolor import colored


async def parse_incoming_then_respond(stream_reader, stream_writer):
    header_bytes = await stream_reader.readuntil(b"\r\n\r\n")

    content_length = 0
    for line in header_bytes.decode("utf-8").split("\r\n")[1:]:
        if line.lower().startswith("content-length:"):
            try:
                content_length = int(line.split(":", 1)[1].strip())
            except ValueError:
                content_length = 0
            break

    body_bytes = await stream_reader.readexactly(content_length) if content_length > 0 else b""

    incoming_as_str = header_bytes.decode("utf-8") + body_bytes.decode("utf-8")

	#Header + body have been received then converted to str
	#Now about to be sent to http_requests_functions/break_down_incoming
    incoming_broken_as_dict = break_down_incoming(incoming_as_str)

    if incoming_broken_as_dict is None:
        stream_writer.close()
        await stream_writer.wait_closed()
        return

    method_type = incoming_broken_as_dict["method_type"]
    uri = incoming_broken_as_dict["uri"]
    session_token = incoming_broken_as_dict.get("session_token")
 
    response = None
    if method_type == "get":
        if uri.startswith('/favicon'):
            response = not_available
        elif uri ==  "/" or uri.startswith(("/html/", "/js/", "/css/")):
            type_of_static_file = incoming_broken_as_dict["type_of_static_file"]
            static_file = incoming_broken_as_dict["static_file"]
            response = return_file_if_found(type_of_static_file, static_file)
        elif uri.startswith("/protected"):
            response = await protected_routes_routing(uri, session_token)

    elif method_type == "post":
        response = await process_post_request(incoming_broken_as_dict)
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
            "dashboard.html": dashboard_html,
        },
        "js": {
            "ping.js": ping_js,
            "datetime.js": datetime_js,
            "register.js": register_js,
            "login.js": login_js,
            "dashboard.js": dashboard_js,
        },
        "css": {
            "style.css": style_css,
            "dashboard.css": dashboard_css,
            "login.css": login_css,
            "register.css": register_css,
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
