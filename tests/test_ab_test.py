from ab_test import ABTestManager


def test_ab_choose_and_load(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text('PROMPT A', encoding='utf-8')
    b.write_text('PROMPT B', encoding='utf-8')

    variants = [
        {'name': 'A', 'path': str(a), 'weight': 1},
        {'name': 'B', 'path': str(b), 'weight': 1},
    ]
    m = ABTestManager(variants=variants)
    v = m.choose()
    assert v['name'] in ('A', 'B')
    content = ABTestManager.load_variant_content(v)
    assert 'PROMPT' in content
