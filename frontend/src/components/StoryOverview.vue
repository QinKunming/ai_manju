<template>
  <div class="story-overview">
    <div class="section">
      <h3 class="section-title">📖 故事大纲</h3>
      <div class="story-info">
        <h2 class="story-title">{{ story.title }}</h2>
        <div class="story-meta">
          <el-tag size="small">{{ story.genre }}</el-tag>
          <el-tag size="small" type="info">{{ story.tone }}</el-tag>
          <el-tag size="small" type="success">{{ story.style }}</el-tag>
        </div>
      </div>
    </div>

    <div class="section">
      <h3 class="section-title">👥 角色设定</h3>
      <div class="characters">
        <div
          v-for="char in story.characters"
          :key="char.id"
          class="character-card"
        >
          <div class="char-header">
            <span class="char-name">{{ char.name }}</span>
            <el-tag size="small" :type="getRoleType(char.role)">
              {{ char.role }}
            </el-tag>
          </div>
          <p class="char-personality">{{ char.personality }}</p>
          <div class="char-visual">
            <span class="visual-label">形象:</span>
            <span class="visual-text">
              {{ char.visual_anchor.facial_features }}、
              {{ char.visual_anchor.hair }}、
              {{ char.visual_anchor.clothing }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <div class="section">
      <h3 class="section-title">🎬 场景设定</h3>
      <div class="scenes">
        <div
          v-for="scene in story.scenes"
          :key="scene.id"
          class="scene-card"
        >
          <span class="scene-name">{{ scene.name }}</span>
          <span class="scene-mood">{{ scene.mood }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { StoryConfig } from '@/types';

defineProps<{
  story: StoryConfig;
}>();

function getRoleType(role: string): 'primary' | 'warning' | 'danger' | 'info' {
  switch (role) {
    case '主角':
      return 'primary';
    case '配角':
      return 'info';
    case '反派':
      return 'danger';
    default:
      return 'info';
  }
}
</script>

<style scoped>
.story-overview {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.section {
  background: white;
  border-radius: 12px;
  padding: 1.25rem;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
}

.section-title {
  margin: 0 0 1rem 0;
  font-size: 0.875rem;
  color: #666;
  font-weight: 600;
}

.story-info {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.story-title {
  margin: 0;
  font-size: 1.25rem;
  color: #1a1a2e;
}

.story-meta {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.characters {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.character-card {
  padding: 0.75rem;
  background: #f9fafb;
  border-radius: 8px;
}

.char-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.char-name {
  font-weight: 600;
  color: #333;
}

.char-personality {
  margin: 0 0 0.5rem 0;
  font-size: 0.875rem;
  color: #666;
}

.char-visual {
  display: flex;
  gap: 0.5rem;
  font-size: 0.75rem;
}

.visual-label {
  color: #888;
}

.visual-text {
  color: #555;
}

.scenes {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.scene-card {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.75rem;
  background: #f0f9ff;
  border-radius: 6px;
  font-size: 0.875rem;
}

.scene-name {
  color: #0369a1;
  font-weight: 500;
}

.scene-mood {
  color: #888;
  font-size: 0.75rem;
}
</style>
