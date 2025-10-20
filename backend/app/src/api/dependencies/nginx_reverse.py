from ipaddress import IPv4Address
from typing import Annotated

from fastapi import Depends, Request


def get_nginx_reverse_ip(request: Request):
    if "x-forwarded-for" in request.headers:
        return request.headers["x-forwarded-for"].split(",")[0].strip()
    elif "x-real-ip" in request.headers:
        return request.headers["x-real-ip"]
    else:
        if request.client is not None:
            return IPv4Address(request.client.host)
        else:
            return IPv4Address("127.0.0.1")


NginxDep = Annotated[IPv4Address, Depends(get_nginx_reverse_ip)]
