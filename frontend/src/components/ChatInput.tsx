import React, { useState, useRef, useCallback } from 'react';
import { Send, Loader2, FileText } from 'lucide-react';
import { useChat } from '@/contexts/ChatContext';

export const ChatInput: React.FC = () => {
  const [input, setInput] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  const { 
    sendMessage, 
    uploadResume, 
    isConnected, 
    isTyping, 
    canSendResume,
    stage 
  } = useChat();

  const handleSubmit = useCallback(() => {
    if (!input.trim() || !isConnected || isTyping) return;
    
    sendMessage(input);
    setInput('');
    
    // 重置textarea高度
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  }, [input, isConnected, isTyping, sendMessage]);

  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  }, [handleSubmit]);

  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    
    // 自动调整高度
    const textarea = e.target;
    textarea.style.height = 'auto';
    textarea.style.height = `${Math.min(textarea.scrollHeight, 200)}px`;
  }, []);

  const handleFileUpload = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    
    try {
      const text = await file.text();
      uploadResume(text);
    } catch (error) {
      console.error('Failed to read file:', error);
    } finally {
      setIsUploading(false);
      // 重置input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  }, [uploadResume]);

  const isDisabled = !isConnected || isTyping || isUploading;
  
  // 判断是否可以输入文字（在问候、收集信息、等待选择阶段都可以输入）
  const canInputText = stage === 'greeting' || 
                       stage === 'collecting_info' || 
                       stage === 'waiting_selection' ||
                       stage === 'chatting' ||
                       (stage === 'ready_to_optimize' && canSendResume);
  
  // 判断是否显示文件上传按钮
  const showFileUpload = stage === 'ready_to_optimize' && canSendResume;
  
  // 根据阶段显示不同的占位符
  const getPlaceholder = () => {
    if (!isConnected) return '正在连接服务器...';
    if (isTyping) return 'Agent正在思考...';
    if (stage === 'ready_to_optimize') {
      return canSendResume 
        ? '请输入你的简历内容，或点击附件按钮上传简历文件...'
        : '请先在左侧选择一个目标岗位';
    }
    if (stage === 'waiting_selection') {
      return '请从左侧选择一个岗位，或继续输入筛选条件...';
    }
    return '输入消息...';
  };

  return (
    <div className="border-t border-gray-200 bg-white p-4">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-end gap-2">
          {/* 文件上传按钮 */}
          {showFileUpload && (
            <>
              <input
                ref={fileInputRef}
                type="file"
                accept=".txt,.md,.pdf,.doc,.docx"
                onChange={handleFileUpload}
                className="hidden"
              />
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={isDisabled}
                className="flex-shrink-0 p-3 text-gray-500 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                title="上传简历文件"
              >
                {isUploading ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <FileText className="w-5 h-5" />
                )}
              </button>
            </>
          )}

          {/* 输入框 */}
          <div className="flex-1 relative">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              placeholder={getPlaceholder()}
              disabled={isDisabled || !canInputText}
              rows={1}
              className="w-full px-4 py-3 pr-12 border border-gray-300 rounded-xl resize-none focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed"
              style={{ minHeight: '52px', maxHeight: '200px' }}
            />
          </div>

          {/* 发送按钮 */}
          <button
            onClick={handleSubmit}
            disabled={isDisabled || !input.trim() || !canInputText}
            className="flex-shrink-0 p-3 bg-primary-600 text-white rounded-xl hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {isTyping ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <Send className="w-5 h-5" />
            )}
          </button>
        </div>

        {/* 提示信息 */}
        <div className="mt-2 text-xs text-gray-500 text-center">
          {canInputText && stage !== 'ready_to_optimize' && (
            <span>按 Enter 发送，Shift + Enter 换行</span>
          )}
        </div>
      </div>
    </div>
  );
};
