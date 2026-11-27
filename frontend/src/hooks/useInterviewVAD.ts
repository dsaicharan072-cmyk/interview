import { useEffect, useRef, useState, useCallback } from 'react';

/**
 * Voice Activity Detection (VAD) & Audio Capture Hook (SPEC.md §8.4, §8.7)
 * Provides automatic silence/speech detection and push-to-talk manual speech controls.
 * Seamlessly works across Chrome, Safari (macOS), Firefox, and mobile browsers.
 */

export interface VADHookProps {
  onUtterance: (base64Audio: string, mimeType: string) => void;
  onBargeIn?: () => void;
  enabled?: boolean;
}

export function useInterviewVAD({ onUtterance, onBargeIn, enabled = true }: VADHookProps) {
  const [isListening, setIsListening] = useState(false);
  const [userSpeaking, setUserSpeaking] = useState(false);
  const [vadError, setVadError] = useState<string | null>(null);

  // References to avoid stale closures in event listeners
  const enabledRef = useRef(enabled);
  const onUtteranceRef = useRef(onUtterance);
  const onBargeInRef = useRef(onBargeIn);
  const userSpeakingRef = useRef(false);

  useEffect(() => {
    enabledRef.current = enabled;
    onUtteranceRef.current = onUtterance;
    onBargeInRef.current = onBargeIn;
  }, [enabled, onUtterance, onBargeIn]);

  useEffect(() => {
    userSpeakingRef.current = userSpeaking;
  }, [userSpeaking]);

  const streamRef = useRef<MediaStream | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const mimeTypeRef = useRef<string>('audio/webm');
  const audioCtxRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const checkIntervalRef = useRef<any>(null);
  const silenceTimerRef = useRef<any>(null);
  const consecutiveVoiceFramesRef = useRef(0);

  // Determine supported MediaRecorder mimeType for the current browser
  const getSupportedMimeType = (): string => {
    if (typeof MediaRecorder === 'undefined') return '';
    if (typeof MediaRecorder.isTypeSupported !== 'function') return 'audio/webm';
    const candidates = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/ogg;codecs=opus',
      'audio/mp4',
      'audio/aac',
      '',
    ];
    for (const t of candidates) {
      if (!t || MediaRecorder.isTypeSupported(t)) return t;
    }
    return '';
  };

  // Stop current utterance recording and dispatch audio payload
  const finishUtterance = useCallback(() => {
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }
    consecutiveVoiceFramesRef.current = 0;

    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      try {
        mediaRecorderRef.current.stop();
      } catch (err) {
        console.warn('[VAD] Error stopping mediaRecorder:', err);
      }
    }
    setUserSpeaking(false);
    userSpeakingRef.current = false;
  }, []);

  // Start recording an utterance chunk
  const beginUtterance = useCallback(() => {
    if (userSpeakingRef.current) return;

    if (onBargeInRef.current) {
      onBargeInRef.current();
    }

    setUserSpeaking(true);
    userSpeakingRef.current = true;

    // Start recorder if active stream exists
    if (mediaRecorderRef.current) {
      audioChunksRef.current = [];
      if (mediaRecorderRef.current.state === 'inactive') {
        try {
          mediaRecorderRef.current.start(200);
        } catch (err) {
          console.warn('[VAD] Failed to start MediaRecorder:', err);
        }
      }
    }
  }, []);

  // Setup local audio level analyzer for hands-free VAD
  const setupAudioAnalyzer = useCallback((stream: MediaStream) => {
    try {
      const AudioCtxClass = window.AudioContext || (window as any).webkitAudioContext;
      if (!AudioCtxClass) return;

      const audioCtx = new AudioCtxClass();
      if (typeof audioCtx.createMediaStreamSource !== 'function' || typeof audioCtx.createAnalyser !== 'function') {
        return;
      }
      audioCtxRef.current = audioCtx;

      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 512;
      analyser.smoothingTimeConstant = 0.4;
      source.connect(analyser);
      analyserRef.current = analyser;

      const bufferLength = analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);

      if (checkIntervalRef.current) clearInterval(checkIntervalRef.current);

      checkIntervalRef.current = setInterval(() => {
        if (!analyserRef.current) return;
        analyserRef.current.getByteFrequencyData(dataArray);

        let sum = 0;
        for (let i = 0; i < bufferLength; i++) {
          sum += dataArray[i];
        }
        const avg = sum / bufferLength; // Volume range 0 to 255

        // Voice threshold (~20 / 255)
        if (avg > 20) {
          consecutiveVoiceFramesRef.current += 1;
          if (consecutiveVoiceFramesRef.current >= 2 && !userSpeakingRef.current) {
            beginUtterance();
          }
          if (silenceTimerRef.current) {
            clearTimeout(silenceTimerRef.current);
            silenceTimerRef.current = null;
          }
        } else {
          consecutiveVoiceFramesRef.current = 0;
          if (userSpeakingRef.current && !silenceTimerRef.current) {
            // Sustained silence for 1600ms triggers automatic completion
            silenceTimerRef.current = setTimeout(() => {
              if (userSpeakingRef.current) {
                finishUtterance();
              }
            }, 1600);
          }
        }
      }, 100);
    } catch (e) {
      console.warn('[VAD] AudioContext analyzer initialization skipped:', e);
    }
  }, [beginUtterance, finishUtterance]);

  // Request mic stream and initialize recorder & analyzer
  const startListening = useCallback(async () => {
    if (typeof window === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
      setVadError('Media capture not supported in this environment.');
      return;
    }

    try {
      setVadError(null);
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });

      streamRef.current = stream;
      const mime = getSupportedMimeType();
      mimeTypeRef.current = mime || 'audio/webm';

      const options: MediaRecorderOptions = mime ? { mimeType: mime } : {};
      const mediaRecorder = new MediaRecorder(stream, options);
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) {
          audioChunksRef.current.push(e.data);
        }
      };

      mediaRecorder.onstop = () => {
        const chunks = audioChunksRef.current;
        audioChunksRef.current = [];
        if (chunks.length > 0) {
          const outMime = mimeTypeRef.current || 'audio/webm';
          const audioBlob = new Blob(chunks, { type: outMime });
          if (audioBlob.size > 100) {
            const reader = new FileReader();
            reader.onloadend = () => {
              const res = reader.result as string;
              const b64 = res ? res.split(',')[1] : null;
              if (b64) {
                onUtteranceRef.current(b64, outMime);
              }
            };
            reader.readAsDataURL(audioBlob);
          }
        }
      };

      setupAudioAnalyzer(stream);
      setIsListening(true);
    } catch (err: any) {
      console.error('[VAD] Microphone permission or capture failed:', err);
      setVadError('Microphone access denied or unavailable. Please check browser permissions.');
    }
  }, [setupAudioAnalyzer]);

  // Stop listening and tear down hardware audio tracks
  const stopListening = useCallback(() => {
    if (checkIntervalRef.current) {
      clearInterval(checkIntervalRef.current);
      checkIntervalRef.current = null;
    }
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }

    if (audioCtxRef.current) {
      try {
        audioCtxRef.current.close();
      } catch (e) {
        // ignore
      }
      audioCtxRef.current = null;
    }

    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      try {
        mediaRecorderRef.current.stop();
      } catch (e) {
        // ignore
      }
      mediaRecorderRef.current = null;
    }

    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    setIsListening(false);
    setUserSpeaking(false);
    userSpeakingRef.current = false;
  }, []);

  // Explicit user trigger: Start Speaking button
  const startSpeaking = useCallback(async () => {
    if (!streamRef.current || !streamRef.current.active) {
      await startListening();
    }
    beginUtterance();
  }, [startListening, beginUtterance]);

  // Explicit user trigger: "I'm Done Speaking" button
  const manualDoneSpeaking = useCallback(() => {
    finishUtterance();
  }, [finishUtterance]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopListening();
    };
  }, [stopListening]);

  return {
    isListening,
    userSpeaking,
    vadError,
    startListening,
    stopListening,
    startSpeaking,
    manualDoneSpeaking,
  };
}
