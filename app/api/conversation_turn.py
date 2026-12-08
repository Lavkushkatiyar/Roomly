import base64
import logging
import time
import uuid
from dataclasses import dataclass

import httpx
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.conversation_responses import (
    CONFIRMATION_RESPONSES,
    CONVERSATION_CLOSING_RESPONSES,
    PENDING_CONFIRMATION_RESPONSES,
)
from app.db.models.conversation import Conversation
from app.db.models.enums import GuestLanguage
from app.db.session import get_db
from app.providers.gnani.client import GnaniAPIError
from app.providers.gnani.dependencies import get_gnani_stt, get_gnani_tts
from app.providers.gnani.stt import GnaniSTT
from app.providers.gnani.text_to_speech import GnaniTTS
from app.providers.reasoning.base import ReasoningProvider
from app.providers.reasoning.llm_factory import get_reasoning_provider
from app.schemas.assistant import AssistantResponse
from app.schemas.conversation_turn import (
    ConversationIntent,
    ConversationTurnAudio,
    ConversationTurnProcessingResult,
    ConversationTurnResponse,
    ConversationTurnResult,
)
from app.schemas.providers.gnani import SpeechGenerationResult
from app.schemas.task_extraction import ProposedServiceRequest
from app.services.conversation_services import ConversationServices
from app.services.service_requests import ServiceRequestServices
from app.services.tts_service import TTSService
from app.services.voice_ingestion import VoiceIngestionServices

logger = logging.getLogger(__name__)
router = APIRouter()


@dataclass
class _TurnState:
    result: ConversationTurnProcessingResult
    turn: ConversationTurnResult
    conversation_ended: bool
    confirmed_raw_input_id: uuid.UUID | None
    pending_raw_input_id: uuid.UUID | None
    pending_tasks: list[ProposedServiceRequest]


async def _ingest_audio_turn(
    *,
    conversation: Conversation,
    audio: UploadFile,
    db: Session,
    stt_provider: GnaniSTT,
    reasoning_provider: ReasoningProvider,
) -> ConversationTurnProcessingResult:
    try:
        audio_data = await audio.read()
        logger.info(
            "Conversation turn received | conversation_id=%s room_id=%s "
            "language=%s audio_bytes=%d",
            conversation.id,
            conversation.room_id,
            conversation.guest_language.value,
            len(audio_data),
        )

        ingestion_service = VoiceIngestionServices(
            stt_provider=stt_provider,
            reasoning_provider=reasoning_provider,
        )

        return await ingestion_service.process_conversation_turn(
            db=db,
            audio=audio_data,
            filename=audio.filename or "recording.wav",
            room_id=conversation.room_id,
            guest_language=conversation.guest_language,
            conversation_id=conversation.id,
        )

    except httpx.HTTPError as exc:
        logger.exception(
            "Conversation speech or reasoning provider failed | conversation_id=%s",
            conversation.id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Conversation processing service failed.",
        ) from exc
    except GnaniAPIError as exc:
        logger.exception(
            "Conversation speech provider failed | conversation_id=%s",
            conversation.id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Conversation processing service failed.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    finally:
        await audio.close()


def _resolve_turn_state(
    *,
    conversation: Conversation,
    result: ConversationTurnProcessingResult,
    pending_raw_input_id: uuid.UUID | None,
    pending_tasks: list[ProposedServiceRequest],
) -> _TurnState:
    turn = result.turn
    if turn.intent == ConversationIntent.END_CONVERSATION and pending_tasks:
        turn = turn.model_copy(
            update={
                "intent": ConversationIntent.UNCLEAR,
                "tasks": [],
                "assistant_response": AssistantResponse(
                    text=PENDING_CONFIRMATION_RESPONSES[conversation.guest_language],
                    language=conversation.guest_language.value,
                ),
            }
        )
        result = result.model_copy(update={"turn": turn})

    conversation_ended = (
        turn.intent == ConversationIntent.END_CONVERSATION and not turn.tasks
    )
    confirmed_raw_input_id = None

    if turn.intent == ConversationIntent.CONFIRMATION:
        if pending_tasks:
            turn = turn.model_copy(update={"tasks": pending_tasks})
            turn = turn.model_copy(
                update={
                    "assistant_response": AssistantResponse(
                        text=CONFIRMATION_RESPONSES[conversation.guest_language],
                        language=conversation.guest_language.value,
                    )
                }
            )
            result = result.model_copy(update={"turn": turn})
            confirmed_raw_input_id = pending_raw_input_id
            pending_tasks = []
            pending_raw_input_id = None
            conversation_ended = True
        else:
            turn = turn.model_copy(
                update={
                    "intent": ConversationIntent.UNCLEAR,
                    "tasks": [],
                }
            )
            result = result.model_copy(update={"turn": turn})
            pending_raw_input_id = None
    elif conversation_ended:
        turn = turn.model_copy(
            update={
                "assistant_response": AssistantResponse(
                    text=CONVERSATION_CLOSING_RESPONSES[conversation.guest_language],
                    language=conversation.guest_language.value,
                )
            }
        )
        result = result.model_copy(update={"turn": turn})
    elif turn.intent == ConversationIntent.REJECTION:
        pending_tasks = []
        pending_raw_input_id = None
    elif turn.intent in (
        ConversationIntent.NEW_REQUEST,
        ConversationIntent.MODIFICATION,
    ):
        pending_tasks = turn.tasks
        pending_raw_input_id = result.raw_input.id if turn.tasks else None

    if conversation_ended:
        pending_tasks = []
        pending_raw_input_id = None

    return _TurnState(
        result=result,
        turn=turn,
        conversation_ended=conversation_ended,
        confirmed_raw_input_id=confirmed_raw_input_id,
        pending_raw_input_id=pending_raw_input_id,
        pending_tasks=pending_tasks,
    )


async def _generate_turn_speech(
    *,
    conversation: Conversation,
    turn: ConversationTurnResult,
    tts_provider: GnaniTTS,
) -> SpeechGenerationResult:
    try:
        started_at = time.perf_counter()
        logger.info(
            "TTS layer started | conversation_id=%s language=%s intent=%s",
            conversation.id,
            conversation.guest_language.value,
            turn.intent.value,
        )
        speech = await TTSService(provider=tts_provider).generate_speech(
            assistant_response=turn.assistant_response,
        )
        logger.info(
            "TTS layer passed | conversation_id=%s audio_bytes=%d duration_ms=%.0f",
            conversation.id,
            len(speech.audio_data),
            (time.perf_counter() - started_at) * 1000,
        )
        return speech
    except (GnaniAPIError, httpx.HTTPError, ValueError) as exc:
        logger.exception(
            "Conversation response speech generation failed | conversation_id=%s",
            conversation.id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Speech generation service failed.",
        ) from exc


def _persist_turn(
    *,
    conversation: Conversation,
    db: Session,
    state: _TurnState,
) -> None:
    turn = state.turn
    if turn.intent == ConversationIntent.CONFIRMATION and turn.tasks:
        logger.info(
            "Service-request persistence started | conversation_id=%s request_count=%d",
            conversation.id,
            len(turn.tasks),
        )
        ServiceRequestServices.create_service_requests(
            db=db,
            raw_input_id=state.confirmed_raw_input_id or state.result.raw_input.id,
            requests=turn.tasks,
            commit=False,
        )
        logger.info(
            "Service-request persistence staged | conversation_id=%s request_count=%d",
            conversation.id,
            len(turn.tasks),
        )

    ConversationServices.save_turn_message(
        db=db,
        conversation_id=conversation.id,
        content=turn.assistant_response.text,
        pending_tasks=state.pending_tasks,
        pending_raw_input_id=state.pending_raw_input_id,
    )
    logger.info(
        "Assistant turn persisted | conversation_id=%s intent=%s pending_tasks=%d",
        conversation.id,
        turn.intent.value,
        len(state.pending_tasks),
    )

    if turn.intent == ConversationIntent.CONFIRMATION and turn.tasks:
        logger.info(
            "Confirmed service requests committed | conversation_id=%s "
            "request_count=%d",
            conversation.id,
            len(turn.tasks),
        )

    if state.conversation_ended:
        ended_conversation = ConversationServices.end_conversation(
            db=db,
            conversation_id=conversation.id,
        )
        if ended_conversation is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Conversation could not be ended.",
            )
        logger.info("Conversation closed | conversation_id=%s", conversation.id)


async def _process_audio_turn(
    *,
    conversation: Conversation,
    audio: UploadFile,
    db: Session,
    stt_provider: GnaniSTT,
    reasoning_provider: ReasoningProvider,
    tts_provider: GnaniTTS,
) -> ConversationTurnResponse:
    started_at = time.perf_counter()

    result = await _ingest_audio_turn(
        conversation=conversation,
        audio=audio,
        db=db,
        stt_provider=stt_provider,
        reasoning_provider=reasoning_provider,
    )
    pending_raw_input_id, pending_tasks = ConversationServices.get_pending_proposal(
        db=db,
        conversation_id=conversation.id,
    )
    state = _resolve_turn_state(
        conversation=conversation,
        result=result,
        pending_raw_input_id=pending_raw_input_id,
        pending_tasks=pending_tasks,
    )
    speech = await _generate_turn_speech(
        conversation=conversation,
        turn=state.turn,
        tts_provider=tts_provider,
    )
    _persist_turn(conversation=conversation, db=db, state=state)

    logger.info(
        "Conversation turn ready | conversation_id=%s intent=%s ended=%s "
        "duration_ms=%.0f",
        conversation.id,
        state.turn.intent.value,
        state.conversation_ended,
        (time.perf_counter() - started_at) * 1000,
    )
    return ConversationTurnResponse(
        conversation_id=conversation.id,
        conversation_ended=state.conversation_ended,
        raw_input=state.result.raw_input,
        turn=state.turn,
        audio=ConversationTurnAudio(
            audio_base64=base64.b64encode(speech.audio_data).decode("ascii"),
            content_type=speech.content_type,
        ),
    )


@router.post(
    "/turns",
    response_model=ConversationTurnResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_or_continue_conversation_turn(
    audio: UploadFile = File(...),
    room_id: uuid.UUID = Form(...),
    guest_language: GuestLanguage = Form(...),
    conversation_id: uuid.UUID | None = Form(default=None),
    db: Session = Depends(get_db),
    stt_provider: GnaniSTT = Depends(get_gnani_stt),
    reasoning_provider: ReasoningProvider = Depends(get_reasoning_provider),
    tts_provider: GnaniTTS = Depends(get_gnani_tts),
):
    if conversation_id is None:
        try:
            conversation = ConversationServices.create_conversation(
                db=db,
                room_id=room_id,
                guest_language=guest_language,
            )
        except ValueError as exc:
            await audio.close()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
    else:
        conversation = ConversationServices.get_active_conversation(
            db=db,
            conversation_id=conversation_id,
        )
        if conversation is None:
            await audio.close()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Active conversation not found.",
            )
        if (
            conversation.room_id != room_id
            or conversation.guest_language != guest_language
        ):
            await audio.close()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Room and language must match the active conversation.",
            )

    return await _process_audio_turn(
        conversation=conversation,
        audio=audio,
        db=db,
        stt_provider=stt_provider,
        reasoning_provider=reasoning_provider,
        tts_provider=tts_provider,
    )


@router.post(
    "/{conversation_id}/turns",
    response_model=ConversationTurnResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation_turn(
    conversation_id: uuid.UUID,
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
    stt_provider: GnaniSTT = Depends(get_gnani_stt),
    reasoning_provider: ReasoningProvider = Depends(get_reasoning_provider),
    tts_provider: GnaniTTS = Depends(get_gnani_tts),
):
    conversation = ConversationServices.get_active_conversation(
        db=db,
        conversation_id=conversation_id,
    )
    if conversation is None:
        await audio.close()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active conversation not found.",
        )

    return await _process_audio_turn(
        conversation=conversation,
        audio=audio,
        db=db,
        stt_provider=stt_provider,
        reasoning_provider=reasoning_provider,
        tts_provider=tts_provider,
    )
