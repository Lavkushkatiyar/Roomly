import { useCallback, useEffect, useRef, useState } from "react";

import { AudioWaveform } from "./AudioWaveform";
import { CallStatus } from "./CallStatus";
import { GuestActivity } from "./GuestActivity";
import { GuestOnboardingModal } from "./GuestOnboardingModal";
import { GreetingSection } from "./GreetingSection";
import { IngestionResults } from "./IngestionResults";
import { VoiceControl } from "./VoiceControl";
import { useAudioRecorder } from "../hooks/useAudioRecorder";
import { useConversationTurn } from "../hooks/useConversationTurn";
import { useServiceRequests } from "../hooks/useServiceRequests";
import { playAudioBlob } from "../utils/audioPlayback";
import { playGreetingChime } from "../utils/greetingChime";
import {
  hasGuestSkippedOnboarding,
  saveGuestOnboardingPreference,
} from "../utils/guestOnboarding";
import { synthesizeNaturalMessage } from "../utils/naturalSpeech";
import "./guest-call.css";

const MINIMUM_GREETING_RING_MS = 600;
export function GuestCallScreen({
  roomId,
  guestLanguage,
  isGuideOpen = false,
  onGuideClose,
}) {
  const [showOnboarding, setShowOnboarding] = useState(
    () => !hasGuestSkippedOnboarding(roomId),
  );
  const [onboardingError, setOnboardingError] = useState(null);
  const [isGreeting, setIsGreeting] = useState(false);
  const [greetingError, setGreetingError] = useState(null);
  const greetingControllerRef = useRef(null);
  const greetingAudioRef = useRef(null);
  const greetingSynthesisRef = useRef(null);
  const conversationStartedRef = useRef(false);
  const {
    status: recorderStatus,
    errorMessage: recordingError,
    audioBlob,
    startRecording,
    stopRecording,
  } = useAudioRecorder();
  const startListeningAfterReply = useCallback(
    () => startRecording(),
    [startRecording],
  );
  const {
    requests,
    status: requestsStatus,
    errorMessage: requestsError,
    reload: reloadRequests,
  } = useServiceRequests(roomId);
  const {
    status: ingestionStatus,
    errorMessage: ingestionError,
    result,
    speechBlob,
    submitRecording,
    playResponse,
  } = useConversationTurn({
    roomId,
    guestLanguage,
    onResponseFinished: startListeningAfterReply,
    onConfirmed: reloadRequests,
  });
  const submittedBlobRef = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    const synthesis = synthesizeNaturalMessage(guestLanguage, "greeting", {
      signal: controller.signal,
    });
    greetingSynthesisRef.current = synthesis;
    synthesis
      .then((audio) => {
        if (!controller.signal.aborted) {
          greetingAudioRef.current = audio;
        }
      })
      .catch((error) => {
        if (!controller.signal.aborted) {
          console.warn("Could not prepare the guest greeting.", error);
        }
      })
      .finally(() => {
        if (greetingSynthesisRef.current === synthesis) {
          greetingSynthesisRef.current = null;
        }
      });

    return () => {
      controller.abort();
      greetingAudioRef.current = null;
      if (greetingSynthesisRef.current === synthesis) {
        greetingSynthesisRef.current = null;
      }
      greetingControllerRef.current?.abort();
    };
  }, [guestLanguage]);

  const startConversationWithGreeting = useCallback(async () => {
    if (conversationStartedRef.current) {
      return;
    }

    conversationStartedRef.current = true;
    greetingControllerRef.current?.abort();
    const controller = new AbortController();
    greetingControllerRef.current = controller;
    setIsGreeting(true);
    setGreetingError(null);

    const ringController = new AbortController();
    const ringStartedAt = performance.now();
    const ringPlayback = playGreetingChime({
      signal: ringController.signal,
    }).catch((error) => {
      if (!ringController.signal.aborted) {
        console.warn("Could not play the greeting ring.", error);
      }
    });
    let greetingAudio;
    try {
      greetingAudio = greetingAudioRef.current;
      if (!greetingAudio && greetingSynthesisRef.current) {
        try {
          greetingAudio = await greetingSynthesisRef.current;
        } catch {
          if (controller.signal.aborted) {
            return;
          }
        }
      }

      if (!greetingAudio && !controller.signal.aborted) {
        greetingAudio = await synthesizeNaturalMessage(
          guestLanguage,
          "greeting",
          { signal: controller.signal },
        );
      }

      if (greetingAudio && !controller.signal.aborted) {
        greetingAudioRef.current = greetingAudio;
      }
    } catch (error) {
      if (controller.signal.aborted) {
        return;
      }

      setGreetingError(
        error instanceof Error
          ? `Greeting playback failed: ${error.message}`
          : "Greeting playback failed.",
      );
    } finally {
      const remainingRingDuration =
        MINIMUM_GREETING_RING_MS - (performance.now() - ringStartedAt);
      if (remainingRingDuration > 0 && !controller.signal.aborted) {
        await new Promise((resolve) =>
          window.setTimeout(resolve, remainingRingDuration),
        );
      }
      ringController.abort();
      await ringPlayback;
    }

    if (controller.signal.aborted) {
      return;
    }

    if (greetingAudio) {
      try {
        await playAudioBlob(greetingAudio, { signal: controller.signal });
      } catch (error) {
        if (controller.signal.aborted) {
          return;
        }
        setGreetingError(
          error instanceof Error
            ? `Greeting playback failed: ${error.message}`
            : "Greeting playback failed.",
        );
      }
    }

    if (controller.signal.aborted) {
      return;
    }

    setIsGreeting(false);
    await startRecording();
  }, [guestLanguage, startRecording]);

  const rememberOnboardingChoice = useCallback(
    (doNotShowAgain) => {
      if (!doNotShowAgain) {
        setOnboardingError(null);
        return true;
      }

      try {
        saveGuestOnboardingPreference(roomId);
        setOnboardingError(null);
        return true;
      } catch (error) {
        setOnboardingError(
          error instanceof Error
            ? `Could not save this preference: ${error.message}`
            : "Could not save this preference. Please try again.",
        );
        return false;
      }
    },
    [roomId],
  );

  const handleOnboardingEnter = useCallback(
    (doNotShowAgain) => {
      return rememberOnboardingChoice(doNotShowAgain);
    },
    [rememberOnboardingChoice],
  );

  const handleOnboardingSkip = useCallback(
    (doNotShowAgain) => rememberOnboardingChoice(doNotShowAgain),
    [rememberOnboardingChoice],
  );
  const handleOnboardingClosed = useCallback(
    () => {
      setShowOnboarding(false);
      onGuideClose?.();
    },
    [onGuideClose],
  );

  useEffect(() => {
    if (ingestionStatus === "conversation_ended") {
      conversationStartedRef.current = false;
    }
  }, [ingestionStatus]);

  useEffect(() => {
    if (
      recorderStatus !== "recorded" ||
      !audioBlob ||
      submittedBlobRef.current === audioBlob
    ) {
      return;
    }

    submittedBlobRef.current = audioBlob;
    void submitRecording(audioBlob);
  }, [
    audioBlob,
    recorderStatus,
    submitRecording,
  ]);

  const toggleRecording = () => {
    if (
      ingestionStatus === "conversation_ended" &&
      !conversationStartedRef.current
    ) {
      void startConversationWithGreeting();
      return;
    }

    setGreetingError(null);

    if (!conversationStartedRef.current) {
      void startConversationWithGreeting();
      return;
    }

    if (recorderStatus === "recording") {
      stopRecording();
      return;
    }

    if (
      ingestionStatus === "uploading" ||
      ingestionStatus === "speaking" ||
      ingestionStatus === "confirming" ||
      ingestionStatus === "saving"
    ) {
      return;
    }

    if (ingestionStatus === "error" && audioBlob) {
      void submitRecording(audioBlob);
      return;
    }

    submittedBlobRef.current = null;
    void startRecording();
  };

  const recorderIsActive = [
    "requesting",
    "recording",
    "processing",
  ].includes(recorderStatus);
  const status = recorderIsActive
    ? recorderStatus
    : isGreeting
      ? "greeting"
      : ingestionStatus !== "idle"
        ? ingestionStatus
        : recorderStatus;
  const isProcessing = [
    "processing",
    "uploading",
    "acknowledging",
    "confirming",
    "saving",
  ].includes(status);
  const errorMessage = ingestionError ?? greetingError ?? recordingError;

  return (
    <main className="guest-call" aria-labelledby="guest-call-title">
      <div className="guest-call__content">
        <GreetingSection />
        <section
          className="guest-call__interaction"
          id="voice-dial"
          aria-label="Voice call"
        >
          <VoiceControl
            status={status}
            onToggle={toggleRecording}
            disabled={[
              "uploading",
              "acknowledging",
              "speaking",
              "confirming",
              "saving",
            ].includes(ingestionStatus) || isGreeting}
            retryUpload={ingestionStatus === "error" && Boolean(audioBlob)}
          />
          <AudioWaveform
            active={status === "recording" || isProcessing}
            processing={isProcessing}
          />
          <CallStatus
            status={status}
            errorMessage={errorMessage}
            retrying={ingestionStatus === "error" && Boolean(audioBlob)}
          />
          {speechBlob && (
            <button
              className="call-status__play"
              type="button"
              onClick={playResponse}
              disabled={
                recorderIsActive ||
                ["uploading", "acknowledging", "speaking"].includes(
                  ingestionStatus,
                )
              }
            >
              Play response
            </button>
          )}
        </section>
        <IngestionResults result={result} />
        <GuestActivity
          requests={requests}
          requestsStatus={requestsStatus}
          requestsError={requestsError}
          onRetryRequests={() => void reloadRequests()}
        />
      </div>
      {(showOnboarding || isGuideOpen) && (
        <GuestOnboardingModal
          errorMessage={onboardingError}
          onEnter={handleOnboardingEnter}
          onClosed={handleOnboardingClosed}
          onSkip={handleOnboardingSkip}
        />
      )}
    </main>
  );
}
