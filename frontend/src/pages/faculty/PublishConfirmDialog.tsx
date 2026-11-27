import React from 'react';
import { AlertTriangle, X, Check } from 'lucide-react';

interface PublishConfirmDialogProps {
  templateTitle: string;
  classroomName: string;
  onConfirm: () => void;
  onCancel: () => void;
  isPublishing: boolean;
}

export const PublishConfirmDialog: React.FC<PublishConfirmDialogProps> = ({
  templateTitle,
  classroomName,
  onConfirm,
  onCancel,
  isPublishing,
}) => {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
      <div className="w-full max-w-md overflow-hidden rounded-3xl border border-amber-200 bg-white p-6 shadow-2xl">
        <div className="flex items-center justify-between pb-3">
          <div className="flex items-center gap-2.5 text-amber-700">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-50 border border-amber-200">
              <AlertTriangle className="h-5 w-5 text-amber-600" />
            </div>
            <h3 className="text-base font-bold text-slate-900">Publish Assessment</h3>
          </div>

          <button onClick={onCancel} className="text-slate-400 hover:text-slate-700">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-3 space-y-3 text-xs text-slate-600">
          <p>
            You are about to publish <strong className="text-slate-900 font-semibold">"{templateTitle}"</strong> to cohort{' '}
            <strong className="text-slate-900 font-semibold">"{classroomName}"</strong>.
          </p>

          <div className="rounded-xl border border-amber-200 bg-amber-50/80 p-3.5 space-y-1.5 text-amber-900">
            <p className="font-bold uppercase tracking-wider text-amber-800">
              ⚠️ Strict Architectural Rules Apply:
            </p>
            <ul className="list-disc pl-4 space-y-1 text-[11px] text-amber-800">
              <li>
                <strong>Single Attempt:</strong> Every enrolled student will receive exactly <strong>one</strong> official attempt.
              </li>
              <li>
                <strong>Permanent Immutability:</strong> Once published, this template cannot be edited or deleted. To make adjustments later, you must create a new version.
              </li>
              <li>
                <strong>Immediate Student Access:</strong> Enrolled students will immediately see this assessment in their portal.
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-6 flex justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            disabled={isPublishing}
            className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
          >
            Cancel
          </button>

          <button
            type="button"
            onClick={onConfirm}
            disabled={isPublishing}
            className="flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-emerald-600/20 transition hover:bg-emerald-500 disabled:opacity-50"
          >
            <Check className="h-4 w-4" />
            {isPublishing ? 'Publishing...' : 'Confirm & Publish'}
          </button>
        </div>
      </div>
    </div>
  );
};
export default PublishConfirmDialog;
