<template>
  <div class="video-preview">
    <div class="preview-header">
      <h3>🎬 视频预览</h3>
    </div>

    <div v-if="videoUrl" class="video-container">
      <video
        ref="videoRef"
        :src="videoUrl"
        controls
        autoplay
        class="video-player"
      />
    </div>

    <div v-else class="empty-preview">
      <div class="empty-icon">📹</div>
      <p>{{ emptyText }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';

const props = defineProps<{
  videoUrl?: string | null;
  emptyText?: string;
}>();

const videoRef = ref<HTMLVideoElement | null>(null);

const emptyText = computed(() =>
  props.emptyText || '视频生成中，请稍候...'
);
</script>

<style scoped>
.video-preview {
  background: white;
  border-radius: 12px;
  padding: 1.25rem;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
  height: 100%;
  display: flex;
  flex-direction: column;
}

.preview-header {
  margin-bottom: 1rem;
}

.preview-header h3 {
  margin: 0;
  font-size: 1rem;
  color: #333;
}

.video-container {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #1a1a2e;
  border-radius: 8px;
  overflow: hidden;
  min-height: 300px;
}

.video-player {
  width: 100%;
  height: 100%;
  max-height: 400px;
  object-fit: contain;
}

.empty-preview {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #f9fafb;
  border-radius: 8px;
  min-height: 300px;
  color: #888;
}

.empty-icon {
  font-size: 4rem;
  margin-bottom: 1rem;
  opacity: 0.5;
}

.empty-preview p {
  margin: 0;
  font-size: 0.875rem;
}
</style>
