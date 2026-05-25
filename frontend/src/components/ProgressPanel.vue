<template>
  <div class="progress-panel">
    <div class="progress-header">
      <h3>生成进度</h3>
      <span class="progress-text">{{ progress }}%</span>
    </div>

    <el-progress
      :percentage="progress"
      :stroke-width="8"
      :show-text="false"
      class="progress-bar"
    />

    <div class="steps">
      <div
        v-for="(step, index) in steps"
        :key="step.key"
        class="step"
        :class="{
          'step-active': currentStep === step.key,
          'step-completed': isStepCompleted(step.key),
          'step-pending': isStepPending(step.key)
        }"
      >
        <div class="step-indicator">
          <span v-if="isStepCompleted(step.key)" class="check">✓</span>
          <span v-else-if="currentStep === step.key" class="spinner">◐</span>
          <span v-else class="dot">○</span>
        </div>
        <span class="step-label">{{ step.label }}</span>
      </div>
    </div>

    <div v-if="task?.shot_progress" class="shot-progress">
      <span class="shot-label">分镜进度</span>
      <span class="shot-count">
        {{ task.shot_progress.completed }} / {{ task.shot_progress.total }}
      </span>
    </div>

    <div v-if="task?.status === 'failed'" class="error-message">
      {{ task.error || '生成失败' }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { GenerationTask, GenerationStep } from '@/types';
import { STEP_LABELS } from '@/types';

const props = defineProps<{
  task: GenerationTask | null;
}>();

const steps: { key: GenerationStep; label: string }[] = [
  { key: 'planning', label: '故事规划' },
  { key: 'shots', label: '生成分镜' },
  { key: 'video', label: '生成视频' },
  { key: 'tts', label: '语音合成' },
  { key: 'bgm', label: 'BGM生成' },
  { key: 'composing', label: '视频拼接' },
  { key: 'subtitles', label: '字幕合成' }
];

const progress = computed(() => props.task?.progress || 0);
const currentStep = computed(() => props.task?.current_step);

const stepOrder: GenerationStep[] = [
  'planning',
  'shots',
  'video',
  'tts',
  'bgm',
  'composing',
  'subtitles'
];

function isStepCompleted(stepKey: GenerationStep): boolean {
  if (!currentStep.value) return false;
  const currentIndex = stepOrder.indexOf(currentStep.value);
  const stepIndex = stepOrder.indexOf(stepKey);
  return stepIndex < currentIndex;
}

function isStepPending(stepKey: GenerationStep): boolean {
  if (!currentStep.value) return true;
  const currentIndex = stepOrder.indexOf(currentStep.value);
  const stepIndex = stepOrder.indexOf(stepKey);
  return stepIndex > currentIndex;
}
</script>

<style scoped>
.progress-panel {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.progress-header h3 {
  margin: 0;
  font-size: 1rem;
  color: #333;
}

.progress-text {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0ea5e9;
}

.progress-bar {
  margin-bottom: 1.5rem;
}

.steps {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.step {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5rem;
  border-radius: 8px;
  transition: background-color 0.2s;
}

.step-active {
  background: #f0f9ff;
}

.step-completed .step-indicator {
  color: #22c55e;
}

.step-active .step-indicator {
  color: #0ea5e9;
}

.step-pending .step-indicator {
  color: #ccc;
}

.step-label {
  font-size: 0.875rem;
  color: #666;
}

.step-active .step-label {
  color: #0ea5e9;
  font-weight: 500;
}

.step-completed .step-label {
  color: #22c55e;
}

.step-indicator {
  width: 20px;
  text-align: center;
  font-size: 1rem;
}

.spinner {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.shot-progress {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #eee;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.shot-label {
  font-size: 0.875rem;
  color: #666;
}

.shot-count {
  font-size: 0.875rem;
  font-weight: 600;
  color: #333;
}

.error-message {
  margin-top: 1rem;
  padding: 0.75rem;
  background: #fef2f2;
  border-radius: 8px;
  color: #ef4444;
  font-size: 0.875rem;
}
</style>
