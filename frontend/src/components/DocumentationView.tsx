// src/components/DocumentationView.tsx
import React, { useState, useEffect } from 'react';
import { Documentation } from '../types/analysis.types';
import ReactMarkdown from 'react-markdown';
import './DocumentationView.css';

interface DocumentationViewProps {
  documentation: Documentation | null;
  loading: boolean;
  error?: string;
}

export const DocumentationView: React.FC<DocumentationViewProps> = ({
  documentation,
  loading,
  error,
}) => {
  const [activeTab, setActiveTab] = useState<'summary' | 'full'>('summary');

  if (loading) {
    return (
      <div className="doc-loading">
        <div className="spinner"></div>
        <p>Загружается документация...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="doc-error">
        <p>❌ {error}</p>
      </div>
    );
  }

  if (!documentation) {
    return (
      <div className="doc-empty">
        <p>Документация еще не создана</p>
      </div>
    );
  }

  return (
    <div className="documentation-view">
      <div className="doc-header">
        <h1>{documentation.title}</h1>
        <div className="doc-meta">
          <span className="meta-item">
            📁 Файлов проанализировано: {documentation.files_analyzed}
          </span>
          <span className="meta-item">
            🔤 Языки:{' '}
            {Object.entries(documentation.languages)
              .map(([lang, count]) => `${lang} (${count})`)
              .join(', ')}
          </span>
        </div>
      </div>

      <div className="doc-tabs">
        <button
          className={`tab-btn ${activeTab === 'summary' ? 'active' : ''}`}
          onClick={() => setActiveTab('summary')}
        >
          Краткое описание
        </button>
        <button
          className={`tab-btn ${activeTab === 'full' ? 'active' : ''}`}
          onClick={() => setActiveTab('full')}
        >
          Полная документация
        </button>
      </div>

      <div className="doc-content">
        {activeTab === 'summary' ? (
          <div className="summary">
            <p>{documentation.summary}</p>
          </div>
        ) : (
          <div className="markdown-content">
            <ReactMarkdown>{documentation.full_documentation}</ReactMarkdown>
          </div>
        )}
      </div>
    </div>
  );
};
