import random
from logger_config import get_logger
from metrics import metrics

logger = get_logger(__name__)


class ABTestManager:
    """简单的 A/B 测试管理器：
    - 初始化时传入变体列表（每项为 (name, filepath, weight)）
    - `choose()` 按权重随机选择一个变体并记录到 metrics
    - `load_variant_content()` 返回所选变体的文本内容
    """
    def __init__(self, variants=None):
        # variants: list of dict {name, path, weight}
        self.variants = variants or []
        self.total_weight = sum(v.get('weight', 1) for v in self.variants) if self.variants else 0

    def choose(self):
        if not self.variants:
            return None
        if self.total_weight <= 0:
            return random.choice(self.variants)
        r = random.uniform(0, self.total_weight)
        upto = 0
        for v in self.variants:
            w = v.get('weight', 1)
            if upto + w >= r:
                metrics.incr_ab_variant(v['name'])
                logger.info('A/B choose variant=%s', v['name'])
                return v
            upto += w
        chosen = self.variants[-1]
        metrics.incr_ab_variant(chosen['name'])
        logger.info('A/B choose fallback variant=%s', chosen['name'])
        return chosen

    @staticmethod
    def load_variant_content(variant):
        path = variant.get('path')
        if not path:
            return ''
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception:
            logger.exception('Failed to load variant file: %s', path)
            return ''
