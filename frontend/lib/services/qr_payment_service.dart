import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/qr_payment.dart';

class QRPaymentService {
  final String baseUrl;

  QRPaymentService({this.baseUrl = 'http://localhost:8000'});

  Future<QRPaymentRecommendation> getRecommendations({
    required String userId,
    required String merchantName,
    required String merchantCategory,
    required int amount,
    required double latitude,
    required double longitude,
  }) async {
    try {
      final response = await http.get(
        Uri.parse(
          '$baseUrl/qr-payment/users/$userId/recommendations'
          '?merchant_name=$merchantName'
          '&merchant_category=$merchantCategory'
          '&amount=$amount'
          '&latitude=$latitude'
          '&longitude=$longitude',
        ),
      );

      if (response.statusCode == 200) {
        final data = json.decode(utf8.decode(response.bodyBytes));
        return QRPaymentRecommendation.fromJson(data);
      } else {
        throw Exception('추천 카드를 불러오는데 실패했습니다');
      }
    } catch (e) {
      throw Exception('추천 카드를 불러오는데 실패했습니다: $e');
    }
  }

  Future<QRPaymentResult> processPayment({
    required String userId,
    required String cardId,
    required String merchantName,
    required String merchantCategory,
    required int amount,
    required double latitude,
    required double longitude,
  }) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/qr-payment/users/$userId/pay'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'card_id': cardId,
          'merchant_name': merchantName,
          'merchant_category': merchantCategory,
          'amount': amount,
          'latitude': latitude,
          'longitude': longitude,
        }),
      );

      if (response.statusCode == 200) {
        final data = json.decode(utf8.decode(response.bodyBytes));
        return QRPaymentResult.fromJson(data);
      } else {
        throw Exception('결제 처리에 실패했습니다');
      }
    } catch (e) {
      throw Exception('결제 처리에 실패했습니다: $e');
    }
  }
}

