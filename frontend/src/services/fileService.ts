import { API_ENDPOINTS } from '../api/config';
import { httpClient } from '../api/httpClient';
import { DownloadResponse, RepositoryFile, UploadResponse } from '../types/file.types';

export const fileService = {
  async listRepositoryFiles(repositoryId: string): Promise<RepositoryFile[]> {
    return httpClient.get<RepositoryFile[]>(API_ENDPOINTS.REPOSITORIES.FILES.LIST(repositoryId));
  },

  async uploadRepositoryFile(repositoryId: string, file: File): Promise<UploadResponse> {
    const data = new FormData();
    data.append('uploaded_file', file);
    return httpClient.postFormData<UploadResponse>(
      API_ENDPOINTS.REPOSITORIES.FILES.UPLOAD(repositoryId),
      data,
    );
  },

  async getDownloadUrl(repositoryId: string, fileId: string): Promise<DownloadResponse> {
    return httpClient.get<DownloadResponse>(
      API_ENDPOINTS.REPOSITORIES.FILES.DOWNLOAD(repositoryId, fileId),
    );
  },

  async deleteRepositoryFile(repositoryId: string, fileId: string): Promise<void> {
    return httpClient.delete<void>(API_ENDPOINTS.REPOSITORIES.FILES.DELETE(repositoryId, fileId));
  },
};
