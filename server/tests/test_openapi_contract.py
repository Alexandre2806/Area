from app.export_openapi import CONTRACT_PATH, contract_text


def test_saved_contract_matches_the_server():
    assert CONTRACT_PATH.read_text(encoding="utf-8") == contract_text()
