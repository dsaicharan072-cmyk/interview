import React from 'react';
import {
  CheckCircle2,
  Clock,
  AlertCircle,
  HelpCircle,
  Monitor,
  GraduationCap,
} from 'lucide-react';

export interface StudentCard {
  id: string;
  name: string;
  usn: string;
  year?: number;
  photo_path?: string;
  status: string;
  latest_score?: number;
  latest_recommendation?: string;
  latest_interview_status?: 'completed' | 'in progress' | 'not started' | 'abandoned' | null;
}

interface ClassroomLayoutViewProps {
  classroomName: string;
  year: number;
  section?: string;
  students: StudentCard[];
  onSelectStudent: (student: StudentCard) => void;
}

export const ClassroomLayoutView: React.FC<ClassroomLayoutViewProps> = ({
  classroomName,
  year,
  section,
  students,
  onSelectStudent,
}) => {
  return (
    <div className="space-y-8 text-slate-800">
      {/* 1. FRONT OF THE CLASSROOM (Smartboard / Podium) */}
      <div className="relative mx-auto max-w-4xl overflow-hidden rounded-3xl border-2 border-sky-200 bg-gradient-to-r from-sky-50 via-white to-blue-50 p-6 shadow-md">
        {/* Top accent strip */}
        <div className="absolute inset-x-0 top-0 h-1.5 bg-gradient-to-r from-sky-500 via-blue-500 to-sky-600" />

        <div className="flex flex-col items-center justify-between gap-4 text-center sm:flex-row sm:text-left">
          <div className="flex items-center gap-3.5">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-sky-100 text-sky-700 border border-sky-200 shadow-sm">
              <Monitor className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="rounded bg-sky-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-800 border border-sky-200">
                  Interactive Lecture Hall
                </span>
                <span className="text-xs text-slate-500">• Front Smartboard</span>
              </div>
              <h2 className="text-lg font-bold text-slate-900">
                {classroomName} {section ? `(Section ${section})` : ''} — Year {year}
              </h2>
            </div>
          </div>

          {/* Quick Legend */}
          <div className="flex flex-wrap items-center justify-center gap-3 rounded-xl border border-sky-100 bg-white px-4 py-2 text-xs text-slate-600 shadow-sm">
            <span className="font-semibold text-slate-800">Desk Status:</span>
            <span className="flex items-center gap-1.5 text-emerald-700">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> Completed
            </span>
            <span className="flex items-center gap-1.5 text-amber-700">
              <Clock className="h-3.5 w-3.5 text-amber-500" /> In Progress
            </span>
            <span className="flex items-center gap-1.5 text-slate-500">
              <HelpCircle className="h-3.5 w-3.5" /> Not Started
            </span>
          </div>
        </div>
      </div>

      {/* 2. CLASSROOM DESKS LAYOUT */}
      {students.length === 0 ? (
        <div className="flex h-64 flex-col items-center justify-center rounded-2xl border border-dashed border-sky-200 bg-sky-50/30 p-8 text-center">
          <GraduationCap className="h-10 w-10 text-slate-400" />
          <h3 className="mt-3 text-sm font-semibold text-slate-900">Classroom is Empty</h3>
          <p className="mt-1 text-xs text-slate-500">
            No students are currently enrolled in this classroom cohort.
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="flex items-center justify-between px-1">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-600">
              Student Seating Arrangement ({students.length} Desks)
            </p>
            <p className="text-xs text-slate-500">
              Click any desk to open detailed student profile & progress charts
            </p>
          </div>

          {/* Responsive Desk Grid (Simulating Classroom Rows) */}
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
            {students.map((student, idx) => {
              const status = student.latest_interview_status;
              const isCompleted = status === 'completed';
              const isInProgress = status === 'in progress';
              const isNotStarted = status === 'not started';

              return (
                <div
                  key={student.id}
                  onClick={() => onSelectStudent(student)}
                  tabIndex={0}
                  role="button"
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') onSelectStudent(student);
                  }}
                  className="group relative cursor-pointer overflow-hidden rounded-2xl border border-sky-100 bg-white p-5 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:border-sky-300 hover:shadow-lg focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
                >
                  {/* Desk Accent on Top of Card */}
                  <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-sky-400 via-blue-500 to-sky-500" />

                  {/* Desk Number Badge */}
                  <div className="flex items-center justify-between pb-3 border-b border-sky-100">
                    <span className="font-mono text-[11px] font-bold text-slate-500">
                      DESK #{idx + 1}
                    </span>

                    {/* Interview Status Badge */}
                    {isCompleted && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 border border-emerald-200">
                        <CheckCircle2 className="h-3 w-3 text-emerald-500" />
                        {student.latest_score ? `${student.latest_score}/10` : 'Completed'}
                      </span>
                    )}
                    {isInProgress && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700 border border-amber-200">
                        <Clock className="h-3 w-3 animate-spin text-amber-500" />
                        In Progress
                      </span>
                    )}
                    {(isNotStarted || !status) && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600 border border-slate-200">
                        Not Started
                      </span>
                    )}
                    {status === 'abandoned' && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2 py-0.5 text-[10px] font-semibold text-rose-700 border border-rose-200">
                        <AlertCircle className="h-3 w-3 text-rose-500" />
                        Abandoned
                      </span>
                    )}
                  </div>

                  {/* Student Face & Info */}
                  <div className="mt-4 flex items-center gap-3.5">
                    {student.photo_path ? (
                      <img
                        src={`/api/v1${student.photo_path}`}
                        alt={student.name}
                        className="h-12 w-12 rounded-xl object-cover ring-2 ring-sky-100 transition group-hover:ring-sky-400"
                      />
                    ) : (
                      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-sky-100 text-base font-bold text-sky-700 ring-1 ring-sky-200 transition group-hover:ring-sky-400">
                        {student.name.charAt(0)}
                      </div>
                    )}

                    <div className="flex-1 overflow-hidden">
                      <h4 className="truncate text-sm font-bold text-slate-900 transition group-hover:text-sky-600">
                        {student.name}
                      </h4>
                      <p className="mt-0.5 font-mono text-xs font-semibold text-sky-700">
                        {student.usn}
                      </p>
                      {student.latest_recommendation && (
                        <p className="mt-1 text-[11px] font-medium text-slate-500">
                          Rec: <span className="text-slate-800 font-semibold">{student.latest_recommendation}</span>
                        </p>
                      )}
                    </div>
                  </div>

                  {/* Desk Bottom Slot */}
                  <div className="mt-4 flex items-center justify-between border-t border-sky-100 pt-3 text-[11px] text-slate-500">
                    <span>Status: {student.status}</span>
                    <span className="font-semibold text-sky-600 group-hover:underline">
                      View Profile →
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
export default ClassroomLayoutView;
