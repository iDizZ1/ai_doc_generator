// src/pages/Dashboard.tsx
import { useEffect, useMemo, useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { repositoryService } from '../services/repositoryService';
import { Repository, RepositoryCreate, RepositoryFilters } from '../types/repository.types';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorMessage from '../components/ErrorMessage';
import '../Styles/Dashboard.css';
import { analysisService } from '../services/analysisService';
import { DocumentationView } from '../components/DocumentationView';
import { AnalysisJob, Documentation } from '../types/analysis.types';
import { permissions } from '../utils/permissions';
import FileManager from '../components/FileManager';
import { useSEO } from '../hooks/useSEO';
import GitHubStats from '../components/GitHubStats';

const Dashboard = () => {
  useSEO({
    title: 'Личный кабинет',
    description: 'Управляйте репозиториями и просматривайте документацию.',
    canonical: '/dashboard',
    noIndex: true,   // закрытая страница — не индексировать
  });

  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const canManageUsers = permissions.canManageUsers(user?.role);
  const canManageRepositories = permissions.canManageOwnRepositories(user?.role);
  const canAnalyzeRepositories = permissions.canUseAnalysis(user?.role);

  const initialFilters: RepositoryFilters = {
    page: Number(searchParams.get('page') || 1),
    pageSize: Number(searchParams.get('pageSize') || 6),
    search: searchParams.get('search') || '',
    language: searchParams.get('language') || '',
    sortBy: (searchParams.get('sortBy') as RepositoryFilters['sortBy']) || 'created_at',
    sortOrder: (searchParams.get('sortOrder') as RepositoryFilters['sortOrder']) || 'desc',
  };

  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>('');
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [filters, setFilters] = useState<RepositoryFilters>(initialFilters);

  const [showAddForm, setShowAddForm] = useState(false);
  const [editingRepository, setEditingRepository] = useState<Repository | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [analyzingRepoId, setAnalyzingRepoId] = useState<string | null>(null);
  const [analysisJobs, setAnalysisJobs] = useState<Record<string, AnalysisJob>>({});

  const [selectedRepoId, setSelectedRepoId] = useState<string | null>(null);
  const [documentation, setDocumentation] = useState<Documentation | null>(null);
  const [documentationLoading, setDocumentationLoading] = useState(false);

  const [formData, setFormData] = useState<RepositoryCreate>({
    name: '',
    url: '',
    description: '',
    language: '',
  });

  const uniqueLanguages = useMemo(() => {
    return Array.from(new Set(repositories.map((repo) => repo.language).filter(Boolean))) as string[];
  }, [repositories]);

  const updateUrlParams = (next: RepositoryFilters) => {
    const params = new URLSearchParams();
    params.set('page', String(next.page));
    params.set('pageSize', String(next.pageSize));
    params.set('sortBy', next.sortBy);
    params.set('sortOrder', next.sortOrder);
    if (next.search?.trim()) params.set('search', next.search.trim());
    if (next.language?.trim()) params.set('language', next.language.trim());
    setSearchParams(params, { replace: true });
  };

  useEffect(() => {
    loadRepositories();
  }, [filters]);

  useEffect(() => {
    if (selectedRepoId) {
      loadDocumentation(selectedRepoId);
    }
  }, [selectedRepoId]);

  const loadRepositories = async () => {
    try {
      setLoading(true);
      const data = await repositoryService.getRepositories(filters);
      setRepositories(data.repositories);
      setTotal(data.total);
      setTotalPages(data.total_pages);

      if (!selectedRepoId && data.repositories.length > 0) {
        setSelectedRepoId(data.repositories[0].id);
      }

      if (selectedRepoId && !data.repositories.some((r) => r.id === selectedRepoId)) {
        setSelectedRepoId(data.repositories[0]?.id || null);
      }

      setError('');
    } catch (err: any) {
      setError(err.message || 'Ошибка загрузки репозиториев');
    } finally {
      setLoading(false);
    }
  };

  const loadDocumentation = async (repoId: string) => {
    try {
      setDocumentationLoading(true);
      const doc = await analysisService.getDocumentation(repoId);
      setDocumentation(doc);
    } catch (err: any) {
      console.error('Ошибка загрузки документации:', err);
      setDocumentation(null);
    } finally {
      setDocumentationLoading(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const updateFilters = (changes: Partial<RepositoryFilters>) => {
    const nextFilters = {
      ...filters,
      ...changes,
    };

    setFilters(nextFilters);
    updateUrlParams(nextFilters);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!formData.name.trim() || !formData.url.trim()) {
      setError('Название и URL обязательны');
      return;
    }

    try {
      setSubmitting(true);
      setError('');

      const payload = {
        name: formData.name.trim(),
        url: formData.url.trim(),
        description: formData.description?.trim() || undefined,
        language: formData.language?.trim() || undefined,
      };

      if (editingRepository) {
        await repositoryService.updateRepository(editingRepository.id, payload);
      } else {
        await repositoryService.createRepository(payload);
      }

      setFormData({
        name: '',
        url: '',
        description: '',
        language: '',
      });
      setEditingRepository(null);
      setShowAddForm(false);
      await loadRepositories();
    } catch (err: any) {
      setError(err.message || 'Ошибка при добавлении репозитория');
    } finally {
      setSubmitting(false);
    }
  };

  const handleEdit = (repo: Repository) => {
    setEditingRepository(repo);
    setFormData({
      name: repo.name,
      url: repo.url,
      description: repo.description || '',
      language: repo.language || '',
    });
    setShowAddForm(true);
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Вы уверены, что хотите удалить этот репозиторий?')) {
      return;
    }

    try {
      await repositoryService.deleteRepository(id);
      await loadRepositories();
      if (selectedRepoId === id) {
        setSelectedRepoId(null);
        setDocumentation(null);
      }
    } catch (err: any) {
      setError(err.message || 'Ошибка при удалении репозитория');
    }
  };

  const handleAnalyze = async (repoId: string) => {
    try {
      setAnalyzingRepoId(repoId);
      const job = await analysisService.startAnalysis(repoId);
      setAnalysisJobs(prev => ({ ...prev, [repoId]: job }));
      
      // Начинаем проверять прогресс каждые 2 секунды
      pollAnalysisStatus(job.id, repoId);
    } catch (err: any) {
      setError(err.message || 'Ошибка при запуске анализа');
      setAnalyzingRepoId(null);
    }
  };

  const pollAnalysisStatus = async (jobId: string, repoId: string) => {
    const maxAttempts = 150; // 5 минут (150 * 2 сек)
    let attempts = 0;

    const interval = setInterval(async () => {
      try {
        const job = await analysisService.getAnalysisStatus(jobId);
        setAnalysisJobs(prev => ({ ...prev, [repoId]: job }));

        if (job.status === 'completed') {
          clearInterval(interval);
          setAnalyzingRepoId(null);
          
          // Автоматически загружаем документацию если это выбранный репозиторий
          if (selectedRepoId === repoId) {
            await loadDocumentation(repoId);
          }
          
          // Обновляем список репозиториев
          await loadRepositories();
        } else if (job.status === 'failed') {
          clearInterval(interval);
          setAnalyzingRepoId(null);
          setError(job.error_message || 'Анализ завершился с ошибкой');
        }

        attempts++;
        if (attempts >= maxAttempts) {
          clearInterval(interval);
          setAnalyzingRepoId(null);
          setError('Таймаут: анализ занял слишком долго');
        }
      } catch (err) {
        console.error('Ошибка при проверке статуса:', err);
      }
    }, 2000); // Проверяем каждые 2 секунды
  };

  return (
    <div className="dashboard-container">
      {/* Header */}
      <header className="dashboard-header">
        <div className="container">
          <div className="header-content">
            <h1>AI Doc Generator</h1>
            <div className="user-info">
              {canManageUsers && (
                <button onClick={() => navigate('/admin')} className="logout-btn" style={{ marginRight: '8px' }}>
                  Админ-панель
                </button>
              )}
              <span className="user-name">{user?.full_name || user?.email}</span>
              <button onClick={handleLogout} className="logout-btn">
                Выйти
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="dashboard-main">
        <div className="container">
          {/* Welcome section */}
          <div className="welcome-section">
            <h2>Мои репозитории</h2>
            <p>Управляйте репозиториями, документацией и файлами</p>
          </div>

          <section className="repo-form-card" style={{ marginBottom: '16px' }}>
            <div className="form-header">
              <h3>Фильтры и поиск</h3>
            </div>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="search">Поиск</label>
                <input
                  id="search"
                  type="text"
                  className="form-input"
                  placeholder="Название, URL, описание"
                  value={filters.search || ''}
                  onChange={(e) => updateFilters({ page: 1, search: e.target.value })}
                />
              </div>

              <div className="form-group">
                <label htmlFor="languageFilter">Язык</label>
                <input
                  id="languageFilter"
                  type="text"
                  list="languages"
                  className="form-input"
                  placeholder="Python, JavaScript..."
                  value={filters.language || ''}
                  onChange={(e) => updateFilters({ page: 1, language: e.target.value })}
                />
                <datalist id="languages">
                  {uniqueLanguages.map((lang) => (
                    <option key={lang} value={lang} />
                  ))}
                </datalist>
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="sortBy">Сортировка</label>
                <select
                  id="sortBy"
                  className="form-input"
                  value={filters.sortBy}
                  onChange={(e) => updateFilters({ sortBy: e.target.value as RepositoryFilters['sortBy'] })}
                >
                  <option value="created_at">По дате создания</option>
                  <option value="updated_at">По дате обновления</option>
                  <option value="name">По названию</option>
                  <option value="language">По языку</option>
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="sortOrder">Порядок</label>
                <select
                  id="sortOrder"
                  className="form-input"
                  value={filters.sortOrder}
                  onChange={(e) => updateFilters({ sortOrder: e.target.value as RepositoryFilters['sortOrder'] })}
                >
                  <option value="desc">По убыванию</option>
                  <option value="asc">По возрастанию</option>
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="pageSize">На странице</label>
                <select
                  id="pageSize"
                  className="form-input"
                  value={filters.pageSize}
                  onChange={(e) => updateFilters({ page: 1, pageSize: Number(e.target.value) })}
                >
                  <option value={6}>6</option>
                  <option value={12}>12</option>
                  <option value={24}>24</option>
                </select>
              </div>
            </div>

            <div className="form-actions">
              <button
                className="btn-secondary"
                type="button"
                onClick={() => updateFilters({
                  page: 1,
                  pageSize: 6,
                  search: '',
                  language: '',
                  sortBy: 'created_at',
                  sortOrder: 'desc',
                })}
              >
                Сбросить
              </button>
              <span>Найдено: {total}</span>
            </div>
          </section>

          {/* Error message */}
          {error && (
            <ErrorMessage 
              message={error} 
              onClose={() => setError('')}
            />
          )}

          {/* Add repository button */}
          {!showAddForm && canManageRepositories && (
            <button 
                  onClick={() => {
                    setEditingRepository(null);
                    setFormData({ name: '', url: '', description: '', language: '' });
                    setShowAddForm(true);
                  }} 
              className="add-repo-btn"
            >
              + Добавить репозиторий
            </button>
          )}

          {/* Add repository form */}
          {showAddForm && canManageRepositories && (
            <div className="repo-form-card">
              <div className="form-header">
                <h3>{editingRepository ? 'Редактировать репозиторий' : 'Добавить новый репозиторий'}</h3>
                <button 
                  onClick={() => {
                    setShowAddForm(false);
                    setEditingRepository(null);
                  }}
                  className="close-btn"
                >
                  ×
                </button>
              </div>

              <form onSubmit={handleSubmit} className="repo-form">
                <div className="form-row">
                  <div className="form-group">
                    <label htmlFor="name">Название *</label>
                    <input
                      type="text"
                      id="name"
                      name="name"
                      value={formData.name}
                      onChange={handleInputChange}
                      className="form-input"
                      placeholder="my-awesome-project"
                      disabled={submitting}
                      required
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor="language">Язык</label>
                    <input
                      type="text"
                      id="language"
                      name="language"
                      value={formData.language}
                      onChange={handleInputChange}
                      className="form-input"
                      placeholder="Python"
                      disabled={submitting}
                    />
                  </div>
                </div>

                <div className="form-group">
                  <label htmlFor="url">GitHub URL *</label>
                  <input
                    type="text"
                    id="url"
                    name="url"
                    value={formData.url}
                    onChange={handleInputChange}
                    className="form-input"
                    placeholder="https://github.com/username/repo"
                    disabled={submitting}
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="description">Описание</label>
                  <textarea
                    id="description"
                    name="description"
                    value={formData.description}
                    onChange={handleInputChange}
                    className="form-input"
                    placeholder="описание файла"
                    rows={3}
                    disabled={submitting}
                  />
                </div>

                <div className="form-actions">
                  <button 
                    type="button"
                    onClick={() => setShowAddForm(false)}
                    className="btn-secondary"
                    disabled={submitting}
                  >
                    Отмена
                  </button>
                  <button 
                    type="submit" 
                    className="btn-primary"
                    disabled={submitting}
                  >
                    {submitting ? 'Сохранение...' : editingRepository ? 'Сохранить' : 'Добавить'}
                  </button>
                </div>
              </form>
            </div>
          )}

          {/* Основной контент с двумя панелями */}
          {loading ? (
            <LoadingSpinner message="Загрузка репозиториев..." />
          ) : repositories.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">📦</div>
              <h3>Репозитории не найдены</h3>
              <p>Добавьте свой первый репозиторий для начала работы</p>
            </div>
          ) : (
            <div className="dashboard-layout">
              {/* Левая панель - список репозиториев */}
              <div className="repos-panel">
                <div className="repos-list">
                  {repositories.map(repo => (
                    <div
                      key={repo.id}
                      className={`repo-card ${selectedRepoId === repo.id ? 'selected' : ''}`}
                      onClick={() => setSelectedRepoId(repo.id)}
                    >
                      <div className="repo-header">
                        <h3>{repo.name}</h3>
                        {repo.language && (
                          <span className="language-badge">{repo.language}</span>
                        )}
                      </div>

                      {repo.description && (
                        <p className="repo-description">{repo.description}</p>
                      )}

                      <a 
                        href={repo.url} 
                        target="_blank" 
                        rel="noopener noreferrer"
                        className="repo-url"
                      >
                        {repo.url}
                      </a>

                      <div className="repo-meta">
                        <span className="repo-date">
                          Создан: {new Date(repo.created_at).toLocaleDateString('ru-RU')}
                        </span>
                        {repo.documentation_status && (
                          <span className={`status-badge ${repo.documentation_status}`}>
                            {repo.documentation_status === 'completed' ? '✅ Готово' : 
                             repo.documentation_status === 'processing' ? '🔄 В процессе' : 
                             '⏳ Ожидает'}
                          </span>
                        )}
                      </div>

                      <div className="repo-actions">
                        {canAnalyzeRepositories && (
                          <button 
                            onClick={(e) => {
                              e.stopPropagation();
                              handleAnalyze(repo.id);
                            }}
                            className="btn-action btn-analyze"
                            disabled={analyzingRepoId === repo.id}
                          >
                            {analyzingRepoId === repo.id 
                              ? `Анализ... ${analysisJobs[repo.id]?.progress || 0}%` 
                              : 'Анализировать'}
                          </button>
                        )}
                        {canManageRepositories && (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleEdit(repo);
                            }}
                            className="btn-action"
                          >
                            Изменить
                          </button>
                        )}
                        {canManageRepositories && (
                          <button 
                            onClick={(e) => {
                              e.stopPropagation();
                              handleDelete(repo.id);
                            }}
                            className="btn-action btn-delete"
                          >
                            Удалить
                          </button>
                        )}
                      </div>

                      {analysisJobs[repo.id] && (
                        <div className="analysis-progress">
                          <div className="progress-bar">
                            <div 
                              className="progress-fill"
                              style={{ width: `${analysisJobs[repo.id].progress}%` }}
                            ></div>
                          </div>
                          <span className="status">
                            {analysisJobs[repo.id].status === 'completed' ? '✅ Готово' :
                             analysisJobs[repo.id].status === 'failed' ? '❌ Ошибка' :
                             'Обработка...'}
                          </span>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Правая панель - документация */}
              <div className="doc-panel">
                {selectedRepoId ? (
                  <>
                    <GitHubStats
                      repoUrl={repositories.find(r => r.id === selectedRepoId)?.url ?? ''}
                    />
                    <FileManager repositoryId={selectedRepoId} />
                    <DocumentationView 
                      documentation={documentation}
                      loading={documentationLoading}
                      error={analysisJobs[selectedRepoId]?.error_message}
                      repoName={repositories.find(r => r.id === selectedRepoId)?.name}
                    />
                  </>
                ) : (
                  <div className="no-selection">
                    <div className="empty-icon">📚</div>
                    <h3>Выберите репозиторий</h3>
                    <p>Выберите репозиторий из списка слева для просмотра документации</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {totalPages > 1 && (
            <div className="form-actions" style={{ marginTop: '16px' }}>
              <button
                className="btn-secondary"
                type="button"
                disabled={filters.page <= 1}
                onClick={() => updateFilters({ page: filters.page - 1 })}
              >
                Назад
              </button>
              <span>Страница {filters.page} из {totalPages}</span>
              <button
                className="btn-secondary"
                type="button"
                disabled={filters.page >= totalPages}
                onClick={() => updateFilters({ page: filters.page + 1 })}
              >
                Вперед
              </button>
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default Dashboard;