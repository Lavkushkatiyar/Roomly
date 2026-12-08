import { useCallback, useEffect, useRef, useState } from "react";

import { playAudioBlob } from "../../utils/audioPlayback";
import { playGreetingChime } from "../../utils/greetingChime";
import { synthesizeNaturalMessage } from "../../utils/naturalSpeech";

const MINIMUM_GREETING_RING_MS = 600;

export function useGuestGreeting({ guestLanguage, startRecording }) {
  const [isGreeting, setIsGreeting] = useState(false);
  const [greetingError, setGreetingError] = useState(null);
  const greetingControllerRef = useRef(null);
  const greetingAudioRef = useRef(null);
  const greetingSynthesisRef = useRef(null);
  const conversationStartedRef = useRef(false);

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

  return {
    conversationStartedRef,
    greetingError,
    isGreeting,
    setGreetingError,
    startConversationWithGreeting,
  };
}
