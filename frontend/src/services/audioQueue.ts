/**
 * Audio Playback Queue Service (SPEC.md §8.4, §8.7, §14.3)
 * Enforces sequential sentence-by-sentence playback of streaming AI audio chunks,
 * preventing overlaps and supporting instant barge-in cancellation.
 */

export interface AudioChunkItem {
  id: string;
  sentenceId?: string | number;
  audioBase64: string;
  mimeType?: string;
  isLast?: boolean;
}

export type AudioStateListener = (isPlaying: boolean) => void;
export type SentenceListener = (sentenceId: string | number | undefined) => void;

export class AudioQueueService {
  private queue: AudioChunkItem[] = [];
  private isPlaying: boolean = false;
  private currentAudio: HTMLAudioElement | null = null;
  private currentSentenceId?: string | number;

  private stateListeners: Set<AudioStateListener> = new Set();
  private sentenceStartListeners: Set<SentenceListener> = new Set();
  private sentenceEndListeners: Set<SentenceListener> = new Set();

  public subscribeState(listener: AudioStateListener): () => void {
    this.stateListeners.add(listener);
    listener(this.isPlaying);
    return () => this.stateListeners.delete(listener);
  }

  public subscribeSentenceStart(listener: SentenceListener): () => void {
    this.sentenceStartListeners.add(listener);
    return () => this.sentenceStartListeners.delete(listener);
  }

  public subscribeSentenceEnd(listener: SentenceListener): () => void {
    this.sentenceEndListeners.add(listener);
    return () => this.sentenceEndListeners.delete(listener);
  }

  private notifyState(playing: boolean): void {
    this.isPlaying = playing;
    this.stateListeners.forEach((fn) => fn(playing));
  }

  /**
   * Add a synthesized sentence audio chunk to the sequential playback queue.
   */
  public enqueue(chunk: AudioChunkItem): void {
    this.queue.push(chunk);
    if (!this.isPlaying) {
      this.playNext();
    }
  }

  /**
   * Process the next audio chunk in FIFO order.
   */
  private playNext(): void {
    if (this.queue.length === 0) {
      this.notifyState(false);
      this.currentSentenceId = undefined;
      return;
    }

    const item = this.queue.shift()!;
    this.currentSentenceId = item.sentenceId;
    this.notifyState(true);
    this.sentenceStartListeners.forEach((fn) => fn(item.sentenceId));

    try {
      const mime = item.mimeType || 'audio/wav';
      const audioUrl = `data:${mime};base64,${item.audioBase64}`;
      const audio = new Audio(audioUrl);
      this.currentAudio = audio;

      const handleDone = () => {
        if (this.currentAudio === audio) {
          this.currentAudio = null;
          this.sentenceEndListeners.forEach((fn) => fn(item.sentenceId));
          this.playNext();
        }
      };

      audio.onended = handleDone;
      audio.onerror = (e) => {
        console.warn(`[AudioQueue] Failed playing chunk ${item.id}:`, e);
        handleDone();
      };

      const playPromise = audio.play();
      if (playPromise !== undefined) {
        playPromise.catch((err) => {
          // May occur if user hasn't interacted with page yet or element is unmounted
          console.warn('[AudioQueue] Playback failed or was interrupted:', err);
          handleDone();
        });
      }
    } catch (err) {
      console.error('[AudioQueue] Error initializing Audio object:', err);
      this.playNext();
    }
  }

  /**
   * Barge-in handler: immediately stops ongoing audio playback and flushes remaining queue.
   */
  public stop(): void {
    this.queue = [];
    if (this.currentAudio) {
      try {
        this.currentAudio.pause();
        this.currentAudio.currentTime = 0;
      } catch (err) {
        console.warn('[AudioQueue] Error pausing current audio:', err);
      }
      this.currentAudio = null;
    }
    const hadSentence = this.currentSentenceId;
    this.currentSentenceId = undefined;
    if (hadSentence !== undefined) {
      this.sentenceEndListeners.forEach((fn) => fn(hadSentence));
    }
    this.notifyState(false);
  }

  public getQueueLength(): number {
    return this.queue.length;
  }

  public getIsPlaying(): boolean {
    return this.isPlaying;
  }

  public getCurrentSentenceId(): string | number | undefined {
    return this.currentSentenceId;
  }
}

// Global default instance for convenience
export const audioQueue = new AudioQueueService();
