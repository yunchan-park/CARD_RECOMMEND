from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models import (
    User, CardProduct, CardPerformanceTier, CardBenefit,
    Badge, UserCard, Transaction, PerformanceClassification, BenefitAggregation, UserBadge
)
from datetime import datetime, timedelta
import uuid
from sqlalchemy import func

def init_sample_data():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # ===== 사용자 생성 =====
        user = db.query(User).filter(User.id == "user_123").first()
        if not user:
            user = User(
                id="user_123",
                name="김테스트",
                email="test@cardbuddy.com",
                preferred_benefit_type="discount"
            )
            db.add(user)
            db.commit()
        
        # ===== 6개 카드 생성 (이미지 기반) =====
        cards_data = [
            {
                "id": "kb_goodday",
                "name": "KB국민 굿데이카드",
                "issuer": "KB국민",
                "card_type": ["credit"],
                "benefit_types": ["discount"],
                "annual_fee_domestic": 10000,
                "annual_fee_international": 13000,
                "min_monthly_spending": 300000,
                "image_url": "KB_굿데이카드.png",
            },
            {
                "id": "kb_cheongchun",
                "name": "KB국민 청춘대로톡톡카드",
                "issuer": "KB국민",
                "card_type": ["credit"],
                "benefit_types": ["discount"],
                "annual_fee_domestic": 12000,
                "annual_fee_international": 15000,
                "min_monthly_spending": 400000,
                "image_url": "KB_청춘대로톡톡카드.png",
            },
            {
                "id": "card_essence_shopping",
                "name": "카드의정석 Shopping",
                "issuer": "카드의정석",
                "card_type": ["credit"],
                "benefit_types": ["discount"],
                "annual_fee_domestic": 15000,
                "annual_fee_international": 18000,
                "min_monthly_spending": 500000,
                "image_url": "카드의정석_Shopping.png",
            },
            {
                "id": "toss_likitall",
                "name": "토스 LIKITALL",
                "issuer": "토스뱅크",
                "card_type": ["credit"],
                "benefit_types": ["discount", "cashback"],
                "annual_fee_domestic": 0,
                "annual_fee_international": 0,
                "min_monthly_spending": 0,
                "image_url": "토스_LIKITALL.png",
            },
            {
                "id": "toss_samsung",
                "name": "토스 삼성카드",
                "issuer": "토스뱅크",
                "card_type": ["credit"],
                "benefit_types": ["discount"],
                "annual_fee_domestic": 10000,
                "annual_fee_international": 13000,
                "min_monthly_spending": 300000,
                "image_url": "토스_삼성카드.png",
            },
            {
                "id": "toss_shinhan_mrlife",
                "name": "토스 신한MR.LIFE",
                "issuer": "토스뱅크",
                "card_type": ["credit"],
                "benefit_types": ["discount", "cashback"],
                "annual_fee_domestic": 12000,
                "annual_fee_international": 15000,
                "min_monthly_spending": 300000,
                "image_url": "토스_신한MR.LIFE.png",
            },
        ]
        
        for card_data in cards_data:
            existing_card = db.query(CardProduct).filter(CardProduct.id == card_data["id"]).first()
            if existing_card:
                # 기존 카드가 있으면 업데이트
                for key, value in card_data.items():
                    setattr(existing_card, key, value)
            else:
                # 새 카드 추가
                card = CardProduct(**card_data)
                db.add(card)
        
        db.commit()
        
        # ===== 실적 구간 생성 =====
        tier_configs = [
            ("kb_goodday", [
                ("T1", "1구간", 100000, 299999),
                ("T2", "2구간", 300000, None),
            ]),
            ("kb_cheongchun", [
                ("T1", "1구간", 100000, 399999),
                ("T2", "2구간", 400000, None),
            ]),
            ("card_essence_shopping", [
                ("T1", "1구간", 100000, 499999),
                ("T2", "2구간", 500000, None),
            ]),
            ("toss_likitall", [
                ("T1", "1구간", 0, None),
            ]),
            ("toss_samsung", [
                ("T1", "1구간", 100000, 299999),
                ("T2", "2구간", 300000, None),
            ]),
            ("toss_shinhan_mrlife", [
                ("T1", "1구간", 100000, 299999),
                ("T2", "2구간", 300000, None),
            ]),
        ]
        
        for card_id, tiers in tier_configs:
            for tier_code, tier_label, min_amount, max_amount in tiers:
                existing_tier = db.query(CardPerformanceTier).filter(
                    CardPerformanceTier.card_id == card_id,
                    CardPerformanceTier.tier_code == tier_code
                ).first()
                if not existing_tier:
                    tier = CardPerformanceTier(
                        card_id=card_id,
                        tier_code=tier_code,
                        tier_label=tier_label,
                        min_amount=min_amount,
                        max_amount=max_amount
                    )
                    db.add(tier)
        
        db.commit()
        
        # ===== 카드 혜택 생성 =====
        _create_kb_goodday_benefits(db)
        _create_kb_cheongchun_benefits(db)
        _create_card_essence_shopping_benefits(db)
        _create_toss_likitall_benefits(db)
        _create_toss_samsung_benefits(db)
        _create_toss_shinhan_mrlife_benefits(db)
        
        db.commit()
        
        # ===== 뱃지 생성 =====
        badges_data = [
            {
                "id": "benefit_hunter",
                "name": "혜택 헌터",
                "description": "한 달 동안 10,000원 이상 혜택을 받았어요",
                "icon_emoji": "🎯",
                "tier": "Bronze",
                "condition_type": "benefit_amount_monthly",
                "condition_value": {"min_amount": 10000}
            },
            {
                "id": "saving_master",
                "name": "절약 마스터",
                "description": "3개월 연속 5,000원 이상 혜택을 받았어요",
                "icon_emoji": "💰",
                "tier": "Silver",
                "condition_type": "benefit_consecutive_months",
                "condition_value": {"min_amount": 5000, "months": 3}
            },
            {
                "id": "card_collector",
                "name": "카드 컬렉터",
                "description": "5개 이상의 카드를 등록했어요",
                "icon_emoji": "💳",
                "tier": "Gold",
                "condition_type": "card_count",
                "condition_value": {"min_count": 5}
            },
            {
                "id": "first_card",
                "name": "첫 카드",
                "description": "첫 번째 카드를 등록했어요",
                "icon_emoji": "🎉",
                "tier": "Bronze",
                "condition_type": "card_count",
                "condition_value": {"min_count": 1}
            },
            {
                "id": "spending_master",
                "name": "소비 마스터",
                "description": "한 달에 100만원 이상 사용했어요",
                "icon_emoji": "💸",
                "tier": "Silver",
                "condition_type": "monthly_spending",
                "condition_value": {"min_amount": 1000000}
            },
            {
                "id": "benefit_expert",
                "name": "혜택 전문가",
                "description": "한 달에 50,000원 이상 혜택을 받았어요",
                "icon_emoji": "🏆",
                "tier": "Gold",
                "condition_type": "benefit_amount_monthly",
                "condition_value": {"min_amount": 50000}
            },
        ]
        
        for badge_data in badges_data:
            existing_badge = db.query(Badge).filter(Badge.id == badge_data["id"]).first()
            if not existing_badge:
                badge = Badge(**badge_data)
                db.add(badge)
        
        db.commit()
        
        # ===== 사용자 카드 등록 =====
        user_cards_to_register = [
            ("kb_goodday", "주력 카드"),
            ("toss_likitall", "토스 카드"),
            ("card_essence_shopping", "쇼핑 카드"),
        ]
        
        for card_id, nickname in user_cards_to_register:
            user_card = db.query(UserCard).filter(
                UserCard.user_id == "user_123",
                UserCard.card_id == card_id
            ).first()
            if not user_card:
                user_card = UserCard(
                    user_id="user_123",
                    card_id=card_id,
                    nickname=nickname
                )
                db.add(user_card)
        
        db.commit()
        
        # ===== 샘플 거래 내역 추가 =====
        _add_sample_transactions(db, "user_123", "kb_goodday")
        _add_sample_transactions(db, "user_123", "toss_likitall")
        _add_sample_transactions(db, "user_123", "card_essence_shopping")
        
        # ===== 12월 거래 내역 추가 =====
        _add_december_transactions(db, "user_123", "kb_goodday")
        _add_december_transactions(db, "user_123", "toss_likitall")
        _add_december_transactions(db, "user_123", "card_essence_shopping")
        
        # ===== 사용자 뱃지 획득 =====
        first_card_badge = db.query(UserBadge).filter(
            UserBadge.user_id == "user_123",
            UserBadge.badge_id == "first_card"
        ).first()
        if not first_card_badge:
            first_card_badge = UserBadge(
                user_id="user_123",
                badge_id="first_card",
                earned_at=datetime.now()
            )
            db.add(first_card_badge)
        
        db.commit()
        print("✅ 초기 데이터 삽입 완료! (6개 카드 포함)")
    except Exception as e:
        db.rollback()
        print(f"❌ 에러 발생: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


# ===== KB국민 굿데이카드 혜택 =====
def _create_kb_goodday_benefits(db: Session):
    benefits = [
        ("all", "기본할인", "전 가맹점 1% 청구할인", 0.01, 2000000, 20000),
        ("cafe", "카페", "카페 5% 청구할인", 0.05, 300000, 15000),
        ("dining", "외식", "외식 5% 청구할인", 0.05, 500000, 25000),
        ("transport", "대중교통", "대중교통 5% 청구할인", 0.05, 300000, 15000),
    ]
    
    for category, title, desc, rate, usage_limit, discount_limit in benefits:
        benefit_id = f"kb_goodday_{category}"
        existing = db.query(CardBenefit).filter(CardBenefit.id == benefit_id).first()
        if not existing:
            benefit = CardBenefit(
                id=benefit_id,
                card_id="kb_goodday",
                category=category,
                title=title,
                short_description=desc,
                benefit_type="discount",
                rate=rate,
                previous_month_min_spending=300000,
                monthly_usage_limit=usage_limit,
                monthly_discount_limit=discount_limit,
                detail_description=f"전월 30만원 이상 사용 시 혜택 제공"
            )
            db.add(benefit)


# ===== KB국민 청춘대로톡톡카드 혜택 =====
def _create_kb_cheongchun_benefits(db: Session):
    benefits = [
        ("all", "기본할인", "전 가맹점 1.2% 청구할인", 0.012, 2000000, 24000),
        ("cafe", "카페", "카페 7% 청구할인", 0.07, 300000, 21000),
        ("dining", "외식", "외식 7% 청구할인", 0.07, 500000, 35000),
        ("culture", "문화", "문화 10% 청구할인", 0.10, 200000, 20000),
    ]
    
    for category, title, desc, rate, usage_limit, discount_limit in benefits:
        benefit_id = f"kb_cheongchun_{category}"
        existing = db.query(CardBenefit).filter(CardBenefit.id == benefit_id).first()
        if not existing:
            benefit = CardBenefit(
                id=benefit_id,
                card_id="kb_cheongchun",
                category=category,
                title=title,
                short_description=desc,
                benefit_type="discount",
                rate=rate,
                previous_month_min_spending=400000,
                monthly_usage_limit=usage_limit,
                monthly_discount_limit=discount_limit,
                detail_description=f"전월 40만원 이상 사용 시 혜택 제공"
            )
            db.add(benefit)


# ===== 카드의정석 Shopping 혜택 =====
def _create_card_essence_shopping_benefits(db: Session):
    benefits = [
        ("shopping", "쇼핑", "쇼핑 10% 청구할인", 0.10, 1000000, 50000),
        ("mart", "대형마트", "대형마트 7% 청구할인", 0.07, 500000, 35000),
        ("cafe", "카페", "카페 5% 청구할인", 0.05, 300000, 15000),
        ("dining", "외식", "외식 5% 청구할인", 0.05, 500000, 25000),
    ]
    
    for category, title, desc, rate, usage_limit, discount_limit in benefits:
        benefit_id = f"card_essence_shopping_{category}"
        existing = db.query(CardBenefit).filter(CardBenefit.id == benefit_id).first()
        if not existing:
            benefit = CardBenefit(
                id=benefit_id,
                card_id="card_essence_shopping",
                category=category,
                title=title,
                short_description=desc,
                benefit_type="discount",
                rate=rate,
                previous_month_min_spending=500000,
                monthly_usage_limit=usage_limit,
                monthly_discount_limit=discount_limit,
                detail_description=f"전월 50만원 이상 사용 시 혜택 제공"
            )
            db.add(benefit)


# ===== 토스 LIKITALL 혜택 =====
def _create_toss_likitall_benefits(db: Session):
    benefits = [
        ("all", "기본캐시백", "전 가맹점 1% 캐시백", 0.01, None, 50000),
        ("cafe", "카페", "카페 5% 캐시백", 0.05, 500000, 25000),
        ("dining", "외식", "외식 5% 캐시백", 0.05, 500000, 25000),
        ("shopping", "쇼핑", "쇼핑 3% 캐시백", 0.03, 1000000, 30000),
    ]
    
    for category, title, desc, rate, usage_limit, discount_limit in benefits:
        benefit_id = f"toss_likitall_{category}"
        existing = db.query(CardBenefit).filter(CardBenefit.id == benefit_id).first()
        if not existing:
            benefit = CardBenefit(
                id=benefit_id,
                card_id="toss_likitall",
                category=category,
                title=title,
                short_description=desc,
                benefit_type="cashback",
                rate=rate,
                previous_month_min_spending=None,
                monthly_usage_limit=usage_limit,
                monthly_discount_limit=discount_limit,
                detail_description="실적 조건 없이 항상 혜택 제공"
            )
            db.add(benefit)


# ===== 토스 삼성카드 혜택 =====
def _create_toss_samsung_benefits(db: Session):
    benefits = [
        ("all", "기본할인", "전 가맹점 1% 청구할인", 0.01, 2000000, 20000),
        ("transport", "대중교통", "대중교통 20% 청구할인", 0.20, 300000, 30000),
        ("gas", "주유", "주유 10% 청구할인", 0.10, 500000, 25000),
        ("culture", "문화", "문화 10% 청구할인", 0.10, 300000, 15000),
    ]
    
    for category, title, desc, rate, usage_limit, discount_limit in benefits:
        benefit_id = f"toss_samsung_{category}"
        existing = db.query(CardBenefit).filter(CardBenefit.id == benefit_id).first()
        if not existing:
            benefit = CardBenefit(
                id=benefit_id,
                card_id="toss_samsung",
                category=category,
                title=title,
                short_description=desc,
                benefit_type="discount",
                rate=rate,
                previous_month_min_spending=300000,
                monthly_usage_limit=usage_limit,
                monthly_discount_limit=discount_limit,
                detail_description=f"전월 30만원 이상 사용 시 혜택 제공"
            )
            db.add(benefit)


# ===== 토스 신한MR.LIFE 혜택 =====
def _create_toss_shinhan_mrlife_benefits(db: Session):
    benefits = [
        ("all", "기본할인", "전 가맹점 1.2% 청구할인", 0.012, 2000000, 24000),
        ("cafe", "카페", "카페 5% 청구할인", 0.05, 500000, 25000),
        ("dining", "외식", "외식 5% 청구할인", 0.05, 500000, 25000),
        ("transport", "대중교통", "대중교통 10% 청구할인", 0.10, 300000, 15000),
        ("shopping", "쇼핑", "쇼핑 3% 캐시백", 0.03, 1000000, 30000),
    ]
    
    for category, title, desc, rate, usage_limit, discount_limit in benefits:
        benefit_id = f"toss_shinhan_mrlife_{category}"
        existing = db.query(CardBenefit).filter(CardBenefit.id == benefit_id).first()
        if not existing:
            benefit_type = "cashback" if category == "shopping" else "discount"
            benefit = CardBenefit(
                id=benefit_id,
                card_id="toss_shinhan_mrlife",
                category=category,
                title=title,
                short_description=desc,
                benefit_type=benefit_type,
                rate=rate,
                previous_month_min_spending=300000,
                monthly_usage_limit=usage_limit,
                monthly_discount_limit=discount_limit,
                detail_description=f"전월 30만원 이상 사용 시 혜택 제공"
            )
            db.add(benefit)


# ===== 더미 함수 (사용하지 않음) =====
def _create_woori_myway_benefits(db: Session):
    benefits = [
        ("all", "기본할인", "전 가맹점 1% 청구할인", 0.01, 2000000, 20000),
        ("shopping", "쇼핑", "쇼핑 3% 청구할인", 0.03, 1000000, 30000),
        ("dining", "외식", "외식 3% 청구할인", 0.03, 500000, 15000),
        ("cafe", "카페", "카페 3% 청구할인", 0.03, 300000, 10000),
    ]
    
    for category, title, desc, rate, usage_limit, discount_limit in benefits:
        benefit_id = f"woori_myway_{category}"
        existing = db.query(CardBenefit).filter(CardBenefit.id == benefit_id).first()
        if not existing:
            benefit = CardBenefit(
                id=benefit_id,
                card_id="woori_myway",
                category=category,
                title=title,
                short_description=desc,
                benefit_type="discount",
                rate=rate,
                previous_month_min_spending=400000,
                monthly_usage_limit=usage_limit,
                monthly_discount_limit=discount_limit,
            )
            db.add(benefit)


    pass


def _add_sample_transactions(db: Session, user_id: str, card_id: str):
    """샘플 거래 내역 추가"""
    categories = [
        ("스타벅스 강남점", "cafe", 5800),
        ("이마트 역삼점", "mart", 45000),
        ("CU편의점", "cvs", 8500),
        ("CGV 강남", "movie", 15000),
        ("교보문고", "culture", 25000),
        ("지하철", "transport", 1350),
        ("버스", "transport", 1400),
        ("GS25", "cvs", 6500),
        ("올리브영", "beauty", 32000),
        ("맥도날드", "dining", 12000),
    ]
    
    # 최근 30일 거래 생성
    now = datetime.now()
    for i in range(30):
        date = now - timedelta(days=i)
        for j in range(2):  # 하루에 2건
            merchant, category, base_amount = categories[(i * 2 + j) % len(categories)]
            amount = base_amount + (i * 100)
            
            tx_id = f"tx_{user_id}_{card_id}_{i}_{j}"
            existing_tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
            if not existing_tx:
                tx = Transaction(
                    id=tx_id,
                    user_id=user_id,
                    card_id=card_id,
                    merchant_name=merchant,
                    merchant_category=category,
                    amount=amount,
                    approved_at=date,
                    is_cancelled=False
                )
                db.add(tx)
                
                # 실적 분류
                perf_class = PerformanceClassification(
                    transaction_id=tx_id,
                    card_id=card_id,
                    is_counted_for_performance=True,
                    is_counted_for_benefit=True,
                    performance_amount=amount
                )
                db.add(perf_class)
    
    db.commit()


def _add_december_transactions(db: Session, user_id: str, card_id: str):
    """12월 거래 내역 추가"""
    categories = [
        ("스타벅스 신논현점", "cafe", 6200),
        ("이마트 서초점", "mart", 52000),
        ("세븐일레븐", "cvs", 7800),
        ("롯데시네마 월드타워", "movie", 18000),
        ("교보문고 광화문점", "culture", 31000),
        ("지하철 9호선", "transport", 1550),
        ("버스 472", "transport", 1500),
        ("이디야커피", "cafe", 4500),
        ("올리브영 강남점", "beauty", 45000),
        ("피자헛", "dining", 28000),
        ("GS칼텍스", "gas", 65000),
        ("CGV 용산", "movie", 16000),
        ("쿠팡이츠", "dining", 15800),
        ("네이버페이", "shopping", 89000),
        ("카카오T", "transport", 12500),
    ]
    
    # 현재 연도 12월 1일 ~ 15일 거래 생성
    current_year = datetime.now().year
    december_start = datetime(current_year, 12, 1)
    for i in range(15):  # 12월 1일 ~ 15일
        date = december_start + timedelta(days=i)
        for j in range(3):  # 하루에 3건
            merchant, category, base_amount = categories[(i * 3 + j) % len(categories)]
            amount = base_amount + (i * 150)
            
            tx_id = f"tx_{user_id}_{card_id}_dec_{i}_{j}"
            existing_tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
            if not existing_tx:
                tx = Transaction(
                    id=tx_id,
                    user_id=user_id,
                    card_id=card_id,
                    merchant_name=merchant,
                    merchant_category=category,
                    amount=amount,
                    approved_at=date,
                    is_cancelled=False
                )
                db.add(tx)
                
                # 실적 분류
                perf_class = PerformanceClassification(
                    transaction_id=tx_id,
                    card_id=card_id,
                    is_counted_for_performance=True,
                    is_counted_for_benefit=True,
                    performance_amount=amount
                )
                db.add(perf_class)
    
    db.commit()


if __name__ == "__main__":
    init_sample_data()
