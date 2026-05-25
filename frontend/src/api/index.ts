/**
 * API Service for AI Manga Drama
 */
import axios, { AxiosInstance } from 'axios';
import type {
  StoryConfig,
  StoryPlanRequest,
  VideoGenerateRequest,
  GenerationTask,
  Shot
} from '@/types';

const api: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 300000, // 5 minutes for video generation
  headers: {
    'Content-Type': 'application/json'
  }
});

// API Response wrapper
interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
}

// Story API
export const storyApi = {
  plan: async (request: StoryPlanRequest): Promise<StoryConfig> => {
    const response = await api.post<ApiResponse<StoryConfig>>(
      '/story/plan',
      request
    );
    return response.data.data;
  },

  get: async (storyId: string): Promise<StoryConfig> => {
    const response = await api.get<ApiResponse<StoryConfig>>(`/story/${storyId}`);
    return response.data.data;
  },

  list: async (): Promise<StoryConfig[]> => {
    const response = await api.get<ApiResponse<StoryConfig[]>>('/story/');
    return response.data.data;
  },

  delete: async (storyId: string): Promise<void> => {
    await api.delete(`/story/${storyId}`);
  },

  regenerateShot: async (
    storyId: string,
    shotId: number
  ): Promise<{ visual_prompt: string; video_prompt: string }> => {
    const response = await api.post<ApiResponse<{
      visual_prompt: string;
      video_prompt: string;
    }>>(`/story/${storyId}/shots/${shotId}/regenerate`);
    return response.data.data;
  },

  updateShot: async (
    storyId: string,
    shotId: number,
    updates: Partial<Pick<Shot, 'dialogue' | 'narration' | 'visual_prompt' | 'video_prompt' | 'duration'>>
  ): Promise<Shot> => {
    const response = await api.put<ApiResponse<Shot>>(
      `/story/${storyId}/shots/${shotId}`,
      updates
    );
    return response.data.data;
  }
};

// Video API
export const videoApi = {
  generate: async (request: VideoGenerateRequest): Promise<GenerationTask> => {
    const response = await api.post<ApiResponse<GenerationTask>>(
      '/video/generate',
      request
    );
    return response.data.data;
  },

  getTaskStatus: async (taskId: string): Promise<GenerationTask> => {
    const response = await api.get<ApiResponse<GenerationTask>>(
      `/video/task/${taskId}`
    );
    return response.data.data;
  },

  getDownloadUrl: (storyId: string): string => {
    return `${api.defaults.baseURL}/video/download/${storyId}`;
  }
};

// TTS API
export const ttsApi = {
  synthesize: async (
    text: string,
    voiceId: string = 'female_youth_01'
  ): Promise<{ audio_path: string; duration: number }> => {
    const response = await api.post<ApiResponse<{
      audio_path: string;
      duration: number;
    }>>('/tts/synthesize', { text, voice_id: voiceId });
    return response.data.data;
  }
};

// Settings API
export const settingsApi = {
  getProviders: async () => {
    const response = await api.get<ApiResponse<{
      llm: { defaults?: { api_key?: string; base_url?: string; model?: string; provider?: string } }[];
      video: { defaults?: { api_key?: string; base_url?: string; model_id?: string } }[];
      image: { defaults?: { api_key?: string; base_url?: string; model_id?: string } }[];
      tts: {
        id: string;
        name: string;
        default_base_url: string;
        models: { id: string; name: string }[];
        default_model_id: string;
        voices: { id: string; name: string; desc: string; gender: string; lang: string }[];
        defaults?: { api_key?: string; base_url?: string; model_id?: string; voice?: string };
      };
    }>>('/settings/providers');
    return response.data.data;
  },

  validateKey: async (params: {
    provider_type: string;
    provider: string;
    api_key: string;
    model?: string;
    base_url?: string;
  }) => {
    const response = await api.post<ApiResponse<{
      valid: boolean;
      error?: string;
    }>>('/settings/validate-key', params);
    return response.data.data;
  }
};

// BGM API
export const bgmApi = {
  upload: async (file: File): Promise<{ path: string }> => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post<ApiResponse<{ path: string }>>(
      '/tts/bgm/upload',
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    );
    return response.data.data;
  },

  getPresets: async (): Promise<{ id: string; name: string; mood: string; path: string }[]> => {
    const response = await api.get<ApiResponse<{ id: string; name: string; mood: string; path: string }[]>>(
      '/tts/bgm/presets'
    );
    return response.data.data;
  }
};

export default api;
