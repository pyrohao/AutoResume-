// 消息类型
export type MessageType = 
  | 'connected'
  | 'message'
  | 'tool_call'
  | 'tool_calling'
  | 'job_results'
  | 'selection_prompt'
  | 'ready'
  | 'optimization_started'
  | 'optimization_progress'
  | 'agent_result'
  | 'agent_card'
  | 'optimization_complete'
  | 'optimization_error'
  | 'error'
  | 'progress';

// 对话阶段
export type ConversationStage = 
  | 'greeting'
  | 'collecting_info'
  | 'searching_jobs'
  | 'showing_results'
  | 'waiting_selection'
  | 'ready_to_optimize'
  | 'optimizing'
  | 'chatting';

// 岗位信息
export interface Job {
  id: string;
  title: string;
  company: string;
  salary: string;
  location: string;
  requirement: string;
  description: string;
  deadline: string;
  url: string;
}

// WebSocket消息
export interface WebSocketMessage {
  type: MessageType;
  content: string;
  data?: Record<string, unknown>;
  tool_calls?: ToolCall[];
  // Agent结果相关字段
  agent?: string;
  result?: Record<string, unknown>;
  display_data?: Record<string, unknown>;
  // Agent卡片相关字段
  card_type?: string;
  title?: string;
}

// 工具调用
export interface ToolCall {
  name: string;
  parameters: Record<string, unknown>;
}

// 聊天消息
export interface ChatMessage {
  id: string;
  role: 'user' | 'agent';
  content: string;
  type?: MessageType;
  timestamp: number;
  data?: Record<string, unknown>;
}

// 会话状态
export interface SessionState {
  sessionId: string;
  stage: ConversationStage;
  isConnected: boolean;
  isTyping: boolean;
  jobs: Job[];
  selectedJob: Job | null;
  canSendResume: boolean;
  optimizationStatus: 'idle' | 'running' | 'complete' | 'error';
  optimizedResume?: string;
  reviewScore?: number;
}

// 用户偏好
export interface UserPreferences {
  jobType: string;
  city: string;
  keywords: string[];
}
