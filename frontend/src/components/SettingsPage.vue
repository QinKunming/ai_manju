<template>
  <div class="settings-page">
    <div class="settings-header">
      <h2>模型配置</h2>
      <el-button text @click="$emit('close')">关闭</el-button>
    </div>

    <div class="settings-body">
      <!-- Video Model -->
      <section class="settings-section">
        <h3>视频生成模型</h3>
        <p class="section-hint">用于生成分镜视频片段</p>
        <div class="form-row">
          <label>API Base URL</label>
          <el-input v-model="config.videoBaseUrl" placeholder="如 https://ark.cn-beijing.volces.com/api/plan/v3" />
        </div>
        <div class="form-row">
          <label>API Key</label>
          <el-input v-model="config.videoApiKey" type="password" placeholder="视频生成 API Key" show-password />
        </div>
        <div class="form-row">
          <label>模型 ID</label>
          <el-input v-model="config.videoModelId" placeholder="如 doubao-seedance-1-5-pro-251215" />
        </div>
      </section>

      <!-- Image Model -->
      <section class="settings-section">
        <h3>图片生成模型</h3>
        <p class="section-hint">用于生成角色参考图和视频首帧</p>
        <div class="form-row">
          <label>API Base URL</label>
          <el-input v-model="config.imageBaseUrl" placeholder="如 https://ark.cn-beijing.volces.com/api/plan/v3" />
        </div>
        <div class="form-row">
          <label>API Key</label>
          <el-input v-model="config.imageApiKey" type="password" placeholder="图片生成 API Key（可与视频共用）" show-password />
        </div>
        <div class="form-row">
          <label>模型 ID</label>
          <el-input v-model="config.imageModelId" placeholder="如 doubao-seedream-5-0-260128" />
        </div>
      </section>

      <!-- LLM Model -->
      <section class="settings-section">
        <h3>文本模型 (LLM)</h3>
        <p class="section-hint">用于生成故事脚本和分镜提示词</p>
        <div class="form-row">
          <label>API Base URL</label>
          <el-input v-model="config.llmBaseUrl" placeholder="如 https://ark.cn-beijing.volces.com/api/v3" />
        </div>
        <div class="form-row">
          <label>API Key</label>
          <el-input v-model="config.llmApiKey" type="password" placeholder="LLM API Key" show-password />
        </div>
        <div class="form-row">
          <label>模型 ID</label>
          <el-input v-model="config.llmModel" placeholder="如 glm-5, gpt-4o, claude-sonnet-4-6" />
        </div>
        <div class="form-row">
          <label>LLM 提示词优化</label>
          <el-switch v-model="config.refinePrompts" />
          <span class="switch-hint">开启后用 LLM 二次优化分镜提示词</span>
        </div>
        <el-button size="small" :loading="validatingLLM" @click="validateLLMKey">
          测试连接
        </el-button>
        <span v-if="llmKeyStatus !== null" class="validate-result" :class="llmKeyStatus ? 'success' : 'fail'">
          {{ llmKeyStatus ? '有效' : '无效' }}
        </span>
      </section>

      <!-- TTS Model -->
      <section class="settings-section">
        <h3>语音合成模型 (TTS)</h3>
        <p class="section-hint">用于生成分镜旁白/对话配音</p>
        <div class="form-row">
          <label>API Base URL</label>
          <el-input v-model="config.ttsBaseUrl" placeholder="如 https://dashscope.aliyuncs.com/api/v1" />
        </div>
        <div class="form-row">
          <label>API Key</label>
          <el-input v-model="config.ttsApiKey" type="password" placeholder="TTS API Key" show-password />
        </div>
        <div class="form-row">
          <label>模型 ID</label>
          <el-select v-model="config.ttsModelId" placeholder="选择TTS模型" filterable>
            <el-option
              v-for="m in ttsModels"
              :key="m.id"
              :label="m.name"
              :value="m.id"
            />
          </el-select>
        </div>
        <div class="form-row">
          <label>语音角色</label>
          <el-select v-model="config.ttsVoice" placeholder="选择语音角色" filterable>
            <el-option
              v-for="v in ttsVoices"
              :key="v.id"
              :label="`${v.name} (${v.id})`"
              :value="v.id"
            >
              <div class="voice-option">
                <span class="voice-name">{{ v.name }}</span>
                <span class="voice-desc">{{ v.desc }}</span>
                <span class="voice-tag">{{ v.gender }} · {{ v.lang }}</span>
              </div>
            </el-option>
          </el-select>
        </div>
      </section>

      <!-- Character Reference -->
      <section class="settings-section">
        <h3>角色参考图</h3>
        <p class="section-hint">可选。提供角色参考图URL以确保角色一致性</p>
        <div class="form-row">
          <label>图片 URL</label>
          <el-input v-model="config.characterRefUrl" placeholder="输入角色参考图的URL地址" />
        </div>
      </section>

      <!-- BGM -->
      <section class="settings-section">
        <h3>背景音乐 (BGM)</h3>
        <div class="form-row">
          <label>BGM 预设</label>
          <el-select v-model="config.bgmPreset" clearable placeholder="选择预设BGM">
            <el-option v-for="p in bgmPresets" :key="p.id" :label="p.name" :value="p.path" />
          </el-select>
        </div>
        <div class="form-row">
          <label>上传 BGM</label>
          <el-upload
            :auto-upload="true"
            :show-file-list="false"
            :action="uploadUrl"
            :on-success="handleBGMUpload"
            accept="audio/*"
          >
            <el-button size="small">选择文件</el-button>
          </el-upload>
          <span v-if="config.bgmPath" class="file-hint">已上传: {{ config.bgmPath.split('/').pop() }}</span>
        </div>
      </section>
    </div>

    <div class="settings-footer">
      <el-button @click="resetSettings">恢复默认</el-button>
      <el-button type="primary" @click="saveSettings">保存设置</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { ElMessage } from 'element-plus';
import { useSettingsStore } from '@/stores/settings';
import { settingsApi, bgmApi } from '@/api';

defineEmits<{
  (e: 'close'): void;
}>();

const settingsStore = useSettingsStore();
const config = ref({ ...settingsStore.config });

const validatingLLM = ref(false);
const llmKeyStatus = ref<boolean | null>(null);
const bgmPresets = ref<{ id: string; name: string; mood: string; path: string }[]>([]);
const ttsVoices = ref<{ id: string; name: string; desc: string; gender: string; lang: string }[]>([]);
const ttsModels = ref<{ id: string; name: string }[]>([]);
const uploadUrl = (import.meta.env.VITE_API_BASE_URL || '/api') + '/tts/bgm/upload';

onMounted(async () => {
  try {
    bgmPresets.value = await bgmApi.getPresets();
  } catch {
    // presets not available yet
  }
  try {
    const providers = await settingsApi.getProviders();

    // TTS defaults from .env
    const tts = providers.tts;
    if (tts) {
      ttsVoices.value = tts.voices || [];
      ttsModels.value = tts.models || [];
      const d = tts.defaults || {};
      if (!config.value.ttsApiKey && d.api_key) config.value.ttsApiKey = d.api_key;
      if (!config.value.ttsBaseUrl && d.base_url) config.value.ttsBaseUrl = d.base_url;
      if (!config.value.ttsModelId && (d.model_id || tts.default_model_id)) {
        config.value.ttsModelId = d.model_id || tts.default_model_id;
      }
      if (!config.value.ttsVoice && d.voice) config.value.ttsVoice = d.voice;
    }

    // Video defaults from .env
    const video = providers.video?.[0];
    if (video?.defaults) {
      if (!config.value.videoApiKey && video.defaults.api_key) config.value.videoApiKey = video.defaults.api_key;
      if (!config.value.videoBaseUrl && video.defaults.base_url) config.value.videoBaseUrl = video.defaults.base_url;
      if (!config.value.videoModelId && video.defaults.model_id) config.value.videoModelId = video.defaults.model_id;
    }

    // Image defaults from .env
    const image = providers.image?.[0];
    if (image?.defaults) {
      if (!config.value.imageApiKey && image.defaults.api_key) config.value.imageApiKey = image.defaults.api_key;
      if (!config.value.imageBaseUrl && image.defaults.base_url) config.value.imageBaseUrl = image.defaults.base_url;
      if (!config.value.imageModelId && image.defaults.model_id) config.value.imageModelId = image.defaults.model_id;
    }

    // LLM defaults from .env
    const llm = providers.llm?.[0];
    if (llm?.defaults) {
      if (!config.value.llmApiKey && llm.defaults.api_key) config.value.llmApiKey = llm.defaults.api_key;
      if (!config.value.llmBaseUrl && llm.defaults.base_url) config.value.llmBaseUrl = llm.defaults.base_url;
      if (!config.value.llmModel && llm.defaults.model) config.value.llmModel = llm.defaults.model;
      if (!config.value.llmProvider && llm.defaults.provider) config.value.llmProvider = llm.defaults.provider;
    }
  } catch (e) {
    console.warn('Failed to load providers:', e);
  }
});

async function validateLLMKey() {
  validatingLLM.value = true;
  llmKeyStatus.value = null;
  try {
    const result = await settingsApi.validateKey({
      provider_type: 'llm',
      provider: 'openai-compatible',
      api_key: config.value.llmApiKey,
      model: config.value.llmModel,
      base_url: config.value.llmBaseUrl,
    });
    llmKeyStatus.value = result.valid;
    if (!result.valid) ElMessage.warning(result.error || 'API Key 无效');
  } catch {
    llmKeyStatus.value = false;
  } finally {
    validatingLLM.value = false;
  }
}

function handleBGMUpload(response: any) {
  if (response.success && response.data?.path) {
    config.value.bgmPath = response.data.path;
    ElMessage.success('BGM 上传成功');
  }
}

function saveSettings() {
  settingsStore.config = { ...config.value };
  settingsStore.save();
  ElMessage.success('设置已保存');
}

function resetSettings() {
  settingsStore.reset();
  config.value = { ...settingsStore.config };
  ElMessage.info('已恢复默认设置');
}
</script>

<style scoped>
.settings-page {
  background: white;
  border-radius: 16px;
  max-width: 600px;
  margin: 0 auto;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  overflow: hidden;
}

.settings-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid #eee;
}

.settings-header h2 {
  margin: 0;
  font-size: 1.25rem;
  color: #1a1a2e;
}

.settings-body {
  padding: 1.5rem;
  max-height: 65vh;
  overflow-y: auto;
}

.settings-section {
  margin-bottom: 2rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid #f0f0f0;
}

.settings-section:last-child {
  border-bottom: none;
}

.settings-section h3 {
  margin: 0 0 0.25rem 0;
  font-size: 1rem;
  color: #333;
}

.section-hint {
  margin: 0 0 1rem 0;
  font-size: 0.8rem;
  color: #999;
}

.form-row {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  margin-bottom: 1rem;
}

.form-row label {
  font-size: 0.8rem;
  color: #666;
  font-weight: 500;
}

.validate-result {
  font-size: 0.8rem;
  margin-left: 0.5rem;
}

.validate-result.success {
  color: #22c55e;
}

.validate-result.fail {
  color: #ef4444;
}

.switch-hint {
  font-size: 0.75rem;
  color: #999;
  margin-left: 0.5rem;
}

.file-hint {
  font-size: 0.75rem;
  color: #666;
  margin-left: 0.5rem;
}

.voice-option {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.voice-name {
  font-weight: 500;
  color: #333;
}

.voice-desc {
  font-size: 0.8rem;
  color: #999;
}

.voice-tag {
  font-size: 0.7rem;
  color: #999;
  background: #f5f5f5;
  padding: 0.1rem 0.4rem;
  border-radius: 3px;
}

.settings-footer {
  padding: 1rem 1.5rem;
  border-top: 1px solid #eee;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}
</style>
