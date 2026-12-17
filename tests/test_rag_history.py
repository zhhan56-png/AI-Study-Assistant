"""rag_history 单元测试（BUG-13 回归保护），全部使用离线合成消息。

运行：
    python -m pytest tests -q
"""

from rag_history import get_chat_history


def _log(spec):
    """把 u1 a1 u2 这样的标记串转成消息列表（u=user，a=assistant，内容即标记）。"""
    roles = {"u": "user", "a": "assistant"}
    return [{"role": roles[tok[0]], "content": tok} for tok in spec.split()]


class _CountingLog:
    """只支持 len 与下标/切片的消息序列，记录被读取的元素个数。"""

    def __init__(self, items):
        self.items = items
        self.reads = 0

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        if isinstance(index, slice):
            self.reads += len(range(*index.indices(len(self.items))))
        else:
            self.reads += 1
        return self.items[index]


def test_first_turn_history_is_empty():
    assert get_chat_history(_log("u1"), 3) == ""


def test_pending_question_is_not_history():
    history = get_chat_history(_log("u1 a1 u2 a2 u3"), 2)
    assert history == "Human: u1\nAI: a1\nHuman: u2\nAI: a2"


def test_oldest_turn_kept_and_window_starts_on_user():
    history = get_chat_history(_log("u1 a1 u2 a2 u3 a3 u4"), 3)
    assert history.split("\n") == [
        "Human: u1", "AI: a1", "Human: u2", "AI: a2", "Human: u3", "AI: a3",
    ]


def test_fewer_turns_than_memory_size():
    assert get_chat_history(_log("u1 a1 u2"), 3) == "Human: u1\nAI: a1"


def test_memory_size_limits_pairs():
    assert get_chat_history(_log("u1 a1 u2 a2 u3 a3 u4"), 1) == "Human: u3\nAI: a3"


def test_valid_history_without_pending_turn_unchanged():
    assert get_chat_history(_log("u1 a1 u2 a2"), 1) == "Human: u2\nAI: a2"
    assert get_chat_history(_log("u1 a1 u2 a2"), 3) == (
        "Human: u1\nAI: a1\nHuman: u2\nAI: a2"
    )


def test_failed_generation_orphan_user_is_skipped():
    # u2 生成失败没有回复，u3 是当前问题
    assert get_chat_history(_log("u1 a1 u2 u3"), 3) == "Human: u1\nAI: a1"


def test_orphan_user_between_complete_turns_is_skipped():
    history = get_chat_history(_log("u1 a1 u2 u3 a3 u4"), 2)
    assert history == "Human: u1\nAI: a1\nHuman: u3\nAI: a3"


def test_scan_stops_after_enough_pairs():
    messages = []
    for n in range(10_000):
        messages.append({"role": "user", "content": f"u{n}"})
        messages.append({"role": "assistant", "content": f"a{n}"})
    messages.append({"role": "user", "content": "pending"})
    log = _CountingLog(messages)

    assert get_chat_history(log, 1) == "Human: u9999\nAI: a9999"
    assert log.reads <= 10
