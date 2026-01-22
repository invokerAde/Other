import logging
import os

LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

def get_logger(name: str = 'after_sales'):
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter('%(asctime)s %(levelname)s %(name)s: %(message)s')

    # 控制台：仅显示 WARNING 及以上（不显示 INFO/DEBUG）
    sh = logging.StreamHandler()
    sh.setLevel(logging.WARNING)
    sh.setFormatter(fmt)
    logger.addHandler(sh)

    # 文件：保留 INFO 级别的详细日志
    fh = logging.FileHandler(os.path.join(LOG_DIR, 'after_sales.log'), encoding='utf-8')
    fh.setLevel(logging.INFO)
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    return logger


# 关闭 jieba 的分词调试输出
try:
    import jieba
    jieba.setLogLevel(logging.WARNING)
except Exception:
    pass
