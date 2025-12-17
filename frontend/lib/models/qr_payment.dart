class QRPaymentMerchantInfo {
  final String merchantName;
  final String merchantCategory;
  final double latitude;
  final double longitude;

  QRPaymentMerchantInfo({
    required this.merchantName,
    required this.merchantCategory,
    required this.latitude,
    required this.longitude,
  });

  factory QRPaymentMerchantInfo.fromJson(Map<String, dynamic> json) {
    return QRPaymentMerchantInfo(
      merchantName: json['merchant_name'],
      merchantCategory: json['merchant_category'],
      latitude: json['latitude'].toDouble(),
      longitude: json['longitude'].toDouble(),
    );
  }
}

class QRPaymentCardRecommendation {
  final String cardId;
  final String cardName;
  final String cardIssuer;
  final int expectedBenefit;
  final double benefitRate;
  final String benefitDescription;
  final bool isOptimal;

  QRPaymentCardRecommendation({
    required this.cardId,
    required this.cardName,
    required this.cardIssuer,
    required this.expectedBenefit,
    required this.benefitRate,
    required this.benefitDescription,
    required this.isOptimal,
  });

  factory QRPaymentCardRecommendation.fromJson(Map<String, dynamic> json) {
    return QRPaymentCardRecommendation(
      cardId: json['card_id'],
      cardName: json['card_name'],
      cardIssuer: json['card_issuer'],
      expectedBenefit: json['expected_benefit'],
      benefitRate: json['benefit_rate'].toDouble(),
      benefitDescription: json['benefit_description'],
      isOptimal: json['is_optimal'],
    );
  }
}

class QRPaymentRecommendation {
  final QRPaymentMerchantInfo merchantInfo;
  final List<QRPaymentCardRecommendation> recommendedCards;
  final String optimalCardId;

  QRPaymentRecommendation({
    required this.merchantInfo,
    required this.recommendedCards,
    required this.optimalCardId,
  });

  factory QRPaymentRecommendation.fromJson(Map<String, dynamic> json) {
    return QRPaymentRecommendation(
      merchantInfo: QRPaymentMerchantInfo.fromJson(json['merchant_info']),
      recommendedCards: (json['recommended_cards'] as List)
          .map((card) => QRPaymentCardRecommendation.fromJson(card))
          .toList(),
      optimalCardId: json['optimal_card_id'],
    );
  }
}

class QRPaymentResult {
  final String transactionId;
  final String cardId;
  final String cardName;
  final String merchantName;
  final int amount;
  final int benefitAmount;
  final DateTime approvedAt;
  final bool success;

  QRPaymentResult({
    required this.transactionId,
    required this.cardId,
    required this.cardName,
    required this.merchantName,
    required this.amount,
    required this.benefitAmount,
    required this.approvedAt,
    required this.success,
  });

  factory QRPaymentResult.fromJson(Map<String, dynamic> json) {
    return QRPaymentResult(
      transactionId: json['transaction_id'],
      cardId: json['card_id'],
      cardName: json['card_name'],
      merchantName: json['merchant_name'],
      amount: json['amount'],
      benefitAmount: json['benefit_amount'],
      approvedAt: DateTime.parse(json['approved_at']),
      success: json['success'],
    );
  }
}

