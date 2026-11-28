/**
 * BrowserProvider Execution Fallback (SPEC.md §11)
 * Degraded client-side runner for Python (Pyodide) and JavaScript (Web Worker)
 * with a kill timer, used automatically when the server sandbox is unavailable.
 */

export interface BrowserExecutionResult {
  status: 'passed' | 'failed' | 'timeout' | 'error' | 'degraded';
  stdout: string;
  stderr?: string;
  executionTimeMs?: number;
}

const DEFAULT_TIMEOUT_MS = 5000;
let _pyodideInstancePromise: Promise<any> | null = null;

async function getPyodideInstance(): Promise<any> {
  if (_pyodideInstancePromise) return _pyodideInstancePromise;

  _pyodideInstancePromise = (async () => {
    if (!(window as any).loadPyodide) {
      await new Promise<void>((resolve, reject) => {
        const script = document.createElement('script');
        script.src = 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js';
        script.onload = () => resolve();
        script.onerror = () => reject(new Error('Failed to load Pyodide WebAssembly runtime from CDN.'));
        document.head.appendChild(script);
      });
    }
    return await (window as any).loadPyodide({
      stdout: () => {},
      stderr: () => {},
    });
  })();

  try {
    return await _pyodideInstancePromise;
  } catch (err) {
    _pyodideInstancePromise = null;
    throw err;
  }
}

/**
 * Execute JavaScript in an isolated Web Worker with strict timeout enforcement.
 */
export async function executeJavaScriptInWorker(
  code: string,
  stdin: string = '',
  timeoutMs: number = DEFAULT_TIMEOUT_MS
): Promise<BrowserExecutionResult> {
  const startTime = performance.now();

  return new Promise((resolve) => {
    const workerScript = `
      self.onmessage = function(e) {
        const { code, stdin } = e.data;
        let logs = [];
        let errors = [];

        const originalLog = console.log;
        const originalError = console.error;
        console.log = function(...args) {
          logs.push(args.map(a => typeof a === 'object' ? JSON.stringify(a) : String(a)).join(' '));
        };
        console.error = function(...args) {
          errors.push(args.map(a => typeof a === 'object' ? JSON.stringify(a) : String(a)).join(' '));
        };

        // Mock Node.js fs.readFileSync for standard I/O problems
        const fs = {
          readFileSync: function(fd) {
            return stdin;
          }
        };

        try {
          const runFn = new Function('require', 'fs', 'process', code);
          const processMock = {
            stdin: {
              read: () => stdin,
            },
            argv: []
          };
          const requireMock = function(mod) {
            if (mod === 'fs') return fs;
            throw new Error('Module not found in browser worker: ' + mod);
          };

          runFn(requireMock, fs, processMock);
          self.postMessage({ success: true, stdout: logs.join('\\n'), stderr: errors.join('\\n') });
        } catch (err) {
          self.postMessage({ success: false, stdout: logs.join('\\n'), stderr: (err && err.message) || String(err) });
        }
      };
    `;

    const blob = new Blob([workerScript], { type: 'application/javascript' });
    const workerUrl = URL.createObjectURL(blob);
    const worker = new Worker(workerUrl);

    let isDone = false;

    const timer = setTimeout(() => {
      if (!isDone) {
        isDone = true;
        worker.terminate();
        URL.revokeObjectURL(workerUrl);
        resolve({
          status: 'timeout',
          stdout: '',
          stderr: `Time Limit Exceeded: JavaScript execution exceeded safety limit (${timeoutMs} ms)`,
          executionTimeMs: performance.now() - startTime,
        });
      }
    }, timeoutMs);

    worker.onmessage = (e) => {
      if (isDone) return;
      isDone = true;
      clearTimeout(timer);
      worker.terminate();
      URL.revokeObjectURL(workerUrl);

      const { success, stdout, stderr } = e.data;
      resolve({
        status: success ? 'passed' : 'failed',
        stdout: stdout || '',
        stderr: stderr || undefined,
        executionTimeMs: performance.now() - startTime,
      });
    };

    worker.onerror = (e) => {
      if (isDone) return;
      isDone = true;
      clearTimeout(timer);
      worker.terminate();
      URL.revokeObjectURL(workerUrl);

      resolve({
        status: 'error',
        stdout: '',
        stderr: e.message || 'Worker runtime error',
        executionTimeMs: performance.now() - startTime,
      });
    };

    worker.postMessage({ code, stdin });
  });
}

/**
 * Execute Python code via Pyodide WebAssembly with stdout redirection.
 */
export async function executePythonInBrowser(
  code: string,
  stdin: string = '',
  timeoutMs: number = DEFAULT_TIMEOUT_MS
): Promise<BrowserExecutionResult> {
  const startTime = performance.now();

  try {
    const pyodide = await getPyodideInstance();

    let stdoutBuffer = '';
    let stderrBuffer = '';

    pyodide.setStdout({ batched: (msg: string) => { stdoutBuffer += msg + '\n'; } });
    pyodide.setStderr({ batched: (msg: string) => { stderrBuffer += msg + '\n'; } });

    // Inject stdin via sys.stdin mock
    const wrappedCode = `
import sys
import io

sys.stdin = io.StringIO(${JSON.stringify(stdin)})
${code}
`;

    // Run with timeout safety
    const runPromise = pyodide.runPythonAsync(wrappedCode);
    const timeoutPromise = new Promise((_, reject) =>
      setTimeout(() => reject(new Error(`Execution timed out after ${timeoutMs}ms`)), timeoutMs)
    );

    await Promise.race([runPromise, timeoutPromise]);

    return {
      status: 'passed',
      stdout: stdoutBuffer.trim(),
      stderr: stderrBuffer.trim() || undefined,
      executionTimeMs: performance.now() - startTime,
    };
  } catch (err: any) {
    const isTimeout = err?.message?.includes('timed out');
    return {
      status: isTimeout ? 'timeout' : 'failed',
      stdout: '',
      stderr: err?.message || String(err),
      executionTimeMs: performance.now() - startTime,
    };
  }
}

/**
 * Unified client-side execution gateway.
 */
export async function executeInBrowserFallback(
  language: string,
  code: string,
  stdin: string = ''
): Promise<BrowserExecutionResult> {
  const lang = language.toLowerCase();

  if (lang === 'javascript' || lang === 'js') {
    return executeJavaScriptInWorker(code, stdin);
  }

  if (lang === 'python' || lang === 'py') {
    return executePythonInBrowser(code, stdin);
  }

  // C / C++ degraded status per SPEC §11
  return {
    status: 'degraded',
    stdout: '',
    stderr: `Client-side execution for ${language.toUpperCase()} is not supported in browser fallback mode. Server runner is currently unavailable, but your code has been recorded for review. Aria is continuing the evaluation based on your logic.`,
  };
}
