import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api/client';
import {
  GraduationCap,
  Users,
  BookOpen,
  Plus,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  BarChart3,
  Archive,
  Layers,
  Trash2,
  Edit,
  Send,
} from 'lucide-react';
import { ClassroomLayoutView, type StudentCard } from './ClassroomLayoutView';
import { StudentProfileModal } from './StudentProfileModal';
import { TemplateEditorModal, type TemplateData } from './TemplateEditorModal';
import { PublishConfirmDialog } from './PublishConfirmDialog';
import { TemplateAnalyticsModal } from './TemplateAnalyticsModal';

interface FacultySlot {
  slot: number;
  faculty_id: string;
  faculty_name: string;
  faculty_email: string;
}

interface Classroom {
  id: string;
  name: string;
  year: number;
  section?: string;
  capacity: number;
  enrolled_count: number;
  faculty_slots: FacultySlot[];
}

interface TemplateItem {
  id: string;
  classroom_id: string;
  author_name?: string;
  title: string;
  domain: 'dsa' | 'web';
  topics: string[];
  difficulty: 'easy' | 'medium' | 'hard';
  seniority: 'fresher' | 'junior' | 'mid';
  question_budget: number;
  focus_notes?: string;
  available_from?: string;
  available_until?: string;
  status: 'draft' | 'published' | 'archived';
  published_at?: string;
  version: number;
  sessions_count: number;
  completed_count: number;
}

interface TopicCatalogue {
  dsa_topics: string[];
  web_topics: string[];
}

export const FacultyDashboard: React.FC = () => {
  const [classrooms, setClassrooms] = useState<Classroom[]>([]);
  const [selectedClassroom, setSelectedClassroom] = useState<Classroom | null>(null);
  const [activeTab, setActiveTab] = useState<'students' | 'interviews'>('students');

  // Students path state
  const [students, setStudents] = useState<StudentCard[]>([]);
  const [isLoadingStudents, setIsLoadingStudents] = useState(false);
  const [selectedStudentId, setSelectedStudentId] = useState<string | null>(null);

  // Interviews path state
  const [templates, setTemplates] = useState<TemplateItem[]>([]);
  const [catalogue, setCatalogue] = useState<TopicCatalogue>({ dsa_topics: [], web_topics: [] });
  const [isLoadingTemplates, setIsLoadingTemplates] = useState(false);
  const [templateFilter, setTemplateFilter] = useState<'all' | 'draft' | 'published' | 'archived'>('all');

  // Modals state
  const [isEditorOpen, setIsEditorOpen] = useState(false);
  const [editingTemplate, setEditingTemplate] = useState<TemplateData | null>(null);
  const [publishingTemplate, setPublishingTemplate] = useState<TemplateItem | null>(null);
  const [isPublishing, setIsPublishing] = useState(false);
  const [analyticsTemplateId, setAnalyticsTemplateId] = useState<string | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const fetchClassrooms = async () => {
    setIsLoading(true);
    setFeedback(null);
    try {
      const data = await apiRequest<Classroom[]>('/faculty/classrooms');
      setClassrooms(data);
      if (data.length > 0 && !selectedClassroom) {
        setSelectedClassroom(data[0]);
      }
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to load assigned classrooms.' });
    } finally {
      setIsLoading(false);
    }
  };

  const fetchTopicCatalogue = async () => {
    try {
      const data = await apiRequest<TopicCatalogue>('/faculty/topics');
      setCatalogue(data);
    } catch {
      // Fallback defaults
      setCatalogue({
        dsa_topics: ['arrays', 'strings', 'hashing', 'two pointers & sliding window'],
        web_topics: ['React', 'CSS', 'Node.js', 'Express'],
      });
    }
  };

  const loadStudents = async (classroomId: string, silent = false) => {
    if (!silent) setIsLoadingStudents(true);
    try {
      const data = await apiRequest<StudentCard[]>(`/faculty/classrooms/${classroomId}/students`);
      setStudents(data);
    } catch {
      if (!silent) setStudents([]);
    } finally {
      if (!silent) setIsLoadingStudents(false);
    }
  };

  const loadTemplates = async (classroomId: string, silent = false) => {
    if (!silent) setIsLoadingTemplates(true);
    try {
      const data = await apiRequest<TemplateItem[]>(`/faculty/classrooms/${classroomId}/templates`);
      setTemplates(data);
    } catch {
      if (!silent) setTemplates([]);
    } finally {
      if (!silent) setIsLoadingTemplates(false);
    }
  };

  useEffect(() => {
    fetchClassrooms();
    fetchTopicCatalogue();
  }, []);

  useEffect(() => {
    if (selectedClassroom) {
      if (activeTab === 'students') {
        loadStudents(selectedClassroom.id);
      } else {
        loadTemplates(selectedClassroom.id);
      }

      // Live connected polling: periodically refresh desk layout and template analytics
      const timer = setInterval(() => {
        if (activeTab === 'students') {
          loadStudents(selectedClassroom.id, true);
        } else {
          loadTemplates(selectedClassroom.id, true);
        }
      }, 5000);

      return () => clearInterval(timer);
    }
  }, [selectedClassroom, activeTab]);

  const handleSelectClassroom = (c: Classroom) => {
    setSelectedClassroom(c);
  };

  const handlePublishConfirm = async () => {
    if (!publishingTemplate) return;
    setIsPublishing(true);
    setFeedback(null);
    try {
      await apiRequest(`/faculty/templates/${publishingTemplate.id}/publish`, {
        method: 'POST',
      });
      setPublishingTemplate(null);
      setFeedback({
        type: 'success',
        message: `Template "${publishingTemplate.title}" published! Enrolled students may now take their single attempt.`,
      });
      if (selectedClassroom) {
        await loadTemplates(selectedClassroom.id);
        await loadStudents(selectedClassroom.id);
      }
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to publish template.' });
    } finally {
      setIsPublishing(false);
    }
  };

  const handleArchive = async (templateId: string, title: string) => {
    if (!window.confirm(`Are you sure you want to archive "${title}"?`)) return;
    try {
      await apiRequest(`/faculty/templates/${templateId}/archive`, { method: 'POST' });
      setFeedback({ type: 'success', message: `Template "${title}" has been archived.` });
      if (selectedClassroom) loadTemplates(selectedClassroom.id);
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to archive template.' });
    }
  };

  const handleDeleteDraft = async (templateId: string, title: string) => {
    if (!window.confirm(`Delete draft template "${title}"?`)) return;
    try {
      await apiRequest(`/faculty/templates/${templateId}`, { method: 'DELETE' });
      setFeedback({ type: 'success', message: `Draft template "${title}" deleted.` });
      if (selectedClassroom) loadTemplates(selectedClassroom.id);
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to delete template.' });
    }
  };

  const handleCreateVersion = async (templateId: string) => {
    try {
      const newTpl = await apiRequest<TemplateItem>(`/faculty/templates/${templateId}/version`, {
        method: 'POST',
      });
      setFeedback({
        type: 'success',
        message: `Created new draft version: "${newTpl.title}" (v${newTpl.version}).`,
      });
      if (selectedClassroom) loadTemplates(selectedClassroom.id);
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to create new version.' });
    }
  };

  const filteredTemplates = templates.filter((t) => {
    if (templateFilter === 'all') return true;
    return t.status === templateFilter;
  });

  return (
    <div className="space-y-8 text-slate-800">
      {/* 1. Header & Classroom Selector */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Faculty Classroom Portal</h1>
          <p className="mt-1 text-sm text-slate-500">
            Monitor classroom desk layouts, track student progress, and author standardized assessments.
          </p>
        </div>

        {selectedClassroom && (
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 shadow-sm">
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500"></span>
              </span>
              <span>Live Connected</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-slate-500">Cohort:</span>
              <div className="rounded-xl border border-sky-200 bg-sky-50 px-3.5 py-1.5 text-xs font-bold text-sky-800 shadow-sm">
                {selectedClassroom.name}
              </div>
            </div>
          </div>
        )}
      </div>

      {feedback && (
        <div
          className={`flex items-center gap-2 rounded-xl border p-4 text-sm ${
            feedback.type === 'success'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />
          ) : (
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
          )}
          <span>{feedback.message}</span>
        </div>
      )}

      {/* 2. My Classrooms Cards */}
      {isLoading ? (
        <div className="flex h-32 items-center justify-center rounded-2xl border border-sky-100 bg-white shadow-sm">
          <RefreshCw className="h-6 w-6 animate-spin text-sky-600" />
        </div>
      ) : classrooms.length === 0 ? (
        <div className="flex h-64 flex-col items-center justify-center rounded-2xl border border-dashed border-sky-200 bg-sky-50/30 p-8 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-50 text-amber-600 border border-amber-200">
            <GraduationCap className="h-6 w-6" />
          </div>
          <h3 className="mt-3 text-base font-bold text-slate-900">No Assigned Classrooms</h3>
          <p className="mt-1 max-w-sm text-xs text-slate-500">
            You do not currently hold a faculty slot in any classroom. An administrator will assign you to Slot 1 or Slot 2.
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Classrooms Selector Ribbon */}
          <div className="flex flex-wrap gap-3">
            {classrooms.map((c) => {
              const isSelected = selectedClassroom?.id === c.id;
              return (
                <button
                  key={c.id}
                  onClick={() => handleSelectClassroom(c)}
                  className={`flex items-center gap-3 rounded-2xl border px-4 py-3 text-left transition ${
                    isSelected
                      ? 'border-sky-500 bg-sky-50 text-sky-900 shadow-md shadow-sky-500/10'
                      : 'border-sky-100 bg-white text-slate-600 hover:border-sky-200 hover:text-slate-900 shadow-sm'
                  }`}
                >
                  <div
                    className={`flex h-9 w-9 items-center justify-center rounded-xl ${
                      isSelected ? 'bg-sky-600 text-white' : 'bg-sky-100 text-sky-700'
                    }`}
                  >
                    <GraduationCap className="h-4 w-4" />
                  </div>
                  <div>
                    <h3 className="text-xs font-bold text-slate-900">{c.name}</h3>
                    <p className="text-[11px] text-slate-500">
                      Year {c.year} {c.section ? `• Sec ${c.section}` : ''} • {c.enrolled_count} Students
                    </p>
                  </div>
                </button>
              );
            })}
          </div>

          {/* 3. EXACTLY TWO PATHS: Students (Classroom View) vs Interviews (Customisation) */}
          {selectedClassroom && (
            <div className="rounded-3xl border border-sky-100 bg-white p-6 shadow-md shadow-sky-500/5 space-y-6">
              {/* Path Tabs */}
              <div className="flex flex-col justify-between gap-4 border-b border-sky-100 pb-4 sm:flex-row sm:items-center">
                <div className="flex gap-2 rounded-2xl bg-sky-50/80 p-1.5 border border-sky-100">
                  <button
                    onClick={() => setActiveTab('students')}
                    className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
                      activeTab === 'students'
                        ? 'bg-sky-600 text-white shadow-sm'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    <Users className="h-4 w-4" />
                    Path 1: Students (Classroom View)
                  </button>

                  <button
                    onClick={() => setActiveTab('interviews')}
                    className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
                      activeTab === 'interviews'
                        ? 'bg-sky-600 text-white shadow-sm'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    <BookOpen className="h-4 w-4" />
                    Path 2: Interviews (Customisation & Analytics)
                  </button>
                </div>

                {activeTab === 'interviews' && (
                  <button
                    onClick={() => {
                      setEditingTemplate(null);
                      setIsEditorOpen(true);
                    }}
                    className="flex items-center gap-2 rounded-xl bg-sky-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500"
                  >
                    <Plus className="h-4 w-4" />
                    Create Interview Template
                  </button>
                )}
              </div>

              {/* PATH 1: STUDENTS CLASSROOM VIEW */}
              {activeTab === 'students' && (
                <div>
                  {isLoadingStudents ? (
                    <div className="flex h-64 items-center justify-center">
                      <RefreshCw className="h-6 w-6 animate-spin text-sky-600" />
                    </div>
                  ) : (
                    <ClassroomLayoutView
                      classroomName={selectedClassroom.name}
                      year={selectedClassroom.year}
                      section={selectedClassroom.section}
                      students={students}
                      onSelectStudent={(s) => setSelectedStudentId(s.id)}
                    />
                  )}
                </div>
              )}

              {/* PATH 2: INTERVIEWS (CUSTOMISATION & ANALYTICS) */}
              {activeTab === 'interviews' && (
                <div className="space-y-6">
                  {/* Status Filters */}
                  <div className="flex items-center gap-2 text-xs">
                    {(['all', 'draft', 'published', 'archived'] as const).map((filter) => (
                      <button
                        key={filter}
                        onClick={() => setTemplateFilter(filter)}
                        className={`rounded-xl px-3 py-1.5 font-semibold capitalize transition ${
                          templateFilter === filter
                            ? 'bg-sky-100 text-sky-800 border border-sky-200'
                            : 'text-slate-500 hover:text-slate-800'
                        }`}
                      >
                        {filter} (
                        {filter === 'all'
                          ? templates.length
                          : templates.filter((t) => t.status === filter).length}
                        )
                      </button>
                    ))}
                  </div>

                  {isLoadingTemplates ? (
                    <div className="flex h-64 items-center justify-center">
                      <RefreshCw className="h-6 w-6 animate-spin text-sky-600" />
                    </div>
                  ) : filteredTemplates.length === 0 ? (
                    <div className="flex h-56 flex-col items-center justify-center rounded-2xl border border-dashed border-sky-200 bg-sky-50/30 p-6 text-center text-xs text-slate-500">
                      <BookOpen className="h-8 w-8 text-sky-600 mb-2" />
                      <p>No {templateFilter !== 'all' ? templateFilter : ''} interview templates found.</p>
                      <button
                        onClick={() => {
                          setEditingTemplate(null);
                          setIsEditorOpen(true);
                        }}
                        className="mt-3 text-sky-600 hover:underline font-semibold"
                      >
                        Create your first template
                      </button>
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
                      {filteredTemplates.map((template) => {
                        const isDraft = template.status === 'draft';
                        const isPublished = template.status === 'published';
                        const isArchived = template.status === 'archived';

                        return (
                          <div
                            key={template.id}
                            className="flex flex-col justify-between rounded-2xl border border-sky-100 bg-sky-50/30 p-5 shadow-sm transition hover:border-sky-300 hover:shadow-md"
                          >
                            <div>
                              <div className="flex items-start justify-between gap-3">
                                <div className="flex items-center gap-2">
                                  <span className="rounded-md bg-sky-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-800 border border-sky-200">
                                    {template.domain}
                                  </span>
                                  <span className="text-[11px] font-mono text-slate-500">
                                    v{template.version}
                                  </span>
                                </div>

                                <span
                                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                                    isPublished
                                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                      : isDraft
                                      ? 'bg-amber-50 text-amber-700 border border-amber-200'
                                      : 'bg-slate-100 text-slate-600 border border-slate-200'
                                  }`}
                                >
                                  {template.status}
                                </span>
                              </div>

                              <h3 className="mt-2.5 text-base font-bold text-slate-900">
                                {template.title}
                              </h3>

                              <div className="mt-2 flex flex-wrap gap-2 text-xs text-slate-500">
                                <span>Difficulty: <strong className="capitalize text-slate-800">{template.difficulty}</strong></span>
                                <span>•</span>
                                <span>Budget: <strong className="text-slate-800">{template.question_budget} Qs</strong></span>
                                <span>•</span>
                                <span>Target: <strong className="capitalize text-slate-800">{template.seniority}</strong></span>
                              </div>

                              {/* Topics Tags */}
                              <div className="mt-3 flex flex-wrap gap-1.5">
                                {template.topics.map((t, idx) => (
                                  <span
                                    key={idx}
                                    className="rounded-md bg-white border border-sky-100 px-2 py-0.5 text-[10px] text-slate-600"
                                  >
                                    {t}
                                  </span>
                                ))}
                              </div>

                              {template.focus_notes && (
                                <p className="mt-3 rounded-lg bg-white p-2.5 text-[11px] text-slate-600 italic border border-sky-100">
                                  "{template.focus_notes}"
                                </p>
                              )}
                            </div>

                            {/* Template Card Action Buttons */}
                            <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-sky-100 pt-4">
                              <span className="text-[11px] text-slate-500">
                                {isPublished
                                  ? `${template.completed_count} completed attempts`
                                  : isDraft
                                  ? 'Draft (Editable)'
                                  : 'Archived'}
                              </span>

                              <div className="flex items-center gap-2">
                                {/* DRAFT ACTIONS */}
                                {isDraft && (
                                  <>
                                    <button
                                      onClick={() => {
                                        setEditingTemplate({
                                          id: template.id,
                                          title: template.title,
                                          domain: template.domain,
                                          topics: template.topics,
                                          difficulty: template.difficulty,
                                          seniority: template.seniority,
                                          question_budget: template.question_budget,
                                          focus_notes: template.focus_notes,
                                          available_from: template.available_from,
                                          available_until: template.available_until,
                                        });
                                        setIsEditorOpen(true);
                                      }}
                                      className="flex items-center gap-1 rounded-xl border border-sky-200 bg-white px-3 py-1.5 text-xs font-semibold text-sky-800 transition hover:bg-sky-50"
                                    >
                                      <Edit className="h-3.5 w-3.5" />
                                      Edit
                                    </button>

                                    <button
                                      onClick={() => setPublishingTemplate(template)}
                                      className="flex items-center gap-1 rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white shadow-md shadow-emerald-600/20 transition hover:bg-emerald-500"
                                    >
                                      <Send className="h-3.5 w-3.5" />
                                      Publish
                                    </button>

                                    <button
                                      onClick={() => handleDeleteDraft(template.id, template.title)}
                                      className="rounded-xl border border-rose-200 p-1.5 text-rose-500 transition hover:bg-rose-50"
                                      title="Delete draft"
                                    >
                                      <Trash2 className="h-3.5 w-3.5" />
                                    </button>
                                  </>
                                )}

                                {/* PUBLISHED ACTIONS */}
                                {isPublished && (
                                  <>
                                    <button
                                      onClick={() => setAnalyticsTemplateId(template.id)}
                                      className="flex items-center gap-1.5 rounded-xl bg-sky-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500"
                                    >
                                      <BarChart3 className="h-3.5 w-3.5" />
                                      Results & Analytics
                                    </button>

                                    <button
                                      onClick={() => handleCreateVersion(template.id)}
                                      className="flex items-center gap-1 rounded-xl border border-sky-200 bg-white px-3 py-1.5 text-xs font-semibold text-sky-800 transition hover:bg-sky-50"
                                      title="Fork into a new draft version"
                                    >
                                      <Layers className="h-3.5 w-3.5" />
                                      New Version
                                    </button>

                                    <button
                                      onClick={() => handleArchive(template.id, template.title)}
                                      className="rounded-xl border border-slate-200 p-1.5 text-slate-500 transition hover:bg-slate-100"
                                      title="Archive template"
                                    >
                                      <Archive className="h-3.5 w-3.5" />
                                    </button>
                                  </>
                                )}

                                {/* ARCHIVED ACTIONS */}
                                {isArchived && (
                                  <button
                                    onClick={() => setAnalyticsTemplateId(template.id)}
                                    className="flex items-center gap-1.5 rounded-xl border border-sky-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-sky-800 transition hover:bg-sky-50"
                                  >
                                    <BarChart3 className="h-3.5 w-3.5" />
                                    View Past Results
                                  </button>
                                )}
                              </div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* MODAL 1: STUDENT PROFILE */}
      {selectedStudentId && (
        <StudentProfileModal
          studentId={selectedStudentId}
          onClose={() => setSelectedStudentId(null)}
        />
      )}

      {/* MODAL 2: TEMPLATE EDITOR */}
      {isEditorOpen && selectedClassroom && (
        <TemplateEditorModal
          classroomId={selectedClassroom.id}
          catalogue={catalogue}
          initialData={editingTemplate}
          onClose={() => {
            setIsEditorOpen(false);
            setEditingTemplate(null);
          }}
          onSaved={() => {
            setIsEditorOpen(false);
            setEditingTemplate(null);
            setFeedback({ type: 'success', message: 'Template saved successfully!' });
            loadTemplates(selectedClassroom.id);
          }}
        />
      )}

      {/* MODAL 3: PUBLISH CONFIRMATION DIALOG */}
      {publishingTemplate && selectedClassroom && (
        <PublishConfirmDialog
          templateTitle={publishingTemplate.title}
          classroomName={selectedClassroom.name}
          onConfirm={handlePublishConfirm}
          onCancel={() => setPublishingTemplate(null)}
          isPublishing={isPublishing}
        />
      )}

      {/* MODAL 4: TEMPLATE RESULTS & COHORT ANALYTICS */}
      {analyticsTemplateId && (
        <TemplateAnalyticsModal
          templateId={analyticsTemplateId}
          onClose={() => setAnalyticsTemplateId(null)}
        />
      )}
    </div>
  );
};
export default FacultyDashboard;
