import { useState, useEffect, useCallback, useRef } from 'react';
import { Button } from './components/ui/button';
import { Progress } from './components/ui/progress';
import { Badge } from './components/ui/badge';
import { Skeleton } from './components/ui/skeleton';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './components/ui/select';

// ── Types ───────────────────────────────────────────────────

interface Task {
  index: number;
  task_id: string;
  batch: string;
  paper_category: string;
  category: string;
  subcategory: string;
  difficulty: string;
  prompt: string;
  num_models_rated: number;
}

interface Evaluation {
  if_rated: boolean;
  if_hasobject: boolean | null;
  if_position_correct: boolean | null;
  if_material_correct: boolean | null;
  if_shape_correct: boolean | null;
  if_goodlooking: number | null;
  rated_at: string | null;
}

interface EvaluationsMap {
  [taskId: string]: {
    [modelName: string]: Evaluation;
  };
}

interface Filters {
  category: string;
  subcategory: string;
  difficulty: string;
}

interface FilterOptions {
  categories: string[];
  subcategories: string[];
  difficulties: string[];
}

interface Screenshots {
  [model: string]: string | string[];
}

// ── Helpers ─────────────────────────────────────────────────

const EMPTY_EVAL: Evaluation = {
  if_rated: false,
  if_hasobject: null,
  if_position_correct: null,
  if_material_correct: null,
  if_shape_correct: null,
  if_goodlooking: null,
  rated_at: null,
};

const LS_KEY = 'human-eval-ui-evaluations';

function loadLocalEvals(): EvaluationsMap {
  try {
    const raw = localStorage.getItem(LS_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function saveLocalEvals(evals: EvaluationsMap) {
  localStorage.setItem(LS_KEY, JSON.stringify(evals));
}

// ── ImageWithFallback ───────────────────────────────────────

function ImageWithFallback({ src, alt }: { src: string; alt: string }) {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);

  return (
    <div className="relative rounded-lg overflow-hidden border border-border bg-muted aspect-square">
      {!loaded && !error && (
        <Skeleton className="absolute inset-0 w-full h-full" />
      )}
      {error ? (
        <div className="flex items-center justify-center w-full h-full text-muted-foreground text-sm">
          Image not found
        </div>
      ) : (
        <img
          src={src}
          alt={alt}
          className={`w-full h-full object-contain transition-opacity ${loaded ? 'opacity-100' : 'opacity-0'}`}
          onLoad={() => setLoaded(true)}
          onError={() => setError(true)}
        />
      )}
    </div>
  );
}

// ── Main App ────────────────────────────────────────────────

export default function App() {
  // Data
  const [tasks, setTasks] = useState<Task[]>([]);
  const [filteredTasks, setFilteredTasks] = useState<Task[]>([]);
  const [filterOptions, setFilterOptions] = useState<FilterOptions>({
    categories: [],
    subcategories: [],
    difficulties: [],
  });
  const [screenshots, setScreenshots] = useState<Screenshots>({});
  const [evaluations, setEvaluations] = useState<EvaluationsMap>({});

  // Navigation
  const [currentTaskIndex, setCurrentTaskIndex] = useState(0);
  const [currentModelIndex, setCurrentModelIndex] = useState(0);

  // Filters
  const [filters, setFilters] = useState<Filters>({
    category: '__all__',
    subcategory: '__all__',
    difficulty: '__all__',
  });

  // UI state
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statsInfo, setStatsInfo] = useState<{ evaluated_pairs: number; total_task_model_pairs: number } | null>(null);
  const [saveMessage, setSaveMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  // Track the previous task+model for auto-save on navigation
  const prevRef = useRef<{ taskId: string; model: string } | null>(null);

  // ── Derived state ──────────────────────────────────────

  const currentTask = filteredTasks[currentTaskIndex] ?? null;
  const models = currentTask ? Object.keys(screenshots).sort() : [];
  const currentModel = models[currentModelIndex] ?? '';

  const currentEval: Evaluation =
    (currentTask && currentModel
      ? evaluations[currentTask.task_id]?.[currentModel]
      : null) ?? { ...EMPTY_EVAL };

  const currentImages: string[] = (() => {
    if (!currentModel || !screenshots[currentModel]) return [];
    const val = screenshots[currentModel];
    return Array.isArray(val) ? val : [val];
  })();

  // ── Data loading ───────────────────────────────────────

  useEffect(() => {
    async function init() {
      try {
        const [tasksRes, evalsRes] = await Promise.all([
          fetch('/api/tasks'),
          fetch('/api/evaluations'),
        ]);
        if (!tasksRes.ok) throw new Error('Failed to load tasks');

        const tasksData = await tasksRes.json();
        setTasks(tasksData.tasks);
        setFilterOptions(tasksData.filters);
        setFilteredTasks(tasksData.tasks);

        if (evalsRes.ok) {
          const evalsData = await evalsRes.json();
          const merged = { ...loadLocalEvals(), ...evalsData.evaluations };
          setEvaluations(merged);
          saveLocalEvals(merged);
        } else {
          setEvaluations(loadLocalEvals());
        }

        setLoading(false);
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : 'Unknown error');
        setLoading(false);
      }
    }
    init();
  }, []);

  // Load screenshots when task changes
  useEffect(() => {
    if (!currentTask) return;
    let cancelled = false;
    async function loadScreenshots() {
      try {
        const res = await fetch(`/api/tasks/${currentTask.task_id}/screenshots`);
        if (!res.ok) throw new Error('Failed to load screenshots');
        const data = await res.json();
        if (!cancelled) {
          setScreenshots(data.models || {});
          setCurrentModelIndex(0);
        }
      } catch {
        if (!cancelled) setScreenshots({});
      }
    }
    loadScreenshots();
    return () => { cancelled = true; };
  }, [currentTask?.task_id]);

  // Refresh stats periodically
  useEffect(() => {
    async function loadStats() {
      try {
        const res = await fetch('/api/stats');
        if (res.ok) setStatsInfo(await res.json());
      } catch { /* ignore */ }
    }
    loadStats();
    const interval = setInterval(loadStats, 30000);
    return () => clearInterval(interval);
  }, []);

  // ── Filtering ──────────────────────────────────────────

  useEffect(() => {
    let result = tasks;
    if (filters.category !== '__all__') {
      result = result.filter((t) => t.category === filters.category);
    }
    if (filters.subcategory !== '__all__') {
      result = result.filter((t) => t.subcategory === filters.subcategory);
    }
    if (filters.difficulty !== '__all__') {
      result = result.filter((t) => t.difficulty === filters.difficulty);
    }
    setFilteredTasks(result);
    setCurrentTaskIndex(0);
    setCurrentModelIndex(0);
  }, [filters, tasks]);

  // ── Evaluation helpers ─────────────────────────────────

  const updateEvaluation = useCallback(
    (field: keyof Evaluation, value: boolean | number | null) => {
      if (!currentTask || !currentModel) return;
      setEvaluations((prev) => {
        const next = { ...prev };
        if (!next[currentTask.task_id]) next[currentTask.task_id] = {};
        const updated = {
          ...(next[currentTask.task_id][currentModel] ?? { ...EMPTY_EVAL }),
          [field]: value,
        };
        // Auto-compute if_rated and rated_at
        const allFilled =
          updated.if_hasobject !== null &&
          updated.if_position_correct !== null &&
          updated.if_material_correct !== null &&
          updated.if_shape_correct !== null &&
          updated.if_goodlooking !== null;
        updated.if_rated = allFilled;
        if (allFilled && !updated.rated_at) {
          updated.rated_at = new Date().toISOString();
        }
        next[currentTask.task_id][currentModel] = updated;
        saveLocalEvals(next);
        return next;
      });
    },
    [currentTask, currentModel],
  );

  // Auto-save to server when navigating away from a task+model
  const saveToServer = useCallback(
    async (taskId: string, model: string) => {
      const evalData = evaluations[taskId]?.[model];
      if (!evalData) return;
      // Only save if at least one field is set
      const hasData =
        evalData.if_hasobject !== null ||
        evalData.if_position_correct !== null ||
        evalData.if_material_correct !== null ||
        evalData.if_shape_correct !== null ||
        evalData.if_goodlooking !== null;
      if (!hasData) return;
      try {
        await fetch('/api/evaluations', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            task_id: taskId,
            model_name: model,
            evaluation: evalData,
          }),
        });
      } catch { /* silently fail, localStorage has the data */ }
    },
    [evaluations],
  );

  // Manual submit
  const handleSubmit = useCallback(async () => {
    if (!currentTask || !currentModel) return;
    const evalData = evaluations[currentTask.task_id]?.[currentModel];
    if (!evalData) {
      setSaveMessage({ text: 'Nothing to save — no evaluation data yet.', type: 'error' });
      setTimeout(() => setSaveMessage(null), 3000);
      return;
    }
    try {
      const res = await fetch('/api/evaluations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          task_id: currentTask.task_id,
          model_name: currentModel,
          evaluation: evalData,
        }),
      });
      const data = await res.json();
      if (res.ok) {
        setSaveMessage({ text: `Saved to ${data.saved_to}`, type: 'success' });
      } else {
        setSaveMessage({ text: `Save failed: ${data.error}`, type: 'error' });
      }
    } catch {
      setSaveMessage({ text: 'Save failed — server unreachable.', type: 'error' });
    }
    setTimeout(() => setSaveMessage(null), 4000);
  }, [currentTask, currentModel, evaluations]);

  // Save previous task+model when navigating
  useEffect(() => {
    if (prevRef.current) {
      saveToServer(prevRef.current.taskId, prevRef.current.model);
    }
    if (currentTask && currentModel) {
      prevRef.current = { taskId: currentTask.task_id, model: currentModel };
    }
  }, [currentTask?.task_id, currentModel]);

  // ── Navigation ─────────────────────────────────────────

  const goToTask = useCallback(
    (delta: number) => {
      setCurrentTaskIndex((prev) => {
        const next = prev + delta;
        if (next < 0 || next >= filteredTasks.length) return prev;
        return next;
      });
    },
    [filteredTasks.length],
  );

  // Keyboard navigation
  useEffect(() => {
    function handleKey(e: KeyboardEvent) {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        goToTask(-1);
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        goToTask(1);
      }
    }
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [goToTask]);

  // ── Evaluation progress for current task ───────────────

  const taskProgress = (() => {
    if (!currentTask) return { done: 0, total: 0 };
    const taskEvals = evaluations[currentTask.task_id] ?? {};
    const done = Object.values(taskEvals).filter((e) => e.if_rated).length;
    return { done, total: models.length };
  })();

  // ── Render ─────────────────────────────────────────────

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-muted-foreground">Loading tasks...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-red-500">Error: {error}</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background p-8">
      <div className="max-w-5xl mx-auto space-y-6">
        {/* ── Global Progress Bar ── */}
        {statsInfo && (
          <div className="bg-card border border-border rounded-lg p-4 space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">
                Overall Progress: {statsInfo.evaluated_pairs} / {statsInfo.total_task_model_pairs} evaluated
              </span>
              <span className="text-foreground font-medium">
                {statsInfo.total_task_model_pairs > 0
                  ? Math.round((statsInfo.evaluated_pairs / statsInfo.total_task_model_pairs) * 100)
                  : 0}%
              </span>
            </div>
            <Progress
              value={
                statsInfo.total_task_model_pairs > 0
                  ? (statsInfo.evaluated_pairs / statsInfo.total_task_model_pairs) * 100
                  : 0
              }
            />
          </div>
        )}

        {/* ── Filter Bar ── */}
        <div className="bg-card border border-border rounded-lg p-4">
          <div className="flex items-center gap-4 flex-wrap">
            <div className="flex items-center gap-2">
              <span className="text-muted-foreground text-sm">Category:</span>
              <Select
                value={filters.category}
                onValueChange={(v) => setFilters((f) => ({ ...f, category: v }))}
              >
                <SelectTrigger className="w-[200px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="__all__">All</SelectItem>
                  {filterOptions.categories.map((c) => (
                    <SelectItem key={c} value={c}>{c}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="flex items-center gap-2">
              <span className="text-muted-foreground text-sm">Subcategory:</span>
              <Select
                value={filters.subcategory}
                onValueChange={(v) => setFilters((f) => ({ ...f, subcategory: v }))}
              >
                <SelectTrigger className="w-[220px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="__all__">All</SelectItem>
                  {filterOptions.subcategories.map((c) => (
                    <SelectItem key={c} value={c}>{c}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="flex items-center gap-2">
              <span className="text-muted-foreground text-sm">Difficulty:</span>
              <Select
                value={filters.difficulty}
                onValueChange={(v) => setFilters((f) => ({ ...f, difficulty: v }))}
              >
                <SelectTrigger className="w-[140px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="__all__">All</SelectItem>
                  {filterOptions.difficulties.map((c) => (
                    <SelectItem key={c} value={c}>{c}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <Badge variant="secondary" className="ml-auto">
              {filteredTasks.length} tasks
            </Badge>
          </div>
        </div>

        {/* ── Task Navigation ── */}
        <div className="flex items-center justify-between">
          <Button
            variant="outline"
            disabled={currentTaskIndex === 0}
            onClick={() => goToTask(-1)}
          >
            Previous
          </Button>

          <span className="text-muted-foreground text-sm">
            Task {filteredTasks.length > 0 ? currentTaskIndex + 1 : 0} / {filteredTasks.length}
          </span>

          <Button
            variant="outline"
            disabled={currentTaskIndex >= filteredTasks.length - 1}
            onClick={() => goToTask(1)}
          >
            Next
          </Button>
        </div>

        {currentTask && (
          <>
            {/* ── Task Metadata Header ── */}
            <div className="bg-card border border-border rounded-lg p-6 space-y-4">
              <div className="flex items-start justify-between gap-4">
                <h1 className="text-foreground">Task: {currentTask.task_id}</h1>
                <div className="flex gap-4">
                  <div className="bg-secondary/50 rounded-md p-3 border border-border min-w-[200px]">
                    <div className="text-muted-foreground mb-2" style={{ fontSize: '0.875rem' }}>Prompt</div>
                    <p className="text-foreground">{currentTask.prompt}</p>
                  </div>
                  <div className="bg-secondary/50 rounded-md p-3 border border-border">
                    <div className="text-muted-foreground mb-1" style={{ fontSize: '0.875rem' }}>Model</div>
                    <div className="text-foreground">{currentModel || '—'}</div>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-4 gap-4">
                <div className="bg-secondary/50 rounded-md p-3 border border-border">
                  <div className="text-muted-foreground mb-1" style={{ fontSize: '0.875rem' }}>Category</div>
                  <div className="text-foreground">{currentTask.category}</div>
                </div>
                <div className="bg-secondary/50 rounded-md p-3 border border-border">
                  <div className="text-muted-foreground mb-1" style={{ fontSize: '0.875rem' }}>Subcategory</div>
                  <div className="text-foreground">{currentTask.subcategory}</div>
                </div>
                <div className="bg-secondary/50 rounded-md p-3 border border-border">
                  <div className="text-muted-foreground mb-1" style={{ fontSize: '0.875rem' }}>Paper Category</div>
                  <div className="text-foreground">{currentTask.paper_category}</div>
                </div>
                <div className="bg-secondary/50 rounded-md p-3 border border-border">
                  <div className="text-muted-foreground mb-1" style={{ fontSize: '0.875rem' }}>Difficulty</div>
                  <div className="text-foreground">{currentTask.difficulty}</div>
                </div>
              </div>
            </div>

            {/* ── Model Selector + Task Model Progress ── */}
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <span className="text-muted-foreground text-sm">Model:</span>
                <Select
                  value={currentModel}
                  onValueChange={(v) => {
                    const idx = models.indexOf(v);
                    if (idx >= 0) setCurrentModelIndex(idx);
                  }}
                >
                  <SelectTrigger className="w-[260px]">
                    <SelectValue placeholder="No models available" />
                  </SelectTrigger>
                  <SelectContent>
                    {models.map((m) => {
                      const evalDone = evaluations[currentTask.task_id]?.[m];
                      const complete = evalDone?.if_rated === true;
                      return (
                        <SelectItem key={m} value={m}>
                          {complete ? '\u2713 ' : ''}{m}
                        </SelectItem>
                      );
                    })}
                  </SelectContent>
                </Select>
              </div>

              <span className="text-muted-foreground text-sm">
                {taskProgress.done} / {taskProgress.total} models evaluated
              </span>

              <div className="flex gap-1 ml-auto">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={currentModelIndex === 0}
                  onClick={() => setCurrentModelIndex((i) => i - 1)}
                >
                  Prev Model
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={currentModelIndex >= models.length - 1}
                  onClick={() => setCurrentModelIndex((i) => i + 1)}
                >
                  Next Model
                </Button>
              </div>
            </div>

            {/* ── Visual Evaluation Area ── */}
            <div className="space-y-6">
              {/* 2x2 Image Grid */}
              <div className="grid grid-cols-2 gap-4 max-w-3xl mx-auto">
                {currentImages.length > 0 ? (
                  currentImages.map((src, index) => (
                    <ImageWithFallback
                      key={`${currentTask.task_id}-${currentModel}-${index}`}
                      src={src}
                      alt={`${currentModel} view ${index + 1}`}
                    />
                  ))
                ) : (
                  <div className="col-span-2 flex items-center justify-center h-64 text-muted-foreground">
                    {models.length === 0
                      ? 'No screenshots available for this task'
                      : 'No images for this model'}
                  </div>
                )}
              </div>

              {/* ── Evaluation Controls ── */}
              <div className="max-w-3xl mx-auto space-y-4">
                {/* Four criteria in a row */}
                <div className="grid grid-cols-4 gap-4">
                  {/* Object Presence */}
                  <div className="bg-secondary/50 border border-border rounded-lg p-4">
                    <div className="text-muted-foreground mb-3" style={{ fontSize: '0.875rem' }}>Object Presence</div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => updateEvaluation('if_hasobject', true)}
                        className={`flex-1 px-4 py-3 rounded-lg border-2 transition-all ${
                          currentEval.if_hasobject === true
                            ? 'bg-green-500 border-green-500 text-white'
                            : 'bg-secondary/50 border-border text-foreground hover:border-green-500'
                        }`}
                      >
                        Yes
                      </button>
                      <button
                        onClick={() => updateEvaluation('if_hasobject', false)}
                        className={`flex-1 px-4 py-3 rounded-lg border-2 transition-all ${
                          currentEval.if_hasobject === false
                            ? 'bg-red-500 border-red-500 text-white'
                            : 'bg-secondary/50 border-border text-foreground hover:border-red-500'
                        }`}
                      >
                        No
                      </button>
                    </div>
                  </div>

                  {/* Spatial Correctness */}
                  <div className="bg-secondary/50 border border-border rounded-lg p-4">
                    <div className="text-muted-foreground mb-3" style={{ fontSize: '0.875rem' }}>Spatial Correctness</div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => updateEvaluation('if_position_correct', true)}
                        className={`flex-1 px-4 py-3 rounded-lg border-2 transition-all ${
                          currentEval.if_position_correct === true
                            ? 'bg-green-500 border-green-500 text-white'
                            : 'bg-secondary/50 border-border text-foreground hover:border-green-500'
                        }`}
                      >
                        Yes
                      </button>
                      <button
                        onClick={() => updateEvaluation('if_position_correct', false)}
                        className={`flex-1 px-4 py-3 rounded-lg border-2 transition-all ${
                          currentEval.if_position_correct === false
                            ? 'bg-red-500 border-red-500 text-white'
                            : 'bg-secondary/50 border-border text-foreground hover:border-red-500'
                        }`}
                      >
                        No
                      </button>
                    </div>
                  </div>

                  {/* Material Correctness */}
                  <div className="bg-secondary/50 border border-border rounded-lg p-4">
                    <div className="text-muted-foreground mb-3" style={{ fontSize: '0.875rem' }}>Material Correctness</div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => updateEvaluation('if_material_correct', true)}
                        className={`flex-1 px-4 py-3 rounded-lg border-2 transition-all ${
                          currentEval.if_material_correct === true
                            ? 'bg-green-500 border-green-500 text-white'
                            : 'bg-secondary/50 border-border text-foreground hover:border-green-500'
                        }`}
                      >
                        Yes
                      </button>
                      <button
                        onClick={() => updateEvaluation('if_material_correct', false)}
                        className={`flex-1 px-4 py-3 rounded-lg border-2 transition-all ${
                          currentEval.if_material_correct === false
                            ? 'bg-red-500 border-red-500 text-white'
                            : 'bg-secondary/50 border-border text-foreground hover:border-red-500'
                        }`}
                      >
                        No
                      </button>
                    </div>
                  </div>

                  {/* Shape Correctness */}
                  <div className="bg-secondary/50 border border-border rounded-lg p-4">
                    <div className="text-muted-foreground mb-3" style={{ fontSize: '0.875rem' }}>Shape Correctness</div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => updateEvaluation('if_shape_correct', true)}
                        className={`flex-1 px-4 py-3 rounded-lg border-2 transition-all ${
                          currentEval.if_shape_correct === true
                            ? 'bg-green-500 border-green-500 text-white'
                            : 'bg-secondary/50 border-border text-foreground hover:border-green-500'
                        }`}
                      >
                        Yes
                      </button>
                      <button
                        onClick={() => updateEvaluation('if_shape_correct', false)}
                        className={`flex-1 px-4 py-3 rounded-lg border-2 transition-all ${
                          currentEval.if_shape_correct === false
                            ? 'bg-red-500 border-red-500 text-white'
                            : 'bg-secondary/50 border-border text-foreground hover:border-red-500'
                        }`}
                      >
                        No
                      </button>
                    </div>
                  </div>
                </div>

                {/* Visual Quality */}
                <div className="bg-secondary/50 border border-border rounded-lg p-4">
                  <div className="text-muted-foreground mb-3" style={{ fontSize: '0.875rem' }}>Visual Quality (0-10)</div>
                  <div className="flex gap-2">
                    {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((score) => {
                      const getScoreColor = (s: number) => {
                        if (s <= 3) return 'red';
                        if (s <= 6) return 'yellow';
                        return 'green';
                      };
                      const color = getScoreColor(score);
                      const selectedClasses = color === 'red'
                        ? 'bg-red-500 border-red-500 text-white'
                        : color === 'yellow'
                        ? 'bg-yellow-500 border-yellow-500 text-white'
                        : 'bg-green-500 border-green-500 text-white';
                      const hoverColor = color === 'red'
                        ? 'hover:border-red-500'
                        : color === 'yellow'
                        ? 'hover:border-yellow-500'
                        : 'hover:border-green-500';

                      return (
                        <button
                          key={score}
                          onClick={() => updateEvaluation('if_goodlooking', score)}
                          className={`flex-1 px-3 py-3 rounded-lg border-2 transition-all ${
                            currentEval.if_goodlooking === score
                              ? selectedClasses
                              : `bg-secondary/50 border-border text-foreground ${hoverColor}`
                          }`}
                        >
                          {score}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Submit Button */}
                <div className="flex items-center gap-4">
                  <Button onClick={handleSubmit} className="px-8">
                    Submit
                  </Button>
                  {saveMessage && (
                    <span className={`text-sm ${saveMessage.type === 'success' ? 'text-green-500' : 'text-red-500'}`}>
                      {saveMessage.text}
                    </span>
                  )}
                </div>
              </div>
            </div>
          </>
        )}

        {!currentTask && filteredTasks.length === 0 && (
          <div className="text-center text-muted-foreground py-16">
            No tasks match the current filters.
          </div>
        )}
      </div>
    </div>
  );
}
