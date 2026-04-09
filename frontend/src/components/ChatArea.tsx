import React, { useEffect, useRef } from 'react';
import { Loader2, Bot } from 'lucide-react';
import { ChatMessage } from './ChatMessage';
import { ChatInput } from './ChatInput';
import { useChat } from '@/contexts/ChatContext';

export const ChatArea: React.FC = () => {
  const { messages, isTyping, isConnected, optimizationStatus } = useChat();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  return (
    <div className="flex-1 flex flex-col h-full bg-gray-50">
      {/* 消息列表 */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-gray-400">
            <Bot className="w-16 h-16 mb-4" />
            <p className="text-lg">开始与 AutoResume Agent 对话</p>
            <p className="text-sm mt-2">告诉我你想找什么类型的岗位</p>
          </div>
        ) : (
          messages.map((message) => (
            <ChatMessage key={message.id} message={message} />
          ))
        )}

        {/* 正在输入指示器 */}
        {isTyping && (
          <div className="flex items-center gap-2 text-gray-500 animate-fade-in">
            <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center">
              <Bot className="w-4 h-4" />
            </div>
            <div className="flex items-center gap-1">
              <Loader2 className="w-4 h-4 animate-spin" />
              <span className="text-sm">Agent正在思考...</span>
            </div>
          </div>
        )}

        {/* 优化进度指示器 */}
        {optimizationStatus === 'running' && (
          <div className="flex items-center justify-center py-4">
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 px-6 py-4 flex items-center gap-3">
              <Loader2 className="w-5 h-5 text-primary-500 animate-spin" />
              <div>
                <p className="font-medium text-gray-900">正在优化简历...</p>
                <p className="text-sm text-gray-500">这可能需要几秒钟</p>
              </div>
            </div>
          </div>
        )}

        {/* 优化完成提示 */}
        {optimizationStatus === 'complete' && (
          <div className="flex items-center justify-center py-4">
            <div className="bg-green-50 rounded-lg shadow-sm border border-green-200 px-6 py-4">
              <p className="font-medium text-green-800">✅ 简历优化完成！</p>
              <p className="text-sm text-green-600 mt-1">优化后的简历已生成</p>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* 连接状态提示 */}
      {!isConnected && messages.length > 0 && (
        <div className="bg-yellow-50 border-t border-yellow-200 px-4 py-2 text-center">
          <p className="text-sm text-yellow-700">
            ⚠️ 连接已断开，正在尝试重新连接...
          </p>
        </div>
      )}

      {/* 输入框 */}
      <ChatInput />
    </div>
  );
};
