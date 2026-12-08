import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.conversation_turn import (
    _process_audio_turn as _process_audio_turn,
)
from app.api.conversation_turn import (
    router as conversation_turn_router,
)
from app.db.session import get_db
from app.schemas.conversation import ConversationCreate, ConversationResponse
from app.services.conversation_services import ConversationServices

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


@router.post(
    "/",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    conversation_data: ConversationCreate,
    db: Session = Depends(get_db),
):
    try:
        return ConversationServices.create_conversation(
            db=db,
            room_id=conversation_data.room_id,
            guest_language=conversation_data.guest_language,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse,
    status_code=status.HTTP_200_OK,
)
def get_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    conversation = ConversationServices.get_active_conversation(
        db=db,
        conversation_id=conversation_id,
    )
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active conversation not found",
        )

    return conversation


@router.get(
    "/",
    status_code=status.HTTP_200_OK,
)
def get_all_conversations(
    db: Session = Depends(get_db),
):
    conversations = ConversationServices.get_all_conversations(db=db)
    if conversations is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active conversation not found",
        )

    return conversations


@router.post(
    "/{conversation_id}/end",
    response_model=ConversationResponse,
    status_code=status.HTTP_200_OK,
)
def end_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    conversation = ConversationServices.end_conversation(
        db=db,
        conversation_id=conversation_id,
    )
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active conversation not found",
        )

    return conversation


router.include_router(conversation_turn_router)
