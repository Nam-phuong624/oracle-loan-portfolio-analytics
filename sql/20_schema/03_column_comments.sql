COMMENT ON TABLE REF_YES_NO IS 'Mã có hoặc không dùng chung cho các cờ nhị phân';
COMMENT ON COLUMN REF_YES_NO.FLAG_CODE IS 'Mã gốc từ Freddie Mac dùng cho mã có hoặc không dùng chung cho các cờ nhị phân';
COMMENT ON COLUMN REF_YES_NO.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_FIRST_TIME_HOMEBUYER IS 'Tình trạng mua nhà lần đầu';
COMMENT ON COLUMN REF_FIRST_TIME_HOMEBUYER.HOMEBUYER_CODE IS 'Mã gốc từ Freddie Mac dùng cho tình trạng mua nhà lần đầu';
COMMENT ON COLUMN REF_FIRST_TIME_HOMEBUYER.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_OCCUPANCY IS 'Mục đích sử dụng nhà thế chấp';
COMMENT ON COLUMN REF_OCCUPANCY.OCCUPANCY_CODE IS 'Mã gốc từ Freddie Mac dùng cho mục đích sử dụng nhà thế chấp';
COMMENT ON COLUMN REF_OCCUPANCY.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_CHANNEL IS 'Kênh giải ngân';
COMMENT ON COLUMN REF_CHANNEL.CHANNEL_CODE IS 'Mã gốc từ Freddie Mac dùng cho kênh giải ngân';
COMMENT ON COLUMN REF_CHANNEL.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_AMORTIZATION_TYPE IS 'Loại lãi suất của khoản vay';
COMMENT ON COLUMN REF_AMORTIZATION_TYPE.AMORTIZATION_CODE IS 'Mã gốc từ Freddie Mac dùng cho loại lãi suất của khoản vay';
COMMENT ON COLUMN REF_AMORTIZATION_TYPE.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_STATE IS 'Bang hoặc vùng lãnh thổ của tài sản bảo đảm';
COMMENT ON COLUMN REF_STATE.STATE_CODE IS 'Mã gốc từ Freddie Mac dùng cho bang hoặc vùng lãnh thổ của tài sản bảo đảm';

COMMENT ON TABLE REF_MSA_METRO_DIVISION IS 'Vùng thống kê đô thị hoặc phân vùng đô thị của tài sản';
COMMENT ON COLUMN REF_MSA_METRO_DIVISION.MSA_CODE IS 'Mã gốc từ Freddie Mac dùng cho vùng thống kê đô thị hoặc phân vùng đô thị của tài sản';

COMMENT ON TABLE REF_POSTAL_CODE IS 'Tiền tố mã bưu chính của tài sản';
COMMENT ON COLUMN REF_POSTAL_CODE.POSTAL_CODE IS 'Mã gốc từ Freddie Mac dùng cho tiền tố mã bưu chính của tài sản';

COMMENT ON TABLE REF_PROPERTY_TYPE IS 'Loại tài sản bảo đảm';
COMMENT ON COLUMN REF_PROPERTY_TYPE.PROPERTY_TYPE_CODE IS 'Mã gốc từ Freddie Mac dùng cho loại tài sản bảo đảm';
COMMENT ON COLUMN REF_PROPERTY_TYPE.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_LOAN_PURPOSE IS 'Mục đích cấp vốn';
COMMENT ON COLUMN REF_LOAN_PURPOSE.PURPOSE_CODE IS 'Mã gốc từ Freddie Mac dùng cho mục đích cấp vốn';
COMMENT ON COLUMN REF_LOAN_PURPOSE.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_SELLER IS 'Tên bên bán khoản vay cho Freddie Mac';
COMMENT ON COLUMN REF_SELLER.SELLER_ID IS 'Khóa nội bộ tự sinh của tên tổ chức được công bố';
COMMENT ON COLUMN REF_SELLER.SELLER_NAME IS 'Tên duy nhất như được Freddie Mac công bố';

COMMENT ON TABLE REF_SERVICER IS 'Tên đơn vị quản lý khoản vay theo tháng';
COMMENT ON COLUMN REF_SERVICER.SERVICER_ID IS 'Khóa nội bộ tự sinh của tên tổ chức được công bố';
COMMENT ON COLUMN REF_SERVICER.SERVICER_NAME IS 'Tên duy nhất như được Freddie Mac công bố';

COMMENT ON TABLE REF_SPECIAL_ELIGIBILITY IS 'Chương trình đủ điều kiện đặc biệt';
COMMENT ON COLUMN REF_SPECIAL_ELIGIBILITY.PROGRAM_CODE IS 'Mã gốc từ Freddie Mac dùng cho chương trình đủ điều kiện đặc biệt';
COMMENT ON COLUMN REF_SPECIAL_ELIGIBILITY.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_VALUATION_METHOD IS 'Phương pháp định giá tài sản bảo đảm';
COMMENT ON COLUMN REF_VALUATION_METHOD.METHOD_CODE IS 'Mã gốc từ Freddie Mac dùng cho phương pháp định giá tài sản bảo đảm';
COMMENT ON COLUMN REF_VALUATION_METHOD.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_DELINQUENCY IS 'Trạng thái quá hạn được công bố theo tháng';
COMMENT ON COLUMN REF_DELINQUENCY.DELINQ_CODE IS 'Mã gốc từ Freddie Mac dùng cho trạng thái quá hạn được công bố theo tháng';
COMMENT ON COLUMN REF_DELINQUENCY.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_DELINQ_BUCKET IS 'Nhóm trạng thái sử dụng khi phân tích danh mục';
COMMENT ON COLUMN REF_DELINQ_BUCKET.BUCKET_CODE IS 'Mã nhóm trạng thái dùng trong phân tích';
COMMENT ON COLUMN REF_DELINQ_BUCKET.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_MODIFICATION IS 'Trạng thái điều chỉnh khoản vay';
COMMENT ON COLUMN REF_MODIFICATION.MOD_FLAG IS 'Mã gốc từ Freddie Mac dùng cho trạng thái điều chỉnh khoản vay';
COMMENT ON COLUMN REF_MODIFICATION.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_PAYMENT_DEFERRAL IS 'Trạng thái hoãn thanh toán';
COMMENT ON COLUMN REF_PAYMENT_DEFERRAL.DEFERRAL_CODE IS 'Mã gốc từ Freddie Mac dùng cho trạng thái hoãn thanh toán';
COMMENT ON COLUMN REF_PAYMENT_DEFERRAL.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_BORROWER_ASSISTANCE IS 'Chương trình hỗ trợ người vay';
COMMENT ON COLUMN REF_BORROWER_ASSISTANCE.ASSISTANCE_CODE IS 'Mã gốc từ Freddie Mac dùng cho chương trình hỗ trợ người vay';
COMMENT ON COLUMN REF_BORROWER_ASSISTANCE.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_MI_CANCELLATION IS 'Trạng thái hủy bảo hiểm thế chấp';
COMMENT ON COLUMN REF_MI_CANCELLATION.MI_CANCELLATION_CODE IS 'Mã gốc từ Freddie Mac dùng cho trạng thái hủy bảo hiểm thế chấp';
COMMENT ON COLUMN REF_MI_CANCELLATION.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE REF_ZERO_BALANCE IS 'Lý do dư nợ về không hoặc khoản vay rời danh mục';
COMMENT ON COLUMN REF_ZERO_BALANCE.ZERO_BALANCE_CODE IS 'Mã gốc từ Freddie Mac dùng cho lý do dư nợ về không hoặc khoản vay rời danh mục';
COMMENT ON COLUMN REF_ZERO_BALANCE.DESCRIPTION IS 'Diễn giải mã';

COMMENT ON TABLE LOAN IS 'Thông tin tại thời điểm giải ngân, mỗi dòng một khoản vay';
COMMENT ON COLUMN LOAN.LOAN_ID
    IS 'Khóa nội bộ tự sinh của khoản vay';
COMMENT ON COLUMN LOAN.LOAN_SEQ_NO
    IS 'Mã khoản vay Freddie Mac';
COMMENT ON COLUMN LOAN.VINTAGE_YEAR
    IS 'Năm giải ngân theo lứa của tệp nguồn';
COMMENT ON COLUMN LOAN.CREDIT_SCORE
    IS 'Điểm tín dụng tại giải ngân, NULL khi không có';
COMMENT ON COLUMN LOAN.FIRST_PAYMENT_DATE
    IS 'Tháng thanh toán đầu tiên';
COMMENT ON COLUMN LOAN.FIRST_TIME_HOMEBUYER_FLAG
    IS 'Mã mua nhà lần đầu';
COMMENT ON COLUMN LOAN.MATURITY_DATE
    IS 'Tháng đáo hạn ban đầu';
COMMENT ON COLUMN LOAN.MSA_METRO_DIVISION
    IS 'Mã vùng thống kê hoặc phân vùng đô thị của tài sản';
COMMENT ON COLUMN LOAN.MI_PCT
    IS 'Tỷ lệ bảo hiểm thế chấp, đơn vị phần trăm';
COMMENT ON COLUMN LOAN.NUM_UNITS
    IS 'Số đơn vị nhà ở dùng làm tài sản bảo đảm';
COMMENT ON COLUMN LOAN.OCCUPANCY_STATUS
    IS 'Mã mục đích sử dụng nhà';
COMMENT ON COLUMN LOAN.ORIG_CLTV
    IS 'Tỷ lệ tổng dư nợ có bảo đảm trên giá trị tài sản lúc giải ngân, đơn vị phần trăm';
COMMENT ON COLUMN LOAN.ORIG_DTI
    IS 'Tỷ lệ nghĩa vụ nợ trên thu nhập lúc giải ngân, đơn vị phần trăm';
COMMENT ON COLUMN LOAN.ORIG_UPB
    IS 'Dư nợ gốc tại giải ngân theo công bố, USD';
COMMENT ON COLUMN LOAN.ORIG_LTV
    IS 'Tỷ lệ dư nợ khoản vay trên giá trị tài sản lúc giải ngân, đơn vị phần trăm';
COMMENT ON COLUMN LOAN.ORIG_RATE
    IS 'Lãi suất tại giải ngân, đơn vị phần trăm';
COMMENT ON COLUMN LOAN.CHANNEL
    IS 'Mã kênh giải ngân';
COMMENT ON COLUMN LOAN.PREPAYMENT_PENALTY_FLAG
    IS 'Cờ có phạt trả trước hạn';
COMMENT ON COLUMN LOAN.AMORTIZATION_TYPE
    IS 'Mã loại lãi suất dùng để khấu hao khoản vay';
COMMENT ON COLUMN LOAN.PROPERTY_STATE
    IS 'Mã bang hoặc vùng lãnh thổ của tài sản bảo đảm';
COMMENT ON COLUMN LOAN.PROPERTY_TYPE
    IS 'Mã loại tài sản bảo đảm';
COMMENT ON COLUMN LOAN.POSTAL_CODE
    IS 'Ba chữ số đầu mã bưu chính được công bố';
COMMENT ON COLUMN LOAN.LOAN_PURPOSE
    IS 'Mã mục đích khoản vay';
COMMENT ON COLUMN LOAN.ORIG_TERM
    IS 'Kỳ hạn theo hợp đồng tại giải ngân, tính theo tháng';
COMMENT ON COLUMN LOAN.NUM_BORROWERS
    IS 'Số người vay của khoản vay';
COMMENT ON COLUMN LOAN.SELLER_ID
    IS 'Khóa nội bộ của bên bán khoản vay';
COMMENT ON COLUMN LOAN.SUPER_CONFORMING_FLAG
    IS 'Cờ khoản vay thuộc diện Super Conforming';
COMMENT ON COLUMN LOAN.PRE_HARP_LOAN_SEQ_NO
    IS 'Mã nguồn của khoản vay trước tái cấp vốn HARP';
COMMENT ON COLUMN LOAN.SPECIAL_ELIGIBILITY_PROGRAM
    IS 'Mã chương trình đủ điều kiện đặc biệt';
COMMENT ON COLUMN LOAN.HARP_INDICATOR
    IS 'Cờ tái cấp vốn HARP';
COMMENT ON COLUMN LOAN.PROPERTY_VALUATION_METHOD
    IS 'Mã phương pháp định giá tài sản';
COMMENT ON COLUMN LOAN.INTEREST_ONLY_INDICATOR
    IS 'Cờ có giai đoạn chỉ trả lãi';
COMMENT ON COLUMN LOAN.VANTAGESCORE_4
    IS 'Điểm VantageScore 4.0 tại giải ngân, NULL khi không có';

COMMENT ON TABLE LOAN_MONTH IS 'Lịch sử khoản vay tại từng tháng báo cáo';
COMMENT ON COLUMN LOAN_MONTH.LOAN_ID
    IS 'Khóa khoản vay được theo dõi';
COMMENT ON COLUMN LOAN_MONTH.PERIOD
    IS 'Ngày đầu tháng báo cáo';
COMMENT ON COLUMN LOAN_MONTH.CURRENT_UPB
    IS 'Dư nợ gốc hiện hành theo công bố, USD';
COMMENT ON COLUMN LOAN_MONTH.DELINQ_CODE
    IS 'Mã quá hạn gốc của Freddie Mac';
COMMENT ON COLUMN LOAN_MONTH.DELINQ_MONTHS
    IS 'Số tháng quá hạn suy ra từ mã số, NULL với RA hoặc XX';
COMMENT ON COLUMN LOAN_MONTH.LOAN_AGE
    IS 'Tuổi khoản vay theo tháng, có thể tính lại khi điều chỉnh';
COMMENT ON COLUMN LOAN_MONTH.REMAINING_MONTHS
    IS 'Số tháng còn lại tới khi đáo hạn theo hợp đồng hiện hành';
COMMENT ON COLUMN LOAN_MONTH.DEFECT_SETTLEMENT_DATE
    IS 'Tháng xác nhận lỗi thẩm định hoặc quản lý khoản vay';
COMMENT ON COLUMN LOAN_MONTH.MOD_FLAG
    IS 'Mã điều chỉnh trong kỳ hoặc kỳ trước';
COMMENT ON COLUMN LOAN_MONTH.CURRENT_RATE
    IS 'Lãi suất hiện hành, đơn vị phần trăm';
COMMENT ON COLUMN LOAN_MONTH.NON_INTEREST_BEARING_UPB
    IS 'Phần dư nợ gốc không tính lãi theo công bố, USD';
COMMENT ON COLUMN LOAN_MONTH.LAST_PAID_INSTALLMENT_DATE
    IS 'Tháng đến hạn của kỳ thanh toán gần nhất đã được trả';
COMMENT ON COLUMN LOAN_MONTH.CUM_MOD_COSTS
    IS 'Chi phí điều chỉnh lũy kế do nguồn công bố, USD';
COMMENT ON COLUMN LOAN_MONTH.INTEREST_RATE_STEP_INDICATOR
    IS 'Cờ lãi suất bậc thang sau điều chỉnh';
COMMENT ON COLUMN LOAN_MONTH.PAYMENT_DEFERRAL_FLAG
    IS 'Mã hoãn thanh toán trong kỳ hoặc kỳ trước';
COMMENT ON COLUMN LOAN_MONTH.ELTV
    IS 'Tỷ lệ dư nợ trên giá trị tài sản ước tính, đơn vị phần trăm';
COMMENT ON COLUMN LOAN_MONTH.DELINQUENCY_DUE_TO_DISASTER
    IS 'Cờ quá hạn do thiên tai';
COMMENT ON COLUMN LOAN_MONTH.BORROWER_ASSISTANCE_PLAN
    IS 'Mã chương trình hỗ trợ người vay';
COMMENT ON COLUMN LOAN_MONTH.CURRENT_PERIOD_MOD_COSTS
    IS 'Chi phí điều chỉnh trong kỳ do nguồn công bố, USD';
COMMENT ON COLUMN LOAN_MONTH.INTEREST_BEARING_UPB
    IS 'Phần dư nợ gốc có tính lãi theo công bố, USD';
COMMENT ON COLUMN LOAN_MONTH.MI_CANCELLATION_INDICATOR
    IS 'Cờ hủy bảo hiểm thế chấp';
COMMENT ON COLUMN LOAN_MONTH.SERVICER_ID
    IS 'Khóa nội bộ đơn vị quản lý khoản vay tại kỳ báo cáo';
COMMENT ON COLUMN LOAN_MONTH.BANKRUPTCY_CRAMDOWN_COSTS
    IS 'Chi phí giảm nghĩa vụ nợ theo phán quyết phá sản được báo cáo trong kỳ, USD';

COMMENT ON TABLE LOAN_TERMINATION IS 'Sự kiện về dư nợ không của khoản vay';
COMMENT ON COLUMN LOAN_TERMINATION.LOAN_ID
    IS 'Khoản vay có sự kiện về dư nợ không';
COMMENT ON COLUMN LOAN_TERMINATION.ZERO_BALANCE_CODE
    IS 'Mã gốc chỉ lý do dư nợ về không';
COMMENT ON COLUMN LOAN_TERMINATION.ZERO_BALANCE_DATE
    IS 'Ngày đầu tháng có hiệu lực của sự kiện';
COMMENT ON COLUMN LOAN_TERMINATION.REMOVAL_UPB
    IS 'Dư nợ gốc ngay trước sự kiện dư nợ về không, USD';
COMMENT ON COLUMN LOAN_TERMINATION.LOSS_ELIGIBLE_LOAN_ID
    IS 'Khóa tham chiếu tổn thất, có giá trị khi mã kết thúc là 02, 03, 09 hoặc 15';

COMMENT ON TABLE LOAN_LOSS IS 'Số liệu tổn thất và các cấu phần của khoản vay đủ điều kiện công bố';
COMMENT ON COLUMN LOAN_LOSS.LOAN_ID
    IS 'Khóa khoản vay có số liệu tổn thất';
COMMENT ON COLUMN LOAN_LOSS.MI_RECOVERIES
    IS 'Khoản thu hồi từ bảo hiểm thế chấp theo dấu nguồn, USD';
COMMENT ON COLUMN LOAN_LOSS.NET_SALES_PROCEEDS
    IS 'Số tiền thu ròng khi bán tài sản theo dấu nguồn, USD';
COMMENT ON COLUMN LOAN_LOSS.NON_MI_RECOVERIES
    IS 'Khoản thu hồi ngoài bảo hiểm thế chấp theo dấu nguồn, USD';
COMMENT ON COLUMN LOAN_LOSS.TOTAL_EXPENSES
    IS 'Tổng chi phí xử lý do nguồn công bố, USD';
COMMENT ON COLUMN LOAN_LOSS.LEGAL_COSTS
    IS 'Chi phí pháp lý theo dấu nguồn, USD';
COMMENT ON COLUMN LOAN_LOSS.MAINTENANCE_PRESERVATION_COSTS
    IS 'Chi phí bảo trì và bảo quản tài sản theo dấu nguồn, USD';
COMMENT ON COLUMN LOAN_LOSS.TAXES_AND_INSURANCE
    IS 'Thuế và bảo hiểm liên quan tới xử lý tài sản, USD';
COMMENT ON COLUMN LOAN_LOSS.MISC_EXPENSES
    IS 'Các chi phí xử lý khác theo dấu nguồn, USD';
COMMENT ON COLUMN LOAN_LOSS.DELINQUENT_ACCRUED_INTEREST
    IS 'Lãi quá hạn đã tích lũy theo công bố, USD';
COMMENT ON COLUMN LOAN_LOSS.ACTUAL_LOSS
    IS 'Tổn thất thực tế do Freddie Mac công bố, số âm là khoản lãi, USD';
