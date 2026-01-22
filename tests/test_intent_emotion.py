import pytest
from intent_emotion import extract_intent, detect_emotion


def test_extract_intent_order():
    intent, slots = extract_intent('请问我的订单号123456的订单状态')
    assert intent == 'ask_order_status'
    assert 'order_id' in slots


def test_extract_intent_greet():
    intent, slots = extract_intent('你好，想咨询发票')
    assert intent in ('greet', 'ask_invoice') or intent == 'greet'


def test_detect_emotion_negative():
    assert detect_emotion('你们太差了，我要投诉') is True
