import { ChangeEvent, useEffect, useMemo, useState } from 'react';

import { fileService } from '../services/fileService';
import { RepositoryFile } from '../types/file.types';

interface Props {
  repositoryId: string;
}

const MAX_FILE_SIZE_MB = 10;
const ALLOWED_TYPES = [
  'application/pdf',
  'text/plain',
  'text/markdown',
  'application/json',
  'text/csv',
];

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function FileManager({ repositoryId }: Props) {
  const [files, setFiles] = useState<RepositoryFile[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string>('');

  const acceptedTypes = useMemo(() => ALLOWED_TYPES.join(','), []);

  const loadFiles = async () => {
    try {
      setLoading(true);
      const data = await fileService.listRepositoryFiles(repositoryId);
      setFiles(data);
      setError('');
    } catch (err: any) {
      setError(err.message || 'Не удалось загрузить список файлов');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFiles();
  }, [repositoryId]);

  const onUpload = async (event: ChangeEvent<HTMLInputElement>) => {
    const selected = event.target.files?.[0];
    if (!selected) return;

    const maxBytes = MAX_FILE_SIZE_MB * 1024 * 1024;
    if (selected.size > maxBytes) {
      setError(`Файл превышает ${MAX_FILE_SIZE_MB} MB`);
      event.target.value = '';
      return;
    }

    if (!ALLOWED_TYPES.includes(selected.type)) {
      setError('Тип файла не поддерживается');
      event.target.value = '';
      return;
    }

    try {
      setUploading(true);
      await fileService.uploadRepositoryFile(repositoryId, selected);
      await loadFiles();
    } catch (err: any) {
      setError(err.message || 'Ошибка загрузки файла');
    } finally {
      setUploading(false);
      event.target.value = '';
    }
  };

  const onDownload = async (fileId: string) => {
    try {
      const payload = await fileService.getDownloadUrl(repositoryId, fileId);
      window.open(payload.download_url, '_blank', 'noopener,noreferrer');
    } catch (err: any) {
      setError(err.message || 'Ошибка получения ссылки для скачивания');
    }
  };

  const onDelete = async (fileId: string) => {
    if (!confirm('Удалить файл?')) return;

    try {
      await fileService.deleteRepositoryFile(repositoryId, fileId);
      await loadFiles();
    } catch (err: any) {
      setError(err.message || 'Ошибка удаления файла');
    }
  };

  return (
    <section className="repo-form-card" style={{ marginBottom: '16px' }}>
      <div className="form-header">
        <h3>Файлы репозитория</h3>
      </div>

      {error && <p style={{ color: '#b00020', marginTop: 8 }}>{error}</p>}

      <div style={{ marginTop: 12, marginBottom: 12 }}>
        <input
          type="file"
          accept={acceptedTypes}
          onChange={onUpload}
          disabled={uploading}
        />
        {uploading && <p>Загрузка...</p>}
      </div>

      {loading ? (
        <p>Загрузка файлов...</p>
      ) : files.length === 0 ? (
        <p>Файлов пока нет.</p>
      ) : (
        <div className="repos-list">
          {files.map((file) => (
            <div key={file.id} className="repo-card">
              <div className="repo-header">
                <h3>{file.original_filename}</h3>
                <span className="language-badge">{formatBytes(file.size_bytes)}</span>
              </div>
              <p className="repo-description">{file.content_type}</p>
              <div className="repo-actions">
                <button className="btn-action btn-analyze" onClick={() => onDownload(file.id)}>
                  Скачать
                </button>
                <button className="btn-action btn-delete" onClick={() => onDelete(file.id)}>
                  Удалить
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
