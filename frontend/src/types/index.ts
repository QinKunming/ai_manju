/**
 * TypeScript type definitions for AI Manga Drama
 */

// Visual Anchor for characters
export interface VisualAnchor {
  facial_features: string;
  hair: string;
  clothing: string;
  body_type: string;
  accessories?: string;
  color_palette: string[];
}

// Character
export interface Character {
  id: string;
  name: string;
  role: '主角' | '配角' | '反派' | '路人';
  visual_anchor: VisualAnchor;
  personality: string;
  backstory?: string;
  voice_id: string;
  emotion_expressions: Record<string, string>;
}

// Scene Anchor
export interface SceneAnchor {
  architecture: string;
  environment: string;
  color_palette: string[];
  props: string[];
}

// Lighting Configuration
export interface LightingConfig {
  type: '日光' | '月光' | '烛光' | '灯光';
  direction: string;
  color: string;
}

// Scene
export interface Scene {
  id: string;
  name: string;
  location: string;
  visual_anchor: SceneAnchor;
  lighting: LightingConfig;
  mood: string;
  camera_angles: string[];
}

// Shot types
export type ShotType = '远景' | '全景' | '中景' | '近景' | '特写' | '空镜';
export type TransitionType = '切入' | '淡入淡出' | '叠化' | '推镜头' | '拉镜头' | '旋转';
export type ShotStatus = 'pending' | 'generating' | 'completed' | 'failed';

// Shot
export interface Shot {
  id: number;
  shot_type: ShotType;
  scene_id: string;
  character_ids: string[];
  visual_prompt: string;
  video_prompt: string;
  dialogue?: string;
  narration?: string;
  sound_effects: string[];
  duration: number;
  transition: TransitionType;
  status: ShotStatus;
  video_path?: string;
  audio_path?: string;
}

// BGM Configuration
export interface BGMConfig {
  mood: string;
  bpm?: number;
  loop: boolean;
  fade_in: number;
  fade_out: number;
}

// Story Configuration
export interface StoryConfig {
  id: string;
  title: string;
  theme: string;
  genre: string;
  tone: string;
  style: string;
  duration: number;
  created_at: string;
  characters: Character[];
  scenes: Scene[];
  shots: Shot[];
  bgm?: BGMConfig;
  final_video_path?: string;
}

// Generation Step
export type GenerationStep =
  | 'planning'
  | 'shots'
  | 'video'
  | 'tts'
  | 'bgm'
  | 'composing'
  | 'subtitles';

// Task Status
export type TaskStatus = 'pending' | 'running' | 'completed' | 'failed';

// Generation Task
export interface GenerationTask {
  id: string;
  story_id: string;
  status: TaskStatus;
  progress: number;
  current_step: GenerationStep;
  shot_progress: { completed: number; total: number };
  video_paths: string[];
  final_video_path?: string;
  error?: string;
  created_at: string;
  completed_at?: string;
}

// Visual Style
export type VisualStyle = '二次元动漫' | '写实' | '水墨' | '油画';

// Model Configuration
export interface ModelConfig {
  // Video generation
  videoBaseUrl: string;
  videoApiKey: string;
  videoModelId: string;
  // Image generation (independent from video)
  imageBaseUrl: string;
  imageApiKey: string;
  imageModelId: string;
  // LLM provider
  llmProvider: string;
  llmApiKey: string;
  llmModel: string;
  llmBaseUrl: string;
  // TTS
  ttsBaseUrl: string;
  ttsApiKey: string;
  ttsModelId: string;
  ttsVoice: string;
  // Reference image
  characterRefUrl: string;
  // Options
  refinePrompts: boolean;
  // BGM
  bgmPath: string;
  bgmPreset: string;
}

export const DEFAULT_MODEL_CONFIG: ModelConfig = {
  videoBaseUrl: '',
  videoApiKey: '',
  videoModelId: '',
  imageBaseUrl: '',
  imageApiKey: '',
  imageModelId: '',
  llmProvider: 'openai-compatible',
  llmApiKey: '',
  llmModel: '',
  llmBaseUrl: '',
  ttsBaseUrl: '',
  ttsApiKey: '',
  ttsModelId: '',
  ttsVoice: '',
  characterRefUrl: '',
  refinePrompts: false,
  bgmPath: '',
  bgmPreset: '',
};

// Story Plan Request
export interface StoryPlanRequest {
  theme: string;
  style: VisualStyle;
  duration: number;
  genre_preference?: string;
  llm_provider?: string;
  llm_api_key?: string;
  llm_model?: string;
  llm_base_url?: string;
}

// Video Generate Request
export interface VideoGenerateRequest {
  story_id: string;
  provider?: string;
  character_ref_url?: string;
  video_api_key?: string;
  video_base_url?: string;
  video_model_id?: string;
  image_api_key?: string;
  image_base_url?: string;
  image_model_id?: string;
  tts_api_key?: string;
  tts_base_url?: string;
  tts_model_id?: string;
  tts_voice?: string;
  llm_provider?: string;
  llm_api_key?: string;
  llm_model?: string;
  llm_base_url?: string;
  refine_prompts?: boolean;
  bgm_path?: string;
}

// Step labels mapping
export const STEP_LABELS: Record<GenerationStep, string> = {
  planning: '故事规划',
  shots: '生成分镜',
  video: '生成视频',
  tts: '语音合成',
  bgm: 'BGM生成',
  composing: '视频拼接',
  subtitles: '字幕合成'
};
