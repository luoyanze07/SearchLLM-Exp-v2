"""
Streamlit frontend for SearchLLM-Exp.
"""
import os
import re
import html
import uuid
import httpx
import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path

# 模板目录路径
TEMPLATE_DIR = Path(__file__).parent / "templates"

# 后端 API 地址（支持从环境变量读取，用于 Docker 容器化部署）
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
API_URL = f"{BACKEND_URL}/search"

# 思考标签正则表达式（用于匹配  标签）
THINK_PATTERN = r'<think>(.*?)</think>(.*)'


def load_template(template_name: str) -> str:
    """
    加载模板文件内容。
    
    Args:
        template_name: 模板文件名
        
    Returns:
        模板文件内容字符串
        
    Raises:
        FileNotFoundError: 模板文件不存在
        Exception: 读取文件时发生错误
    """
    template_path = TEMPLATE_DIR / template_name
    if not template_path.exists():
        raise FileNotFoundError(f"模板文件不存在: {template_path}")
    with open(template_path, "r", encoding="utf-8") as f:
        return f.read()


def is_error_message(content: str) -> bool:
    """
    判断消息内容是否为错误消息。
    
    Args:
        content: 消息内容
        
    Returns:
        如果是错误消息返回 True，否则返回 False
    """
    return content.startswith(("请求失败:", "网络错误:", "发生错误:"))


def extract_answer_content(content: str) -> str:
    """
    从消息内容中提取回答正文（去除  标签）。
    始终使用实时提取，确保正确性。
    
    Args:
        content: 消息内容
        
    Returns:
        去除  标签后的回答正文
    """
    match = re.search(THINK_PATTERN, content, re.DOTALL)
    if match:
        return match.group(2).strip()
    return content


def link_references(answer: str, sources: list) -> str:
    """
    将答案中的引用序号 [1], [2] 等转换为可点击的超链接。
    
    Args:
        answer: 包含引用标记的答案文本
        sources: 来源列表，每个元素是包含 title 和 url 的字典
        
    Returns:
        转换后的 HTML 文本
    """
    if not sources:
        return answer
    
    def repl(match):
        num = int(match.group(1))
        if 1 <= num <= len(sources):
            url = sources[num - 1].get("url", "")
            return f'<a href="{url}" target="_blank">[{num}]</a>'
        return match.group(0)
    
    return re.sub(r'\[(\d+)\]', repl, answer)


def markdown_to_plain_text(markdown_text: str) -> str:
    """
    将 Markdown 文本转换为纯文本。
    
    Args:
        markdown_text: Markdown 格式的文本
        
    Returns:
        去除 Markdown 标记后的纯文本
    """
    text = markdown_text
    
    # 移除代码块（```...```）
    text = re.sub(r'```[\s\S]*?```', lambda m: m.group(0).replace('```', '').strip(), text)
    
    # 移除行内代码（`code`）
    text = re.sub(r'`([^`]+)`', r'\1', text)
    
    # 移除标题标记（# ## ### 等）
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    
    # 移除粗体和斜体标记（**text** 或 *text* 或 _text_）
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    text = re.sub(r'__([^_]+)__', r'\1', text)
    text = re.sub(r'_([^_]+)_', r'\1', text)
    
    # 移除链接，保留链接文字 [text](url) -> text
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    
    # 移除图片 ![alt](url) -> alt
    text = re.sub(r'!\[([^\]]*)]\([^)]+\)', r'\1', text)
    
    # 移除引用标记（>）
    text = re.sub(r'^>\s+', '', text, flags=re.MULTILINE)
    
    # 移除列表标记（- * + 或 1.）
    text = re.sub(r'^[\-\*\+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\d+\.\s+', '', text, flags=re.MULTILINE)
    
    # 移除水平线（--- 或 ***）
    text = re.sub(r'^[\-\*]{3,}$', '', text, flags=re.MULTILINE)
    
    # 移除 HTML 标签
    text = re.sub(r'<[^>]+>', '', text)
    
    # 解码 HTML 实体
    text = html.unescape(text)
    
    # 清理多余空行（保留段落结构）
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()


def escape_js_string(s: str) -> str:
    """
    转义 JavaScript 字符串中的特殊字符。
    
    Args:
        s: 原始字符串
        
    Returns:
        转义后的字符串
    """
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r')


def get_copy_buttons_html(answer_content: str, plain_text: str, msg_id: str) -> str:
    """
    生成复制按钮的 HTML/JavaScript 代码。
    
    Args:
        answer_content: Markdown 格式的回答内容
        plain_text: 纯文本格式的回答内容
        msg_id: 消息唯一标识符
        
    Returns:
        HTML 字符串，包含复制按钮和 JavaScript 代码
    """
    try:
        md_escaped = escape_js_string(answer_content)
        plain_escaped = escape_js_string(plain_text)
        
        # 加载模板并替换占位符
        template = load_template("copy_buttons.html")
        html_code = template.format(
            msg_id=msg_id,
            plain_escaped=plain_escaped,
            md_escaped=md_escaped
        )
        return html_code
    except Exception as e:
        st.error(f"加载复制按钮模板失败: {e}")
        return ""


def display_assistant_message(content: str, sources: list = None, show_copy_buttons: bool = True):
    """
    显示助手消息，处理  标签。
    
    Args:
        content: 助手消息内容
        sources: 来源列表，用于将引用序号转换为超链接
        show_copy_buttons: 是否显示复制按钮
    """
    # 匹配  标签和剩余部分（使用 re.DOTALL 支持多行）
    match = re.search(THINK_PATTERN, content, re.DOTALL)
    
    # 生成唯一消息 ID
    msg_id = str(uuid.uuid4())[:8]
    
    if match:
        think_content = match.group(1).strip()
        answer_content = match.group(2).strip()
        
        # 用可折叠区域显示思考过程
        with st.expander("思考过程"):
            # 使用浅色字体（灰色）
            st.markdown(f'<div style="color:gray">{think_content}</div>', unsafe_allow_html=True)
        
        # 将引用序号转换为超链接
        linked_answer = link_references(answer_content, sources)
        
        # 用正常颜色渲染回答正文（支持 HTML）
        st.markdown(linked_answer, unsafe_allow_html=True)
        
        # 添加复制按钮（仅在非错误消息时显示）
        if show_copy_buttons:
            plain_text = markdown_to_plain_text(answer_content)
            copy_buttons = get_copy_buttons_html(answer_content, plain_text, msg_id)
            if copy_buttons:
                components.html(copy_buttons, height=60)
    else:
        # 没有思考标签，直接渲染整个内容
        # 将引用序号转换为超链接
        linked_content = link_references(content, sources)
        
        st.markdown(linked_content, unsafe_allow_html=True)
        
        # 添加复制按钮（整个内容作为回答，仅在非错误消息时显示）
        if show_copy_buttons:
            plain_text = markdown_to_plain_text(content)
            copy_buttons = get_copy_buttons_html(content, plain_text, msg_id)
            if copy_buttons:
                components.html(copy_buttons, height=60)


def display_sources(sources: list):
    """
    显示来源链接列表。
    
    Args:
        sources: 来源列表，每个元素是包含 title 和 url 的字典
    """
    if not sources:
        return
    
    with st.expander("来源链接"):
        for i, src in enumerate(sources, start=1):
            title = src.get("title", "无标题")
            url = src.get("url", "")
            if url:
                st.markdown(f"{i}. [{title}]({url})")
            else:
                st.markdown(f"{i}. {title}")


def main():
    """主函数：运行 Streamlit 应用."""
    st.set_page_config(
        page_title="SearchLLM-Exp",
        page_icon="🔍",
        layout="wide"
    )

    st.title("🔍 SearchLLM-Exp")
    st.caption("实验性 LLM 智能搜索工具")

    # 初始化消息列表
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # 侧边栏配置
    with st.sidebar:
        st.header("配置")
        
        fetch_count = st.number_input(
            "抓取结果数",
            min_value=1,
            max_value=20,
            value=10,
            help="从 Bing 抓取的搜索结果数量",
            key="fetch_count"
        )
        
        rerank_top_k = st.number_input(
            "重排序后保留数",
            min_value=1,
            max_value=10,
            value=5,
            help="语义重排序后保留的结果数量",
            key="rerank_top_k"
        )
        
        st.divider()
        
        openai_base_url = st.text_input(
            "OpenAI Base URL",
            value="http://localhost:11434/v1",
            help="OpenAI 兼容 API 的基础 URL（如 Ollama）",
            key="openai_base_url"
        )
        
        openai_api_key = st.text_input(
            "OpenAI API Key",
            type="password",
            value="",
            help="API 密钥，本地部署可留空",
            key="openai_api_key"
        )
        
        model_name = st.text_input(
            "模型名称",
            value="deepseek-r1:latest",
            help="输入要使用的模型名称。如果使用本地 Ollama 模型，请确保 Ollama 服务已运行且模型已下载。",
            key="model_name"
        )
        
        temperature = st.slider(
            "温度",
            min_value=0.0,
            max_value=2.0,
            value=0.7,
            step=0.1,
            help="生成温度，越高越随机",
            key="temperature"
        )
        
        max_tokens = st.number_input(
            "最大生成令牌数",
            min_value=1,
            max_value=4096,
            value=2048,
            step=1,
            help="生成答案的最大令牌数量（根据模型限制调整）",
            key="max_tokens"
        )
        
        st.divider()
        
        # 清空对话按钮
        if st.button("清空对话", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    # 显示对话历史
    for idx, message in enumerate(st.session_state.messages):
        with st.chat_message(message["role"]):
            if message["role"] == "user":
                # 显示用户消息内容
                st.write(message["content"])
            else:
                # 助手消息
                sources = message.get("sources", [])
                is_error = is_error_message(message["content"])
                
                # 显示消息内容（不显示复制按钮，稍后单独显示）
                display_assistant_message(message["content"], sources, show_copy_buttons=False)
                
                # 显示复制按钮（如果非错误消息）
                if not is_error:
                    # 实时提取 answer_content，确保正确性（不依赖存储的字段）
                    answer_content = extract_answer_content(message["content"])
                    plain_text = markdown_to_plain_text(answer_content)
                    msg_id = str(uuid.uuid4())[:8]
                    copy_html = get_copy_buttons_html(answer_content, plain_text, msg_id)
                    if copy_html:
                        components.html(copy_html, height=60)
                
                # 显示来源链接
                display_sources(sources)

    # 用户输入
    if prompt := st.chat_input("输入您的问题..."):
        # 验证模型名称
        if not st.session_state.model_name.strip():
            st.error("请输入模型名称！")
            return

        # 显示用户消息
        with st.chat_message("user"):
            st.write(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        # 发送请求到后端
        with st.chat_message("assistant"):
            with st.spinner("正在搜索..."):
                try:
                    # 准备请求数据
                    request_data = {
                        "query": prompt,
                        "history": [
                            {"role": m["role"], "content": m["content"]}
                            for m in st.session_state.messages[:-1]  # 不包括刚添加的用户消息
                        ],
                        "fetch_count": st.session_state.fetch_count,
                        "rerank_top_k": st.session_state.rerank_top_k,
                        "openai_base_url": st.session_state.openai_base_url,
                        "openai_api_key": st.session_state.openai_api_key if st.session_state.openai_api_key else None,
                        "model_name": st.session_state.model_name,
                        "temperature": st.session_state.temperature,
                        "max_tokens": st.session_state.max_tokens
                    }

                    # 发送 POST 请求
                    with httpx.Client(timeout=120.0) as client:
                        response = client.post(API_URL, json=request_data)
                        response.raise_for_status()
                        result = response.json()

                    answer = result.get("answer", "未能获取答案")
                    sources = result.get("sources", [])

                    # 显示答案
                    display_assistant_message(answer, sources)
                    display_sources(sources)

                    # 保存助手消息（不再存储 answer_content，使用实时提取）
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources
                    })

                except httpx.HTTPStatusError as e:
                    error_msg = f"请求失败: {e.response.status_code}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg,
                        "sources": []
                    })
                except httpx.RequestError as e:
                    error_msg = f"网络错误: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg,
                        "sources": []
                    })
                except Exception as e:
                    error_msg = f"发生错误: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg,
                        "sources": []
                    })


if __name__ == "__main__":
    main()
