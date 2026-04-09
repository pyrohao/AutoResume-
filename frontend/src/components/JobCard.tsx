import React, { useState } from 'react';
import { MapPin, DollarSign, Calendar, ExternalLink, ChevronDown, ChevronUp, Building2 } from 'lucide-react';
import type { Job } from '@/types';

interface JobCardProps {
  job: Job;
  isSelected: boolean;
  onSelect: (job: Job) => void;
}

export const JobCard: React.FC<JobCardProps> = ({ job, isSelected, onSelect }) => {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <div 
      className={`border rounded-lg p-4 transition-all duration-200 cursor-pointer ${
        isSelected 
          ? 'border-primary-500 bg-primary-50 shadow-md' 
          : 'border-gray-200 bg-white hover:border-primary-300 hover:shadow-sm'
      }`}
    >
      {/* 头部：复选框 + 标题 */}
      <div className="flex items-start gap-3">
        <input
          type="checkbox"
          checked={isSelected}
          onChange={() => onSelect(job)}
          className="mt-1 w-5 h-5 text-primary-600 border-gray-300 rounded focus:ring-primary-500"
          onClick={(e) => e.stopPropagation()}
        />
        
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-gray-900 truncate">{job.title}</h3>
          <div className="flex items-center gap-1 text-sm text-gray-600 mt-1">
            <Building2 className="w-4 h-4" />
            <span>{job.company}</span>
          </div>
        </div>
      </div>

      {/* 基本信息 */}
      <div className="mt-3 space-y-2">
        <div className="flex items-center gap-4 text-sm text-gray-600">
          <div className="flex items-center gap-1">
            <MapPin className="w-4 h-4" />
            <span className="truncate">{job.location}</span>
          </div>
          <div className="flex items-center gap-1">
            <DollarSign className="w-4 h-4" />
            <span>{job.salary}</span>
          </div>
        </div>
        
        <div className="flex items-center gap-1 text-sm text-gray-500">
          <Calendar className="w-4 h-4" />
          <span>截止: {job.deadline}</span>
        </div>
      </div>

      {/* 展开/收起按钮 */}
      <button
        onClick={(e) => {
          e.stopPropagation();
          setIsExpanded(!isExpanded);
        }}
        className="mt-3 flex items-center gap-1 text-sm text-primary-600 hover:text-primary-700"
      >
        {isExpanded ? (
          <>
            <ChevronUp className="w-4 h-4" />
            <span>收起详情</span>
          </>
        ) : (
          <>
            <ChevronDown className="w-4 h-4" />
            <span>查看详情</span>
          </>
        )}
      </button>

      {/* 展开详情 */}
      {isExpanded && (
        <div className="mt-4 pt-4 border-t border-gray-200 space-y-3 animate-fade-in">
          {job.requirement && (
            <div>
              <h4 className="font-medium text-gray-900 mb-1">任职要求</h4>
              <p className="text-sm text-gray-600 whitespace-pre-wrap">{job.requirement}</p>
            </div>
          )}
          
          {job.description && (
            <div>
              <h4 className="font-medium text-gray-900 mb-1">职位描述</h4>
              <p className="text-sm text-gray-600 whitespace-pre-wrap">{job.description}</p>
            </div>
          )}
          
          <a
            href={job.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-sm text-primary-600 hover:text-primary-700"
            onClick={(e) => e.stopPropagation()}
          >
            <ExternalLink className="w-4 h-4" />
            <span>查看原始链接</span>
          </a>
        </div>
      )}
    </div>
  );
};
