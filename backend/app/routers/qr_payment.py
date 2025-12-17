from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from datetime import datetime
import uuid

from app.database import get_db
from app.models import User, UserCard, CardProduct, CardBenefit, Transaction, PerformanceClassification, BenefitAggregation
from app.schemas import (
    QRPaymentMerchantInfo,
    QRPaymentCardRecommendation,
    QRPaymentRecommendationResponse,
    QRPaymentRequest,
    QRPaymentResponse
)

router = APIRouter(prefix="/qr-payment", tags=["QR Payment"])


@router.get("/users/{user_id}/recommendations", response_model=QRPaymentRecommendationResponse)
async def get_qr_payment_recommendations(
    user_id: str,
    merchant_name: str,
    merchant_category: str,
    amount: int,
    latitude: float,
    longitude: float,
    db: Session = Depends(get_db)
):
    """
    QR 결제 시 위치 기반 최적 카드 추천
    """
    # 사용자 확인
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다")
    
    # 사용자의 등록된 카드 조회
    user_cards = db.query(UserCard).filter(UserCard.user_id == user_id).all()
    if not user_cards:
        raise HTTPException(status_code=404, detail="등록된 카드가 없습니다")
    
    # 각 카드별 예상 혜택 계산
    card_recommendations = []
    
    for user_card in user_cards:
        card_product = db.query(CardProduct).filter(CardProduct.id == user_card.card_id).first()
        if not card_product:
            continue
        
        # 해당 카드의 혜택 조회 (카테고리별)
        benefits = db.query(CardBenefit).filter(
            CardBenefit.card_id == user_card.card_id
        ).filter(
            (CardBenefit.category == merchant_category) | (CardBenefit.category == "all")
        ).all()
        
        # 가장 높은 혜택률 찾기
        max_benefit = 0
        best_benefit_desc = "혜택 없음"
        best_rate = 0.0
        
        for benefit in benefits:
            if benefit.rate:
                potential_benefit = int(amount * benefit.rate)
                if potential_benefit > max_benefit:
                    max_benefit = potential_benefit
                    best_benefit_desc = benefit.short_description or benefit.title
                    best_rate = benefit.rate
        
        card_recommendations.append(
            QRPaymentCardRecommendation(
                card_id=card_product.id,
                card_name=card_product.name,
                card_issuer=card_product.issuer,
                expected_benefit=max_benefit,
                benefit_rate=best_rate,
                benefit_description=best_benefit_desc,
                is_optimal=False  # 나중에 최적 카드 표시
            )
        )
    
    # 혜택이 가장 높은 카드 찾기
    if card_recommendations:
        card_recommendations.sort(key=lambda x: x.expected_benefit, reverse=True)
        optimal_card = card_recommendations[0]
        optimal_card.is_optimal = True
        optimal_card_id = optimal_card.card_id
    else:
        raise HTTPException(status_code=404, detail="추천할 카드가 없습니다")
    
    merchant_info = QRPaymentMerchantInfo(
        merchant_name=merchant_name,
        merchant_category=merchant_category,
        latitude=latitude,
        longitude=longitude
    )
    
    return QRPaymentRecommendationResponse(
        merchant_info=merchant_info,
        recommended_cards=card_recommendations,
        optimal_card_id=optimal_card_id
    )


@router.post("/users/{user_id}/pay", response_model=QRPaymentResponse)
async def process_qr_payment(
    user_id: str,
    payment_request: QRPaymentRequest,
    db: Session = Depends(get_db)
):
    """
    QR 결제 처리
    """
    # 사용자 확인
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다")
    
    # 카드 확인
    user_card = db.query(UserCard).filter(
        UserCard.user_id == user_id,
        UserCard.card_id == payment_request.card_id
    ).first()
    if not user_card:
        raise HTTPException(status_code=404, detail="등록되지 않은 카드입니다")
    
    card_product = db.query(CardProduct).filter(CardProduct.id == payment_request.card_id).first()
    if not card_product:
        raise HTTPException(status_code=404, detail="카드 정보를 찾을 수 없습니다")
    
    # 트랜잭션 생성
    transaction_id = f"qr_{user_id}_{uuid.uuid4().hex[:12]}"
    approved_at = datetime.now()
    
    transaction = Transaction(
        id=transaction_id,
        user_id=user_id,
        card_id=payment_request.card_id,
        merchant_name=payment_request.merchant_name,
        merchant_category=payment_request.merchant_category,
        amount=payment_request.amount,
        approved_at=approved_at,
        is_cancelled=False
    )
    db.add(transaction)
    
    # 실적 분류
    perf_class = PerformanceClassification(
        transaction_id=transaction_id,
        card_id=payment_request.card_id,
        is_counted_for_performance=True,
        is_counted_for_benefit=True,
        performance_amount=payment_request.amount
    )
    db.add(perf_class)
    
    # 혜택 계산
    benefits = db.query(CardBenefit).filter(
        CardBenefit.card_id == payment_request.card_id
    ).filter(
        (CardBenefit.category == payment_request.merchant_category) | (CardBenefit.category == "all")
    ).all()
    
    total_benefit = 0
    for benefit in benefits:
        if benefit.rate:
            benefit_amount = int(payment_request.amount * benefit.rate)
            if benefit_amount > 0:
                benefit_agg = BenefitAggregation(
                    transaction_id=transaction_id,
                    card_id=payment_request.card_id,
                    card_benefit_id=benefit.id,
                    benefit_type=benefit.benefit_type,
                    benefit_amount=benefit_amount
                )
                db.add(benefit_agg)
                total_benefit += benefit_amount
    
    db.commit()
    
    return QRPaymentResponse(
        transaction_id=transaction_id,
        card_id=payment_request.card_id,
        card_name=card_product.name,
        merchant_name=payment_request.merchant_name,
        amount=payment_request.amount,
        benefit_amount=total_benefit,
        approved_at=approved_at,
        success=True
    )

