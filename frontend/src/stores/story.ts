/**
 * Pinia Store for Story Management
 */
import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { storyApi, videoApi } from '@/api';
import { useSettingsStore } from './settings';
import type {
  StoryConfig,
  GenerationTask,
  Shot,
  GenerationStep,
  VisualStyle
} from '@/types';
import { STEP_LABELS } from '@/types';

export const useStoryStore = defineStore('story', () => {
  // ========== State ==========
  const story = ref<StoryConfig | null>(null);
  const task = ref<GenerationTask | null>(null);
  const selectedShotId = ref<number | null>(null);
  const isLoading = ref(false);
  const isGenerating = ref(false);
  const error = ref<string | null>(null);
  const stories = ref<StoryConfig[]>([]);

  // Polling control
  let pollTimer: ReturnType<typeof setTimeout> | null = null;

  // ========== Getters ==========
  const selectedShot = computed(() => {
    if (!story.value || selectedShotId.value === null) return null;
    return story.value.shots.find(s => s.id === selectedShotId.value) || null;
  });

  const completedShots = computed(() => {
    return story.value?.shots.filter(s => s.status === 'completed') || [];
  });

  const progress = computed(() => {
    return task.value?.progress || 0;
  });

  const currentStepLabel = computed(() => {
    if (!task.value) return '';
    return STEP_LABELS[task.value.current_step] || task.value.current_step;
  });

  const isCompleted = computed(() => {
    return task.value?.status === 'completed';
  });

  const isFailed = computed(() => {
    return task.value?.status === 'failed';
  });

  const finalVideoUrl = computed(() => {
    if (!story.value?.final_video_path) return null;
    return `/videos/${story.value.final_video_path.split('/').pop()}`;
  });

  // ========== Actions ==========

  function stopPolling() {
    if (pollTimer) {
      clearTimeout(pollTimer);
      pollTimer = null;
    }
  }

  async function planStory(
    theme: string,
    style: VisualStyle = '二次元动漫',
    duration: number = 180
  ) {
    isLoading.value = true;
    error.value = null;

    try {
      const settingsStore = useSettingsStore();
      const llmParams = settingsStore.getLLMParams();

      story.value = await storyApi.plan({
        theme,
        style,
        duration,
        ...llmParams
      });
      return story.value;
    } catch (e: any) {
      error.value = e.message || 'Story planning failed';
      throw e;
    } finally {
      isLoading.value = false;
    }
  }

  async function startGeneration(provider?: string, characterRefUrl?: string) {
    if (!story.value) {
      throw new Error('No story to generate');
    }

    isGenerating.value = true;
    error.value = null;

    try {
      const settingsStore = useSettingsStore();
      const videoParams = settingsStore.getVideoParams();
      const llmParams = settingsStore.getLLMParams();

      task.value = await videoApi.generate({
        story_id: story.value.id,
        ...videoParams,
        ...llmParams,
        refine_prompts: settingsStore.config.refinePrompts,
      });

      pollTaskStatus();
    } catch (e: any) {
      error.value = e.message || 'Video generation failed';
      isGenerating.value = false;
      throw e;
    }
  }

  function pollTaskStatus() {
    if (!task.value) return;

    stopPolling();

    const poll = async () => {
      if (!task.value) return;
      try {
        const updatedTask = await videoApi.getTaskStatus(task.value.id);
        task.value = updatedTask;

        if (story.value && updatedTask.video_paths.length > 0) {
          story.value.shots.forEach((shot, index) => {
            if (updatedTask.video_paths[index]) {
              shot.video_path = updatedTask.video_paths[index];
              shot.status = 'completed';
            }
          });
        }

        if (updatedTask.status === 'completed') {
          story.value!.final_video_path = updatedTask.final_video_path;
          isGenerating.value = false;
          // Show warning if partial failure
          if (updatedTask.error) {
            error.value = updatedTask.error;
          }
          return;
        }

        if (updatedTask.status === 'failed') {
          error.value = updatedTask.error || 'Generation failed';
          isGenerating.value = false;
          return;
        }

        pollTimer = setTimeout(poll, 3000);
      } catch (e) {
        console.error('Poll error:', e);
        isGenerating.value = false;
      }
    };

    poll();
  }

  function selectShot(shotId: number | null) {
    selectedShotId.value = shotId;
  }

  async function loadStory(storyId: string) {
    isLoading.value = true;
    try {
      story.value = await storyApi.get(storyId);
    } finally {
      isLoading.value = false;
    }
  }

  async function loadStories() {
    isLoading.value = true;
    try {
      stories.value = await storyApi.list();
    } finally {
      isLoading.value = false;
    }
  }

  async function deleteStory(storyId: string) {
    await storyApi.delete(storyId);
    if (story.value?.id === storyId) {
      story.value = null;
    }
    stories.value = stories.value.filter(s => s.id !== storyId);
  }

  async function updateShot(storyId: string, shotId: number, updates: Partial<Shot>) {
    const updated = await storyApi.updateShot(storyId, shotId, updates);
    if (story.value) {
      const idx = story.value.shots.findIndex(s => s.id === shotId);
      if (idx >= 0) {
        story.value.shots[idx] = updated;
      }
    }
    return updated;
  }

  function reset() {
    stopPolling();
    story.value = null;
    task.value = null;
    selectedShotId.value = null;
    isLoading.value = false;
    isGenerating.value = false;
    error.value = null;
  }

  return {
    story,
    task,
    selectedShotId,
    isLoading,
    isGenerating,
    error,
    stories,

    selectedShot,
    completedShots,
    progress,
    currentStepLabel,
    isCompleted,
    isFailed,
    finalVideoUrl,

    planStory,
    startGeneration,
    selectShot,
    loadStory,
    loadStories,
    deleteStory,
    updateShot,
    reset,
  };
});
