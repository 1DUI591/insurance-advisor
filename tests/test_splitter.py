from app.rag.splitter import extract_metadata, split_document

SAMPLE = """产品名称：康宁终身寿险
条款编号：KN-LIFE-2024-001
版本号：2024版
生效日期：2024年6月1日

第一条 保险合同构成

本保险合同由保险单、保险条款、投保单及与本合同有关的其他书面文件共同构成。

第二条 保险责任

一、身故保险金：被保险人在等待期后身故，按基本保险金额给付身故保险金。

二、等待期内身故的，按已交保险费给付，本合同终止。
"""


def test_split_document_produces_parents_with_children():
    parents = split_document(SAMPLE, chunk_size=40, chunk_overlap=10)

    assert len(parents) >= 3
    headings = [parent.heading for parent in parents]
    assert any("第一条" in heading for heading in headings)
    assert any("第二条" in heading for heading in headings)
    assert all(parent.children for parent in parents)


def test_child_windows_respect_chunk_size_and_overlap():
    long_text = "甲" * 200
    parents = split_document(f"第一条 测试\n\n{long_text}", chunk_size=60, chunk_overlap=15)

    assert len(parents) == 1
    children = parents[0].children
    assert len(children) > 1
    assert all(len(child) <= 60 for child in children)
    # 子块之间存在重叠
    assert children[0][-15:] == children[1][:15]


def test_extract_metadata():
    metadata = extract_metadata(SAMPLE)

    assert metadata["product_name"] == "康宁终身寿险"
    assert metadata["clause_no"] == "KN-LIFE-2024-001"
    assert metadata["clause_version"] == "2024版"
    assert metadata["effective_date"].isoformat() == "2024-06-01"


def test_extract_metadata_missing_fields_returns_none():
    metadata = extract_metadata("第一条 保险责任\n\n这是普通条款内容，没有任何元数据信息。")

    assert metadata["product_name"] is None
    assert metadata["clause_no"] is None
    assert metadata["effective_date"] is None
