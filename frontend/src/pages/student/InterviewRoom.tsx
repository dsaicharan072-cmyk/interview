import React, { useEffect, useRef, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Mic,
  MicOff,
  Send,
  Volume2,
  StopCircle,
  ShieldAlert,
  Lightbulb,
  Award,
  ArrowRight,
  RotateCcw,
  Sparkles,
  FastForward,
  HelpCircle,
  Check,
  X,
  AlertCircle,
  RefreshCw,
  Loader2,
  Maximize2,
  Clock,
  CheckCircle2,
  Globe,
} from 'lucide-react';

import {
  CodeEditorPanel,
  type QuestionData,
  type RunResultData,
  type SubmitResultData,
} from '../../components/interview/CodeEditorPanel';
import { ScorecardView, type ScorecardData } from '../../components/scorecard/ScorecardView';
import { useInterviewVAD } from '../../hooks/useInterviewVAD';
import { useIntegrityMonitoring } from '../../hooks/useIntegrityMonitoring';
import { audioQueue } from '../../services/audioQueue';
import { executeInBrowserFallback } from '../../services/browserExecution';
import { apiRequest } from '../../api/client';
import {
  selectQuestionsForSession,
  evaluateAnswerTurn,
  buildAndSaveScorecard,
  type SimQuestion,
  type QuestionEvalRecord,
} from '../../services/offlineInterviewEngine';

interface CaptionMessage {
  id: string;
  speaker: 'ai' | 'candidate' | 'system';
  text: string;
  timestamp: string;
  languages?: string[];
  confidence?: number;
}

interface UnderstoodChipData {
  text: string;
  confidence: number;
  languages: string[];
}

interface WaitingRoomData {
  inWaitingRoom: boolean;
  position?: number;
  message?: string;
}

export const InterviewRoom: React.FC = () => {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();

  // Session & Metadata State
  const [sessionMode, setSessionMode] = useState<'practice' | 'published'>('practice');
  const [sessionState, setSessionState] = useState<string>('INITIALIZING');
  const [languagesSeen, setLanguagesSeen] = useState<string[]>(['EN']);
  const [preInterviewAccepted, setPreInterviewAccepted] = useState(false);

  // Connection Lifecycle
  const [isConnected, setIsConnected] = useState(false);
  const [isConnecting, setIsConnecting] = useState(true);
  const [isReconnecting, setIsReconnecting] = useState(false);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  const [waitingRoom, setWaitingRoom] = useState<WaitingRoomData>({ inWaitingRoom: false });

  // Problem & Editor State
  const [question, setQuestion] = useState<QuestionData | null>(null);
  const [selectedLanguage, setSelectedLanguage] = useState<string>('python');
  const [code, setCode] = useState<string>('');
  const [isRunningCode, setIsRunningCode] = useState(false);
  const [isSubmittingCode, setIsSubmittingCode] = useState(false);
  const [runResult, setRunResult] = useState<RunResultData | null>(null);
  const [submitResult, setSubmitResult] = useState<SubmitResultData | null>(null);
  const [browserFallbackActive, setBrowserFallbackActive] = useState(false);

  // Audio, Speech & Live Captions
  const [captions, setCaptions] = useState<CaptionMessage[]>([]);
  const [isAISpeaking, setIsAISpeaking] = useState(false);
  const [typedAnswer, setTypedAnswer] = useState('');
  const [showTypingFallback, setShowTypingFallback] = useState(false);
  const [understoodChip, setUnderstoodChip] = useState<UnderstoodChipData | null>(null);
  const [clarifyPrompt, setClarifyPrompt] = useState<string | null>(null);
  const [hints, setHints] = useState<string[]>([]);

  // Modals & Scorecard
  const [isEndModalOpen, setIsEndModalOpen] = useState(false);
  const [scorecardReady, setScorecardReady] = useState<{
    id: string;
    recommendation: string;
    score?: number;
  } | null>(null);
  const [fullScorecard, setFullScorecard] = useState<ScorecardData | null>(null);

  // Offline / Static AI Interview Simulator State
  const [simMode, setSimMode] = useState(false);
  const simModeRef = useRef(false);
  const simQuestionsRef = useRef<SimQuestion[]>([]);
  const simIndexRef = useRef(0);
  const simFollowUpRef = useRef(false);
  const simRecordsRef = useRef<QuestionEvalRecord[]>([]);
  const simConfigRef = useRef<any>({ domain: 'dsa', topics: [], question_budget: 4 });
  const speechRecRef = useRef<any>(null);
  const [simListening, setSimListening] = useState(false);
  const captionsRef = useRef<CaptionMessage[]>([]);
  useEffect(() => {
    captionsRef.current = captions;
  }, [captions]);

  const fetchFullScorecard = useCallback(async (scId?: string) => {
    try {
      const scData = await apiRequest<ScorecardData>(`/interviews/${sessionId}/scorecard`);
      setFullScorecard(scData);
      setSessionState('COMPLETED');
      return;
    } catch (e) {
      // Fallback
    }
    if (scId) {
      try {
        const scData = await apiRequest<ScorecardData>(`/students/scorecards/${scId}`);
        setFullScorecard(scData);
        setSessionState('COMPLETED');
      } catch (err) {
        console.error('Failed to fetch full scorecard', err);
      }
    }
  }, [sessionId]);

  // Refs
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<any>(null);
  const reconnectAttemptsRef = useRef<number>(0);
  const captionsEndRef = useRef<HTMLDivElement | null>(null);
  const isMountedRef = useRef<boolean>(true);

  // Auto-scroll captions
  useEffect(() => {
    captionsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [captions, understoodChip, clarifyPrompt]);

  // Audio Queue Subscription
  useEffect(() => {
    const unsubscribe = audioQueue.subscribeState((playing) => {
      setIsAISpeaking(playing);
    });
    return () => {
      unsubscribe();
      audioQueue.stop();
    };
  }, []);

  // Fetch session details on mount to determine mode (practice vs published)
  useEffect(() => {
    if (!sessionId) return;
    const fetchSessionMeta = async () => {
      try {
        const data = await apiRequest<any>(`/interviews/${sessionId}`);
        if (data.mode === 'published') {
          setSessionMode('published');
          // If published, candidate must view integrity disclosure
          setPreInterviewAccepted(false);
        } else {
          setSessionMode('practice');
          setPreInterviewAccepted(true);
        }
      } catch (err) {
        // Fallback default
        setPreInterviewAccepted(true);
      }
    };
    fetchSessionMeta();
  }, [sessionId]);

  // Send message helper
  const sendWS = useCallback((data: any) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
      return true;
    }
    return false;
  }, []);

  // Barge-In Trigger (SPEC §8.7)
  const handleBargeIn = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    audioQueue.stop();
    sendWS({ type: 'barge_in' });
  }, [sendWS]);

  // VAD & Voice Capture Hook
  const {
    isListening,
    userSpeaking,
    vadError,
    startListening,
    stopListening,
    startSpeaking,
    manualDoneSpeaking,
  } = useInterviewVAD({
    enabled: isConnected && !waitingRoom.inWaitingRoom && (sessionMode === 'practice' || preInterviewAccepted),
    onUtterance: (base64Audio, mimeType) => {
      sendWS({
        type: 'utterance',
        audio_base64: base64Audio,
        mime_type: mimeType,
      });
    },
    onBargeIn: () => {
      handleBargeIn();
    },
  });

  // Client-Side Integrity Monitoring Hook (SPEC §13 - published only)
  const { proctoringNotice } = useIntegrityMonitoring({
    sessionMode: preInterviewAccepted ? sessionMode : 'practice', // active only once interview starts
    onEvent: (eventType, meta) => {
      sendWS({
        type: 'integrity_event',
        event_type: eventType,
        meta,
      });
    },
  });

  const startListeningRef = useRef(startListening);
  const stopListeningRef = useRef(stopListening);
  const sessionStateRef = useRef(sessionState);
  const scorecardReadyRef = useRef(scorecardReady);
  useEffect(() => {
    startListeningRef.current = startListening;
    stopListeningRef.current = stopListening;
    sessionStateRef.current = sessionState;
    scorecardReadyRef.current = scorecardReady;
  });

  const handleServerMessageRef = useRef<(data: any) => void>(() => {});

  // WebSocket Connection & Reconnection Management (SPEC §8.3, §8.5)
  const connectWebSocket = useCallback((isResume: boolean = false) => {
    if (!sessionId || !isMountedRef.current) return;

    if (reconnectTimerRef.current) {
      clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }

    if (wsRef.current) {
      const oldWs = wsRef.current;
      wsRef.current = null;
      oldWs.onopen = null;
      oldWs.onmessage = null;
      oldWs.onerror = null;
      oldWs.onclose = null;
      try {
        oldWs.close(1000, 'Reconnecting');
      } catch (e) {
        // ignore
      }
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const wsUrl = `${protocol}//${host}/ws/interview/${sessionId}`;

    if (isResume) {
      setIsReconnecting(true);
    } else {
      setIsConnecting(true);
    }

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      if (!isMountedRef.current) return;
      setIsConnected(true);
      setIsConnecting(false);
      setIsReconnecting(false);
      setConnectionError(null);
      reconnectAttemptsRef.current = 0;

      // Send initial hello / resume handshake
      ws.send(JSON.stringify({ type: 'hello', resume: isResume }));

      // Automatically activate speech VAD
      startListeningRef.current();
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleServerMessageRef.current(data);
      } catch (err) {
        console.error('[InterviewRoom] Failed to parse server message:', err);
      }
    };

    ws.onerror = (err) => {
      console.warn('[InterviewRoom] WebSocket error:', err);
    };

    ws.onclose = (event) => {
      if (wsRef.current !== ws) return;
      if (!isMountedRef.current) return;
      if (simModeRef.current) return;
      setIsConnected(false);
      setIsConnecting(false);

      if (
        event.code === 1000 ||
        event.code === 1001 ||
        event.code === 1005 ||
        sessionStateRef.current === 'COMPLETED' ||
        sessionStateRef.current === 'completed' ||
        scorecardReadyRef.current !== null
      ) {
        // Normal clean closure or interview already finished
        setIsReconnecting(false);
        return;
      }

      if (event.code === 1008) {
        setConnectionError('Unauthorized access or session already closed.');
        setIsReconnecting(false);
        return;
      }

      // If initial WebSocket fails (no backend running), fall back seamlessly to AI Simulator
      if (reconnectAttemptsRef.current === 0) {
        startOfflineSimulator();
        return;
      }

      // Unexpected drop: Initiate automatic reconnect with exponential backoff (SPEC §8.3)
      const attempt = reconnectAttemptsRef.current + 1;
      reconnectAttemptsRef.current = attempt;

      if (attempt <= 10) {
        setIsReconnecting(true);
        const delay = Math.min(1000 * Math.pow(1.5, attempt - 1), 8000);
        reconnectTimerRef.current = setTimeout(() => {
          connectWebSocket(true);
        }, delay);
      } else {
        setIsReconnecting(false);
        setConnectionError('Unable to reconnect to the interview session. Please check your network connection.');
      }
    };
  }, [sessionId]);

  const startOfflineSimulator = useCallback(async () => {
    if (simModeRef.current) return;
    simModeRef.current = true;
    setSimMode(true);
    setIsConnecting(false);
    setIsReconnecting(false);
    setIsConnected(true);
    setConnectionError(null);
    setBrowserFallbackActive(true);
    setShowTypingFallback(true);
    setSessionState('IN_PROGRESS');

    let meta: any = {};
    try {
      if (sessionId) {
        meta = await apiRequest<any>(`/interviews/${sessionId}`);
      }
    } catch {}
    simConfigRef.current = meta;

    const picked = selectQuestionsForSession({
      domain: meta?.domain || 'dsa',
      topics: meta?.topics || [],
      question_budget: meta?.question_budget || 4,
    });
    simQuestionsRef.current = picked;
    simIndexRef.current = 0;
    simFollowUpRef.current = false;
    simRecordsRef.current = picked.map((q) => ({
      question: q,
      answers: [],
      hintsUsed: 0,
      skipped: false,
      codeSubmitted: false,
      testsPassed: 0,
      testsTotal: q.visible_tests?.length || 1,
      score10: 0,
      matchedKeywords: [],
    }));

    const first = picked[0];
    if (first) {
      handleServerMessageRef.current({
        type: 'open_editor',
        question_id: first.id,
        kind: first.kind,
        prompt: first.prompt,
        title: first.title,
        starter_code: first.starter_code,
        visible_tests: first.visible_tests,
        constraints: first.constraints,
        input_format: first.input_format,
        output_format: first.output_format,
      });

      const greeting = `Hi! I'm Aria, your AI Technical Interviewer. We have ${picked.length} questions today. Let's start with Question 1 on ${first.topic}: ${first.prompt}`;
      handleServerMessageRef.current({
        type: 'caption',
        speaker: 'ai',
        text: greeting,
      });
    }
  }, [sessionId]);

  const finishOfflineInterview = useCallback(() => {
    setSessionState('SCORING');
    setTimeout(() => {
      const sc = buildAndSaveScorecard(
        sessionId || `sess-${Date.now()}`,
        sessionMode,
        simConfigRef.current,
        simRecordsRef.current,
        captionsRef.current
      );
      setScorecardReady({
        id: sc.id || 'sc-local',
        recommendation: sc.overall_recommendation,
        score: sc.overall_score,
      });
      setFullScorecard(sc);
      setSessionState('COMPLETED');
    }, 600);
  }, [sessionId, sessionMode]);

  const advanceOfflineQuestion = useCallback(() => {
    const nextIdx = simIndexRef.current + 1;
    if (nextIdx >= simQuestionsRef.current.length) {
      handleServerMessageRef.current({
        type: 'caption',
        speaker: 'ai',
        text: 'That wraps up all our questions! I am now evaluating your answers and generating your detailed scorecard.',
      });
      finishOfflineInterview();
      return;
    }

    simIndexRef.current = nextIdx;
    simFollowUpRef.current = false;
    const nextQ = simQuestionsRef.current[nextIdx];
    setHints([]);
    setRunResult(null);
    setSubmitResult(null);

    handleServerMessageRef.current({
      type: 'open_editor',
      question_id: nextQ.id,
      kind: nextQ.kind,
      prompt: nextQ.prompt,
      title: nextQ.title,
      starter_code: nextQ.starter_code,
      visible_tests: nextQ.visible_tests,
      constraints: nextQ.constraints,
      input_format: nextQ.input_format,
      output_format: nextQ.output_format,
    });

    handleServerMessageRef.current({
      type: 'caption',
      speaker: 'ai',
      text: `Question ${nextIdx + 1} of ${simQuestionsRef.current.length} (${nextQ.topic}): ${nextQ.prompt}`,
    });
  }, [finishOfflineInterview]);

  const processOfflineCandidateAnswer = useCallback(
    (answerText: string) => {
      const idx = simIndexRef.current;
      const q = simQuestionsRef.current[idx];
      const rec = simRecordsRef.current[idx];
      if (!q || !rec) return;

      handleServerMessageRef.current({
        type: 'caption',
        speaker: 'candidate',
        text: answerText,
      });

      const { reply, advanceToNext, updatedRecord } = evaluateAnswerTurn(
        q,
        answerText,
        rec,
        simFollowUpRef.current
      );
      simRecordsRef.current[idx] = updatedRecord;

      handleServerMessageRef.current({
        type: 'caption',
        speaker: 'ai',
        text: reply,
      });

      if (advanceToNext) {
        setTimeout(() => advanceOfflineQuestion(), 900);
      } else {
        simFollowUpRef.current = true;
      }
    },
    [advanceOfflineQuestion]
  );

  // Connect on mount (activate AI Simulator immediately on static hosts)
  useEffect(() => {
    isMountedRef.current = true;
    const isStaticHost =
      typeof window !== 'undefined' &&
      (window.location.hostname.includes('github.io') || import.meta.env.PROD);

    if (isStaticHost) {
      startOfflineSimulator();
    } else {
      connectWebSocket(false);
    }

    return () => {
      isMountedRef.current = false;
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = null;
      }
      stopListeningRef.current();
      audioQueue.stop();
      if (wsRef.current) {
        const oldWs = wsRef.current;
        wsRef.current = null;
        oldWs.onopen = null;
        oldWs.onmessage = null;
        oldWs.onerror = null;
        oldWs.onclose = null;
        try {
          oldWs.close(1000, 'Page navigation');
        } catch (e) {
          // ignore
        }
      }
    };
  }, [sessionId, connectWebSocket]);

  // Server message router (SPEC §8.5)
  const handleServerMessage = (data: any) => {
    const type = data.type;

    if (type === 'waiting_room') {
      setWaitingRoom({
        inWaitingRoom: true,
        position: data.position,
        message: data.message,
      });
    } else if (type === 'state') {
      setSessionState(data.state);
      if (waitingRoom.inWaitingRoom) {
        setWaitingRoom({ inWaitingRoom: false });
      }
    } else if (type === 'caption') {
      setCaptions((prev) => [
        ...prev,
        {
          id: Math.random().toString(36).substring(7),
          speaker: data.speaker,
          text: data.text,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);

      // Audible voice output via Browser Web Speech API
      if (data.speaker === 'ai' && typeof window !== 'undefined' && 'speechSynthesis' in window) {
        try {
          const cleanText = data.text.replace(/\{\{.*?\}\}/g, '').trim();
          if (cleanText) {
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(cleanText);
            utterance.rate = 1.0;
            utterance.pitch = 1.0;
            const voices = window.speechSynthesis.getVoices();
            const naturalVoice = voices.find((v) =>
              v.lang.startsWith('en') &&
              (v.name.includes('Natural') ||
               v.name.includes('Google') ||
               v.name.includes('Samantha') ||
               v.name.includes('Karen') ||
               v.name.includes('Zira') ||
               v.name.includes('Fiona'))
            ) || voices.find((v) => v.lang.startsWith('en'));
            if (naturalVoice) utterance.voice = naturalVoice;
            utterance.onstart = () => setIsAISpeaking(true);
            utterance.onend = () => setIsAISpeaking(false);
            utterance.onerror = () => setIsAISpeaking(false);
            window.speechSynthesis.speak(utterance);
          }
        } catch (e) {
          console.warn('[InterviewRoom] SpeechSynthesis playback error:', e);
        }
      }
    } else if (type === 'interpretation') {
      // Show subtle dismissible "I understood: …" chip (SPEC §8.5)
      setUnderstoodChip({
        text: data.normalized_text,
        confidence: data.confidence,
        languages: data.languages || ['EN'],
      });

      // Update languages seen
      if (data.languages && Array.isArray(data.languages)) {
        setLanguagesSeen((prev) => {
          const upper = data.languages.map((l: string) => l.toUpperCase());
          return Array.from(new Set([...prev, ...upper]));
        });
      }

      // Annotate last candidate caption with language / confidence
      setCaptions((prev) => {
        const last = prev[prev.length - 1];
        if (last && last.speaker === 'candidate') {
          return [
            ...prev.slice(0, -1),
            {
              ...last,
              languages: data.languages,
              confidence: data.confidence,
            },
          ];
        }
        return prev;
      });
    } else if (type === 'ai_audio') {
      if (data.audio_base64 || data.chunk) {
        audioQueue.enqueue({
          id: `chunk_${data.sentence_id || Date.now()}`,
          sentenceId: data.sentence_id,
          audioBase64: data.audio_base64 || data.chunk,
          mimeType: data.mime || data.mime_type || 'audio/wav',
          isLast: data.last,
        });
      }
    } else if (type === 'open_editor') {
      if (waitingRoom.inWaitingRoom) {
        setWaitingRoom({ inWaitingRoom: false });
      }
      const starterCode = data.starter_code || {};
      const lang = selectedLanguage in starterCode ? selectedLanguage : Object.keys(starterCode)[0] || 'python';
      setSelectedLanguage(lang);
      setCode(starterCode[lang] || '# Write your solution here\n');

      setQuestion({
        id: data.question_id,
        kind: data.kind,
        prompt: data.prompt,
        title: data.title || 'Technical Interview Problem',
        starter_code: starterCode,
        visible_tests: data.visible_tests || [],
        constraints: data.constraints,
        input_format: data.input_format,
        output_format: data.output_format,
      });
    } else if (type === 'run_result') {
      setIsRunningCode(false);
      setRunResult({
        status: data.status,
        tests_passed: data.tests_passed,
        tests_total: data.tests_total,
        stdout: data.stdout || '',
        stderr: data.stderr,
      });
    } else if (type === 'submit_result') {
      setIsSubmittingCode(false);
      setSubmitResult({
        status: data.status,
        tests_passed: data.tests_passed,
        tests_total: data.tests_total,
        passed: data.passed,
        failed_categories: data.failed_categories || [],
      });
    } else if (type === 'hint_given') {
      setHints((prev) => [...prev, data.hint]);
    } else if (type === 'clarify') {
      setClarifyPrompt(data.text);
    } else if (type === 'scoring_started') {
      setSessionState('SCORING');
    } else if (type === 'scorecard_ready') {
      setScorecardReady({
        id: data.scorecard_id,
        recommendation: data.overall_recommendation,
        score: data.overall_score,
      });
      fetchFullScorecard(data.scorecard_id);
      setSessionState('COMPLETED');
    } else if (type === 'error') {
      setIsRunningCode(false);
      setIsSubmittingCode(false);
      if (data.code === 'CLARIFICATION_LIMIT') {
        setShowTypingFallback(true);
      } else if (data.code === 'SANDBOX_UNAVAILABLE' || data.code === 'RUNNER_UNAVAILABLE') {
        setBrowserFallbackActive(true);
      }
    }
  };
  handleServerMessageRef.current = handleServerMessage;

  // Run Code Action with BrowserProvider Degraded Fallback (SPEC §11)
  const handleRunCode = async (customStdin?: string) => {
    setIsRunningCode(true);
    setRunResult(null);

    if (browserFallbackActive || simModeRef.current) {
      try {
        const result = await executeInBrowserFallback(selectedLanguage, code, customStdin || '');
        setRunResult({
          status: result.status,
          tests_passed: result.status === 'passed' ? 1 : 0,
          tests_total: 1,
          stdout: result.stdout,
          stderr: result.stderr,
        });
      } finally {
        setIsRunningCode(false);
      }
      return;
    }

    const sent = sendWS({
      type: 'code_run',
      question_id: question?.id || '',
      language: selectedLanguage,
      code,
      stdin: customStdin || undefined,
    });

    if (!sent) {
      // Server socket unresponsive, activate browser fallback
      setBrowserFallbackActive(true);
      const result = await executeInBrowserFallback(selectedLanguage, code, customStdin || '');
      setRunResult({
        status: result.status,
        tests_passed: result.status === 'passed' ? 1 : 0,
        tests_total: 1,
        stdout: result.stdout,
        stderr: result.stderr,
      });
      setIsRunningCode(false);
    }
  };

  // Submit Code Action
  const handleSubmitCode = async () => {
    setIsSubmittingCode(true);
    setSubmitResult(null);

    if (browserFallbackActive || simModeRef.current) {
      try {
        const result = await executeInBrowserFallback(selectedLanguage, code);
        const passed = result.status === 'passed';
        const testsTotal = question?.visible_tests?.length || 1;
        const testsPassed = passed ? testsTotal : 0;

        setSubmitResult({
          status: result.status,
          tests_passed: testsPassed,
          tests_total: testsTotal,
          passed,
          failed_categories: passed ? [] : ['visible tests'],
        });

        if (simModeRef.current) {
          const idx = simIndexRef.current;
          const rec = simRecordsRef.current[idx];
          if (rec) {
            rec.codeSubmitted = true;
            rec.testsPassed = testsPassed;
            rec.testsTotal = testsTotal;
            rec.score10 = Math.min(10, Math.max(rec.score10, passed ? 8.5 : 5.0));
          }
          handleServerMessageRef.current({
            type: 'caption',
            speaker: 'ai',
            text: passed
              ? 'Your code ran and passed! Feel free to explain your time/space complexity or click Skip/End when ready.'
              : 'Your code had a runtime or test issue. Review the output panel or explain your approach in the chat.',
          });
        }
      } finally {
        setIsSubmittingCode(false);
      }
      return;
    }

    const sent = sendWS({
      type: 'code_submit',
      question_id: question?.id || '',
      language: selectedLanguage,
      code,
    });

    if (!sent) {
      setIsSubmittingCode(false);
    }
  };

  // Throttled Snapshot Callback (SPEC §8.5, §11)
  const handleCodeSnapshot = (currentCode: string) => {
    sendWS({
      type: 'code_snapshot',
      question_id: question?.id || '',
      code: currentCode,
    });
  };

  // Typed Answer Submission
  const handleSendTypedAnswer = () => {
    if (!typedAnswer.trim()) return;
    const text = typedAnswer.trim();
    handleBargeIn();
    setTypedAnswer('');
    setClarifyPrompt(null);

    if (simModeRef.current) {
      processOfflineCandidateAnswer(text);
      return;
    }

    sendWS({
      type: 'typed_answer',
      text,
    });
  };

  // 4 Request Buttons (SPEC §8.5)
  const handleRequestHint = () => {
    if (simModeRef.current) {
      const idx = simIndexRef.current;
      const q = simQuestionsRef.current[idx];
      const rec = simRecordsRef.current[idx];
      if (q && rec) {
        const hintIdx = Math.min(rec.hintsUsed, q.hints.length - 1);
        const hintText = q.hints[hintIdx];
        rec.hintsUsed += 1;
        setHints((prev) => [...prev, hintText]);
        handleServerMessageRef.current({
          type: 'caption',
          speaker: 'ai',
          text: `Hint ${rec.hintsUsed}: ${hintText}`,
        });
      }
      return;
    }
    sendWS({ type: 'request', kind: 'hint' });
  };

  const handleRepeat = () => {
    if (simModeRef.current) {
      const q = simQuestionsRef.current[simIndexRef.current];
      if (q) {
        handleServerMessageRef.current({
          type: 'caption',
          speaker: 'ai',
          text: `Repeating question: ${q.prompt}`,
        });
      }
      return;
    }
    sendWS({ type: 'request', kind: 'repeat' });
  };

  const handleRephrase = () => {
    if (simModeRef.current) {
      const q = simQuestionsRef.current[simIndexRef.current];
      if (q) {
        handleServerMessageRef.current({
          type: 'caption',
          speaker: 'ai',
          text: `In simpler terms: ${q.followUpPrompt} Focus on ${q.topic}.`,
        });
      }
      return;
    }
    sendWS({ type: 'request', kind: 'rephrase' });
  };

  const handleSkip = () => {
    if (simModeRef.current) {
      const rec = simRecordsRef.current[simIndexRef.current];
      if (rec && rec.answers.length === 0 && !rec.codeSubmitted) {
        rec.skipped = true;
      }
      advanceOfflineQuestion();
      return;
    }
    sendWS({ type: 'request', kind: 'skip' });
  };

  // End Interview Action
  const handleEndInterview = () => {
    setIsEndModalOpen(false);
    if (simModeRef.current) {
      finishOfflineInterview();
      return;
    }
    sendWS({ type: 'end_interview' });
  };

  // Pre-interview Disclosure Modal Acceptance (Published Mode)
  const handleAcceptDisclosure = () => {
    setPreInterviewAccepted(true);
    // Request fullscreen per SPEC §13 if supported
    if (document.documentElement.requestFullscreen) {
      document.documentElement.requestFullscreen().catch(() => {});
    }
  };

  // 1. Loading Initial Connection Screen
  if (isConnecting && !isConnected && !isReconnecting) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-gradient-to-br from-sky-50 via-white to-blue-50 text-slate-800">
        <div className="flex flex-col items-center gap-4 text-center">
          <div className="relative flex h-16 w-16 items-center justify-center">
            <div className="absolute h-full w-full animate-ping rounded-full bg-sky-200" />
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-md shadow-sky-600/30">
              <Sparkles className="h-6 w-6 animate-pulse" />
            </div>
          </div>
          <h2 className="text-lg font-bold text-slate-900">Connecting to Interview Room...</h2>
          <p className="text-xs text-slate-500 max-w-sm">
            Establishing encrypted bi-directional voice pipeline and loading candidate question harness.
          </p>
        </div>
      </div>
    );
  }

  // 2. Fatal Connection Error Screen
  if (connectionError && !isReconnecting) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-sky-50/50 p-6 text-slate-800">
        <div className="max-w-md rounded-3xl border border-rose-200 bg-white p-8 text-center shadow-xl">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-rose-50 text-rose-600 border border-rose-200">
            <ShieldAlert className="h-6 w-6" />
          </div>
          <h2 className="mt-4 text-lg font-bold text-slate-900">Interview Disconnected</h2>
          <p className="mt-2 text-xs text-rose-700 leading-relaxed">{connectionError}</p>
          <div className="mt-6 flex items-center justify-center gap-3">
            <button
              type="button"
              onClick={() => connectWebSocket(true)}
              className="inline-flex items-center gap-2 rounded-2xl bg-sky-600 px-5 py-2.5 text-xs font-semibold text-white transition hover:bg-sky-500 shadow-md shadow-sky-600/20"
            >
              <RefreshCw className="h-4 w-4" />
              <span>Retry Reconnect</span>
            </button>
            <button
              type="button"
              onClick={() => navigate('/student/dashboard')}
              className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-5 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Dashboard
            </button>
          </div>
        </div>
      </div>
    );
  }

  // 3. Admission Control Waiting Room Screen (SPEC §15)
  if (waitingRoom.inWaitingRoom) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-gradient-to-br from-sky-50 via-white to-blue-50 text-slate-800 p-6">
        <div className="max-w-md rounded-3xl border border-sky-100 bg-white p-8 text-center shadow-xl space-y-6">
          <div className="relative mx-auto flex h-16 w-16 items-center justify-center">
            <div className="absolute h-full w-full animate-ping rounded-full bg-sky-200" />
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-md shadow-sky-600/20">
              <Clock className="h-6 w-6 animate-pulse" />
            </div>
          </div>
          <div>
            <span className="rounded-full bg-sky-100 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-sky-800">
              Capacity Queue
            </span>
            <h2 className="mt-3 text-xl font-extrabold text-slate-900">Interview Waiting Room</h2>
            <p className="mt-2 text-xs text-slate-500 leading-relaxed">
              {waitingRoom.message || 'All interview compute slots are currently engaged. You will enter the room automatically when a slot frees up.'}
            </p>
          </div>

          {waitingRoom.position !== undefined && (
            <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-4">
              <span className="text-[10px] uppercase font-bold text-slate-500">Your Current Position</span>
              <div className="text-2xl font-black text-sky-600 mt-1">#{waitingRoom.position}</div>
            </div>
          )}

          <div className="flex items-center justify-center gap-2 text-xs text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin text-sky-600" />
            <span>Please keep this window open. Do not refresh.</span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen w-screen flex-col bg-slate-50/60 text-slate-800 overflow-hidden font-sans relative">
      {/* Floating Proctoring Notice (SPEC §13) */}
      {proctoringNotice && (
        <div
          role="status"
          aria-live="polite"
          className="absolute top-16 left-1/2 -translate-x-1/2 z-40 flex items-center gap-2 rounded-full border border-amber-300 bg-amber-50 px-4 py-1.5 text-xs font-semibold text-amber-900 shadow-lg backdrop-blur transition-all animate-fade-in"
        >
          <ShieldAlert className="h-4 w-4 text-amber-600 shrink-0" />
          <span>{proctoringNotice}</span>
        </div>
      )}

      {/* Reconnecting Status Banner */}
      {isReconnecting && (
        <div
          role="alert"
          aria-live="assertive"
          className="bg-amber-500 text-white px-4 py-1.5 text-xs font-semibold flex items-center justify-center gap-2 backdrop-blur shrink-0 z-30 shadow-xs"
        >
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
          <span>Connection interrupted. Reconnecting automatically... (Attempt {reconnectAttemptsRef.current})</span>
        </div>
      )}

      {/* Degraded Browser Execution Banner (SPEC §11) */}
      {browserFallbackActive && (
        <div
          role="status"
          className="bg-sky-50 border-b border-sky-200 px-4 py-1 text-xs text-sky-900 flex items-center justify-center gap-2 shrink-0 z-20"
        >
          <AlertCircle className="h-3.5 w-3.5 text-sky-600" />
          <span>Server runner unavailable. Operating in client-side browser fallback mode.</span>
        </div>
      )}

      {/* Top Navigation & Status Bar */}
      <header className="flex h-14 shrink-0 items-center justify-between border-b border-sky-100 bg-white/95 px-6 backdrop-blur shadow-xs">
        <div className="flex items-center gap-3">
          <div
            className={`flex items-center gap-2 rounded-full border px-3 py-1 text-[11px] font-bold ${
              isConnected
                ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                : 'border-amber-200 bg-amber-50 text-amber-700'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                isConnected ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500'
              }`}
            />
            <span>{isConnected ? `LIVE (${sessionState})` : 'RECONNECTING'}</span>
          </div>

          <div className="hidden items-center gap-2 text-xs text-slate-500 sm:flex">
            <span>Interviewer:</span>
            <span className="font-bold text-slate-800">Aria</span>
          </div>

          {/* Subtle Language Indicator (SPEC §7.3, §9.1) */}
          <div className="hidden items-center gap-1.5 rounded-lg border border-sky-100 bg-sky-50/70 px-2 py-0.5 text-[10px] font-semibold text-slate-600 md:flex">
            <Globe className="h-3 w-3 text-sky-600" />
            <span>Languages:</span>
            <span className="text-slate-800 font-bold">{languagesSeen.join(' • ')}</span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* AI Speaking Indicator & Instant Barge-In Button (SPEC §8.7) */}
          {isAISpeaking && (
            <div className="flex items-center gap-2 rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-[11px] font-medium text-sky-800 animate-pulse">
              <Volume2 className="h-3.5 w-3.5 text-sky-600" />
              <span>Aria is speaking...</span>
              <button
                type="button"
                onClick={handleBargeIn}
                className="ml-1 text-[10px] font-bold text-sky-700 underline hover:text-sky-900"
              >
                Interrupt
              </button>
            </div>
          )}

          {/* End Interview Button */}
          <button
            type="button"
            onClick={() => setIsEndModalOpen(true)}
            className="flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-1.5 text-xs font-semibold text-rose-700 transition hover:bg-rose-100 shadow-xs"
          >
            <StopCircle className="h-4 w-4" />
            <span>End Interview</span>
          </button>
        </div>
      </header>

      {/* Main Dual-Panel Workspace */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left Panel: Conversational AI & Live Captions */}
        <div className="flex w-full flex-col border-r border-sky-100 bg-white lg:w-[42%] shadow-sm">
          {/* AI Persona Header Banner & Quick Action Buttons */}
          <div className="flex items-center justify-between border-b border-sky-100 bg-gradient-to-r from-sky-50/80 via-white to-blue-50/60 p-3 shadow-2xs">
            <div className="flex items-center gap-3">
              <div className="relative flex h-9 w-9 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-md shadow-sky-600/20">
                <Sparkles className="h-4 w-4" />
                {isAISpeaking && (
                  <span className="absolute -top-1 -right-1 flex h-2.5 w-2.5">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-sky-400 opacity-75" />
                    <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-sky-500" />
                  </span>
                )}
              </div>
              <div>
                <h3 className="text-xs font-bold text-slate-800">Conversational Voice & Chat</h3>
                <p className="text-[10px] text-slate-500">
                  Speak naturally or use the text box below.
                </p>
              </div>
            </div>

            {/* 4 Request Action Buttons (SPEC §7.3, §8.5) */}
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={handleRepeat}
                title="Repeat question"
                aria-label="Repeat question statement"
                className="rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800 transition"
              >
                <RotateCcw className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={handleRephrase}
                title="Rephrase question"
                className="rounded-lg border border-slate-200 px-2 py-1 text-[10px] font-semibold text-slate-600 hover:bg-slate-100 hover:text-slate-900 transition"
              >
                Rephrase
              </button>
              <button
                type="button"
                onClick={handleRequestHint}
                title="Request tiered hint"
                className="flex items-center gap-1 rounded-lg bg-sky-50 border border-sky-200 px-2 py-1 text-[10px] font-semibold text-sky-700 hover:bg-sky-100 transition"
              >
                <Lightbulb className="h-3 w-3" />
                <span>Hint</span>
              </button>
              <button
                type="button"
                onClick={handleSkip}
                title="Skip to next slot"
                className="flex items-center gap-1 rounded-lg border border-slate-200 px-2 py-1 text-[10px] font-semibold text-slate-600 hover:bg-slate-100 hover:text-slate-900 transition"
              >
                <FastForward className="h-3 w-3" />
                <span>Skip</span>
              </button>
            </div>
          </div>

          {/* Captions Transcript Stream (SPEC §7.3, §8.4) */}
          <div
            tabIndex={0}
            role="log"
            aria-label="Live interview transcript and captions"
            className="flex-1 space-y-4 overflow-y-auto p-4 bg-slate-50/40"
          >
            {captions.length === 0 && (
              <div className="flex h-full items-center justify-center text-center text-xs text-slate-400 font-medium">
                Aria is preparing to speak...
              </div>
            )}

            {captions.map((msg) => (
              <div
                key={msg.id}
                className={`flex flex-col ${
                  msg.speaker === 'candidate' ? 'items-end' : 'items-start'
                }`}
              >
                <div className="flex items-center gap-1.5 text-[10px] text-slate-400 mb-1">
                  <span className="font-semibold text-slate-600">
                    {msg.speaker === 'candidate' ? 'You' : 'Aria'}
                  </span>
                  <span>•</span>
                  <span>{msg.timestamp}</span>
                  {msg.languages && msg.languages.length > 0 && (
                    <span className="ml-1 rounded bg-sky-100 px-1 py-0.5 text-[9px] text-sky-700 uppercase font-mono font-medium">
                      {msg.languages.join('/')}
                    </span>
                  )}
                </div>

                <div
                  className={`max-w-[88%] rounded-2xl px-4 py-2.5 text-xs leading-relaxed ${
                    msg.speaker === 'candidate'
                      ? 'bg-sky-600 text-white rounded-tr-none shadow-sm font-sans'
                      : 'bg-white border border-sky-100 text-slate-800 rounded-tl-none shadow-xs font-sans'
                  }`}
                >
                  {msg.text}
                </div>
              </div>
            ))}

            {/* Clarification Box (SPEC §9.3) */}
            {clarifyPrompt && (
              <div className="rounded-2xl border border-amber-200 bg-amber-50 p-3.5 space-y-1.5 animate-fade-in shadow-xs">
                <div className="flex items-center gap-1.5 text-xs font-bold text-amber-800">
                  <HelpCircle className="h-3.5 w-3.5" />
                  <span>Aria requested a clarification:</span>
                </div>
                <p className="text-xs text-amber-900 leading-relaxed">{clarifyPrompt}</p>
              </div>
            )}

            {/* Tiered Hints Display */}
            {hints.length > 0 && (
              <div className="rounded-2xl border border-sky-200 bg-sky-50 p-3.5 space-y-2 animate-fade-in shadow-xs">
                <div className="flex items-center gap-1.5 text-xs font-bold text-sky-900">
                  <Lightbulb className="h-3.5 w-3.5 text-sky-600" />
                  <span>Provided Guidance Hints</span>
                </div>
                {hints.map((h, i) => (
                  <p key={i} className="text-xs text-sky-800 leading-relaxed font-medium">
                    Level {i + 1}: {h}
                  </p>
                ))}
              </div>
            )}

            <div ref={captionsEndRef} />
          </div>

          {/* Dismissible "I understood: …" Chip (SPEC §7.3, §8.5) */}
          {understoodChip && (
            <div className="mx-4 mb-2 flex items-center justify-between rounded-xl border border-sky-200 bg-sky-50/90 px-3 py-2 text-[11px] text-sky-900 shadow-sm backdrop-blur">
              <div className="flex items-center gap-2 truncate pr-2">
                <Check className="h-3.5 w-3.5 text-emerald-600 shrink-0" />
                <span className="text-sky-700 font-bold shrink-0">I understood:</span>
                <span className="truncate italic">"{understoodChip.text}"</span>
                {understoodChip.languages.length > 0 && (
                  <span className="rounded bg-sky-100 px-1 py-0.2 text-[9px] text-sky-700 uppercase shrink-0 font-bold">
                    {understoodChip.languages.join('/')}
                  </span>
                )}
              </div>
              <button
                type="button"
                onClick={() => setUnderstoodChip(null)}
                aria-label="Dismiss interpreted chip"
                className="rounded-lg p-1 text-slate-400 hover:text-slate-700 hover:bg-sky-100"
              >
                <X className="h-3 w-3" />
              </button>
            </div>
          )}

          {/* Speech Control & Utterance Dock */}
          <div className="border-t border-sky-100 bg-white p-4 space-y-3 shadow-xs">
            {vadError && (
              <div className="mx-auto max-w-md rounded-xl border border-amber-200 bg-amber-50 px-3 py-1.5 text-center text-[11px] text-amber-800 font-medium">
                {vadError} — You can type your answers directly below!
              </div>
            )}
            <div className="flex items-center justify-center gap-3">
              {/* Mic / VAD Status Button */}
              {simMode ? (
                !simListening ? (
                  <button
                    type="button"
                    onClick={() => {
                      handleBargeIn();
                      const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
                      if (!SpeechRec) {
                        setShowTypingFallback(true);
                        return;
                      }
                      try {
                        const rec = new SpeechRec();
                        rec.lang = 'en-US';
                        rec.continuous = true;
                        rec.interimResults = true;
                        let finalText = '';
                        rec.onresult = (event: any) => {
                          let interim = '';
                          for (let i = event.resultIndex; i < event.results.length; i++) {
                            const transcript = event.results[i][0].transcript;
                            if (event.results[i].isFinal) finalText += transcript + ' ';
                            else interim += transcript;
                          }
                          setTypedAnswer((finalText + interim).trim());
                        };
                        rec.onend = () => {
                          setSimListening(false);
                        };
                        rec.onerror = () => {
                          setSimListening(false);
                        };
                        speechRecRef.current = rec;
                        rec.start();
                        setSimListening(true);
                      } catch {
                        setShowTypingFallback(true);
                      }
                    }}
                    className="flex h-11 items-center gap-2 rounded-full bg-sky-600 px-6 text-xs font-bold text-white shadow-md shadow-sky-600/30 transition-all hover:bg-sky-500"
                  >
                    <Mic className="h-4 w-4" />
                    <span>Speak Answer</span>
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => {
                      try {
                        speechRecRef.current?.stop();
                      } catch {}
                      setSimListening(false);
                      if (typedAnswer.trim()) {
                        processOfflineCandidateAnswer(typedAnswer.trim());
                        setTypedAnswer('');
                      }
                    }}
                    className="flex h-11 items-center gap-2 rounded-full bg-rose-600 px-6 text-xs font-bold text-white shadow-md shadow-rose-600/30 transition hover:bg-rose-500 animate-pulse ring-2 ring-rose-300"
                  >
                    <MicOff className="h-4 w-4" />
                    <span>Stop &amp; Submit Voice</span>
                  </button>
                )
              ) : !userSpeaking ? (
                <button
                  type="button"
                  onClick={async () => {
                    handleBargeIn();
                    await startSpeaking();
                  }}
                  className={`flex h-11 items-center gap-2 rounded-full px-6 text-xs font-bold text-white shadow-md transition-all ${
                    isListening
                      ? 'bg-sky-600 hover:bg-sky-500 shadow-sky-600/30 ring-2 ring-sky-300'
                      : 'bg-sky-700 hover:bg-sky-600 shadow-sky-700/30'
                  }`}
                >
                  <Mic className="h-4 w-4" />
                  <span>{isListening ? 'Listening (Click to Speak)' : 'Start Speaking'}</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={manualDoneSpeaking}
                  className="flex h-11 items-center gap-2 rounded-full bg-rose-600 px-6 text-xs font-bold text-white shadow-md shadow-rose-600/30 transition hover:bg-rose-500 animate-pulse ring-2 ring-rose-300"
                >
                  <MicOff className="h-4 w-4" />
                  <span>I'm Done Speaking</span>
                </button>
              )}

              {/* Text Fallback Toggle */}
              <button
                type="button"
                onClick={() => setShowTypingFallback(!showTypingFallback)}
                className={`rounded-full border px-4 py-2 text-xs font-semibold transition-all ${
                  showTypingFallback
                    ? 'border-sky-300 bg-sky-50 text-sky-800'
                    : 'border-slate-200 bg-white text-slate-600 hover:text-sky-700 hover:bg-sky-50/50'
                }`}
              >
                {showTypingFallback ? 'Hide Text Box' : 'Type Answer'}
              </button>
            </div>

            {/* Text Input Drawer */}
            {(showTypingFallback || Boolean(vadError) || !isListening) && (
              <div className="flex items-center gap-2 pt-1 animate-fade-in">
                <input
                  type="text"
                  value={typedAnswer}
                  onChange={(e) => setTypedAnswer(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSendTypedAnswer()}
                  placeholder="Type your explanation or response to Aria..."
                  className="flex-1 rounded-xl border border-slate-200 bg-slate-50/60 px-3.5 py-2 text-xs text-slate-800 placeholder-slate-400 focus:border-sky-500 focus:ring-1 focus:ring-sky-100 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={handleSendTypedAnswer}
                  disabled={!typedAnswer.trim()}
                  className="rounded-xl bg-sky-600 px-4 py-2 text-xs font-bold text-white transition hover:bg-sky-500 disabled:opacity-50 shadow-xs"
                >
                  <Send className="h-4 w-4" />
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Right Panel: Monaco Editor & Web Sandbox */}
        <div className="hidden flex-1 flex-col bg-white lg:flex overflow-hidden">
          <CodeEditorPanel
            question={question}
            selectedLanguage={selectedLanguage}
            onLanguageChange={(lang) => {
              setSelectedLanguage(lang);
              if (question?.starter_code && question.starter_code[lang]) {
                setCode(question.starter_code[lang]);
              }
            }}
            code={code}
            onCodeChange={setCode}
            onRunCode={handleRunCode}
            onSubmitCode={handleSubmitCode}
            onCodeSnapshot={handleCodeSnapshot}
            isRunning={isRunningCode}
            isSubmitting={isSubmittingCode}
            runResult={runResult}
            submitResult={submitResult}
          />
        </div>
      </div>

      {/* Confirmation Modal to End Interview */}
      {isEndModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-sm rounded-3xl border border-sky-100 bg-white p-6 text-center shadow-2xl animate-fade-in">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-rose-50 text-rose-600 border border-rose-200">
              <StopCircle className="h-6 w-6" />
            </div>
            <h3 className="mt-4 text-base font-bold text-slate-900">End Interview Now?</h3>
            <p className="mt-2 text-xs text-slate-500 leading-relaxed">
              This will finalize your voice and code turns and initiate immediate multi-dimensional scoring against the rubric.
            </p>

            <div className="mt-6 flex items-center justify-center gap-3">
              <button
                type="button"
                onClick={() => setIsEndModalOpen(false)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50 shadow-xs"
              >
                Continue
              </button>
              <button
                type="button"
                onClick={handleEndInterview}
                className="rounded-xl bg-rose-600 px-5 py-2 text-xs font-bold text-white hover:bg-rose-500 shadow-md shadow-rose-600/20"
              >
                Finalize & Score
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Pre-interview Integrity Disclosure Modal (SPEC §13 for Published Mode) */}
      {sessionMode === 'published' && !preInterviewAccepted && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-3xl border border-sky-100 bg-white p-6 shadow-2xl space-y-5 text-left animate-fade-in">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-md shadow-sky-600/20">
                <ShieldAlert className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900">Official Examination Disclosure</h3>
                <p className="text-xs text-slate-500">Institutional integrity safeguards are active for this published session.</p>
              </div>
            </div>

            <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-4 space-y-2.5 text-xs text-slate-700">
              <div className="font-semibold text-sky-900">Monitored Environment Parameters:</div>
              <ul className="space-y-1.5 pl-2 text-slate-600">
                <li className="flex items-start gap-2">
                  <span className="text-sky-600 font-bold">•</span>
                  <span>Tab switching and browser window focus loss (with duration recorded).</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-sky-600 font-bold">•</span>
                  <span>Fullscreen status (the interview room requests fullscreen mode).</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-sky-600 font-bold">•</span>
                  <span>Clipboard copy, cut, and paste events (length and short hash only; no raw clipboard content).</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-sky-600 font-bold">•</span>
                  <span>Large code paste detections (&ge; 150 characters).</span>
                </li>
              </ul>
            </div>

            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-3.5 text-[11px] text-emerald-900 space-y-1">
              <div className="font-bold text-emerald-800">Privacy Safeguards:</div>
              <p>No webcam feed is recorded. No screen recordings are stored. No candidate audio is stored on disk.</p>
            </div>

            <div className="flex justify-end pt-2">
              <button
                type="button"
                onClick={handleAcceptDisclosure}
                className="flex items-center gap-2 rounded-2xl bg-sky-600 px-6 py-2.5 text-xs font-bold text-white hover:bg-sky-500 shadow-md shadow-sky-600/20 transition"
              >
                <Maximize2 className="h-4 w-4" />
                <span>I Understand & Start Interview</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Scoring & Scorecard Ready Overlay (SPEC §12) */}
      {(sessionState === 'SCORING' || sessionState === 'COMPLETED') && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/40 p-4 sm:p-8 backdrop-blur-sm animate-fade-in">
          {fullScorecard ? (
            <div className="mx-auto max-w-6xl space-y-6 pt-4">
              <div className="flex items-center justify-between border-b border-sky-100 bg-white/90 p-4 rounded-2xl shadow-sm pb-4">
                <span className="text-xs font-bold uppercase tracking-wider text-emerald-700 flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Official Candidate Scorecard
                </span>
                <button
                  type="button"
                  onClick={() => navigate('/student/dashboard')}
                  className="rounded-xl bg-sky-600 px-4 py-2 text-xs font-bold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500"
                >
                  Return to Dashboard
                </button>
              </div>
              <ScorecardView scorecard={fullScorecard} />
            </div>
          ) : scorecardReady ? (
            <div className="flex min-h-[85vh] items-center justify-center">
              <div className="w-full max-w-lg rounded-3xl border border-sky-100 bg-white p-8 text-center shadow-2xl space-y-6 animate-fade-in">
                <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600 border border-emerald-200">
                  <Award className="h-8 w-8" />
                </div>
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-3 py-1 rounded-full border border-emerald-200">
                    Evaluation Complete
                  </span>
                  <h2 className="text-2xl font-extrabold text-slate-900 mt-3">Scorecard Generated</h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Your interview was evaluated across all 5 dimensions.
                  </p>
                </div>

                <div className="flex justify-center gap-4">
                  <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-4 px-6 shadow-xs">
                    <div className="text-[10px] uppercase font-bold text-slate-500">Recommendation</div>
                    <div className="text-lg font-black text-sky-600">{scorecardReady.recommendation}</div>
                  </div>
                  {scorecardReady.score !== undefined && (
                    <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-4 px-6 shadow-xs">
                      <div className="text-[10px] uppercase font-bold text-slate-500">Overall Score</div>
                      <div className="text-lg font-black text-emerald-600">{scorecardReady.score} / 10</div>
                    </div>
                  )}
                </div>

                <button
                  type="button"
                  onClick={() => fetchFullScorecard(scorecardReady.id)}
                  className="inline-flex items-center gap-2 rounded-2xl bg-sky-600 px-6 py-3 text-xs font-bold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500"
                >
                  <span>View Complete Scorecard</span>
                  <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          ) : (
            <div className="flex min-h-[85vh] items-center justify-center">
              <div className="w-full max-w-lg rounded-3xl border border-sky-100 bg-white p-8 text-center shadow-2xl space-y-6 animate-fade-in">
                <div className="relative mx-auto flex h-16 w-16 items-center justify-center">
                  <div className="absolute h-full w-full animate-ping rounded-full bg-sky-200" />
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-md shadow-sky-600/20">
                    <Sparkles className="h-6 w-6 animate-pulse" />
                  </div>
                </div>
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-sky-700 bg-sky-50 px-3 py-1 rounded-full border border-sky-200">
                    Evaluation in Progress
                  </span>
                  <h2 className="text-2xl font-extrabold text-slate-900 mt-3">Preparing your scorecard…</h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Synthesizing problem solving, test pass rates, complexity, and communication.
                  </p>
                </div>
                <div className="space-y-2 text-left max-w-sm mx-auto text-xs text-slate-600 bg-sky-50/50 p-4 rounded-2xl border border-sky-100">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    <span>Transcripts and code submissions aggregated</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    <span>Deterministic test suite verification</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Loader2 className="h-4 w-4 animate-spin text-sky-600" />
                    <span className="text-sky-700 font-semibold">Generating multi-dimensional rubric scores...</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
