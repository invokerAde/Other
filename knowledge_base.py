import os
import re
import time
from collections import OrderedDict
from langchain_community.document_loaders import TextLoader, DirectoryLoader
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from config import KNOWLEDGE_BASE_PATH, VECTOR_DB_PATH
from logger_config import get_logger
from metrics import metrics

logger = get_logger(__name__)

# 初始化嵌入模型（本地轻量，无需API）
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# 简单的内存缓存（LRU）以加速短期重复查询
_KB_CACHE = OrderedDict()
_KB_CACHE_SIZE = 128


def build_knowledge_base():
    """构建本地知识库向量库：加载文档→分块→向量化"""
    # 加载 knowledge_base 下所有txt文件
    if not os.path.exists(KNOWLEDGE_BASE_PATH):
        os.makedirs(KNOWLEDGE_BASE_PATH)
    loader = DirectoryLoader(
        'knowledge_base',
        glob="*.txt",
        loader_cls=lambda path: TextLoader(path, encoding="utf-8")
    )
    documents = loader.load()
    # 文本分块（避免超长文本）
    text_splitter = CharacterTextSplitter(chunk_size=300, chunk_overlap=50)
    docs = text_splitter.split_documents(documents)
    # 构建并保存向量库
    db = FAISS.from_documents(docs, embeddings)
    db.save_local(VECTOR_DB_PATH)
    return db


def get_knowledge_base():
    """获取已构建的向量库，不存在则自动构建"""
    if not os.path.exists(VECTOR_DB_PATH):
        return build_knowledge_base()
    return FAISS.load_local(VECTOR_DB_PATH, embeddings, allow_dangerous_deserialization=True)


def _cache_put(key, value):
    if key in _KB_CACHE:
        _KB_CACHE.move_to_end(key)
    _KB_CACHE[key] = (time.time(), value)
    if len(_KB_CACHE) > _KB_CACHE_SIZE:
        _KB_CACHE.popitem(last=False)


def _cache_get(key):
    v = _KB_CACHE.get(key)
    if not v:
        return None
    # move to end
    _KB_CACHE.move_to_end(key)
    return v[1]


def retrieve_knowledge(query, top_k=3):
    """检索知识库，返回匹配文本+相似度分数。增强点：
    - 内存缓存短期热点查询
    - 基于关键字重排序（简单加权）
    """
    qnorm = query.strip().lower()
    cached = _cache_get(qnorm)
    if cached:
        logger.info('KB cache hit for query: %s', qnorm)
        metrics.incr_kb_query()
        return cached

    db = get_knowledge_base()
    similar_docs = db.similarity_search_with_score(query, k=top_k)

    # 如果没有结果，返回空
    if not similar_docs:
        logger.info('KB returned no results for query: %s', qnorm)
        _cache_put(qnorm, ("", 0.0))
        metrics.incr_kb_query()
        return "", 0.0

    # 基于关键字的简单重排序：若 query 中关键字出现在文档中，适度提升该条权重
    results = []
    q_tokens = set(re.findall(r"\w+|[\u4e00-\u9fff]+", qnorm))
    for doc, score in similar_docs:
        content = doc.page_content
        # 计算关键字命中数
        hit = sum(1 for t in q_tokens if t and t in content.lower())
        # 经验性提升，避免过大改动
        boosted = score + 0.1 * hit
        results.append((content, boosted))

    # 按得分降序排列（保留 top_k）
    results.sort(key=lambda x: x[1], reverse=True)
    top_contents = results[:top_k]
    knowledge_text = "\n".join([c for c, s in top_contents])
    max_score = top_contents[0][1]

    _cache_put(qnorm, (knowledge_text, max_score))
    metrics.incr_kb_query()
    # 若最高分超过 0.7（经验阈值），记为 KB 命中
    if max_score >= 0.7:
        metrics.incr_kb_hit()
    logger.info('KB query=%s top_score=%.4f hits=%d', qnorm, max_score, sum(1 for _, s in top_contents if s >= 0.7))
    return knowledge_text, max_score