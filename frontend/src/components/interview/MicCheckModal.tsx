import React, { useEffect, useRef, useState } from 'react';
import {
  Mic,
  Headphones,
  Volume2,
  CheckCircle2,
  AlertTriangle,
  Play,
  Square,
  X,
  ArrowRight,
  Keyboard,
} from 'lucide-react';

interface MicCheckModalProps {
  isOpen: boolean;
  onReady: () => void;
  onCancel: () => void;
  interviewTitle?: string;
}

export const MicCheckModal: React.FC<MicCheckModalProps> = ({
  isOpen,
  onReady,
  onCancel,
  interviewTitle = 'Technical Interview',
}) => {
  const [micStream, setMicStream] = useState<MediaStream | null>(null);
  const [micPermission, setMicPermission] = useState<'idle' | 'prompt' | 'granted' | 'denied'>('idle');
  const [audioLevel, setAudioLevel] = useState<number>(0);
  const [maxDetectedLevel, setMaxDetectedLevel] = useState<number>(0);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Test recording state
  const [isRecordingSample, setIsRecordingSample] = useState(false);
  const [sampleAudioUrl, setSampleAudioUrl] = useState<string | null>(null);
  const [isPlayingSample, setIsPlayingSample] = useState(false);

  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const animFrameRef = useRef<number | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const recordedChunksRef = useRef<Blob[]>([]);
  const audioPlayerRef = useRef<HTMLAudioElement | null>(null);

  const startMic = async () => {
    setErrorMessage(null);
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('Web Audio media devices are not supported in this browser.');
      }

      setMicPermission('prompt');
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });

      setMicStream(stream);
      setMicPermission('granted');

      // Set up AudioContext and AnalyserNode
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
      const audioCtx = new AudioCtx();
      audioContextRef.current = audioCtx;

      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      analyserRef.current = analyser;

      const source = audioCtx.createMediaStreamSource(stream);
      source.connect(analyser);

      const dataArray = new Uint8Array(analyser.frequencyBinCount);

      const updateVolume = () => {
        if (!analyserRef.current) return;
        analyserRef.current.getByteFrequencyData(dataArray);

        // Calculate Root-Mean-Square level
        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) {
          sum += dataArray[i] * dataArray[i];
        }
        const rms = Math.sqrt(sum / dataArray.length);
        const normalized = Math.min(100, Math.round((rms / 128) * 100));

        setAudioLevel(normalized);
        setMaxDetectedLevel((prev) => Math.max(prev, normalized));

        animFrameRef.current = requestAnimationFrame(updateVolume);
      };

      updateVolume();
    } catch (err: any) {
      setMicPermission('denied');
      setErrorMessage(
        err?.message || 'Microphone access was denied or not found. You can still practice seamlessly using Text Mode below.'
      );
    }
  };

  const stopMic = () => {
    if (animFrameRef.current) {
      cancelAnimationFrame(animFrameRef.current);
      animFrameRef.current = null;
    }
    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
    if (micStream) {
      micStream.getTracks().forEach((track) => track.stop());
      setMicStream(null);
    }
  };

  useEffect(() => {
    if (isOpen) {
      startMic();
    } else {
      stopMic();
    }
    return () => {
      stopMic();
    };
  }, [isOpen]);

  const handleRecordSample = () => {
    if (!micStream) return;
    try {
      recordedChunksRef.current = [];
      const recorder = new MediaRecorder(micStream);
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          recordedChunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const audioBlob = new Blob(recordedChunksRef.current, { type: 'audio/webm' });
        const url = URL.createObjectURL(audioBlob);
        setSampleAudioUrl(url);
        setIsRecordingSample(false);
      };

      recorder.start();
      setIsRecordingSample(true);

      // Record for 3 seconds then stop automatically
      setTimeout(() => {
        if (recorder.state === 'recording') {
          recorder.stop();
        }
      }, 3000);
    } catch (err: any) {
      setErrorMessage('Could not record test sample: ' + (err?.message || 'MediaRecorder failed'));
      setIsRecordingSample(false);
    }
  };

  const handlePlaySample = () => {
    if (!sampleAudioUrl) return;
    if (audioPlayerRef.current) {
      audioPlayerRef.current.src = sampleAudioUrl;
      audioPlayerRef.current.play();
      setIsPlayingSample(true);
      audioPlayerRef.current.onended = () => setIsPlayingSample(false);
    }
  };

  if (!isOpen) return null;

  const isLevelGood = maxDetectedLevel >= 15;
  const isMicReady = micPermission === 'granted';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
      <div className="w-full max-w-xl overflow-hidden rounded-3xl border border-sky-100 bg-white shadow-2xl animate-fade-in">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-sky-100 bg-gradient-to-r from-sky-50 via-white to-blue-50 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-md shadow-sky-600/20">
              <Mic className="h-5 w-5" />
            </div>
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-sky-600">
                Pre-Interview Hardware Check
              </span>
              <h3 className="text-base font-bold text-slate-800">Audio & Microphone Verification</h3>
            </div>
          </div>
          <button
            onClick={onCancel}
            aria-label="Close hardware check modal"
            className="rounded-xl p-1.5 text-slate-400 transition hover:bg-sky-50 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Body */}
        <div className="max-h-[70vh] overflow-y-auto p-6 space-y-4 text-xs text-slate-600">
          {/* Target Assessment Notice */}
          <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-3.5 flex items-center justify-between">
            <span className="text-slate-500 font-medium">Target Assessment:</span>
            <span className="font-bold text-sky-950">{interviewTitle}</span>
          </div>

          {/* Headphone Recommendation Banner */}
          <div className="rounded-2xl border border-sky-200/80 bg-sky-50 p-4">
            <div className="flex items-start gap-3">
              <Headphones className="h-5 w-5 shrink-0 text-sky-600 mt-0.5" />
              <div>
                <p className="font-bold text-sky-900 mb-0.5">Headphones Highly Recommended:</p>
                <p className="text-[11px] text-sky-800 leading-relaxed">
                  Wearing earphones or headphones eliminates audio feedback and echo, enabling accurate speech recognition and smooth barge-in during the interview.
                </p>
              </div>
            </div>
          </div>

          {/* Microphone Live Level Meter */}
          <div className="rounded-2xl border border-sky-100 bg-white p-5 space-y-3 shadow-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 font-bold text-slate-800">
                <Volume2 className="h-4 w-4 text-sky-600" />
                <span>Microphone Input Level</span>
              </div>
              <span
                className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                  isMicReady
                    ? isLevelGood
                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      : 'bg-amber-50 text-amber-700 border border-amber-200'
                    : 'bg-sky-100 text-sky-800 border border-sky-200'
                }`}
              >
                {isMicReady
                  ? isLevelGood
                    ? 'Signal Detected'
                    : 'Speak Louder'
                  : 'Text Mode Active'}
              </span>
            </div>

            {/* Visual Level Meter Bar */}
            <div className="h-3.5 w-full overflow-hidden rounded-full bg-slate-100 p-0.5 border border-slate-200">
              <div
                className={`h-full rounded-full transition-all duration-75 ${
                  audioLevel > 80
                    ? 'bg-rose-500'
                    : audioLevel > 50
                    ? 'bg-amber-500'
                    : audioLevel > 15
                    ? 'bg-emerald-500 shadow-sm'
                    : 'bg-sky-500'
                }`}
                style={{ width: `${Math.max(4, audioLevel)}%` }}
              />
            </div>

            <p className="text-[11px] text-slate-500">
              Speak a few sentences (e.g. <em>"Hello, testing my microphone 1, 2, 3"</em>) to verify audio movement.
            </p>
          </div>

          {/* Error Message if Denied */}
          {errorMessage && (
            <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-amber-900 flex items-start gap-3">
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-600" />
              <div className="space-y-1">
                <p className="font-bold text-amber-950">Notice: Microphone Unavailable</p>
                <p className="text-[11px] text-amber-800 leading-relaxed">{errorMessage}</p>
                <div className="flex gap-2 pt-1">
                  <button
                    onClick={startMic}
                    className="rounded-xl bg-amber-600 px-3 py-1 text-[11px] font-semibold text-white hover:bg-amber-500 shadow-sm"
                  >
                    Retry Permission
                  </button>
                  <button
                    onClick={onReady}
                    className="rounded-xl bg-white border border-amber-300 px-3 py-1 text-[11px] font-semibold text-amber-900 hover:bg-amber-100"
                  >
                    Continue with Text Mode
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Test Utterance Recording & Playback */}
          <div className="rounded-2xl border border-sky-100 bg-sky-50/30 p-4 space-y-3">
            <h4 className="font-bold text-slate-800 text-xs">Audio Echo & Clarity Test</h4>
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={handleRecordSample}
                disabled={!isMicReady || isRecordingSample}
                className="flex items-center gap-2 rounded-xl bg-white border border-sky-200 px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-sky-50 disabled:opacity-50"
              >
                {isRecordingSample ? (
                  <>
                    <Square className="h-3.5 w-3.5 text-rose-500 animate-pulse" />
                    Recording 3s Sample...
                  </>
                ) : (
                  <>
                    <Mic className="h-3.5 w-3.5 text-sky-600" />
                    Record 3s Test Audio
                  </>
                )}
              </button>

              {sampleAudioUrl && (
                <button
                  type="button"
                  onClick={handlePlaySample}
                  disabled={isPlayingSample}
                  className="flex items-center gap-2 rounded-xl bg-sky-600 text-white px-3.5 py-2 text-xs font-semibold transition hover:bg-sky-500 shadow-sm"
                >
                  <Play className="h-3.5 w-3.5" />
                  {isPlayingSample ? 'Playing Back...' : 'Listen to Sample'}
                </button>
              )}
            </div>

            {sampleAudioUrl && (
              <p className="text-[11px] text-emerald-700 font-medium flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                Sample recorded! Play it back to ensure your audio sounds crisp and intelligible.
              </p>
            )}
            <audio ref={audioPlayerRef} className="hidden" />
          </div>

          {/* Status checklist */}
          <div className="rounded-2xl border border-sky-100 bg-sky-50/40 p-3.5 space-y-2 text-[11px]">
            <div className="flex items-center gap-2">
              <CheckCircle2
                className={`h-4 w-4 ${
                  isMicReady ? 'text-emerald-600' : 'text-slate-400'
                }`}
              />
              <span className={isMicReady ? 'text-slate-800 font-medium' : 'text-slate-500'}>
                {isMicReady ? 'Microphone permission active' : 'Microphone optional (Text typing ready)'}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              <span className="text-slate-800 font-medium">
                Dual input support enabled (Speech + Typed Responses)
              </span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              <span className="text-slate-800 font-medium">
                Code execution and live Monaco editor configured
              </span>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-sky-100 bg-gradient-to-r from-sky-50/50 via-white to-blue-50/50 px-6 py-4">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-600 shadow-sm hover:bg-slate-50 hover:text-slate-800"
          >
            Cancel
          </button>

          <div className="flex items-center gap-2">
            {!isMicReady && (
              <button
                type="button"
                onClick={onReady}
                className="flex items-center gap-1.5 rounded-xl border border-sky-200 bg-sky-50 px-4 py-2 text-xs font-semibold text-sky-700 hover:bg-sky-100 transition"
              >
                <Keyboard className="h-3.5 w-3.5" />
                <span>Skip to Text Mode</span>
              </button>
            )}

            <button
              type="button"
              onClick={onReady}
              className="flex items-center gap-2 rounded-xl bg-sky-600 px-5 py-2 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 hover:scale-[1.01]"
            >
              <span>{isMicReady ? 'Enter Interview Room' : 'Enter Room (Text Mode)'}</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
