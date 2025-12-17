import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import '../../theme/colors.dart';
import '../../theme/typography.dart';
import '../../theme/spacing.dart';
import '../../services/qr_payment_service.dart';
import '../../models/qr_payment.dart';

class QRPaymentScreen extends StatefulWidget {
  const QRPaymentScreen({super.key});

  @override
  State<QRPaymentScreen> createState() => _QRPaymentScreenState();
}

class _QRPaymentScreenState extends State<QRPaymentScreen> {
  final QRPaymentService _qrService = QRPaymentService();
  
  bool _isLoading = false;
  bool _locationPermissionGranted = false;
  Position? _currentPosition;
  QRPaymentRecommendation? _recommendation;
  String? _selectedCardId;
  
  // 테스트용 결제 정보
  final String _merchantName = "스타벅스 강남점";
  final String _merchantCategory = "cafe";
  final int _paymentAmount = 5800;

  @override
  void initState() {
    super.initState();
    _checkLocationPermission();
  }

  Future<void> _checkLocationPermission() async {
    try {
      bool serviceEnabled;
      LocationPermission permission;

      serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        _useDefaultLocation();
        return;
      }

      permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
        if (permission == LocationPermission.denied) {
          _useDefaultLocation();
          return;
        }
      }

      if (permission == LocationPermission.deniedForever) {
        _useDefaultLocation();
        return;
      }

      setState(() {
        _locationPermissionGranted = true;
      });
      
      await _getCurrentLocation();
    } catch (e) {
      // 위치 권한 체크 실패 시 기본 위치 사용
      _useDefaultLocation();
    }
  }

  void _useDefaultLocation() {
    // 서울 시청 기본 위치 사용
    setState(() {
      _currentPosition = Position(
        latitude: 37.5665,
        longitude: 126.9780,
        timestamp: DateTime.now(),
        accuracy: 0,
        altitude: 0,
        heading: 0,
        speed: 0,
        speedAccuracy: 0,
        altitudeAccuracy: 0,
        headingAccuracy: 0,
      );
    });
    _loadRecommendations();
  }

  Future<void> _getCurrentLocation() async {
    try {
      Position position = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
      );
      if (mounted) {
        setState(() {
          _currentPosition = position;
        });
        await _loadRecommendations();
      }
    } catch (e) {
      // 위치를 가져올 수 없을 때 기본 위치 사용
      _useDefaultLocation();
    }
  }

  Future<void> _loadRecommendations() async {
    if (_currentPosition == null) return;

    if (mounted) {
      setState(() {
        _isLoading = true;
      });
    }

    try {
      final recommendation = await _qrService.getRecommendations(
        userId: 'user_123',
        merchantName: _merchantName,
        merchantCategory: _merchantCategory,
        amount: _paymentAmount,
        latitude: _currentPosition!.latitude,
        longitude: _currentPosition!.longitude,
      );

      if (mounted) {
        setState(() {
          _recommendation = recommendation;
          _selectedCardId = recommendation.optimalCardId;
          _isLoading = false;
        });
      }
    } catch (e) {
      print('QR 추천 에러: $e');
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('추천 카드를 불러오는데 실패했습니다.\n기본 위치로 재시도합니다.'),
            duration: Duration(seconds: 2),
          ),
        );
      }
    }
  }

  Future<void> _processPayment() async {
    if (_selectedCardId == null || _currentPosition == null) return;

    setState(() {
      _isLoading = true;
    });

    try {
      final result = await _qrService.processPayment(
        userId: 'user_123',
        cardId: _selectedCardId!,
        merchantName: _merchantName,
        merchantCategory: _merchantCategory,
        amount: _paymentAmount,
        latitude: _currentPosition!.latitude,
        longitude: _currentPosition!.longitude,
      );

      setState(() {
        _isLoading = false;
      });

      if (mounted) {
        _showPaymentSuccessDialog(result);
      }
    } catch (e) {
      setState(() {
        _isLoading = false;
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('결제 처리에 실패했습니다: $e')),
        );
      }
    }
  }

  void _showPaymentSuccessDialog(QRPaymentResult result) {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: Row(
          children: [
            Icon(Icons.check_circle, color: AppColors.success, size: 32),
            SizedBox(width: 12),
            Text('결제 완료', style: AppTypography.h3),
          ],
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildResultRow('가맹점', result.merchantName),
            SizedBox(height: 8),
            _buildResultRow('카드', result.cardName),
            SizedBox(height: 8),
            _buildResultRow('결제금액', '${_formatCurrency(result.amount)}원'),
            SizedBox(height: 8),
            _buildResultRow(
              '혜택',
              '${_formatCurrency(result.benefitAmount)}원',
              valueColor: AppColors.primaryBlue,
            ),
            SizedBox(height: 8),
            Divider(),
            SizedBox(height: 8),
            _buildResultRow(
              '최종금액',
              '${_formatCurrency(result.amount - result.benefitAmount)}원',
              isTotal: true,
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () {
              Navigator.of(context).pop();
              // 홈으로 돌아가기
              Navigator.of(context).pop();
            },
            child: Text('확인', style: TextStyle(color: AppColors.primaryBlue)),
          ),
        ],
      ),
    );
  }

  Widget _buildResultRow(String label, String value, {Color? valueColor, bool isTotal = false}) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: isTotal ? AppTypography.body1.copyWith(fontWeight: FontWeight.w700) : AppTypography.body2,
        ),
        Text(
          value,
          style: isTotal
              ? AppTypography.h3.copyWith(color: AppColors.primaryBlue)
              : AppTypography.body1.copyWith(fontWeight: FontWeight.w700, color: valueColor ?? AppColors.textPrimary),
        ),
      ],
    );
  }

  String _formatCurrency(int amount) {
    return amount.toString().replaceAllMapped(
      RegExp(r'(\d{1,3})(?=(\d{3})+(?!\d))'),
      (Match m) => '${m[1]},',
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        title: Text('QR 결제', style: AppTypography.h2),
        leading: IconButton(
          icon: Icon(Icons.close, color: AppColors.textPrimary),
          onPressed: () => Navigator.of(context).pop(),
        ),
      ),
      body: _isLoading
          ? Center(child: CircularProgressIndicator(color: AppColors.primaryBlue))
          : _recommendation == null
              ? Center(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(Icons.location_off, size: 64, color: AppColors.grey300),
                      SizedBox(height: 16),
                      Text('위치 정보를 불러오는 중...', style: AppTypography.body1),
                    ],
                  ),
                )
              : Column(
                  children: [
                    Expanded(
                      child: SingleChildScrollView(
                        padding: EdgeInsets.all(AppSpacing.lg),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            // QR 코드 영역
                            _buildQRCodeSection(),
                            SizedBox(height: AppSpacing.xl),
                            
                            // 가맹점 정보
                            _buildMerchantInfo(),
                            SizedBox(height: AppSpacing.xl),
                            
                            // 결제 금액
                            _buildPaymentAmount(),
                            SizedBox(height: AppSpacing.xl),
                            
                            // 최적 카드 추천
                            _buildOptimalCardSection(),
                            SizedBox(height: AppSpacing.lg),
                            
                            // 다른 카드 선택
                            _buildOtherCardsSection(),
                          ],
                        ),
                      ),
                    ),
                    
                    // 결제 버튼
                    _buildPaymentButton(),
                  ],
                ),
    );
  }

  Widget _buildQRCodeSection() {
    return Container(
      width: double.infinity,
      padding: EdgeInsets.all(AppSpacing.xl),
      decoration: BoxDecoration(
        color: AppColors.grey50,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        children: [
          Container(
            width: 200,
            height: 200,
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(
              Icons.qr_code_2,
              size: 160,
              color: AppColors.grey300,
            ),
          ),
          SizedBox(height: 16),
          Text(
            'QR 코드를 스캔해주세요',
            style: AppTypography.body2.copyWith(color: AppColors.grey600),
          ),
        ],
      ),
    );
  }

  Widget _buildMerchantInfo() {
    return Container(
      padding: EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        border: Border.all(color: AppColors.divider),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          Icon(Icons.store, color: AppColors.primaryBlue, size: 28),
          SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(_merchantName, style: AppTypography.body1.copyWith(fontWeight: FontWeight.w700)),
                SizedBox(height: 4),
                Text(
                  _getCategoryLabel(_merchantCategory),
                  style: AppTypography.caption.copyWith(color: AppColors.grey600),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPaymentAmount() {
    return Container(
      width: double.infinity,
      padding: EdgeInsets.all(AppSpacing.lg),
      decoration: BoxDecoration(
        color: AppColors.primaryBlueLight,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          Text('결제 금액', style: AppTypography.body2),
          SizedBox(height: 8),
          Text(
            '${_formatCurrency(_paymentAmount)}원',
            style: AppTypography.h1.copyWith(color: AppColors.primaryBlue),
          ),
        ],
      ),
    );
  }

  Widget _buildOptimalCardSection() {
    if (_recommendation == null) return SizedBox.shrink();

    final optimalCard = _recommendation!.recommendedCards
        .firstWhere((card) => card.cardId == _recommendation!.optimalCardId);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(Icons.recommend, color: AppColors.warning, size: 24),
            SizedBox(width: 8),
            Text('최적 혜택 카드', style: AppTypography.h3),
          ],
        ),
        SizedBox(height: 12),
        _buildCardItem(optimalCard, isOptimal: true),
      ],
    );
  }

  Widget _buildOtherCardsSection() {
    if (_recommendation == null) return SizedBox.shrink();

    final otherCards = _recommendation!.recommendedCards
        .where((card) => card.cardId != _recommendation!.optimalCardId)
        .toList();

    if (otherCards.isEmpty) return SizedBox.shrink();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('다른 카드로 결제', style: AppTypography.h3),
        SizedBox(height: 12),
        ...otherCards.map((card) => Padding(
          padding: EdgeInsets.only(bottom: 12),
          child: _buildCardItem(card),
        )),
      ],
    );
  }

  Widget _buildCardItem(QRPaymentCardRecommendation card, {bool isOptimal = false}) {
    final isSelected = _selectedCardId == card.cardId;

    return GestureDetector(
      onTap: () {
        setState(() {
          _selectedCardId = card.cardId;
        });
      },
      child: Container(
        padding: EdgeInsets.all(AppSpacing.md),
        decoration: BoxDecoration(
          color: isOptimal ? AppColors.warningLight : Colors.white,
          border: Border.all(
            color: isSelected ? AppColors.primaryBlue : AppColors.divider,
            width: isSelected ? 2 : 1,
          ),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Row(
          children: [
            // 선택 체크박스
            Container(
              width: 24,
              height: 24,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(
                  color: isSelected ? AppColors.primaryBlue : AppColors.grey300,
                  width: 2,
                ),
                color: isSelected ? AppColors.primaryBlue : Colors.white,
              ),
              child: isSelected
                  ? Icon(Icons.check, size: 16, color: Colors.white)
                  : null,
            ),
            SizedBox(width: 12),
            
            // 카드 정보
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Text(card.cardName, style: AppTypography.body1.copyWith(fontWeight: FontWeight.w700)),
                      if (isOptimal) ...[
                        SizedBox(width: 8),
                        Container(
                          padding: EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                          decoration: BoxDecoration(
                            color: AppColors.warning,
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: Text(
                            '추천',
                            style: AppTypography.caption.copyWith(
                              color: Colors.white,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                  SizedBox(height: 4),
                  Text(
                    card.cardIssuer,
                    style: AppTypography.caption.copyWith(color: AppColors.grey600),
                  ),
                  SizedBox(height: 8),
                  Text(
                    card.benefitDescription,
                    style: AppTypography.body2.copyWith(color: AppColors.grey700),
                  ),
                ],
              ),
            ),
            
            // 예상 혜택
            Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Text(
                  '${_formatCurrency(card.expectedBenefit)}원',
                  style: AppTypography.body1.copyWith(fontWeight: FontWeight.w700, color: AppColors.primaryBlue),
                ),
                Text(
                  '절약',
                  style: AppTypography.caption.copyWith(color: AppColors.grey600),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildPaymentButton() {
    return Container(
      padding: EdgeInsets.all(AppSpacing.lg),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [
          BoxShadow(
            color: AppColors.shadowLight,
            blurRadius: 8,
            offset: Offset(0, -2),
          ),
        ],
      ),
      child: SafeArea(
        child: ElevatedButton(
          onPressed: _selectedCardId != null ? _processPayment : null,
          style: ElevatedButton.styleFrom(
            backgroundColor: AppColors.primaryBlue,
            foregroundColor: Colors.white,
            padding: EdgeInsets.symmetric(vertical: 16),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(12),
            ),
            elevation: 0,
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text('${_formatCurrency(_paymentAmount)}원 결제하기', style: AppTypography.h3.copyWith(color: Colors.white)),
              if (_selectedCardId != null) ...[
                SizedBox(width: 8),
                Text(
                  '(${_formatCurrency(_getSelectedCardBenefit())}원 절약)',
                  style: AppTypography.body2.copyWith(color: Colors.white.withOpacity(0.9)),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  int _getSelectedCardBenefit() {
    if (_recommendation == null || _selectedCardId == null) return 0;
    
    final selectedCard = _recommendation!.recommendedCards
        .firstWhere((card) => card.cardId == _selectedCardId);
    
    return selectedCard.expectedBenefit;
  }

  String _getCategoryLabel(String category) {
    const categoryMap = {
      'cafe': '카페/베이커리',
      'dining': '외식',
      'mart': '대형마트',
      'cvs': '편의점',
      'shopping': '쇼핑',
      'transport': '대중교통',
      'gas': '주유',
      'culture': '문화',
      'movie': '영화',
      'beauty': '뷰티',
      'all': '전체',
    };
    return categoryMap[category] ?? category;
  }
}

