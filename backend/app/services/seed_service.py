"""演示数据种子：保费费率表（仅首次启动写入）"""

from __future__ import annotations

import logging
from decimal import Decimal

from sqlalchemy import func, select

from app.models.base import async_session_factory
from app.models.document_status import InsuranceType
from app.models.premium_rate import PremiumRate
from app.models.product import Product

logger = logging.getLogger(__name__)

PRODUCT_NAMES = {
    InsuranceType.LIFE: "康宁终身寿险",
    InsuranceType.CRITICAL: "安心重疾险",
    InsuranceType.MEDICAL: "安康百万医疗险",
    InsuranceType.ACCIDENT: "无忧综合意外险",
}

# 每千元保额基准年费率（演示数据）
BASE_RATES = {
    InsuranceType.LIFE: {"male": 2.2, "female": 1.6},
    InsuranceType.CRITICAL: {"male": 6.5, "female": 5.8},
    InsuranceType.MEDICAL: {"male": 1.2, "female": 1.0},
    InsuranceType.ACCIDENT: {"male": 0.35, "female": 0.25},
}

AGE_BANDS = [(18, 30, 0.8), (31, 40, 1.0), (41, 50, 1.6), (51, 60, 2.6)]
PAYMENT_YEARS = (10, 20)

# 缴费期折算系数：10 年缴年保费更高
PAYMENT_FACTORS = {10: 1.8, 20: 1.0}


def build_seed_rates() -> list[PremiumRate]:
    rates: list[PremiumRate] = []
    for insurance_type, gender_rates in BASE_RATES.items():
        for gender, base_rate in gender_rates.items():
            for min_age, max_age, age_factor in AGE_BANDS:
                for payment_years in PAYMENT_YEARS:
                    amount = (
                        Decimal(str(base_rate))
                        * Decimal(str(age_factor))
                        * Decimal(str(PAYMENT_FACTORS[payment_years]))
                    ).quantize(Decimal("0.01"))
                    rates.append(
                        PremiumRate(
                            insurance_type=insurance_type,
                            product_name=PRODUCT_NAMES[insurance_type],
                            gender=gender,
                            min_age=min_age,
                            max_age=max_age,
                            payment_years=payment_years,
                            rate_per_thousand=amount,
                        )
                    )
    return rates


async def seed_premium_rates() -> None:
    """费率表为空时写入演示数据"""
    async with async_session_factory() as session:
        count = await session.scalar(select(func.count()).select_from(PremiumRate))
        if count:
            return
        session.add_all(build_seed_rates())
        await session.commit()
        logger.info("已写入演示保费费率数据")


HEALTH_QUESTIONS = [
    "被保险人是否曾确诊患有糖尿病、高血压、血脂异常等慢性疾病？",
    "被保险人是否曾确诊患有恶性肿瘤、心脑血管疾病或肝肾疾病？",
    "被保险人最近两年内是否因疾病住院治疗或接受手术？",
    "被保险人目前是否长期服用处方药物？",
]

PRODUCT_SEEDS: list[dict] = [
    {
        "insurance_type": InsuranceType.LIFE,
        "name": "康宁终身寿险",
        "clause_no": "KN-LIFE-2024-001",
        "clause_version": "2024版",
        "slogan": "终身守护，身故全残双保障",
        "tags": ["终身保障", "身故/全残", "等待期180日"],
        "coverage_items": [
            {"name": "身故保险金", "description": "等待期后身故，按基本保险金额给付。"},
            {"name": "全残保险金", "description": "等待期后全残，按基本保险金额给付。"},
            {"name": "终身保障", "description": "保险期间为终身，保单现金价值逐年增长。"},
            {"name": "等待期 180 日", "description": "意外伤害导致的身故/全残不受等待期限制。"},
        ],
        "health_questions": HEALTH_QUESTIONS,
        "needs_health_declaration": True,
        "description": (
            "### 产品亮点\n"
            "- **终身保障**：保险期间为终身，保障不因年龄增长而终止\n"
            "- **身故 / 全残双保障**：等待期后按基本保险金额一次性给付\n"
            "- **现金价值**：现金价值随保单年度增长，可查阅现金价值表\n\n"
            "### 投保提示\n"
            "- 等待期 180 日，因意外伤害导致的身故或全残不受等待期限制\n"
            "- 犹豫期 15 日，犹豫期内解除合同全额退还保险费\n\n"
            "> 演示数据：本产品仅用于系统演示，非真实保险产品。"
        ),
    },
    {
        "insurance_type": InsuranceType.CRITICAL,
        "name": "安心重疾险",
        "clause_no": "AX-CI-2024-002",
        "clause_version": "2024版",
        "slogan": "120 种重疾 + 40 种轻症，确诊即赔",
        "tags": ["120种重疾", "轻症赔付", "终身保障"],
        "coverage_items": [
            {"name": "重大疾病保险金", "description": "120 种重疾，等待期后确诊按基本保额给付。"},
            {"name": "轻症疾病保险金", "description": "40 种轻症，按基本保额的 30% 给付，每种限一次。"},
            {"name": "身故保险金", "description": "按已交保险费与现金价值二者较大者给付。"},
            {"name": "等待期 90 日", "description": "意外伤害导致的重疾不受等待期限制。"},
        ],
        "health_questions": HEALTH_QUESTIONS,
        "needs_health_declaration": True,
        "description": (
            "### 产品亮点\n"
            "- **120 种重大疾病**：覆盖常见高发重疾，确诊即赔\n"
            "- **40 种轻症保障**：按基本保额 30% 额外给付，不占用重疾保额\n"
            "- **终身保障**：保险期间为终身\n\n"
            "### 投保提示\n"
            "- 等待期 90 日，因意外伤害导致的重疾不受等待期限制\n"
            "- 投保时须如实填写健康告知，既往症将影响核保评估\n\n"
            "> 演示数据：本产品仅用于系统演示，非真实保险产品。"
        ),
    },
    {
        "insurance_type": InsuranceType.MEDICAL,
        "name": "安康百万医疗险",
        "clause_no": "AK-MED-2024-003",
        "clause_version": "2024版",
        "slogan": "百万医疗，住院费用安心报",
        "tags": ["百万医疗", "住院报销", "1万免赔"],
        "coverage_items": [
            {"name": "一般医疗保险金", "description": "年度限额 200 万元，涵盖住院、特殊门诊、门诊手术等费用。"},
            {"name": "重大疾病医疗保险金", "description": "年度限额 400 万元，无免赔额。"},
            {"name": "1 万免赔额", "description": "一般医疗年度免赔额 1 万元；社保后 100% 赔付，未社保 60%。"},
            {"name": "等待期 30 日", "description": "意外伤害导致的医疗费用不受等待期限制。"},
        ],
        "health_questions": HEALTH_QUESTIONS,
        "needs_health_declaration": True,
        "description": (
            "### 产品亮点\n"
            "- **一般医疗 200 万 + 重疾医疗 400 万**：覆盖住院与特殊门诊费用\n"
            "- **社保后 100% 赔付**：未从社保获得补偿的按 60% 赔付\n"
            "- **1 年期产品**：不保证续保，续保需经保险公司审核\n\n"
            "### 投保提示\n"
            "- 等待期 30 日，续保无等待期\n"
            "- 投保时须如实告知既往病史与用药情况\n\n"
            "> 演示数据：本产品仅用于系统演示，非真实保险产品。"
        ),
    },
    {
        "insurance_type": InsuranceType.ACCIDENT,
        "name": "无忧综合意外险",
        "clause_no": "WY-ACC-2024-004",
        "clause_version": "2024版",
        "slogan": "一年期综合意外，日常风险全覆盖",
        "tags": ["意外身故/伤残", "意外医疗", "1年期"],
        "coverage_items": [
            {"name": "意外身故保险金", "description": "因意外伤害身故，按基本保险金额给付。"},
            {"name": "意外伤残保险金", "description": "按《人身保险伤残评定标准》对应等级比例给付。"},
            {"name": "意外医疗保险金", "description": "年度限额 5 万元，100 元免赔后按 80% 赔付。"},
            {"name": "1 年期保障", "description": "保险期间 1 年，不保证续保。"},
        ],
        "health_questions": [],
        "needs_health_declaration": False,
        "description": (
            "### 产品亮点\n"
            "- **意外身故 / 伤残双保障**：按伤残等级对应比例给付\n"
            "- **意外医疗 5 万**：日常磕碰、扭伤等医疗费用可报销\n"
            "- **投保简单**：意外险无需健康告知，1-4 类职业可投保\n\n"
            "### 投保提示\n"
            "- 高风险运动（潜水、攀岩、蹦极等）与 5 类及以上职业不在保障范围\n"
            "- 保险期间 1 年，不保证续保\n\n"
            "> 演示数据：本产品仅用于系统演示，非真实保险产品。"
        ),
    },
]


def build_seed_products(price_map: dict[str, Decimal]) -> list[Product]:
    """构造演示商品；price_map 为险种 -> 年缴保费起价"""
    products: list[Product] = []
    for index, seed in enumerate(PRODUCT_SEEDS):
        products.append(
            Product(
                insurance_type=seed["insurance_type"],
                name=seed["name"],
                clause_no=seed["clause_no"],
                clause_version=seed["clause_version"],
                slogan=seed["slogan"],
                description=seed["description"],
                coverage_items=seed["coverage_items"],
                health_questions=seed["health_questions"],
                tags=seed["tags"],
                price_yearly=price_map.get(seed["insurance_type"], Decimal("0")),
                needs_health_declaration=seed["needs_health_declaration"],
                is_on_sale=True,
                sort_order=index,
            )
        )
    return products


async def seed_products() -> None:
    """商品表为空时写入演示商品；价格取该险种最低费率 × 10 万保额"""
    async with async_session_factory() as session:
        count = await session.scalar(select(func.count()).select_from(Product))
        if count:
            return

        rates = (await session.execute(select(PremiumRate))).scalars().all()
        lowest_rates: dict[str, Decimal] = {}
        for rate in rates:
            current = lowest_rates.get(rate.insurance_type)
            if current is None or rate.rate_per_thousand < current:
                lowest_rates[rate.insurance_type] = rate.rate_per_thousand

        if not lowest_rates:
            logger.warning("费率表为空，跳过商品种子数据")
            return

        # 10 万保额 = 100 个千元保额单位
        price_map = {
            insurance_type: (rate * Decimal("100")).quantize(Decimal("0.01"))
            for insurance_type, rate in lowest_rates.items()
        }
        session.add_all(build_seed_products(price_map))
        await session.commit()
        logger.info("已写入演示商品数据")
