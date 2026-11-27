import { useEffect, useState, useRef } from 'react';

/**
 * Client-Side Integrity Monitoring Hook (SPEC.md §13)
 * Active ONLY for published sessions. Practice sessions explicitly bypass monitoring
 * to ensure a safe learning environment.
 */

export interface IntegrityConfig {
  sessionMode: 'practice' | 'published';
  onEvent: (eventType: string, meta: Record<string, any>) => void;
}

// Compute simple, safe SHA-256 prefix hash without storing raw text
async function getShortHash(text: string): Promise<string> {
  try {
    if (window.crypto?.subtle) {
      const msgUint8 = new TextEncoder().encode(text);
      const hashBuffer = await window.crypto.subtle.digest('SHA-256', msgUint8);
      const hashArray = Array.from(new Uint8Array(hashBuffer));
      const hashHex = hashArray.map((b) => b.toString(16).padStart(2, '0')).join('');
      return hashHex.substring(0, 12);
    }
  } catch (err) {
    // Non-secure context fallback
  }
  // Simple fallback hash
  let h = 0;
  for (let i = 0; i < text.length; i++) {
    h = Math.imul(31, h) + text.charCodeAt(i) | 0;
  }
  return Math.abs(h).toString(16).padStart(8, '0');
}

export function useIntegrityMonitoring({ sessionMode, onEvent }: IntegrityConfig) {
  const [proctoringNotice, setProctoringNotice] = useState<string | null>(null);
  const noticeTimerRef = useRef<any>(null);
  const hideStartTimeRef = useRef<number>(0);

  const showNotice = (message: string) => {
    if (noticeTimerRef.current) {
      clearTimeout(noticeTimerRef.current);
    }
    setProctoringNotice(message);
    noticeTimerRef.current = setTimeout(() => {
      setProctoringNotice(null);
    }, 3500);
  };

  useEffect(() => {
    // SPEC §8.1: Integrity monitoring is strictly limited to published sessions
    if (sessionMode !== 'published') {
      return;
    }

    const handleVisibilityChange = () => {
      if (document.hidden) {
        hideStartTimeRef.current = Date.now();
      } else {
        const durationSec = hideStartTimeRef.current > 0
          ? Math.round((Date.now() - hideStartTimeRef.current) / 1000)
          : 0;
        hideStartTimeRef.current = 0;
        onEvent('tab_hidden', { duration_seconds: durationSec });
        showNotice(`Recorded: Tab switch (${durationSec}s away).`);
      }
    };

    const handleBlur = () => {
      onEvent('window_blur', {});
      showNotice('Recorded: Window focus lost.');
    };

    const handleFocus = () => {
      onEvent('window_focus', {});
    };

    const handlePaste = async (e: ClipboardEvent) => {
      const text = e.clipboardData?.getData('text') || '';
      const targetTag = (e.target as HTMLElement)?.tagName?.toLowerCase() || 'unknown';
      const hash = await getShortHash(text);

      onEvent('paste', {
        target: targetTag,
        length: text.length,
        hash,
      });

      // SPEC §13 Large-paste heuristic (>= 150 chars)
      if (text.length >= 150) {
        onEvent('large_paste', {
          target: targetTag,
          length: text.length,
          hash,
        });
        showNotice(`Recorded: Large paste event (${text.length} chars).`);
      } else {
        showNotice('Recorded: Paste action.');
      }
    };

    const handleCopy = async (_e: ClipboardEvent) => {
      const selected = window.getSelection()?.toString() || '';
      const hash = await getShortHash(selected);
      onEvent('copy', {
        length: selected.length,
        hash,
      });
      showNotice('Recorded: Copy action.');
    };

    const handleCut = async (_e: ClipboardEvent) => {
      const selected = window.getSelection()?.toString() || '';
      const hash = await getShortHash(selected);
      onEvent('cut', {
        length: selected.length,
        hash,
      });
      showNotice('Recorded: Cut action.');
    };

    const handleFullscreenChange = () => {
      if (!document.fullscreenElement) {
        onEvent('fullscreen_exit', {});
        showNotice('Recorded: Fullscreen mode exited.');
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);
    window.addEventListener('blur', handleBlur);
    window.addEventListener('focus', handleFocus);
    window.addEventListener('paste', handlePaste);
    document.addEventListener('paste', handlePaste);
    window.addEventListener('copy', handleCopy);
    document.addEventListener('copy', handleCopy);
    window.addEventListener('cut', handleCut);
    document.addEventListener('cut', handleCut);
    document.addEventListener('fullscreenchange', handleFullscreenChange);

    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange);
      window.removeEventListener('blur', handleBlur);
      window.removeEventListener('focus', handleFocus);
      window.removeEventListener('paste', handlePaste);
      document.removeEventListener('paste', handlePaste);
      window.removeEventListener('copy', handleCopy);
      document.removeEventListener('copy', handleCopy);
      window.removeEventListener('cut', handleCut);
      document.removeEventListener('cut', handleCut);
      document.removeEventListener('fullscreenchange', handleFullscreenChange);
      if (noticeTimerRef.current) {
        clearTimeout(noticeTimerRef.current);
      }
    };
  }, [sessionMode, onEvent]);

  return { proctoringNotice };
}
