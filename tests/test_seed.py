from app.services.seed_service import build_seed_rates


def test_build_seed_rates_covers_all_insurance_types():
    rates = build_seed_rates()

    assert rates
    assert {rate.insurance_type for rate in rates} == {
        "life",
        "critical",
        "medical",
        "accident",
    }
    assert all(rate.rate_per_thousand > 0 for rate in rates)
    # 4 险种 × 2 性别 × 4 年龄段 × 2 缴费期
    assert len(rates) == 64
