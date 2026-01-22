from langchain_community.chat_models import ChatOllama
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory

# 保持你原有的工具函数导入
from knowledge_base import retrieve_knowledge
from intent_emotion import extract_intent, detect_emotion
from db_operations import query_order
from config import TRANSFER_HUMAN_CONDITIONS, CLARIFY_THRESHOLD, CONTEXT_WINDOW
from logger_config import get_logger
from metrics import metrics
from ab_test import ABTestManager

logger = get_logger(__name__)

class AfterSalesChatBot:
    def __init__(self, *, llm=None, history=None, retriever=None, order_query_fn=None, response_generator=None, ab_manager: ABTestManager = None):
        """构造函数支持依赖注入以便单元测试与 mock：
        - `llm`: 可选的 LLM 实例（保留兼容性，但不强依赖）
        - `history`: 可注入会话历史对象
        - `retriever`: 用于知识检索的函数，签名：fn(query)->(text, score)
        - `order_query_fn`: 查询订单的函数，签名：fn(order_id)->dict
        - `response_generator`: 可直接注入一个 callable 用于生成回复（替代 chain.invoke），签名：fn(context_dict)->str
        - `ab_manager`: A/B 测试管理器，用于选择不同的 prompt 变体
        """
        # 可注入的组件（保持默认行为以兼容现有部署）
        self.llm = llm or ChatOllama(model="qwen2:0.5b")
        self.history = history or ChatMessageHistory()
        self.negative_count = 0

        self.retriever = retriever or retrieve_knowledge
        self.order_query_fn = order_query_fn or query_order
        self.response_generator = response_generator
        # A/B 管理器（若提供，将用于选择提示模板）
        self.ab_manager = ab_manager

        # 仍然保留提示模板和 chain 以便默认运行
        # 如果注入了 ab_manager，则按选择的变体加载 system prompt
        if self.ab_manager:
            variant = self.ab_manager.choose()
            # 记录所选变体，主程序可读取
            self.selected_variant = variant
            system_prompt = ABTestManager.load_variant_content(variant)
        else:
            system_prompt = """你是专业的电商售后客服，严格按知识库回答，语气亲切简洁。
            参考知识库：{knowledge}
            回答规则：
            1. 退货政策分品类说明，退款时间明确到工作日；
            2. 用户问订单状态，直接说商品名+当前状态；
            3. 用户反馈商品破损且有订单号，告知补发/退款流程；无订单号则引导提供；
            4. 知识库无答案时，回复"抱歉，暂无法解答"；
            5. 绝对不要编造信息。"""

        self.prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{query}"),
        ])

        # 默认 chain（仍然可用），但在测试时可用 response_generator 覆盖
        self.chain = self.prompt | self.llm | StrOutputParser()

    def generate_response(self, query):
        """生成回复：整合意图/情绪/知识库/LCEL链（支持注入用于测试）"""

        # --- A. 预处理：情绪与意图 ---
        metrics.incr_query()
        if detect_emotion(query):
            self.negative_count += 1
            if self.negative_count >= TRANSFER_HUMAN_CONDITIONS["negative_emotion_count"]:
                metrics.incr_transfer()
                return self.transfer_human()

        intent, slots = extract_intent(query)
        metrics.incr_intent(intent)
        order_id = slots.get("order_id")

        if intent == "transfer_human":
            return self.transfer_human()

        if intent == "ask_order_status":
            if not order_id:
                return "麻烦提供一下你的订单号，我帮你查询状态~"
            order_info = self.order_query_fn(order_id)
            logger.info('Order lookup for %s result=%s', order_id, bool(order_info))
            return f"订单【{order_id}】{order_info['product_name']}，状态：{order_info['status']}" if order_info else "未查询到该订单号~"

        # --- B. 知识检索 ---
        knowledge, similarity_score = self.retriever(query)
        no_answer_th = TRANSFER_HUMAN_CONDITIONS.get("no_answer_threshold", 0.5)
        # 相似度很低 -> 转人工
        if similarity_score < no_answer_th:
            metrics.incr_transfer()
            return self.transfer_human()
        # 相似度中等 -> 向用户澄清（而不是立刻转人工）
        if similarity_score < CLARIFY_THRESHOLD:
            snippet = (knowledge.splitlines()[0][:200] + '...') if knowledge else ''
            logger.info('Asking clarify for query=%s score=%.3f', query, similarity_score)
            return f"我找到一些可能相关的信息：\n{snippet}\n请问你是指这个情况吗？能否再简单描述一下商品或问题？"

        # --- C. 执行 LCEL 链 或 注入的 response_generator ---
        if self.response_generator:
            response = self.response_generator({
                "query": query,
                "knowledge": knowledge,
                "chat_history": getattr(self.history, 'messages', [])
            })
        else:
            response = self.chain.invoke({
                "query": query,
                "knowledge": knowledge,
                "chat_history": self.history.messages
            })

        # 更新记忆
        self.history.add_user_message(query)
        self.history.add_ai_message(response)
        # 保持有限的上下文窗口，避免记忆膨胀
        try:
            msgs = getattr(self.history, 'messages', None)
            if msgs and isinstance(msgs, list) and len(msgs) > CONTEXT_WINDOW * 2:
                # 保留最近的 N 轮对话（user+ai 视为 2 条）
                self.history.messages = msgs[-CONTEXT_WINDOW * 2:]
        except Exception:
            pass

        # 若成功提供答案，重置负面计数，避免误触发转人工
        self.negative_count = 0
        logger.info('Responded to query (intent=%s) score=%.3f', intent, similarity_score)

        return response

    def transfer_human(self):
        return "已为你转接人工客服，请稍候..."

    def clear_memory(self):
        self.history.clear()
        self.negative_count = 0