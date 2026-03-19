from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.models.schemas import (
    ChatHistoryResponse,
    ChatMessageRequest,
    ChatMessageResponse,
    StartChatRequest,
    StartChatResponse,
)
from app.services.dialog_service import (
    DialogService,
    InvalidRequestError,
    UnknownUserError,
    get_dialog_service,
)


router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/start", response_model=StartChatResponse)
def start_chat(
    payload: StartChatRequest,
    dialog_service: DialogService = Depends(get_dialog_service),
) -> StartChatResponse:
    try:
        return dialog_service.start_chat(payload.user_id)
    except UnknownUserError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidRequestError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/message", response_model=ChatMessageResponse)
def send_message(
    payload: ChatMessageRequest,
    dialog_service: DialogService = Depends(get_dialog_service),
) -> ChatMessageResponse:
    try:
        return dialog_service.handle_message(payload.user_id, payload.message)
    except UnknownUserError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidRequestError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/history/{user_id}", response_model=ChatHistoryResponse)
def get_history(
    user_id: str,
    dialog_service: DialogService = Depends(get_dialog_service),
) -> ChatHistoryResponse:
    try:
        return dialog_service.get_history(user_id=user_id)
    except UnknownUserError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidRequestError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
