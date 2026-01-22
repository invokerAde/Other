# 知识库路径
KNOWLEDGE_BASE_PATH = "./knowledge_base"
# 向量库存储路径
VECTOR_DB_PATH = "./vector_db/faiss_index"
# 情感负面关键词
NEGATIVE_WORDS = ["气死了", "太差了", "垃圾", "无语", "投诉", "不解决"]
# 人工转接触发条件
TRANSFER_HUMAN_CONDITIONS = {
    "negative_emotion_count": 2,  # 负面情绪次数阈值
    "no_answer_threshold": 0.5    # 知识库匹配度阈值
}
# 当相似度处于该阈值与 no_answer_threshold 之间时，触发澄清问句而非直接转人工
CLARIFY_THRESHOLD = 0.65
# 对话历史保留窗口（条数）
CONTEXT_WINDOW = 8
# 知识库缓存大小（条）
KB_CACHE_SIZE = 128
# 支持的意图列表
SUPPORTED_INTENTS = [
    "ask_return_policy", "ask_refund_time", "report_damage",
    "ask_order_status", "ask_invoice", "transfer_human", "greet", "goodbye"
]