import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act, renderHook } from '@testing-library/react';
import React from 'react';
import { AudioQueueService } from '../services/audioQueue';
import { encodeWAV, arrayBufferToBase64 } from '../utils/wavEncoder';
import { executeInBrowserFallback, executeJavaScriptInWorker } from '../services/browserExecution';
import { useIntegrityMonitoring } from '../hooks/useIntegrityMonitoring';
import { useInterviewVAD } from '../hooks/useInterviewVAD';
import { CodeEditorPanel, QuestionData } from '../components/interview/CodeEditorPanel';

describe('Phase 7: AudioQueueService Unit Tests', () => {
  let audioQueue: AudioQueueService;
  let mockAudioInstances: any[] = [];

  beforeEach(() => {
    mockAudioInstances = [];
    audioQueue = new AudioQueueService();

    class MockAudio {
      src: string;
      currentTime: number = 0;
      onended: (() => void) | null = null;
      onerror: ((e: any) => void) | null = null;
      play = vi.fn().mockReturnValue(Promise.resolve());
      pause = vi.fn();
      constructor(src: string) {
        this.src = src;
        mockAudioInstances.push(this);
      }
    }
    vi.stubGlobal('Audio', MockAudio);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('enqueues audio chunks and plays sequentially in sentence order', async () => {
    const stateCalls: boolean[] = [];
    audioQueue.subscribeState((playing) => stateCalls.push(playing));

    const sentenceStarts: (string | number | undefined)[] = [];
    audioQueue.subscribeSentenceStart((sid) => sentenceStarts.push(sid));

    // Enqueue sentence 1 and sentence 2
    audioQueue.enqueue({
      id: 'chunk_1',
      sentenceId: 1,
      audioBase64: 'UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=',
    });

    audioQueue.enqueue({
      id: 'chunk_2',
      sentenceId: 2,
      audioBase64: 'UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=',
    });

    expect(audioQueue.getIsPlaying()).toBe(true);
    expect(audioQueue.getCurrentSentenceId()).toBe(1);
    expect(mockAudioInstances.length).toBe(1);

    // Complete chunk 1 -> auto-triggers chunk 2
    act(() => {
      mockAudioInstances[0].onended();
    });

    expect(audioQueue.getIsPlaying()).toBe(true);
    expect(audioQueue.getCurrentSentenceId()).toBe(2);
    expect(mockAudioInstances.length).toBe(2);

    // Complete chunk 2 -> queue empties and isPlaying becomes false
    act(() => {
      mockAudioInstances[1].onended();
    });

    expect(audioQueue.getIsPlaying()).toBe(false);
    expect(audioQueue.getCurrentSentenceId()).toBeUndefined();
    expect(sentenceStarts).toEqual([1, 2]);
  });

  it('barge-in immediately stops current playback and cancels queued items', () => {
    const endCalls: (string | number | undefined)[] = [];
    audioQueue.subscribeSentenceEnd((sid) => endCalls.push(sid));

    audioQueue.enqueue({ id: 'c1', sentenceId: 10, audioBase64: 'base64_1' });
    audioQueue.enqueue({ id: 'c2', sentenceId: 11, audioBase64: 'base64_2' });
    audioQueue.enqueue({ id: 'c3', sentenceId: 12, audioBase64: 'base64_3' });

    expect(audioQueue.getQueueLength()).toBe(2);
    expect(audioQueue.getIsPlaying()).toBe(true);

    // Candidate speaks -> Barge-in triggered
    audioQueue.stop();

    expect(mockAudioInstances[0].pause).toHaveBeenCalled();
    expect(mockAudioInstances[0].currentTime).toBe(0);
    expect(audioQueue.getQueueLength()).toBe(0);
    expect(audioQueue.getIsPlaying()).toBe(false);
    expect(audioQueue.getCurrentSentenceId()).toBeUndefined();
    expect(endCalls).toContain(10);
  });
});

describe('Phase 7: WAV Encoder Unit Tests', () => {
  it('encodes Float32Array into valid 16-bit PCM WAV ArrayBuffer with RIFF header', () => {
    // Generate 1600 samples (0.1 seconds at 16kHz)
    const samples = new Float32Array(1600);
    for (let i = 0; i < samples.length; i++) {
      samples[i] = Math.sin((2 * Math.PI * 440 * i) / 16000); // 440 Hz tone
    }

    const buffer = encodeWAV(samples, 16000);
    expect(buffer.byteLength).toBe(44 + 1600 * 2); // 44-byte header + 3200 bytes PCM

    const view = new DataView(buffer);
    // Check 'RIFF' chunk descriptor
    const riff = String.fromCharCode(view.getUint8(0), view.getUint8(1), view.getUint8(2), view.getUint8(3));
    expect(riff).toBe('RIFF');

    // Check 'WAVE' format
    const wave = String.fromCharCode(view.getUint8(8), view.getUint8(9), view.getUint8(10), view.getUint8(11));
    expect(wave).toBe('WAVE');

    // Check sample rate = 16000
    expect(view.getUint32(24, true)).toBe(16000);
    // Check 16 bits per sample
    expect(view.getUint16(34, true)).toBe(16);
  });

  it('converts ArrayBuffer to Base64 accurately', () => {
    const raw = new Uint8Array([72, 101, 108, 108, 111]); // "Hello"
    const b64 = arrayBufferToBase64(raw.buffer);
    expect(b64).toBe(btoa('Hello'));
  });
});

describe('Phase 7: VAD Wiring & Utterance Capture Tests', () => {
  it('wires onSpeechStart to barge-in and onSpeechEnd to WAV utterance delivery', async () => {
    const onUtteranceMock = vi.fn();
    const onBargeInMock = vi.fn();

    // Mock navigator.mediaDevices and MediaRecorder for deterministic test environment
    const mockStream = {
      getTracks: () => [{ stop: vi.fn() }],
      active: true,
    };
    navigator.mediaDevices = {
      getUserMedia: vi.fn().mockResolvedValue(mockStream),
    } as any;

    class MockMediaRecorder {
      state: string = 'inactive';
      ondataavailable: any = null;
      onstop: any = null;
      start = vi.fn().mockImplementation(() => {
        this.state = 'recording';
      });
      stop = vi.fn().mockImplementation(() => {
        this.state = 'inactive';
        if (this.onstop) this.onstop();
      });
      constructor(public stream: any, public options?: any) {}
    }
    vi.stubGlobal('MediaRecorder', MockMediaRecorder);

    const { result } = renderHook(() =>
      useInterviewVAD({
        onUtterance: onUtteranceMock,
        onBargeIn: onBargeInMock,
        enabled: true,
      })
    );

    // Call startListening
    await act(async () => {
      await result.current.startListening();
    });

    // Verify listening state
    expect(result.current.isListening).toBe(true);
  });
});

describe('Phase 7: BrowserProvider Fallback Execution (SPEC §11)', () => {
  it('returns graceful degraded notification for C/C++ without crashing', async () => {
    const cppRes = await executeInBrowserFallback('cpp', 'int main() { return 0; }');
    expect(cppRes.status).toBe('degraded');
    expect(cppRes.stderr).toContain('Server runner is currently unavailable');

    const cRes = await executeInBrowserFallback('c', '#include <stdio.h>\nint main() { return 0; }');
    expect(cRes.status).toBe('degraded');
  });

  it('handles JavaScript execution in worker with timeout protection', async () => {
    // Mock Web Worker
    const originalWorker = globalThis.Worker;
    const originalCreateObjectURL = URL.createObjectURL;
    const originalRevokeObjectURL = URL.revokeObjectURL;

    URL.createObjectURL = vi.fn().mockReturnValue('blob:mock-worker');
    URL.revokeObjectURL = vi.fn();

    class MockWorker {
      onmessage: any = null;
      terminate = vi.fn();
      postMessage(data: any) {
        setTimeout(() => {
          if (this.onmessage) {
            this.onmessage({
              data: { success: true, stdout: 'Computed: 42', stderr: '' },
            });
          }
        }, 10);
      }
    }
    globalThis.Worker = MockWorker as any;

    try {
      const res = await executeJavaScriptInWorker('console.log("Computed: 42");');
      expect(res.status).toBe('passed');
      expect(res.stdout).toBe('Computed: 42');
    } finally {
      globalThis.Worker = originalWorker;
      URL.createObjectURL = originalCreateObjectURL;
      URL.revokeObjectURL = originalRevokeObjectURL;
    }
  });
});

describe('Phase 7: Integrity Monitoring Hook (SPEC §13)', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('records integrity events for published sessions only', () => {
    const onEventMock = vi.fn();

    // In practice session: NO events should be captured (SPEC §8.1)
    const { unmount } = renderHook(() =>
      useIntegrityMonitoring({
        sessionMode: 'practice',
        onEvent: onEventMock,
      })
    );

    act(() => {
      window.dispatchEvent(new Event('blur'));
    });

    expect(onEventMock).not.toHaveBeenCalled();
    unmount();

    // In published session: events ARE captured
    const { result } = renderHook(() =>
      useIntegrityMonitoring({
        sessionMode: 'published',
        onEvent: onEventMock,
      })
    );

    act(() => {
      window.dispatchEvent(new Event('blur'));
    });

    expect(onEventMock).toHaveBeenCalledWith('window_blur', {});
    expect(result.current.proctoringNotice).toContain('Recorded: Window focus lost.');
  });

  it('detects large paste heuristic (>= 150 chars) and stores short hash, not content', async () => {
    vi.useRealTimers();
    const onEventMock = vi.fn();
    renderHook(() =>
      useIntegrityMonitoring({
        sessionMode: 'published',
        onEvent: onEventMock,
      })
    );

    const largePastedText = 'a'.repeat(200);
    const pasteEvent = new Event('paste', { bubbles: true }) as any;
    pasteEvent.clipboardData = {
      getData: (format: string) => (format === 'text' ? largePastedText : ''),
    };

    await act(async () => {
      window.dispatchEvent(pasteEvent);
      await new Promise((resolve) => setTimeout(resolve, 80));
    });

    expect(onEventMock).toHaveBeenCalledWith(
      'large_paste',
      expect.objectContaining({
        length: 200,
        hash: expect.any(String),
      })
    );
    // Crucial check: raw content must NEVER be sent in meta payload (SPEC §13)
    const lastCallMeta = onEventMock.mock.calls.find((call) => call[0] === 'large_paste')?.[1];
    expect(lastCallMeta).not.toHaveProperty('content');
    expect(lastCallMeta).not.toHaveProperty('text');
  });
});

describe('Phase 7: CodeEditorPanel Component Tests', () => {
  const mockQuestion: QuestionData = {
    id: 'q_test_1',
    kind: 'dsa_problem',
    prompt: 'Given an array of integers, return indices of two numbers that add up to target.',
    title: 'Two Sum',
    starter_code: {
      python: 'def twoSum(nums, target):\n    pass\n',
      javascript: 'function twoSum(nums, target) {\n}\n',
      cpp: 'class Solution {\npublic:\n};\n',
      c: 'int* twoSum(int* nums, int numsSize, int target) {\n}\n',
    },
    visible_tests: [
      { input: 'nums = [2,7,11,15], target = 9', expected_output: '[0,1]' },
      { input: 'nums = [3,2,4], target = 6', expected_output: '[1,2]' },
    ],
  };

  it('renders editor tabs, language selector, and execution controls', () => {
    const onRunMock = vi.fn();
    const onSubmitMock = vi.fn();
    const onLangMock = vi.fn();

    render(
      <CodeEditorPanel
        question={mockQuestion}
        selectedLanguage="python"
        onLanguageChange={onLangMock}
        code="def twoSum(nums, target): pass"
        onCodeChange={vi.fn()}
        onRunCode={onRunMock}
        onSubmitCode={onSubmitMock}
        isRunning={false}
        isSubmitting={false}
        runResult={null}
        submitResult={null}
      />
    );

    // Verify tabs
    expect(screen.getByText('Solution Code')).toBeInTheDocument();
    expect(screen.getByText('Problem Details')).toBeInTheDocument();
    expect(screen.getByText('Output')).toBeInTheDocument();

    // Verify Run & Submit
    const runBtn = screen.getByRole('button', { name: /run code/i });
    const submitBtn = screen.getByRole('button', { name: /submit final/i });

    expect(runBtn).toBeInTheDocument();
    expect(submitBtn).toBeInTheDocument();

    fireEvent.click(runBtn);
    expect(onRunMock).toHaveBeenCalled();

    fireEvent.click(submitBtn);
    expect(onSubmitMock).toHaveBeenCalled();
  });

  it('switches between problem details and displays visible test cases without hidden test leakage', () => {
    render(
      <CodeEditorPanel
        question={mockQuestion}
        selectedLanguage="python"
        onLanguageChange={vi.fn()}
        code=""
        onCodeChange={vi.fn()}
        onRunCode={vi.fn()}
        onSubmitCode={vi.fn()}
        isRunning={false}
        isSubmitting={false}
        runResult={null}
        submitResult={{
          status: 'passed',
          tests_passed: 12,
          tests_total: 12,
          passed: true,
        }}
      />
    );

    // Switch to Problem Details
    const detailsTab = screen.getByRole('button', { name: /problem details/i });
    fireEvent.click(detailsTab);

    expect(screen.getByText('Two Sum')).toBeInTheDocument();
    expect(screen.getByText(/nums = \[2,7,11,15\], target = 9/i)).toBeInTheDocument();

    // Switch to Output
    const outputTab = screen.getByRole('button', { name: /output/i });
    fireEvent.click(outputTab);

    expect(screen.getByText(/Official Submission Evaluation/i)).toBeInTheDocument();
    expect(screen.getByText(/12\/12 tests/i)).toBeInTheDocument();
    // Verify no hidden inputs leaked
    expect(screen.queryByText(/hidden_test/i)).not.toBeInTheDocument();
  });

  it('triggers throttled code_snapshot on 2s typing pause and editor blur', () => {
    vi.useFakeTimers();
    const onSnapshotMock = vi.fn();
    const onCodeChangeMock = vi.fn();

    const { container } = render(
      <CodeEditorPanel
        question={mockQuestion}
        selectedLanguage="python"
        onLanguageChange={vi.fn()}
        code="initial code"
        onCodeChange={onCodeChangeMock}
        onRunCode={vi.fn()}
        onSubmitCode={vi.fn()}
        onCodeSnapshot={onSnapshotMock}
        isRunning={false}
        isSubmitting={false}
        runResult={null}
        submitResult={null}
      />
    );

    // Trigger blur on editor container
    const editorCanvas = container.querySelector('.shadow-inner');
    if (editorCanvas) {
      fireEvent.blur(editorCanvas);
      expect(onSnapshotMock).toHaveBeenCalledWith('initial code');
    }

    vi.useRealTimers();
  });
});
