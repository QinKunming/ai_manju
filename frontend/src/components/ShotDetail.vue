<template>
  <div class="shot-detail">
    <div class="detail-header">
      <h3>分镜 {{ shot.id }}</h3>
      <div class="header-actions">
        <span class="shot-type-tag">{{ shot.shot_type }}</span>
        <el-button
          v-if="!isEditing"
          size="small"
          text
          @click="startEditing"
        >
          编辑
        </el-button>
        <template v-else>
          <el-button size="small" type="primary" @click="saveEdit">保存</el-button>
          <el-button size="small" text @click="cancelEdit">取消</el-button>
        </template>
      </div>
    </div>

    <div class="detail-content">
      <div class="field">
        <label>时长</label>
        <span>{{ shot.duration }}秒</span>
      </div>

      <div class="field">
        <label>转场</label>
        <span>{{ shot.transition }}</span>
      </div>

      <div class="field">
        <label>出场角色</label>
        <div class="character-tags">
          <el-tag
            v-for="charId in shot.character_ids"
            :key="charId"
            size="small"
          >
            {{ getCharacterName(charId) }}
          </el-tag>
        </div>
      </div>

      <!-- Dialogue (editable) -->
      <div class="field">
        <label>对话</label>
        <el-input
          v-if="isEditing"
          v-model="editData.dialogue"
          placeholder="输入对话内容（可选）"
          size="small"
        />
        <p v-else-if="shot.dialogue" class="dialogue-text">"{{ shot.dialogue }}"</p>
        <p v-else class="empty-field">无</p>
      </div>

      <!-- Narration (editable) -->
      <div class="field">
        <label>旁白</label>
        <el-input
          v-if="isEditing"
          v-model="editData.narration"
          placeholder="输入旁白内容（可选）"
          size="small"
        />
        <p v-else-if="shot.narration" class="narration-text">{{ shot.narration }}</p>
        <p v-else class="empty-field">无</p>
      </div>

      <!-- Visual prompt (editable) -->
      <div class="field">
        <div class="field-header">
          <label>画面描述</label>
          <el-button
            v-if="isEditing"
            size="small"
            text
            :loading="regenerating"
            @click="regeneratePrompts"
          >
            AI重新生成
          </el-button>
        </div>
        <el-input
          v-if="isEditing"
          v-model="editData.visual_prompt"
          type="textarea"
          :rows="4"
          size="small"
        />
        <p v-else class="prompt-text">{{ shot.visual_prompt }}</p>
      </div>

      <!-- Video prompt (editable) -->
      <div class="field">
        <label>视频提示词</label>
        <el-input
          v-if="isEditing"
          v-model="editData.video_prompt"
          type="textarea"
          :rows="4"
          size="small"
        />
        <p v-else class="prompt-text">{{ shot.video_prompt }}</p>
      </div>

      <div class="status-section">
        <el-tag :type="getStatusType(shot.status)" size="small">
          {{ getStatusText(shot.status) }}
        </el-tag>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue';
import { ElMessage } from 'element-plus';
import type { Shot, Character } from '@/types';
import { useStoryStore } from '@/stores/story';
import { storyApi } from '@/api';

const props = defineProps<{
  shot: Shot;
  characters?: Character[];
  storyId: string;
}>();

const store = useStoryStore();
const isEditing = ref(false);
const regenerating = ref(false);

const editData = reactive({
  dialogue: '',
  narration: '',
  visual_prompt: '',
  video_prompt: '',
});

function getCharacterName(charId: string): string {
  if (!props.characters) return charId;
  const char = props.characters.find(c => c.id === charId);
  return char?.name || charId;
}

function getStatusType(status: string): string {
  switch (status) {
    case 'completed': return 'success';
    case 'generating': return 'primary';
    case 'failed': return 'danger';
    default: return 'info';
  }
}

function getStatusText(status: string): string {
  switch (status) {
    case 'completed': return '已完成';
    case 'generating': return '生成中';
    case 'failed': return '失败';
    default: return '待生成';
  }
}

function startEditing() {
  editData.dialogue = props.shot.dialogue || '';
  editData.narration = props.shot.narration || '';
  editData.visual_prompt = props.shot.visual_prompt || '';
  editData.video_prompt = props.shot.video_prompt || '';
  isEditing.value = true;
}

function cancelEdit() {
  isEditing.value = false;
}

async function saveEdit() {
  try {
    await store.updateShot(props.storyId, props.shot.id, {
      dialogue: editData.dialogue || undefined,
      narration: editData.narration || undefined,
      visual_prompt: editData.visual_prompt,
      video_prompt: editData.video_prompt,
    });
    isEditing.value = false;
    ElMessage.success('分镜已更新');
  } catch (e: any) {
    ElMessage.error('更新失败: ' + (e.message || ''));
  }
}

async function regeneratePrompts() {
  regenerating.value = true;
  try {
    const result = await storyApi.regenerateShot(props.storyId, props.shot.id);
    editData.visual_prompt = result.visual_prompt;
    editData.video_prompt = result.video_prompt;
    ElMessage.success('提示词已重新生成');
  } catch (e: any) {
    ElMessage.error('重新生成失败: ' + (e.message || ''));
  } finally {
    regenerating.value = false;
  }
}
</script>

<style scoped>
.shot-detail {
  background: white;
  border-radius: 12px;
  padding: 1.25rem;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
  height: 100%;
  overflow-y: auto;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.25rem;
  padding-bottom: 0.75rem;
  border-bottom: 1px solid #eee;
}

.detail-header h3 {
  margin: 0;
  font-size: 1.125rem;
  color: #333;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.shot-type-tag {
  font-size: 0.75rem;
  background: #e0f2fe;
  color: #0369a1;
  padding: 4px 8px;
  border-radius: 4px;
}

.detail-content {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.field-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.field label {
  font-size: 0.75rem;
  color: #888;
  text-transform: uppercase;
  font-weight: 500;
}

.field > span {
  font-size: 0.875rem;
  color: #333;
}

.character-tags {
  display: flex;
  gap: 0.25rem;
  flex-wrap: wrap;
}

.dialogue-text {
  margin: 0;
  font-size: 0.875rem;
  color: #333;
  font-style: italic;
  background: #f9fafb;
  padding: 0.75rem;
  border-radius: 6px;
  border-left: 3px solid #0ea5e9;
}

.narration-text {
  margin: 0;
  font-size: 0.875rem;
  color: #666;
  background: #fef9e7;
  padding: 0.75rem;
  border-radius: 6px;
  border-left: 3px solid #f59e0b;
}

.prompt-text {
  margin: 0;
  font-size: 0.8125rem;
  color: #555;
  line-height: 1.6;
  background: #f9fafb;
  padding: 0.75rem;
  border-radius: 6px;
  white-space: pre-wrap;
}

.empty-field {
  margin: 0;
  font-size: 0.8125rem;
  color: #bbb;
}

.status-section {
  margin-top: 0.5rem;
  padding-top: 1rem;
  border-top: 1px solid #eee;
}
</style>
