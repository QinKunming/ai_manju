<template>
  <div class="app">
    <!-- Header -->
    <header class="app-header">
      <div class="header-content">
        <h1 class="logo">AI漫剧工坊</h1>
        <nav class="header-nav">
          <el-button text @click="showSettings = true">设置</el-button>
          <el-button text @click="showHelp = true">帮助</el-button>
        </nav>
      </div>
    </header>

    <!-- Settings Page (overlay) -->
    <div v-if="showSettings" class="settings-overlay">
      <SettingsPage @close="showSettings = false" />
    </div>

    <!-- Help Modal -->
    <el-dialog v-model="showHelp" title="帮助" width="600px">
      <div class="help-content">
        <h4>AI漫剧工坊使用指南</h4>
        <ol>
          <li>先在「设置」中配置视频模型和文本模型的 API Key</li>
          <li>在输入框中输入你想创作的漫剧主题</li>
          <li>AI会自动分析主题，生成故事大纲、角色和分镜</li>
          <li>可以点击分镜编辑对话、旁白和提示词</li>
          <li>点击"开始生成视频"，AI将自动生成每个分镜的视频</li>
          <li>所有分镜生成完成后，自动拼接成最终视频</li>
          <li>下载或分享你的漫剧作品</li>
        </ol>

        <h4>关于角色一致性</h4>
        <p>
          系统使用"视觉锚点"(Visual Anchor)技术确保每个角色在所有分镜中保持一致的外貌特征。
          你也可以在设置中提供角色参考图URL来增强一致性。
        </p>

        <h4>关于LLM提示词优化</h4>
        <p>
          在设置中开启"LLM提示词优化"后，系统会用LLM对每个分镜的提示词进行二次优化，
          提升视频画面的电影级质感。这会增加少量生成时间和API费用。
        </p>
      </div>
    </el-dialog>

    <!-- Main Content -->
    <main class="app-main">
      <!-- Input Stage -->
      <ThemeInput
        v-if="!store.story"
        @submit="handlePlanningComplete"
      />

      <!-- Generation Stage -->
      <div v-else class="generation-view">
        <!-- Left Sidebar: Story Overview -->
        <aside class="sidebar sidebar-left">
          <StoryOverview :story="store.story" />

          <ProgressPanel
            v-if="store.isGenerating || store.task"
            :task="store.task"
            class="progress-section"
          />
        </aside>

        <!-- Main Content: Shot Timeline -->
        <section class="main-content">
          <ShotTimeline
            :shots="store.story.shots"
            :selected-id="store.selectedShotId"
            @select="store.selectShot"
          />

          <!-- Shot Detail / Video Preview -->
          <div class="detail-section">
            <ShotDetail
              v-if="store.selectedShot"
              :shot="store.selectedShot"
              :characters="store.story.characters"
              :story-id="store.story.id"
            />

            <VideoPreview
              v-else-if="store.isCompleted && store.finalVideoUrl"
              :video-url="store.finalVideoUrl"
              empty-text="视频已生成完成"
            />

            <VideoPreview
              v-else
              :video-url="currentShotVideoUrl"
              :empty-text="store.isGenerating ? '视频生成中，请稍候...' : '选择一个分镜预览'"
            />
          </div>

          <!-- Generation Controls -->
          <div class="generation-controls">
            <el-button
              v-if="!store.isGenerating && !store.isCompleted"
              type="primary"
              size="large"
              :loading="store.isGenerating"
              :disabled="!store.story"
              @click="startGeneration"
            >
              开始生成视频
            </el-button>

            <div v-if="store.isGenerating" class="generating-indicator">
              <span class="spinner">&#9675;</span>
              <span>视频生成中，请勿关闭页面...</span>
            </div>
          </div>
        </section>
      </div>
    </main>

    <!-- Footer Actions (when completed) -->
    <footer v-if="store.isCompleted" class="app-footer">
      <el-alert
        v-if="store.error"
        :title="store.error"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom: 12px;"
      />
      <el-button type="primary" size="large" @click="downloadVideo">
        下载视频
      </el-button>
      <el-button size="large" @click="shareVideo">
        分享
      </el-button>
      <el-button size="large" @click="store.reset()">
        重新开始
      </el-button>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { ElMessage } from 'element-plus';
import { useStoryStore } from '@/stores/story';
import { useSettingsStore } from '@/stores/settings';
import { videoApi } from '@/api';
import ThemeInput from '@/components/ThemeInput.vue';
import ProgressPanel from '@/components/ProgressPanel.vue';
import StoryOverview from '@/components/StoryOverview.vue';
import ShotTimeline from '@/components/ShotTimeline.vue';
import ShotDetail from '@/components/ShotDetail.vue';
import VideoPreview from '@/components/VideoPreview.vue';
import SettingsPage from '@/components/SettingsPage.vue';

const store = useStoryStore();
const settingsStore = useSettingsStore();

const showSettings = ref(false);
const showHelp = ref(false);

const currentShotVideoUrl = computed(() => {
  if (!store.selectedShot?.video_path) return null;
  return `/videos/${store.selectedShot.video_path.split('/').pop()}`;
});

function handlePlanningComplete() {
  // Story is set in store, UI will automatically switch to generation view
}

async function startGeneration() {
  try {
    await store.startGeneration();
    ElMessage.success('视频生成完成！');
  } catch (e: any) {
    ElMessage.error(e.message || '生成失败');
  }
}

function downloadVideo() {
  if (!store.story) return;
  const url = videoApi.getDownloadUrl(store.story.id);
  window.open(url, '_blank');
}

function shareVideo() {
  if (!store.story) return;
  const url = `${window.location.origin}${videoApi.getDownloadUrl(store.story.id)}`;
  navigator.clipboard.writeText(url).then(() => {
    ElMessage.success('分享链接已复制到剪贴板');
  }).catch(() => {
    ElMessage.info('分享链接: ' + url);
  });
}
</script>

<style scoped>
.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.app-header {
  background: white;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  position: sticky;
  top: 0;
  z-index: 100;
}

.header-content {
  max-width: 1400px;
  margin: 0 auto;
  padding: 1rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.logo {
  margin: 0;
  font-size: 1.5rem;
  color: #1a1a2e;
}

.header-nav {
  display: flex;
  gap: 0.5rem;
}

.settings-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.4);
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2rem;
}

.app-main {
  flex: 1;
  max-width: 1400px;
  margin: 0 auto;
  padding: 2rem;
  width: 100%;
}

.generation-view {
  display: grid;
  grid-template-columns: 320px 1fr;
  gap: 1.5rem;
  align-items: start;
}

.sidebar-left {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.progress-section {
  margin-top: 0;
}

.main-content {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.detail-section {
  min-height: 400px;
}

.generation-controls {
  padding: 1rem;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
  display: flex;
  justify-content: center;
  align-items: center;
}

.generating-indicator {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  color: #666;
}

.spinner {
  font-size: 1.5rem;
  animation: spin 1s linear infinite;
  color: #0ea5e9;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.app-footer {
  background: white;
  padding: 1rem 2rem;
  display: flex;
  justify-content: center;
  gap: 1rem;
  box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.06);
}

.help-content h4 {
  margin: 1.5rem 0 0.75rem 0;
  color: #333;
}

.help-content h4:first-child {
  margin-top: 0;
}

.help-content ol {
  padding-left: 1.5rem;
  color: #555;
}

.help-content p {
  color: #555;
  line-height: 1.6;
}
</style>
