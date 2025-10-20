from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status, Depends, Query, Request
from linebot.v3.exceptions import InvalidSignatureError
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import RedirectResponse
from src.service import LineHandlerServiceDep

router = APIRouter(
    prefix=f"/{Path(__file__).stem}",
    tags=[Path(__file__).stem],
    responses={404: {"description": "NotFound"}},
)


@router.post("/{channel_id}/callback", summary="LINE Bot Callback")
async def line_bot_callback(
    x_line_signature: Annotated[str, Header()],
    channel_id: str,
    line_handler_service: LineHandlerServiceDep,
    request: Request,
):
    try:
        await line_handler_service.process_webhook(
            channel_id=channel_id,
            body=(await request.body()).decode(),
            x_line_signature=x_line_signature,
        )
    except InvalidSignatureError as ex:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ex.message)

    return "OK"


@router.post("/link", summary="LINE 帳號綁定")
async def link_line_account(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    line_handler_service: LineHandlerServiceDep,
    link_token: Annotated[str, Query()],
):
    nonce = await line_handler_service.link_line_account(form_data=form_data)
    return RedirectResponse(
        url=f"https://access.line.me/dialog/bot/accountLink?linkToken={link_token}&nonce={nonce}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
