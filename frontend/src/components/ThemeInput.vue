<template>
  <div class="theme-input-container animate-fade-in">
    <div class="input-card">
      <div class="header">
        <h1 class="title">🎬 AI漫剧工坊</h1>
        <p class="subtitle">输入一个主题，AI将为你创作一段漫剧视频</p>
      </div>

      <div class="form">
        <el-input
          v-model="theme"
          type="textarea"
          :rows="4"
          placeholder="请输入你的漫剧主题...
例如：穿越到古代成为皇后，在后宫中生存并最终获得爱情的故事
或者：都市白领意外获得超能力，用超能力帮助他人的温馨故事"
          :disabled="isLoading"
          class="theme-textarea"
        />

        <div class="options">
          <div class="option">
            <label>视频风格</label>
            <el-select v-model="style" :disabled="isLoading">
              <el-option label="二次元动漫" value="二次元动漫" />
              <el-option label="写实风格" value="写实" />
              <el-option label="水墨风格" value="水墨" />
              <el-option label="油画风格" value="油画" />
            </el-select>
          </div>

          <div class="option">
            <label>视频时长</label>
            <el-select v-model="duration" :disabled="isLoading">
              <el-option label="20秒" :value="20" />
              <el-option label="30秒" :value="30" />
              <el-option label="1分钟" :value="60" />
              <el-option label="2分钟" :value="120" />
            </el-select>
          </div>
        </div>

        <el-button
          type="primary"
          size="large"
          :loading="isLoading"
          :disabled="!theme.trim()"
          class="submit-btn"
          @click="handleSubmit"
        >
          <span v-if="!isLoading">🚀 开始生成漫剧</span>
          <span v-else>规划中...</span>
        </el-button>

        <p v-if="error" class="error-text">{{ error }}</p>
      </div>
    </div>

    <div class="features">
      <div class="feature">
        <span class="icon">📝</span>
        <span>智能剧本生成</span>
      </div>
      <div class="feature">
        <span class="icon">🎭</span>
        <span>角色一致性保障</span>
      </div>
      <div class="feature">
        <span class="icon">🎬</span>
        <span>自动视频拼接</span>
      </div>
      <div class="feature">
        <span class="icon">🎵</span>
        <span>语音解说合成</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useStoryStore } from '@/stores/story';
import type { VisualStyle } from '@/types';

const emit = defineEmits<{
  (e: 'submit'): void;
}>();

const store = useStoryStore();

const theme = ref('');
const style = ref<VisualStyle>('二次元动漫');
const duration = ref(60);
const isLoading = ref(false);
const error = ref('');

async function handleSubmit() {
  if (!theme.value.trim()) return;

  isLoading.value = true;
  error.value = '';

  try {
    await store.planStory(theme.value, style.value, duration.value);
    emit('submit');
  } catch (e: any) {
    error.value = e.message || '生成失败，请重试';
  } finally {
    isLoading.value = false;
  }
}
</script>

<style scoped>
.theme-input-container {
  max-width: 700px;
  margin: 0 auto;
  padding: 2rem;
}

.input-card {
  background: white;
  border-radius: 16px;
  padding: 2.5rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.header {
  text-align: center;
  margin-bottom: 2rem;
}

.title {
  font-size: 2rem;
  font-weight: 700;
  color: #1a1a2e;
  margin: 0 0 0.5rem 0;
}

.subtitle {
  color: #666;
  margin: 0;
  font-size: 1rem;
}

.form {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.theme-textarea :deep(.el-textarea__inner) {
  font-size: 1rem;
  padding: 1rem;
  border-radius: 12px;
  resize: none;
}

.options {
  display: flex;
  gap: 1rem;
}

.option {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.option label {
  font-size: 0.875rem;
  color: #666;
  font-weight: 500;
}

.submit-btn {
  width: 100%;
  height: 56px;
  font-size: 1.125rem;
  border-radius: 12px;
}

.error-text {
  color: #ef4444;
  font-size: 0.875rem;
  text-align: center;
  margin: 0;
}

.features {
  display: flex;
  justify-content: center;
  gap: 2rem;
  margin-top: 2rem;
  flex-wrap: wrap;
}

.feature {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: #888;
  font-size: 0.875rem;
}

.icon {
  font-size: 1.25rem;
}
</style>
