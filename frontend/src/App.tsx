import React from 'react';
import { ChatProvider } from '@/contexts/ChatContext';
import { Header } from '@/components/Header';
import { JobSidebar } from '@/components/JobSidebar';
import { ChatArea } from '@/components/ChatArea';

function App() {
  return (
    <ChatProvider>
      <div className="h-screen flex flex-col bg-gray-100">
        {/* 顶部导航 */}
        <Header />
        
        {/* 主内容区 */}
        <div className="flex-1 flex overflow-hidden">
          {/* 岗位列表侧边栏 */}
          <JobSidebar />
          
          {/* 对话区域 */}
          <ChatArea />
        </div>
      </div>
    </ChatProvider>
  );
}

export default App;
