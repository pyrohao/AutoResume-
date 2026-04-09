import React from 'react';
import { X, Briefcase, RefreshCw } from 'lucide-react';
import { JobCard } from './JobCard';
import { useChat } from '@/contexts/ChatContext';

export const JobSidebar: React.FC = () => {
  const { 
    sidebarOpen, 
    toggleSidebar, 
    jobs, 
    selectedJob, 
    selectJob,
    isTyping 
  } = useChat();

  return (
    <>
      {/* 遮罩层（移动端） */}
      {sidebarOpen && (
        <div 
          className="fixed inset-0 bg-black/20 z-20 lg:hidden"
          onClick={toggleSidebar}
        />
      )}

      {/* 侧边栏 */}
      <aside 
        className={`fixed lg:static inset-y-0 left-0 z-30 w-80 bg-white border-r border-gray-200 transform transition-transform duration-300 ease-in-out ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0 lg:w-0 lg:overflow-hidden'
        }`}
      >
        <div className="h-full flex flex-col">
          {/* 头部 */}
          <div className="flex items-center justify-between p-4 border-b border-gray-200">
            <div className="flex items-center gap-2">
              <Briefcase className="w-5 h-5 text-primary-600" />
              <h2 className="font-semibold text-gray-900">岗位列表</h2>
              {jobs.length > 0 && (
                <span className="px-2 py-0.5 text-xs bg-primary-100 text-primary-700 rounded-full">
                  {jobs.length}
                </span>
              )}
            </div>
            <button
              onClick={toggleSidebar}
              className="lg:hidden p-1 hover:bg-gray-100 rounded"
            >
              <X className="w-5 h-5 text-gray-500" />
            </button>
          </div>

          {/* 岗位列表 */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {isTyping && jobs.length === 0 && (
              <div className="flex items-center justify-center py-8">
                <RefreshCw className="w-6 h-6 text-primary-500 animate-spin" />
                <span className="ml-2 text-gray-600">搜索中...</span>
              </div>
            )}

            {jobs.length === 0 && !isTyping ? (
              <div className="text-center py-8 text-gray-500">
                <Briefcase className="w-12 h-12 mx-auto mb-3 text-gray-300" />
                <p>暂无岗位信息</p>
                <p className="text-sm mt-1">与Agent对话搜索岗位</p>
              </div>
            ) : (
              jobs.map((job) => (
                <JobCard
                  key={job.id}
                  job={job}
                  isSelected={selectedJob?.id === job.id}
                  onSelect={selectJob}
                />
              ))
            )}
          </div>

          {/* 底部提示 */}
          {jobs.length > 0 && (
            <div className="p-4 border-t border-gray-200 bg-gray-50">
              <p className="text-xs text-gray-600">
                💡 点击复选框选择一个目标岗位
              </p>
            </div>
          )}
        </div>
      </aside>

      {/* 展开按钮（当侧边栏关闭时显示） */}
      {!sidebarOpen && (
        <button
          onClick={toggleSidebar}
          className="fixed left-4 top-20 z-10 p-2 bg-white border border-gray-200 rounded-lg shadow-md hover:shadow-lg transition-shadow lg:hidden"
        >
          <Briefcase className="w-5 h-5 text-primary-600" />
          {jobs.length > 0 && (
            <span className="absolute -top-1 -right-1 w-5 h-5 bg-primary-500 text-white text-xs rounded-full flex items-center justify-center">
              {jobs.length}
            </span>
          )}
        </button>
      )}
    </>
  );
};
