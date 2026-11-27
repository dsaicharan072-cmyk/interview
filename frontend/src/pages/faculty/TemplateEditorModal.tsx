import React, { useState } from 'react';
import { apiRequest } from '../../api/client';
import {
  X,
  BookOpen,
  Check,
  AlertCircle,
  Eye,
} from 'lucide-react';
import { SampleQuestionModal } from './SampleQuestionModal';

interface TopicCatalogue {
  dsa_topics: string[];
  web_topics: string[];
}

export interface TemplateData {
  id?: string;
  title: string;
  domain: 'dsa' | 'web';
  topics: string[];
  difficulty: 'easy' | 'medium' | 'hard';
  seniority: 'fresher' | 'junior' | 'mid';
  question_budget: number;
  focus_notes?: string;
  available_from?: string;
  available_until?: string;
}

interface TemplateEditorModalProps {
  classroomId: string;
  catalogue: TopicCatalogue;
  initialData?: TemplateData | null;
  onClose: () => void;
  onSaved: () => void;
}

export const TemplateEditorModal: React.FC<TemplateEditorModalProps> = ({
  classroomId,
  catalogue,
  initialData,
  onClose,
  onSaved,
}) => {
  const [formData, setFormData] = useState<TemplateData>({
    title: initialData?.title || '',
    domain: initialData?.domain || 'dsa',
    topics: initialData?.topics || ['arrays'],
    difficulty: initialData?.difficulty || 'medium',
    seniority: initialData?.seniority || 'fresher',
    question_budget: initialData?.question_budget || 4,
    focus_notes: initialData?.focus_notes || '',
    available_from: initialData?.available_from || '',
    available_until: initialData?.available_until || '',
  });

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Preview state
  const [previewData, setPreviewData] = useState<any | null>(null);
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);

  const availableTopics = formData.domain === 'dsa' ? catalogue.dsa_topics : catalogue.web_topics;

  const toggleTopic = (topic: string) => {
    if (formData.topics.includes(topic)) {
      if (formData.topics.length === 1) return; // Keep at least 1
      setFormData({ ...formData, topics: formData.topics.filter((t) => t !== topic) });
    } else {
      setFormData({ ...formData, topics: [...formData.topics, topic] });
    }
  };

  const handlePreview = async () => {
    setIsPreviewLoading(true);
    setError(null);
    try {
      const res = await apiRequest('/faculty/templates/preview', {
        method: 'POST',
        body: JSON.stringify({
          domain: formData.domain,
          topics: formData.topics,
          difficulty: formData.difficulty,
          seniority: formData.seniority,
          focus_notes: formData.focus_notes || undefined,
        }),
      });
      setPreviewData(res);
    } catch (err: any) {
      setError(err?.message || 'Failed to generate preview.');
    } finally {
      setIsPreviewLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (formData.focus_notes && formData.focus_notes.length > 500) {
      setError('Focus notes must not exceed 500 characters.');
      return;
    }

    setIsSubmitting(true);
    setError(null);
    try {
      if (initialData?.id) {
        // Update draft
        await apiRequest(`/faculty/templates/${initialData.id}`, {
          method: 'PUT',
          body: JSON.stringify(formData),
        });
      } else {
        // Create new draft
        await apiRequest(`/faculty/classrooms/${classroomId}/templates`, {
          method: 'POST',
          body: JSON.stringify(formData),
        });
      }
      onSaved();
    } catch (err: any) {
      setError(err?.message || 'Failed to save template.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <>
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm overflow-y-auto">
        <div className="my-8 w-full max-w-2xl overflow-hidden rounded-3xl border border-sky-100 bg-white shadow-2xl">
          {/* Header */}
          <div className="flex items-center justify-between border-b border-sky-100 bg-sky-50/60 px-6 py-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700 border border-sky-200">
                <BookOpen className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">
                  {initialData?.id ? 'Edit Draft Interview Template' : 'Create New Interview Template'}
                </h2>
                <p className="text-xs text-slate-500">
                  Standardized AI-Evaluated Assessment (Saved as Draft)
                </p>
              </div>
            </div>

            <button
              onClick={onClose}
              className="rounded-xl p-1.5 text-slate-400 transition hover:bg-sky-100 hover:text-slate-700"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="p-6 space-y-5 text-xs text-slate-700">
            {error && (
              <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-rose-700">
                <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
                <span>{error}</span>
              </div>
            )}

            {/* Title */}
            <div>
              <label className="block font-semibold text-slate-800">Assessment Title</label>
              <input
                type="text"
                required
                placeholder="e.g. DSA Sprint: Arrays & Dynamic Programming"
                value={formData.title}
                onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                className="mt-1.5 block w-full rounded-xl border border-sky-200 bg-white px-3.5 py-2.5 text-xs text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
              />
            </div>

            {/* Domain */}
            <div>
              <label className="block font-semibold text-slate-800">Technical Domain</label>
              <div className="mt-1.5 grid grid-cols-2 gap-3">
                <button
                  type="button"
                  onClick={() =>
                    setFormData({
                      ...formData,
                      domain: 'dsa',
                      topics: [catalogue.dsa_topics[0] || 'arrays'],
                    })
                  }
                  className={`rounded-xl border py-2.5 text-xs font-bold transition ${
                    formData.domain === 'dsa'
                      ? 'border-sky-500 bg-sky-50 text-sky-800 shadow-sm'
                      : 'border-sky-100 bg-white text-slate-600 hover:text-slate-900'
                  }`}
                >
                  Data Structures & Algorithms (DSA)
                </button>

                <button
                  type="button"
                  onClick={() =>
                    setFormData({
                      ...formData,
                      domain: 'web',
                      topics: [catalogue.web_topics[0] || 'React (components, props/state, hooks, effects, rendering)'],
                    })
                  }
                  className={`rounded-xl border py-2.5 text-xs font-bold transition ${
                    formData.domain === 'web'
                      ? 'border-sky-500 bg-sky-50 text-sky-800 shadow-sm'
                      : 'border-sky-100 bg-white text-slate-600 hover:text-slate-900'
                  }`}
                >
                  Full-Stack Web Development
                </button>
              </div>
            </div>

            {/* Topic Multi-Select */}
            <div>
              <div className="flex items-center justify-between">
                <label className="font-semibold text-slate-800">
                  Select Topics ({formData.topics.length} selected)
                </label>
                <span className="text-[11px] text-slate-500">Pick 1 or more topics</span>
              </div>
              <div className="mt-2 flex max-h-40 flex-wrap gap-1.5 overflow-y-auto rounded-xl border border-sky-100 bg-sky-50/30 p-3">
                {availableTopics.map((topic) => {
                  const isSelected = formData.topics.includes(topic);
                  return (
                    <button
                      key={topic}
                      type="button"
                      onClick={() => toggleTopic(topic)}
                      className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11px] font-medium transition ${
                        isSelected
                          ? 'bg-sky-600 text-white shadow-sm'
                          : 'bg-white text-slate-700 border border-sky-100 hover:bg-sky-50'
                      }`}
                    >
                      {isSelected && <Check className="h-3 w-3" />}
                      {topic}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Difficulty, Seniority, Budget */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div>
                <label className="block font-semibold text-slate-800">Difficulty</label>
                <select
                  value={formData.difficulty}
                  onChange={(e) =>
                    setFormData({ ...formData, difficulty: e.target.value as any })
                  }
                  className="mt-1.5 block w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                >
                  <option value="easy">Easy (Fundamentals)</option>
                  <option value="medium">Medium (Standard)</option>
                  <option value="hard">Hard (Advanced)</option>
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-800">Target Seniority</label>
                <select
                  value={formData.seniority}
                  onChange={(e) =>
                    setFormData({ ...formData, seniority: e.target.value as any })
                  }
                  className="mt-1.5 block w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                >
                  <option value="fresher">Fresher (Campus)</option>
                  <option value="junior">Junior (Entry SDE)</option>
                  <option value="mid">Mid-Level</option>
                </select>
              </div>

              <div>
                <div className="flex items-center justify-between">
                  <label className="block font-semibold text-slate-800">Question Budget</label>
                  <span className="font-mono text-sky-700 font-bold">
                    {formData.question_budget} questions
                  </span>
                </div>
                <input
                  type="range"
                  min="3"
                  max="6"
                  value={formData.question_budget}
                  onChange={(e) =>
                    setFormData({ ...formData, question_budget: Number(e.target.value) })
                  }
                  className="mt-3 block w-full accent-sky-600"
                />
                <div className="flex justify-between text-[10px] text-slate-500 mt-1">
                  <span>3 (Brief)</span>
                  <span>4 (Standard)</span>
                  <span>6 (In-Depth)</span>
                </div>
              </div>
            </div>

            {/* Focus Notes (max 500 chars) */}
            <div>
              <div className="flex items-center justify-between">
                <label className="font-semibold text-slate-800">
                  Faculty Focus Notes (Optional Guidance)
                </label>
                <span
                  className={`text-[11px] ${
                    (formData.focus_notes?.length || 0) > 480
                      ? 'text-rose-500 font-bold'
                      : 'text-slate-500'
                  }`}
                >
                  {formData.focus_notes?.length || 0} / 500
                </span>
              </div>
              <textarea
                rows={2}
                maxLength={500}
                placeholder="e.g. Focus on edge case validation and space-efficient pointer manipulations."
                value={formData.focus_notes || ''}
                onChange={(e) => setFormData({ ...formData, focus_notes: e.target.value })}
                className="mt-1.5 block w-full rounded-xl border border-sky-200 bg-white p-3 text-xs text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
              />
              <p className="mt-1 text-[11px] text-slate-500">
                Guiding notes passed to the AI interviewer to emphasize specific concepts.
              </p>
            </div>

            {/* Availability Window */}
            <div>
              <label className="block font-semibold text-slate-800">
                Availability Window (Optional)
              </label>
              <div className="mt-1.5 grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <span className="text-[10px] text-slate-500">Available From</span>
                  <input
                    type="datetime-local"
                    value={formData.available_from ? formData.available_from.slice(0, 16) : ''}
                    onChange={(e) =>
                      setFormData({ ...formData, available_from: e.target.value || undefined })
                    }
                    className="mt-1 block w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                  />
                </div>
                <div>
                  <span className="text-[10px] text-slate-500">Available Until</span>
                  <input
                    type="datetime-local"
                    value={formData.available_until ? formData.available_until.slice(0, 16) : ''}
                    onChange={(e) =>
                      setFormData({ ...formData, available_until: e.target.value || undefined })
                    }
                    className="mt-1 block w-full rounded-xl border border-sky-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                  />
                </div>
              </div>
            </div>

            {/* Actions */}
            <div className="flex flex-col-reverse justify-between gap-3 pt-3 sm:flex-row sm:items-center">
              <button
                type="button"
                onClick={handlePreview}
                disabled={isPreviewLoading}
                className="flex items-center justify-center gap-2 rounded-xl border border-sky-200 bg-sky-50 px-4 py-2.5 text-xs font-semibold text-sky-700 transition hover:bg-sky-100 disabled:opacity-50"
              >
                <Eye className="h-4 w-4" />
                {isPreviewLoading ? 'Generating Mock...' : 'Preview Sample Question'}
              </button>

              <div className="flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={onClose}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="rounded-xl bg-sky-600 px-5 py-2.5 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-50"
                >
                  {isSubmitting ? 'Saving Draft...' : 'Save Draft Template'}
                </button>
              </div>
            </div>
          </form>
        </div>
      </div>

      {previewData && (
        <SampleQuestionModal
          question={previewData}
          onClose={() => setPreviewData(null)}
        />
      )}
    </>
  );
};
export default TemplateEditorModal;
