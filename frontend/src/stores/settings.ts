/**
 * Pinia Store for Model Configuration with localStorage persistence
 */
import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import type { ModelConfig } from '@/types';
import { DEFAULT_MODEL_CONFIG } from '@/types';

const STORAGE_KEY = 'ai_manga_drama_settings';

function loadFromStorage(): ModelConfig {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      return { ...DEFAULT_MODEL_CONFIG, ...JSON.parse(stored) };
    }
  } catch {
    // ignore parse errors
  }
  return { ...DEFAULT_MODEL_CONFIG };
}

export const useSettingsStore = defineStore('settings', () => {
  const config = ref<ModelConfig>(loadFromStorage());

  const isConfigured = computed(() => {
    return !!(config.value.videoApiKey || config.value.llmApiKey);
  });

  function save() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(config.value));
  }

  function reset() {
    config.value = { ...DEFAULT_MODEL_CONFIG };
    localStorage.removeItem(STORAGE_KEY);
  }

  function getVideoParams() {
    return {
      provider: undefined,
      video_base_url: config.value.videoBaseUrl || undefined,
      video_api_key: config.value.videoApiKey || undefined,
      video_model_id: config.value.videoModelId || undefined,
      image_base_url: config.value.imageBaseUrl || undefined,
      image_api_key: config.value.imageApiKey || undefined,
      image_model_id: config.value.imageModelId || undefined,
      tts_base_url: config.value.ttsBaseUrl || undefined,
      tts_api_key: config.value.ttsApiKey || undefined,
      tts_model_id: config.value.ttsModelId || undefined,
      tts_voice: config.value.ttsVoice || undefined,
      character_ref_url: config.value.characterRefUrl || undefined,
      bgm_path: config.value.bgmPath || config.value.bgmPreset || undefined,
    };
  }

  function getLLMParams() {
    return {
      llm_provider: config.value.llmProvider || undefined,
      llm_api_key: config.value.llmApiKey || undefined,
      llm_model: config.value.llmModel || undefined,
      llm_base_url: config.value.llmBaseUrl || undefined,
    };
  }

  return {
    config,
    isConfigured,
    save,
    reset,
    getVideoParams,
    getLLMParams,
  };
});
