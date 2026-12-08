import { useCallback, useEffect, useRef, useState } from "react";

function getMicrophoneReadiness(permissionState, hasInputDevice) {
  if (permissionState === "denied") {
    return {
      state: "error",
      permissionState,
      label: "Microphone access is blocked in browser settings",
    };
  }

  if (permissionState === "granted") {
    return hasInputDevice
      ? { state: "ready", permissionState, label: "Microphone ready" }
      : {
          state: "error",
          permissionState,
          label: "No microphone detected",
        };
  }

  if (permissionState === "prompt") {
    return hasInputDevice
      ? {
          state: "waiting",
          permissionState,
          label: "Microphone detected · access needed",
        }
      : {
          state: "waiting",
          permissionState,
          label: "Microphone access will be checked when you begin",
        };
  }

  return hasInputDevice
    ? { state: "waiting", permissionState, label: "Microphone detected" }
    : {
        state: "waiting",
        permissionState,
        label: "Microphone readiness will be checked when you begin",
      };
}

export function useMicrophoneReadiness() {
  const [readiness, setReadiness] = useState({
    state: "checking",
    permissionState: "unknown",
    label: "Checking microphone status",
  });
  const [isRequesting, setIsRequesting] = useState(false);
  const permissionStatusRef = useRef(null);

  const refreshReadiness = useCallback(async () => {
    const mediaDevices = navigator.mediaDevices;

    if (!mediaDevices?.getUserMedia) {
      const unsupported = {
        state: "error",
        permissionState: "unknown",
        label: "Microphone recording is not supported by this browser",
      };
      setReadiness(unsupported);
      return unsupported;
    }

    let permissionState = "unknown";
    if (navigator.permissions?.query) {
      try {
        const permissionStatus = await navigator.permissions.query({
          name: "microphone",
        });
        permissionStatusRef.current = permissionStatus;
        permissionState = permissionStatus.state;
      } catch {
        permissionState = "unknown";
      }
    }

    try {
      const devices = await mediaDevices.enumerateDevices();
      const currentReadiness = getMicrophoneReadiness(
        permissionState,
        devices.some((device) => device.kind === "audioinput"),
      );
      setReadiness(currentReadiness);
      return currentReadiness;
    } catch {
      const currentReadiness = {
        state: permissionState === "denied" ? "error" : "waiting",
        permissionState,
        label:
          permissionState === "denied"
            ? "Microphone access is blocked in browser settings"
            : "Microphone readiness will be checked when you begin",
      };
      setReadiness(currentReadiness);
      return currentReadiness;
    }
  }, []);

  const requestMicrophoneAccess = useCallback(async () => {
    if (
      readiness.permissionState === "denied" ||
      !navigator.mediaDevices?.getUserMedia
    ) {
      return;
    }

    setIsRequesting(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const hasAudioTrack = stream.getAudioTracks().length > 0;
      stream.getTracks().forEach((track) => track.stop());

      if (hasAudioTrack) {
        setReadiness({
          state: "ready",
          permissionState: "granted",
          label: "Microphone ready",
        });
      } else {
        setReadiness({
          state: "error",
          permissionState: "granted",
          label: "No microphone detected",
        });
      }
    } catch (error) {
      const denied = ["NotAllowedError", "SecurityError"].includes(error?.name);
      const missing = error?.name === "NotFoundError";
      setReadiness({
        state: "error",
        permissionState: denied ? "denied" : readiness.permissionState,
        label: denied
          ? "Access blocked · allow microphone in browser settings"
          : missing
            ? "No microphone detected"
            : "Could not check microphone · try again",
      });
    } finally {
      setIsRequesting(false);
    }
  }, [readiness.permissionState]);

  useEffect(() => {
    let active = true;
    const updateReadiness = async () => {
      const currentReadiness = await refreshReadiness();
      if (!active) {
        return;
      }
      if (permissionStatusRef.current) {
        permissionStatusRef.current.onchange = () => {
          void refreshReadiness();
        };
      }
      return currentReadiness;
    };

    void updateReadiness();

    return () => {
      active = false;
      if (permissionStatusRef.current) {
        permissionStatusRef.current.onchange = null;
      }
    };
  }, [refreshReadiness]);

  return { readiness, isRequesting, requestMicrophoneAccess };
}
