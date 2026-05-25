<template>
  <div class="shot-timeline">
    <div class="timeline-header">
      <h3>📽️ 分镜列表</h3>
      <span class="shot-count">{{ shots.length }} 个分镜</span>
    </div>

    <div class="timeline-scroll">
      <div class="timeline-track">
        <div
          v-for="shot in shots"
          :key="shot.id"
          class="shot-card"
          :class="{
            'shot-selected': selectedId === shot.id,
            'shot-completed': shot.status === 'completed',
            'shot-generating': shot.status === 'generating',
            'shot-failed': shot.status === 'failed'
          }"
          @click="handleSelect(shot.id)"
        >
          <div class="shot-header">
            <span class="shot-number">{{ shot.id }}</span>
            <span class="shot-status">
              <span v-if="shot.status === 'completed'" class="status-icon">✓</span>
              <span v-else-if="shot.status === 'generating'" class="status-icon spin">◐</span>
              <span v-else-if="shot.status === 'failed'" class="status-icon">✗</span>
              <span v-else class="status-icon pending">○</span>
            </span>
          </div>

          <div class="shot-type">{{ shot.shot_type }}</div>

          <div class="shot-duration">{{ shot.duration }}s</div>

          <div v-if="shot.dialogue" class="shot-dialogue">
            "{{ truncate(shot.dialogue, 20) }}"
          </div>

          <div class="shot-transition">{{ shot.transition }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Shot } from '@/types';

defineProps<{
  shots: Shot[];
  selectedId: number | null;
}>();

const emit = defineEmits<{
  (e: 'select', shotId: number): void;
}>();

function handleSelect(shotId: number) {
  emit('select', shotId);
}

function truncate(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength) + '...';
}
</script>

<style scoped>
.shot-timeline {
  background: white;
  border-radius: 12px;
  padding: 1.25rem;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
}

.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.timeline-header h3 {
  margin: 0;
  font-size: 1rem;
  color: #333;
}

.shot-count {
  font-size: 0.875rem;
  color: #666;
}

.timeline-scroll {
  overflow-x: auto;
  padding-bottom: 0.5rem;
  max-width: 100%;
}

.timeline-track {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  max-width: 100%;
}

.shot-card {
  flex-shrink: 0;
  width: 140px;
  padding: 1rem;
  background: #f9fafb;
  border-radius: 10px;
  border: 2px solid transparent;
  cursor: pointer;
  transition: all 0.2s;
}

.shot-card:hover {
  border-color: #e0f2fe;
  transform: translateY(-2px);
}

.shot-selected {
  border-color: #0ea5e9;
  background: #f0f9ff;
}

.shot-completed {
  border-left: 3px solid #22c55e;
}

.shot-generating {
  border-left: 3px solid #0ea5e9;
}

.shot-failed {
  border-left: 3px solid #ef4444;
}

.shot-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.shot-number {
  font-size: 0.75rem;
  font-weight: 700;
  color: #888;
  background: #e5e7eb;
  padding: 2px 6px;
  border-radius: 4px;
}

.shot-status {
  font-size: 0.875rem;
}

.status-icon {
  display: inline-block;
}

.status-icon.spin {
  animation: spin 1s linear infinite;
  color: #0ea5e9;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.shot-type {
  font-size: 0.875rem;
  font-weight: 600;
  color: #333;
  margin-bottom: 0.25rem;
}

.shot-duration {
  font-size: 0.75rem;
  color: #888;
  margin-bottom: 0.5rem;
}

.shot-dialogue {
  font-size: 0.75rem;
  color: #666;
  font-style: italic;
  margin-bottom: 0.5rem;
  line-height: 1.4;
}

.shot-transition {
  font-size: 0.625rem;
  color: #aaa;
  text-transform: uppercase;
}
</style>
