import React from 'react';
import { FileText, Menu, Wifi, WifiOff, RotateCcw } from 'lucide-react';
import { useChat } from '@/contexts/ChatContext';

export const Header: React.FC = () => {
  const { isConnected, sidebarOpen, toggleSidebar, reconnect, sessionId } = useChat();

  return (
    <header className="bg-white border-b border-gray-200 px-4 py-3">
      <div className="flex items-center justify-between">
        {/* 左侧 */}
        <div className="flex items-center gap-3">
          <button
            onClick={toggleSidebar}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors lg:hidden"
          >
            <Menu className="w-5 h-5 text-gray-600" />
          </button>
          
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
              <FileText className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-bold text-gray-900">AutoResume</h1>
              <p className="text-xs text-gray-500">智能简历优化助手</p>
            </div>
          </div>
        </div>

        {/* 右侧 */}
        <div className="flex items-center gap-4">
          {/* 会话ID */}
          {sessionId && (
            <span className="hidden sm:block text-xs text-gray-400">
              会话: {sessionId.slice(0, 8)}...
            </span>
          )}
          
          {/* 连接状态 */}
          <div className="flex items-center gap-2">
            {isConnected ? (
              <>
                <Wifi className="w-4 h-4 text-green-500" />
                <span className="text-sm text-green-600 hidden sm:inline">已连接</span>
              </>
            ) : (
              <>
                <WifiOff className="w-4 h-4 text-red-500" />
                <span className="text-sm text-red-600 hidden sm:inline">已断开</span>
                <button
                  onClick={reconnect}
                  className="p-1 hover:bg-gray-100 rounded"
                  title="重新连接"
                >
                  <RotateCcw className="w-4 h-4 text-gray-500" />
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    </header>
  );
};
