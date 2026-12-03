from app.services.streaming_compliance import StreamingComplianceFilter


def test_holds_partial_sentence_until_complete():
    stream_filter = StreamingComplianceFilter()

    assert stream_filter.feed("等待期为 90") == ""
    assert stream_filter.feed(" 日。") == "等待期为 90 日。"


def test_sanitizes_soft_phrase_before_emit():
    stream_filter = StreamingComplianceFilter()
    output = stream_filter.feed("这是市场上最好的选择。")

    assert "最好" not in output
    assert "较好" in output


def test_hard_phrase_stops_emitting():
    stream_filter = StreamingComplianceFilter()

    assert stream_filter.feed("本产品保障稳定。") == "本产品保障稳定。"
    assert stream_filter.feed("保证收益，稳赚不赔。") == ""
    assert stream_filter.violated is True
    assert stream_filter.flush() == ""


def test_flush_emits_tail():
    stream_filter = StreamingComplianceFilter()

    assert stream_filter.feed("没有句号的内容") == ""
    assert stream_filter.flush() == "没有句号的内容"
