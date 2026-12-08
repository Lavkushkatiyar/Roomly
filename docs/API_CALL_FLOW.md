# API call flow

This diagram covers API calls only. It intentionally leaves out persistence,
database, and other infrastructure layers.

```mermaid
flowchart LR
    subgraph Browser["React frontend"]
        RoomUI["Room setup"]
        TurnUI["Guest conversation"]
        SpeechUI["Greeting / scripted speech"]
        RequestsUI["Service-request list"]
        UnusedHelpers["Unused frontend API helpers"]
    end

    subgraph Roomly["Roomly FastAPI routes and services"]
        RoomAPI["GET /hotel_room/<br/>POST /hotel_room/"]
        TurnAPI["POST /conversations/turns"]
        SpeechAPI["POST /voice_generate/"]
        RequestsAPI["GET /service-requests/"]
        IngestAPI["POST /voice/ingest"]
        ConfirmAPI["POST /voice/confirm"]
        ExtractAPI["POST /task-extraction/{raw_input_id}<br/>(backend route; no current frontend caller)"]
    end

    subgraph Providers["Provider HTTP APIs"]
        GnaniSTT["Gnani Prisma STT<br/>https://api.vachana.ai/stt/v3"]
        Reasoning["Configured reasoning API<br/>Ollama: {OLLAMA_BASE_URL}/api/chat<br/>or OpenRouter: {OPENROUTER_BASE_URL}/chat/completions"]
        GnaniTTS["Gnani Timbre TTS<br/>https://api.vachana.ai/api/v1/tts/inference"]
    end

    RoomUI -->|"GET; POST if room needs creating"| RoomAPI
    TurnUI -->|"multipart audio"| TurnAPI
    SpeechUI -->|"assistant text + language"| SpeechAPI
    RequestsUI -->|"room_id, limit"| RequestsAPI

    TurnAPI -->|"audio + language"| GnaniSTT
    GnaniSTT -->|"transcript"| TurnAPI
    TurnAPI -->|"transcript + conversation context"| Reasoning
    Reasoning -->|"structured turn result"| TurnAPI
    TurnAPI -->|"approved response text"| GnaniTTS
    GnaniTTS -->|"audio bytes"| TurnAPI
    TurnAPI -->|"turn data + base64 audio"| TurnUI

    SpeechAPI -->|"speech text"| GnaniTTS
    GnaniTTS -->|"audio bytes"| SpeechAPI
    SpeechAPI -->|"audio response"| SpeechUI

    UnusedHelpers -.->|"POST /voice/ingest"| IngestAPI
    UnusedHelpers -.->|"POST /voice/confirm"| ConfirmAPI
    IngestAPI --> GnaniSTT
    IngestAPI -->|"task extraction, then response generation"| Reasoning
    ConfirmAPI --> GnaniSTT
    ExtractAPI -->|"task extraction"| Reasoning
```

## What calls what

### Current frontend-to-ROOMLY calls

These are routes used by the current UI:

| Frontend action | ROOMLY route |
|---|---|
| Look up a room; create it if not found | `GET /hotel_room/`, `POST /hotel_room/` |
| Submit a guest audio turn | `POST /conversations/turns` |
| Request a greeting or other scripted speech | `POST /voice_generate/` |
| Load service requests for a room | `GET /service-requests/` |

The frontend sends these to the configured `VITE_API_BASE_URL`. It does not
call Gnani, Ollama, or OpenRouter directly.

### ROOMLY-to-provider calls

| Triggering ROOMLY route | Backend call |
|---|---|
| `POST /conversations/turns` | Gnani STT, selected reasoning provider, then Gnani TTS |
| `POST /voice_generate/` | Gnani TTS |
| `POST /voice/ingest` | Gnani STT, then task extraction and response generation through the selected reasoning provider |
| `POST /voice/confirm` | Gnani STT |
| `POST /task-extraction/{raw_input_id}` | Task extraction through the selected reasoning provider |

`REASONING_PROVIDER` selects either Ollama or OpenRouter. Ollama's default base
URL is `http://localhost:11434`; OpenRouter's default base URL is
`https://openrouter.ai/api/v1`. Ollama may therefore be local to the backend
environment rather than an externally hosted service. Gnani and OpenRouter
are provider APIs called by the backend.

The dotted legacy paths indicate API helper functions/routes present in the
code but not called by the current frontend UI. The frontend also defines a
`POST /service-requests/batch` helper, but the current UI does not invoke it;
confirmed requests are handled within the conversation-turn route.
