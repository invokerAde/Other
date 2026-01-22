import argparse
from chat_manager import AfterSalesChatBot
from knowledge_base import build_knowledge_base
from db_operations import init_db
from logger_config import get_logger
from metrics import metrics
from ab_test import ABTestManager

logger = get_logger(__name__)


def main(ab_enabled: bool = True):
    # 初始化：知识库 + 数据库
    logger.info('Initializing knowledge base...')
    build_knowledge_base()
    logger.info('Initializing order database...')
    init_db()
    logger.info('Service started')
    print("【系统】电商售后客服已启动！输入'退出'结束对话~")
    print("="*50)

    # 示例：创建 A/B 管理器（按需启用）
    variants = [
        {"name": "A", "path": "prompts/prompt_A.txt", "weight": 1},
        {"name": "B", "path": "prompts/prompt_B.txt", "weight": 1},
    ]
    ab_manager = ABTestManager(variants=variants) if ab_enabled else None

    # 创建机器人实例（注入 ab_manager 以启用 A/B prompt）
    bot = AfterSalesChatBot(ab_manager=ab_manager)
    # 若构造过程中选定了变体，打印/记录
    chosen = getattr(bot, 'selected_variant', None)
    if chosen:
        logger.info('A/B variant active: %s', chosen.get('name'))
        print(f"当前使用 A/B 变体：{chosen.get('name')}")
    else:
        print("A/B 测试已禁用（使用默认 prompt）")

    # 对话循环
    try:
        while True:
            query = input("\n你：")
            if query.lower() in ["退出", "exit", "quit"]:
                print("客服：再见！有问题随时联系~")
                break
            # 生成回复
            response = bot.generate_response(query)
            print(f"客服：{response}")
    except KeyboardInterrupt:
        logger.info('Shutting down due to keyboard interrupt')
    finally:
        logger.info('Metrics snapshot: %s', metrics.snapshot())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='启动电商售后客服')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--ab', dest='ab', action='store_true', help='启用 A/B 测试')
    group.add_argument('--no-ab', dest='ab', action='store_false', help='禁用 A/B 测试')
    parser.set_defaults(ab=True)
    args = parser.parse_args()
    main(ab_enabled=args.ab)