"""
智谱AI (GLM) LLM 服务
封装zhipuai SDK，提供统一的LLM调用接口
"""
import os
from typing import AsyncIterator, List, Dict, Any, Optional
from dataclasses import dataclass

# 尝试导入zhipuai
try:
    from zhipuai import ZhipuAI
except ImportError:
    ZhipuAI = None


@dataclass
class Message:
    """消息结构"""
    role: str  # system, user, assistant
    content: str


@dataclass
class LLMResponse:
    """LLM响应结构"""
    content: str
    usage: Optional[Dict[str, int]] = None
    model: str = ""


class GLMService:
    """
    智谱AI GLM 服务
    模型: GLM-4.7
    """
    
    DEFAULT_MODEL = "GLM-4.7"
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        初始化GLM服务
        
        Args:
            api_key: 智谱AI API密钥，默认从环境变量 GLM-APIKEY 读取
            model: 模型名称，默认 GLM-4.7
        """
        if ZhipuAI is None:
            raise ImportError("zhipuai package is not installed. Run: pip install zhipuai")
        
        self.api_key = api_key or os.getenv("GLM-APIKEY")
        if not self.api_key:
            raise ValueError("GLM API key is required. Set GLM-APIKEY environment variable.")
        
        self.model = model or self.DEFAULT_MODEL
        self.client = ZhipuAI(api_key=self.api_key)
    
    def chat(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> LLMResponse:
        """
        同步对话
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            stream: 是否流式输出
            
        Returns:
            LLMResponse
        """
        # 转换消息格式
        formatted_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=formatted_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            
            if stream:
                # 处理流式响应
                content = ""
                for chunk in response:
                    if chunk.choices and chunk.choices[0].delta:
                        content += chunk.choices[0].delta.content or ""
                return LLMResponse(content=content, model=self.model)
            else:
                # 非流式响应
                content = response.choices[0].message.content
                usage = response.usage.model_dump() if response.usage else None
                return LLMResponse(content=content, usage=usage, model=self.model)
                
        except Exception as e:
            raise Exception(f"GLM API call failed: {str(e)}")
    
    async def achat(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> LLMResponse:
        """
        异步对话
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            
        Returns:
            LLMResponse
        """
        # zhipuai SDK 不支持原生async，使用同步方法在线程池中执行
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self.chat,
            messages,
            temperature,
            max_tokens,
            False
        )
    
    async def achat_stream(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        异步流式对话
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            
        Yields:
            内容片段
        """
        formatted_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=formatted_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            )
            
            for chunk in response:
                if chunk.choices and chunk.choices[0].delta:
                    content = chunk.choices[0].delta.content
                    if content:
                        yield content
                        
        except Exception as e:
            raise Exception(f"GLM API stream failed: {str(e)}")
    
    def simple_chat(self, system_prompt: str, user_prompt: str) -> str:
        """
        简单对话（同步）
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            回复内容
        """
        messages = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=user_prompt)
        ]
        
        response = self.chat(messages)
        return response.content
    
    async def asimple_chat(self, system_prompt: str, user_prompt: str) -> str:
        """
        简单对话（异步）
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            
        Returns:
            回复内容
        """
        messages = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=user_prompt)
        ]
        
        response = await self.achat(messages)
        return response.content


# 全局GLM服务实例
glm_service: Optional[GLMService] = None


def get_glm_service() -> GLMService:
    """获取GLM服务单例"""
    global glm_service
    if glm_service is None:
        glm_service = GLMService()
    return glm_service


def create_glm_service(api_key: Optional[str] = None, model: Optional[str] = None) -> GLMService:
    """创建新的GLM服务实例"""
    return GLMService(api_key=api_key, model=model)
