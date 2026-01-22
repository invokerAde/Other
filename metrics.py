from threading import Lock


class Metrics:
    def __init__(self):
        self._lock = Lock()
        self.intent_counts = {}
        self.total_queries = 0
        self.kb_queries = 0
        self.kb_hits = 0
        self.transfers = 0
        self.ab_variants = {}

    def incr_intent(self, intent_name: str):
        with self._lock:
            self.intent_counts[intent_name] = self.intent_counts.get(intent_name, 0) + 1

    def incr_query(self):
        with self._lock:
            self.total_queries += 1

    def incr_kb_query(self):
        with self._lock:
            self.kb_queries += 1

    def incr_kb_hit(self):
        with self._lock:
            self.kb_hits += 1

    def incr_transfer(self):
        with self._lock:
            self.transfers += 1

    def incr_ab_variant(self, name: str):
        with self._lock:
            self.ab_variants[name] = self.ab_variants.get(name, 0) + 1

    def snapshot(self):
        with self._lock:
            return {
                'total_queries': self.total_queries,
                'kb_queries': self.kb_queries,
                'kb_hits': self.kb_hits,
                'transfers': self.transfers,
                'intent_counts': dict(self.intent_counts),
                'ab_variants': dict(self.ab_variants)
            }


# 单例实例，模块级可直接导入使用
metrics = Metrics()
