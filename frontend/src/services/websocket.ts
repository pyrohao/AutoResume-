import type { WebSocketMessage, ChatMessage } from '@/types';

const WS_URL = 'ws://localhost:8000/ws';

export class WebSocketService {
  private ws: WebSocket | null = null;
  private sessionId: string;
  private messageHandlers: ((message: WebSocketMessage) => void)[] = [];
  private openHandlers: (() => void)[] = [];
  private closeHandlers: (() => void)[] = [];
  private errorHandlers: ((error: Event) => void)[] = [];
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 3;

  constructor(sessionId: string = this.generateSessionId()) {
    this.sessionId = sessionId;
  }

  private generateSessionId(): string {
    return Math.random().toString(36).substring(2, 15);
  }

  getSessionId(): string {
    return this.sessionId;
  }

  private isConnecting = false;

  connect(): Promise<void> {
    // 防止重复连接
    if (this.isConnecting || (this.ws && this.ws.readyState === WebSocket.CONNECTING)) {
      console.log('WebSocket is already connecting');
      return Promise.resolve();
    }
    
    // 如果已有连接，先关闭
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    
    this.isConnecting = true;
    
    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(`${WS_URL}/${this.sessionId}`);

        this.ws.onopen = () => {
          console.log('WebSocket connected');
          this.isConnecting = false;
          this.reconnectAttempts = 0;
          this.openHandlers.forEach(handler => handler());
          resolve();
        };

        this.ws.onmessage = (event) => {
          try {
            const message: WebSocketMessage = JSON.parse(event.data);
            console.log('Received:', message);
            this.messageHandlers.forEach(handler => handler(message));
          } catch (error) {
            console.error('Failed to parse message:', error);
          }
        };

        this.ws.onclose = (event) => {
          console.log('WebSocket closed', event.code, event.reason);
          this.isConnecting = false;
          this.closeHandlers.forEach(handler => handler());
          
          // 只有非正常关闭才尝试重连
          if (!event.wasClean && this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`Reconnecting... attempt ${this.reconnectAttempts}`);
            setTimeout(() => this.connect(), 3000);
          }
        };

        this.ws.onerror = (error) => {
          console.error('WebSocket error:', error);
          this.isConnecting = false;
          this.errorHandlers.forEach(handler => handler(error));
          reject(error);
        };
      } catch (error) {
        this.isConnecting = false;
        reject(error);
      }
    });
  }

  disconnect(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  send(message: Omit<WebSocketMessage, 'timestamp'>): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    } else {
      console.error('WebSocket is not connected');
    }
  }

  sendMessage(content: string): void {
    this.send({ type: 'message', content });
  }

  selectJob(jobId: string): void {
    this.send({
      type: 'select_job',
      content: '',
      data: { job_id: jobId }
    });
  }

  uploadResume(resumeContent: string): void {
    this.send({
      type: 'upload_resume',
      content: '',
      data: { resume_content: resumeContent }
    });
  }

  getStatus(): void {
    this.send({ type: 'get_status', content: '' });
  }

  onMessage(handler: (message: WebSocketMessage) => void): () => void {
    // 防止重复注册同一个handler
    if (!this.messageHandlers.includes(handler)) {
      this.messageHandlers.push(handler);
    }
    return () => {
      const index = this.messageHandlers.indexOf(handler);
      if (index > -1) {
        this.messageHandlers.splice(index, 1);
      }
    };
  }

  onOpen(handler: () => void): () => void {
    // 防止重复注册同一个handler
    if (!this.openHandlers.includes(handler)) {
      this.openHandlers.push(handler);
    }
    return () => {
      const index = this.openHandlers.indexOf(handler);
      if (index > -1) {
        this.openHandlers.splice(index, 1);
      }
    };
  }

  onClose(handler: () => void): () => void {
    // 防止重复注册同一个handler
    if (!this.closeHandlers.includes(handler)) {
      this.closeHandlers.push(handler);
    }
    return () => {
      const index = this.closeHandlers.indexOf(handler);
      if (index > -1) {
        this.closeHandlers.splice(index, 1);
      }
    };
  }

  onError(handler: (error: Event) => void): () => void {
    // 防止重复注册同一个handler
    if (!this.errorHandlers.includes(handler)) {
      this.errorHandlers.push(handler);
    }
    return () => {
      const index = this.errorHandlers.indexOf(handler);
      if (index > -1) {
        this.errorHandlers.splice(index, 1);
      }
    };
  }

  isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }
}

// 单例实例
let wsService: WebSocketService | null = null;

export const getWebSocketService = (): WebSocketService => {
  if (!wsService) {
    wsService = new WebSocketService();
  }
  return wsService;
};

export const createNewWebSocketService = (keepSessionId: boolean = true): WebSocketService => {
  // 保存旧的sessionId以便复用
  const oldSessionId = wsService?.getSessionId();
  
  if (wsService) {
    wsService.disconnect();
  }
  
  // 复用旧的sessionId，避免后端创建新会话
  const sessionId = keepSessionId && oldSessionId ? oldSessionId : undefined;
  wsService = new WebSocketService(sessionId);
  return wsService;
};
