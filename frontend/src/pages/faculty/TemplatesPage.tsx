import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiRequest } from '../../api/client';
import {
  BookOpen,
  GraduationCap,
  ArrowRight,
  RefreshCw,
  BarChart3,
} from 'lucide-react';
import { TemplateAnalyticsModal } from './TemplateAnalyticsModal';

interface Classroom {
  id: string;
  name: string;
  year: number;
  section?: string;
}

interface TemplateItem {
  id: string;
  classroom_id: string;
  author_name?: string;
  title: string;
  domain: 'dsa' | 'web';
  topics: string[];
  difficulty: string;
  seniority: string;
  question_budget: number;
  status: 'draft' | 'published' | 'archived';
  version: number;
  sessions_count: number;
  completed_count: number;
}

export const TemplatesPage: React.FC = () => {
  const [templatesByClassroom, setTemplatesByClassroom] = useState<
    Array<{ classroom: Classroom; templates: TemplateItem[] }>
  >([]);
  const [isLoading, setIsLoading] = useState(true);
  const [analyticsTemplateId, setAnalyticsTemplateId] = useState<string | null>(null);

  useEffect(() => {
    const fetchAll = async () => {
      setIsLoading(true);
      try {
        const cls = await apiRequest<Classroom[]>('/faculty/classrooms');

        const tplPromises = cls.map(async (c) => {
          const tpls = await apiRequest<TemplateItem[]>(`/faculty/classrooms/${c.id}/templates`).catch(
            () => []
          );
          return { classroom: c, templates: tpls };
        });

        const results = await Promise.all(tplPromises);
        setTemplatesByClassroom(results);
      } catch {
        // Handled silently
      } finally {
        setIsLoading(false);
      }
    };
    fetchAll();
  }, []);

  return (
    <div className="space-y-8 text-slate-800">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">All Classroom Templates</h1>
        <p className="mt-1 text-sm text-slate-500">
          Overview of technical interview templates authored across all your assigned classrooms.
        </p>
      </div>

      {isLoading ? (
        <div className="flex h-64 items-center justify-center rounded-2xl border border-sky-100 bg-white shadow-sm">
          <RefreshCw className="h-6 w-6 animate-spin text-sky-600" />
        </div>
      ) : templatesByClassroom.length === 0 ? (
        <div className="flex h-64 flex-col items-center justify-center rounded-2xl border border-dashed border-sky-200 bg-sky-50/30 p-8 text-center text-xs text-slate-500">
          <BookOpen className="h-8 w-8 text-slate-400 mb-2" />
          <p>No classrooms or templates found.</p>
        </div>
      ) : (
        <div className="space-y-8">
          {templatesByClassroom.map(({ classroom, templates }) => (
            <div key={classroom.id} className="rounded-3xl border border-sky-100 bg-white p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-sky-100 pb-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-sky-600 text-white">
                    <GraduationCap className="h-4 w-4" />
                  </div>
                  <div>
                    <h2 className="text-sm font-bold text-slate-900">
                      {classroom.name} {classroom.section ? `(${classroom.section})` : ''}
                    </h2>
                    <p className="text-[11px] text-slate-500">Year {classroom.year}</p>
                  </div>
                </div>

                <Link
                  to="/faculty/classrooms"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-sky-600 hover:text-sky-700"
                >
                  Manage in Classroom <ArrowRight className="h-3 w-3" />
                </Link>
              </div>

              {templates.length === 0 ? (
                <p className="py-4 text-xs text-slate-500">No templates created for this classroom yet.</p>
              ) : (
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  {templates.map((tpl) => (
                    <div
                      key={tpl.id}
                      className="flex flex-col justify-between rounded-2xl border border-sky-100 bg-sky-50/30 p-4 shadow-sm"
                    >
                      <div>
                        <div className="flex items-center justify-between">
                          <span className="rounded bg-sky-100 px-2 py-0.5 text-[10px] font-bold uppercase text-sky-800 border border-sky-200">
                            {tpl.domain} • v{tpl.version}
                          </span>
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                              tpl.status === 'published'
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : tpl.status === 'draft'
                                ? 'bg-amber-50 text-amber-700 border border-amber-200'
                                : 'bg-slate-100 text-slate-600 border border-slate-200'
                            }`}
                          >
                            {tpl.status}
                          </span>
                        </div>

                        <h3 className="mt-2 text-sm font-bold text-slate-900">{tpl.title}</h3>
                        <p className="mt-1 text-xs text-slate-500">
                          {tpl.difficulty} • {tpl.question_budget} questions • {tpl.seniority}
                        </p>
                      </div>

                      <div className="mt-4 flex items-center justify-between border-t border-sky-100 pt-3">
                        <span className="text-[11px] text-slate-500">
                          {tpl.status === 'published'
                            ? `${tpl.completed_count} completed`
                            : 'Draft'}
                        </span>

                        {tpl.status === 'published' && (
                          <button
                            onClick={() => setAnalyticsTemplateId(tpl.id)}
                            className="inline-flex items-center gap-1 text-xs font-semibold text-sky-600 hover:text-sky-700"
                          >
                            <BarChart3 className="h-3.5 w-3.5" />
                            Analytics
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {analyticsTemplateId && (
        <TemplateAnalyticsModal
          templateId={analyticsTemplateId}
          onClose={() => setAnalyticsTemplateId(null)}
        />
      )}
    </div>
  );
};
export default TemplatesPage;
