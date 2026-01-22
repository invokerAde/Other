from knowledge_base import retrieve_knowledge


def test_retrieve_knowledge_returns_tuple():
    text, score = retrieve_knowledge('退货政策')
    assert isinstance(text, str)
    assert isinstance(score, float)


def test_retrieve_knowledge_cache():
    q = '物流查询'
    a1 = retrieve_knowledge(q)
    a2 = retrieve_knowledge(q)
    assert a1 == a2
