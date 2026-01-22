import re
import difflib
import unicodedata
from config import SUPPORTED_INTENTS, NEGATIVE_WORDS

try:
    import jieba
except Exception:
    jieba = None


def str_q2b(ustring: str) -> str:
    """全角转半角（中文输入的常见归一化）"""
    return ''.join([chr(ord(c) - 0xFEE0) if '！' <= c <= '～' else c for c in ustring])


def normalize_text(text: str) -> str:
    text = text.strip()
    text = str_q2b(text)
    # 规范化 unicode（拆合字等）
    text = unicodedata.normalize('NFKC', text)
    return text


def tokenize(text: str):
    if jieba:
        return [t for t in jieba.lcut(text) if t.strip()]
    # fallback: simple character/word split (适用于英文/简单中文场景)
    return re.findall(r"\w+|[\u4e00-\u9fff]+", text)


# 同义词/意图扩展（可按需扩充）
SYNONYMS = {
    "查订单": ["订单状态", "看订单", "查询订单"],
    "退货": ["申请退货", "我要退货"],
    "退款": ["退款到账", "退款时间"],
}


# 关键字到意图的映射，用于模糊匹配回退
KEYWORD_INTENT_MAP = {
    "订单状态": "ask_order_status",
    "查订单": "ask_order_status",
    "订单进度": "ask_order_status",
    "退货": "ask_return_policy",
    "退款政策": "ask_return_policy",
    "退款到账": "ask_refund_time",
    "退款时间": "ask_refund_time",
    "破损": "report_damage",
    "坏了": "report_damage",
    "有瑕疵": "report_damage",
    "发票": "ask_invoice",
    "人工": "transfer_human",
    "转人工": "transfer_human",
    "你好": "greet",
    "您好": "greet",
    "再见": "goodbye",
}


def extract_intent(query):
    """提高鲁棒性的规则+关键词意图识别，提取订单号等槽位"""
    raw = normalize_text(query)
    lowered = raw.lower()
    tokens = tokenize(lowered)

    intent = "unknown"
    slots = {}

    # 关键词集合（覆盖中文短语与同义词）
    if any(tok in lowered for tok in ["订单状态", "查订单", "订单进度"]) or any(s in lowered for s in SYNONYMS.get("查订单", [])):
        intent = "ask_order_status"
    elif any(tok in lowered for tok in ["退货", "退款政策"]) or any(s in lowered for s in SYNONYMS.get("退货", [])):
        intent = "ask_return_policy"
    elif any(tok in lowered for tok in ["退款到账", "退款时间"]) or any(s in lowered for s in SYNONYMS.get("退款", [])):
        intent = "ask_refund_time"
    elif any(tok in lowered for tok in ["破损", "坏了", "有瑕疵", "损坏"]):
        intent = "report_damage"
    elif "发票" in lowered:
        intent = "ask_invoice"
    elif "人工" in lowered or "转人工" in lowered:
        intent = "transfer_human"
    elif any(tok in lowered for tok in ["你好", "您好", "嗨"]):
        intent = "greet"
    elif any(tok in lowered for tok in ["再见", "拜拜", "88"]):
        intent = "goodbye"

    # 若仍未识别意图，尝试基于模糊匹配关键词回退
    if intent == "unknown":
        # 将可匹配关键字平铺（包括同义词）
        flat_keywords = set(KEYWORD_INTENT_MAP.keys())
        for syn_list in SYNONYMS.values():
            flat_keywords.update(syn_list)

        for tok in tokens:
            # 使用 difflib 做模糊匹配，cutoff 可调
            matches = difflib.get_close_matches(tok, list(flat_keywords), n=1, cutoff=0.78)
            if matches:
                matched = matches[0]
                # 首先查 KEYWORD_INTENT_MAP
                if matched in KEYWORD_INTENT_MAP:
                    intent = KEYWORD_INTENT_MAP[matched]
                else:
                    # 若在同义词表中，映射到对应意图（简单处理）
                    if matched in SYNONYMS.get("查订单", []):
                        intent = "ask_order_status"
                    elif matched in SYNONYMS.get("退货", []):
                        intent = "ask_return_policy"
                    elif matched in SYNONYMS.get("退款", []):
                        intent = "ask_refund_time"
                break

    # 提取订单号槽位，支持多种常见格式（数字、字母+数字）
    order_match = re.search(r"订单号[:：\s]*([A-Za-z0-9\-]{5,})|订单[:：\s]*([A-Za-z0-9\-]{5,})|(ORD\d{4,})|(\d{6,})", raw)
    if order_match:
        slots["order_id"] = next((g for g in order_match.groups() if g), None)

    return intent, slots


def detect_emotion(query):
    """基于词表的简单情绪检测，支持规范化与分词后匹配"""
    text = normalize_text(query).lower()
    tokens = tokenize(text)
    # 首先匹配精确词表
    if any(neg in text for neg in NEGATIVE_WORDS):
        return True
    # 再匹配分词级别的负面词
    return any(tok in NEGATIVE_WORDS for tok in tokens)