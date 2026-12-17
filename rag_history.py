"""对话记忆窗口（BUG-13）。

只取最近 memory_size 个完整问答对（user 后紧跟 assistant）：末尾尚未回答的
当前问题、生成失败后残留的孤立 user 消息都不会进入历史。
从消息列表末尾向前扫描，凑够 memory_size 对即停止，开销与总对话长度无关。

纯 Python 实现，不依赖 Streamlit / ChromaDB / Ollama，便于离线单元测试。
"""

from __future__ import annotations

from typing import Dict, List

__all__ = ["get_chat_history"]


def get_chat_history(messages: List[Dict[str, str]], memory_size: int) -> str:
    """Format the most recent complete Q&A pairs into a string.

    A pair is a user message immediately followed by an assistant message.
    Unanswered user messages (the pending question, or one whose generation
    failed) are skipped. Scanning goes from the newest message backwards and
    stops once ``memory_size`` pairs are found.

    Args:
        messages (List[Dict[str, str]]): The list of chat messages.
        memory_size (int): The number of recent question-answer pairs to include.

    Returns:
        str: The last ``memory_size`` pairs in chronological order ("" if none).
    """
    pairs = []
    reply = None
    for i in range(len(messages) - 1, -1, -1):
        if len(pairs) >= memory_size:
            break
        msg = messages[i]
        if msg["role"] == "assistant":
            reply = msg
        elif msg["role"] == "user":
            if reply is not None:
                pairs.append((msg, reply))
            reply = None

    formatted_history = []
    for user_msg, ai_msg in reversed(pairs):
        formatted_history.append(f"Human: {user_msg['content']}")
        formatted_history.append(f"AI: {ai_msg['content']}")
    return "\n".join(formatted_history)
