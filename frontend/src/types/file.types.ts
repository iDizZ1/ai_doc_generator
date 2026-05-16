export interface RepositoryFile {
  id: string;
  repository_id: string;
  owner_id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
}

export interface UploadResponse {
  file: RepositoryFile;
}

export interface DownloadResponse {
  file_id: string;
  download_url: string;
  expires_in_seconds: number;
}
