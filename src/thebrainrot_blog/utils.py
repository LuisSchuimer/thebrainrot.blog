from flask import (
    request,
    redirect
)
from werkzeug.wrappers import Response

from jwt import decode, encode # type: ignore
from datetime import datetime, timedelta
from typing import Tuple

from thebrainrot_blog.env import SERVER_SECRET, IS_PRODUCTION
from thebrainrot_blog.backend.markdown_handler.handler_config import piece_types


"""
returns connecting ip addr over cloudflare (if server setup configured as 'production') 
or normal request ip addr (configured as 'non-production')"
"""
def get_remote_ip_addr() -> str:
    return request.headers.get("Cf-Connecting-Ip") or "" if IS_PRODUCTION else request.remote_addr or ""

"Shifts index to be correct after removal/addition of multpile others"
def index_offset(to_be_offset: Tuple[int,int], indexes: list[Tuple[int,int]], removal: bool = True) -> Tuple[int,int]:
    # indexes refering to indexes that are to be removed
    # to_be_offset refers to a index that needs to be offset
    for index in indexes:
        if index[1] <= to_be_offset[0]:
            offset = index[1] - index[0]
            if not removal: offset = -offset
            to_be_offset = (to_be_offset[0] - offset, to_be_offset[1] - offset) 
    return to_be_offset

"Compares two styling lists and return what is absend in the first or second list"
def compare_styling_lists(first: list[piece_types], second: list[piece_types], absend_in_first: bool = False, absend_in_second: bool = False) -> list[piece_types]:
    first, second = first.copy(), second.copy()
    if first == second: return []

    absend: list[piece_types] = list()

    for item in second if absend_in_first else first:
        if item in first if absend_in_first else second: (first if absend_in_first else second).remove(item); continue
        absend.append(item)

    return absend

"Checks if user is logged in and returns the login state"
def logged_in() -> bool | None:
    if not (jwt_token := request.cookies.get("jwt_token")): return False
    decoded = decode(jwt_token, SERVER_SECRET, algorithms=["HS256"])
    if decoded["associated_ipaddr"] == get_remote_ip_addr() and datetime.strptime(decoded["valid_till"], r"%Y %m %d %H %M %S") > datetime.now(): 
        return True
    return None

"Ensures that the path can only be accessed when jwt-token and its values are expected"
def login_required(path): # type: ignore
    def myinner(*args, **kwargs): # type: ignore
        match logged_in():
            case True: return path(*args, **kwargs) # type: ignore
            case False: return redirect("/login")
            case None: return del_jwt_cookie()
    return myinner # type: ignore

"Sets a new jwt token as a cookie when called and redirects to admin page"
def set_jwt_cookie() -> Response:
    response = redirect("/admin")
    expire_date = datetime.now() + timedelta(minutes=30)
    response.set_cookie("jwt_token", encode({
        "associated_ipaddr": get_remote_ip_addr(),
        "valid_till": expire_date.strftime(r"%Y %m %d %H %M %S")
    }, SERVER_SECRET, algorithm="HS256"), expires=expire_date, secure=True, httponly=True, samesite="strict")

    return response

"Delete jwt token cookie when called and redirects to the login form"
def del_jwt_cookie() -> Response:
    resp = redirect("/login")
    resp.delete_cookie("jwt_token")

    return resp
