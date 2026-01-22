from chat_manager import AfterSalesChatBot


class DummyHistory:
    def __init__(self):
        self.messages = []

    def add_user_message(self, msg):
        self.messages.append({'role': 'user', 'content': msg})

    def add_ai_message(self, msg):
        self.messages.append({'role': 'ai', 'content': msg})

    def clear(self):
        self.messages = []


def test_order_status_injection():
    def fake_order_query(oid):
        return {'product_name': '测试商品', 'status': '已发货'}

    bot = AfterSalesChatBot(order_query_fn=fake_order_query, history=DummyHistory())
    resp = bot.generate_response('请帮我查订单 订单号:12345')
    assert '已发货' in resp


def test_kb_and_response_generator_injection():
    def fake_retriever(q):
        return ("这是退货政策的片段", 0.8)

    def fake_generator(context):
        return "基于知识库的回答：" + context['knowledge']

    bot = AfterSalesChatBot(retriever=fake_retriever, response_generator=fake_generator, history=DummyHistory())
    resp = bot.generate_response('退货政策是什么')
    assert resp.startswith('基于知识库的回答：')
