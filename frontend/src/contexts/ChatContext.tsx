import React, { createContext, useContext, useState, useCallback, useEffect, useRef } from 'react';
import type { ChatMessage, Job, WebSocketMessage, ConversationStage } from '@/types';
import { getWebSocketService, createNewWebSocketService } from '@/services/websocket';

interface ChatContextType {
  // 状态
  messages: ChatMessage[];
  isConnected: boolean;
  isTyping: boolean;
  sessionId: string;
  stage: ConversationStage;
  jobs: Job[];
  selectedJob: Job | null;
  canSendResume: boolean;
  optimizationStatus: 'idle' | 'running' | 'complete' | 'error';
  optimizedResume?: string;
  reviewScore?: number;
  sidebarOpen: boolean;
  
  // 操作
  sendMessage: (content: string) => void;
  selectJob: (job: Job) => void;
  uploadResume: (content: string) => void;
  toggleSidebar: () => void;
  reconnect: () => void;
}

const ChatContext = createContext<ChatContextType | undefined>(undefined);

// 辅助函数：解析可能包含JSON的content
const parseContent = (content: string): string => {
  if (!content) return '';
  
  // 尝试解析JSON
  try {
    const parsed = JSON.parse(content);
    // 如果解析成功，提取content字段或转换为字符串
    if (typeof parsed === 'object' && parsed !== null) {
      if (parsed.content) {
        return String(parsed.content);
      }
      // 如果有其他字段，尝试组合显示
      if (parsed.response) {
        return String(parsed.response);
      }
    }
    return String(parsed);
  } catch {
    // 不是JSON，直接返回原内容
    return content;
  }
};

export const ChatProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [sessionId, setSessionId] = useState('');
  const [stage, setStage] = useState<ConversationStage>('greeting');
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedJob, setSelectedJob] = useState<Job | null>(null);
  const [canSendResume, setCanSendResume] = useState(false);
  const [optimizationStatus, setOptimizationStatus] = useState<'idle' | 'running' | 'complete' | 'error'>('idle');
  const [optimizedResume, setOptimizedResume] = useState<string>();
  const [reviewScore, setReviewScore] = useState<number>();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  
  const wsServiceRef = useRef(getWebSocketService());

  // 处理WebSocket消息
  const handleMessage = useCallback((message: WebSocketMessage) => {
    // 解析content，处理可能的JSON格式
    const parsedContent = parseContent(message.content);
    
    switch (message.type) {
      case 'connected':
        setSessionId(message.data?.session_id as string || '');
        setStage((message.data?.stage as ConversationStage) || 'greeting');
        break;
        
      case 'message':
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: parsedContent,
          type: message.type,
          timestamp: Date.now(),
          data: message.data
        }]);
        setIsTyping(false);
        break;
        
      case 'tool_call':
        setIsTyping(true);
        break;
        
      case 'tool_calling':
        // 显示工具调用中状态
        break;
        
      case 'job_results':
        const jobData = message.data?.jobs as Job[] || [];
        setJobs(jobData);
        setStage('waiting_selection');
        setSidebarOpen(true); // 自动展开侧边栏
        setIsTyping(false);
        
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: parsedContent,
          type: message.type,
          timestamp: Date.now(),
          data: message.data
        }]);
        break;
        
      case 'selection_prompt':
        setSelectedJob(message.data?.selected_job as Job);
        setCanSendResume(message.data?.can_send_resume as boolean || false);
        setStage('ready_to_optimize');
        
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: parsedContent,
          type: message.type,
          timestamp: Date.now(),
          data: message.data
        }]);
        break;
        
      case 'ready':
        setStage('optimizing');
        setOptimizationStatus('running');
        
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: parsedContent,
          type: message.type,
          timestamp: Date.now(),
          data: message.data
        }]);
        break;
        
      case 'optimization_started':
        setOptimizationStatus('running');
        break;
        
      case 'optimization_progress':
        // 显示优化进度
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: message.content || '优化中...',
          type: 'progress',
          timestamp: Date.now(),
          data: message.data
        }]);
        break;
        
      case 'agent_result':
        // 显示Agent执行结果
        const agentName = message.agent || 'Agent';
        const agentResult = message.result || {};
        
        let resultContent = `**${agentName}** 执行完成\n\n`;
        
        if (agentName === 'JD_ANALYZER') {
          const suggestions = agentResult.suggestions || [];
          resultContent += `发现 ${suggestions.length} 个优化建议:\n`;
          suggestions.forEach((s: any, i: number) => {
            resultContent += `${i + 1}. [${s.priority}] ${s.category}: ${s.content}\n`;
          });
        } else if (agentName === 'RESUME_OPTIMIZER') {
          resultContent += '✅ 简历已优化\n';
          resultContent += `📄 快照: ${agentResult.snapshot_path || '已保存'}\n`;
        } else if (agentName === 'RESUME_REVIEWER') {
          const score = agentResult.review_score || 0;
          const result = agentResult.review_result || 'UNKNOWN';
          resultContent += `📊 审核分数: **${score}分**\n`;
          resultContent += `✅ 审核结果: ${result}\n`;
          if (agentResult.final_pdf_path) {
            resultContent += `📄 PDF已生成\n`;
          }
        } else if (agentName === 'JOB_SUBMITTER') {
          const matches = agentResult.match_results || [];
          resultContent += `🎯 匹配分析完成，共 ${matches.length} 个岗位\n`;
        }
        
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: resultContent,
          type: 'agent_result',
          timestamp: Date.now(),
          data: agentResult
        }]);
        break;
        
      case 'agent_card':
        // 显示Agent结果卡片 - 包含详细的结构化数据
        const cardType = message.card_type || 'unknown';
        const cardTitle = message.title || 'Agent 结果';
        const cardData = message.data || {};
        
        let cardContent = `### ${cardTitle}\n\n`;
        
        switch (cardType) {
          case 'jd_analysis':
            cardContent += `**目标岗位**: ${cardData.target_jd?.title || '未知'} @ ${cardData.target_jd?.company || '未知'}\n\n`;
            cardContent += `**总体匹配度**: ${cardData.overall_score || 0}/100\n\n`;
            
            // 四维度评分
            const dims = cardData.dimension_scores || {};
            cardContent += '**维度分析**:\n';
            Object.entries(dims).forEach(([key, value]: [string, any]) => {
              const score = value?.score || 0;
              const analysis = value?.analysis || '';
              cardContent += `- ${key}: ${score}分 - ${analysis.slice(0, 100)}${analysis.length > 100 ? '...' : ''}\n`;
            });
            cardContent += '\n';
            
            // 缺失技能
            if (cardData.missing_skills?.length > 0) {
              cardContent += `**缺失技能**: ${cardData.missing_skills.join(', ')}\n\n`;
            }
            
            // 详细分析
            if (cardData.detailed_analysis) {
              cardContent += `**详细分析**:\n${cardData.detailed_analysis.slice(0, 300)}${cardData.detailed_analysis.length > 300 ? '...' : ''}\n`;
            }
            break;
            
          case 'suggestions':
            cardContent += '**优化建议**:\n\n';
            (cardData.suggestions || []).forEach((s: any, i: number) => {
              cardContent += `${i + 1}. **[${s.priority?.toUpperCase() || 'MEDIUM'}]** ${s.category}: ${s.content}\n\n`;
            });
            break;
            
          case 'optimization':
            cardContent += `**质量提升**: ${cardData.quality_before} → ${cardData.quality_after} (+${cardData.improvement_delta})\n`;
            cardContent += `**提升幅度**: ${cardData.improvement_percentage || 0}%\n\n`;
            
            // 改进统计
            const stats = cardData.improvement_stats || {};
            if (Object.keys(stats).length > 0) {
              cardContent += '**改进统计**:\n';
              Object.entries(stats).forEach(([key, value]) => {
                cardContent += `- ${key}: ${value}\n`;
              });
              cardContent += '\n';
            }
            
            // 关键词优化
            if (cardData.keyword_optimizations?.length > 0) {
              cardContent += '**关键词优化**:\n';
              cardData.keyword_optimizations.forEach((opt: string) => {
                cardContent += `- ${opt}\n`;
              });
              cardContent += '\n';
            }
            
            // 量化指标添加
            if (cardData.quantification_additions?.length > 0) {
              cardContent += '**量化指标**:\n';
              cardData.quantification_additions.forEach((add: string) => {
                cardContent += `- ${add}\n`;
              });
            }
            break;
            
          case 'review':
            cardContent += `**审核结果**: ${cardData.review_status === 'PASS' ? '✅ 通过' : '❌ 需修改'}\n`;
            cardContent += `**总体评分**: ${cardData.overall_score || 0}/100\n\n`;
            
            // 发现的问题
            if (cardData.issues?.length > 0) {
              cardContent += '**发现的问题**:\n';
              cardData.issues.forEach((issue: string, i: number) => {
                cardContent += `${i + 1}. ${issue}\n`;
              });
              cardContent += '\n';
            }
            
            // 改进建议
            if (cardData.suggestions?.length > 0) {
              cardContent += '**改进建议**:\n';
              cardData.suggestions.forEach((suggestion: string, i: number) => {
                cardContent += `${i + 1}. ${suggestion}\n`;
              });
            }
            
            // PDF生成信息
            if (cardData.final_pdf_path) {
              cardContent += `\n📄 **PDF已生成**: ${cardData.final_pdf_path}\n`;
            }
            break;
            
          case 'dimension_scores':
            cardContent += `**总体评分**: ${cardData.overall_score || 0}/100\n\n`;
            cardContent += '**各维度详情**:\n\n';
            
            const reviewDims = cardData.dimension_scores || {};
            Object.entries(reviewDims).forEach(([key, value]: [string, any]) => {
              const score = value?.score || 0;
              const max = value?.max || 100;
              const weight = value?.weight || 0;
              cardContent += `**${key}** (权重${weight}%): ${score}/${max}\n`;
              
              // 详细评价
              if (value?.details?.length > 0) {
                value.details.forEach((detail: string) => {
                  cardContent += `  - ${detail}\n`;
                });
              }
              cardContent += '\n';
            });
            break;
            
          case 'job_matching':
            cardContent += `**共分析 ${cardData.total_matches || 0} 个岗位**\n\n`;
            
            // Top匹配岗位
            if (cardData.top_matches?.length > 0) {
              cardContent += '**Top 匹配岗位**:\n\n';
              cardData.top_matches.forEach((match: any, i: number) => {
                cardContent += `${i + 1}. **${match.job_title}** @ ${match.company}\n`;
                cardContent += `   匹配度: ${match.overall_score}% - ${match.suggestion}\n`;
                cardContent += `   分析: ${match.reason?.slice(0, 80)}${match.reason?.length > 80 ? '...' : ''}\n\n`;
              });
            }
            
            if (cardData.summary) {
              cardContent += `**总结**: ${cardData.summary}\n`;
            }
            break;
            
          case 'job_recommendations':
            cardContent += '**⭐ 推荐投递岗位**:\n\n';
            (cardData.recommendations || []).forEach((rec: any, i: number) => {
              cardContent += `${i + 1}. **${rec.job_title}** @ ${rec.company}\n`;
              cardContent += `   匹配度: ${rec.overall_score}%\n`;
              cardContent += `   建议: ${rec.suggestion}\n\n`;
            });
            break;
            
          case 'final_summary':
            cardContent += '🎉 **简历优化完成！**\n\n';
            cardContent += `⏱️ 总耗时: ${Math.round(cardData.duration || 0)}秒\n`;
            cardContent += `📊 匹配分数: ${cardData.overall_match_score || 0}/100\n`;
            cardContent += `📈 质量提升: +${cardData.quality_improvement || 0}分\n`;
            cardContent += `✅ 审核结果: ${cardData.review_result === 'PASS' ? '通过' : '需修改'} (${cardData.review_score || 0}分)\n`;
            cardContent += `🎯 匹配岗位: ${cardData.match_count || 0}个\n`;
            
            if (cardData.final_pdf_path) {
              cardContent += `\n📄 **最终PDF**: ${cardData.final_pdf_path}\n`;
            }
            break;
            
          default:
            cardContent += JSON.stringify(cardData, null, 2);
        }
        
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: cardContent,
          type: 'agent_card',
          timestamp: Date.now(),
          data: cardData
        }]);
        break;
        
      case 'optimization_complete':
        setOptimizationStatus('complete');
        setOptimizedResume(message.data?.optimized_resume as string);
        setReviewScore(message.data?.review_score as number);
        
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: parsedContent + '\n\n优化后的简历已生成！',
          type: message.type,
          timestamp: Date.now(),
          data: message.data
        }]);
        break;
        
      case 'optimization_error':
        setOptimizationStatus('error');
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: parsedContent,
          type: message.type,
          timestamp: Date.now(),
          data: message.data
        }]);
        break;
        
      case 'error':
        setIsTyping(false);
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'agent',
          content: `❌ ${parsedContent}`,
          type: message.type,
          timestamp: Date.now(),
          data: message.data
        }]);
        break;
    }
  }, []);

  // 初始化WebSocket连接
  useEffect(() => {
    const wsService = wsServiceRef.current;
    
    // 用于存储清理函数
    let cleanupHandlers: (() => void)[] = [];
    
    const init = async () => {
      try {
        // 只在未连接时注册处理器和连接
        if (!wsService.isConnected()) {
          // 注册处理器并保存清理函数
          cleanupHandlers.push(wsService.onOpen(() => setIsConnected(true)));
          cleanupHandlers.push(wsService.onClose(() => setIsConnected(false)));
          cleanupHandlers.push(wsService.onMessage(handleMessage));
          
          await wsService.connect();
          setSessionId(wsService.getSessionId());
        }
      } catch (error) {
        console.error('Failed to connect:', error);
      }
    };
    
    init();
    
    // 组件卸载时清理处理器并断开连接
    return () => {
      // 清理所有注册的处理器
      cleanupHandlers.forEach(cleanup => cleanup());
      wsService.disconnect();
    };
    // 注意：不将handleMessage作为依赖，避免重复连接
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const sendMessage = useCallback((content: string) => {
    if (!content.trim()) return;
    
    // 添加用户消息
    setMessages(prev => [...prev, {
      id: Date.now().toString(),
      role: 'user',
      content,
      timestamp: Date.now()
    }]);
    
    // 发送给服务器
    wsServiceRef.current.sendMessage(content);
    setIsTyping(true);
  }, []);

  const selectJob = useCallback((job: Job) => {
    setSelectedJob(job);
    wsServiceRef.current.selectJob(job.id);
  }, []);

  const uploadResume = useCallback((content: string) => {
    wsServiceRef.current.uploadResume(content);
  }, []);

  const toggleSidebar = useCallback(() => {
    setSidebarOpen(prev => !prev);
  }, []);

  const reconnect = useCallback(() => {
    // 复用sessionId，避免后端创建新会话导致重复问候
    const newService = createNewWebSocketService(true);
    wsServiceRef.current = newService;
    
    // 清空状态但保留sessionId
    setMessages([]);
    setJobs([]);
    setSelectedJob(null);
    setCanSendResume(false);
    setOptimizationStatus('idle');
    setOptimizedResume(undefined);
    setReviewScore(undefined);
    
    // 重新连接
    newService.connect().then(() => {
      setSessionId(newService.getSessionId());
      setIsConnected(true);
    });
  }, []);

  const value: ChatContextType = {
    messages,
    isConnected,
    isTyping,
    sessionId,
    stage,
    jobs,
    selectedJob,
    canSendResume,
    optimizationStatus,
    optimizedResume,
    reviewScore,
    sidebarOpen,
    sendMessage,
    selectJob,
    uploadResume,
    toggleSidebar,
    reconnect
  };

  return (
    <ChatContext.Provider value={value}>
      {children}
    </ChatContext.Provider>
  );
};

export const useChat = (): ChatContextType => {
  const context = useContext(ChatContext);
  if (context === undefined) {
    throw new Error('useChat must be used within a ChatProvider');
  }
  return context;
};
