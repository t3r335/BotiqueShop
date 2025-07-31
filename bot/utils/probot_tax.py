# -*- coding: utf-8 -*-
"""
ProBot Tax Calculator - نظام حساب الضرائب مثل ProBot
"""

import re
from typing import Union, Tuple

class ProBotTax:
    """فئة حساب الضرائب مثل ProBot"""
    
    # نسب الضرائب لكل فئة مبلغ (مثل ProBot)
    TAX_BRACKETS = [
        (1000000, 0.20),      # أكثر من مليون - 20%
        (100000, 0.15),       # 100k - 999k - 15%
        (10000, 0.10),        # 10k - 99k - 10%
        (1000, 0.05),         # 1k - 9k - 5%
        (0, 0.02)             # أقل من 1000 - 2%
    ]
    
    @staticmethod
    def parse_amount(amount_str: str) -> Union[int, None]:
        """تحليل المبلغ وتحويل الاختصارات مثل k, m"""
        if not amount_str:
            return None
            
        # إزالة المسافات والفواصل
        amount_str = amount_str.replace(" ", "").replace(",", "").lower()
        
        # البحث عن الأرقام والاختصارات
        pattern = r'^(\d+(?:\.\d+)?)\s*([km]?)$'
        match = re.match(pattern, amount_str)
        
        if not match:
            # محاولة تحليل رقم عادي
            try:
                return int(float(amount_str))
            except ValueError:
                return None
        
        number = float(match.group(1))
        unit = match.group(2)
        
        # تحويل الاختصارات
        if unit == 'k':
            return int(number * 1000)
        elif unit == 'm':
            return int(number * 1000000)
        else:
            return int(number)
    
    @staticmethod
    def calculate_tax(amount: Union[int, str]) -> Tuple[int, float, int, int]:
        """
        حساب الضريبة على المبلغ
        Returns: (original_amount, tax_rate, tax_amount, final_amount)
        """
        if isinstance(amount, str):
            parsed_amount = ProBotTax.parse_amount(amount)
            if parsed_amount is None:
                raise ValueError("مبلغ غير صالح")
            amount = parsed_amount
        
        # العثور على نسبة الضريبة المناسبة
        tax_rate = 0.02  # النسبة الافتراضية
        for min_amount, rate in ProBotTax.TAX_BRACKETS:
            if amount >= min_amount:
                tax_rate = rate
                break
        
        # حساب الضريبة والمبلغ النهائي
        tax_amount = int(amount * tax_rate)
        final_amount = amount + tax_amount
        
        return amount, tax_rate, tax_amount, final_amount
    
    @staticmethod
    def format_amount(amount: int) -> str:
        """تنسيق المبلغ بالفواصل"""
        return f"{amount:,}"
    
    @staticmethod
    def get_tax_info(amount: Union[int, str]) -> str:
        """الحصول على معلومات الضريبة كنص منسق"""
        try:
            original, rate, tax, final = ProBotTax.calculate_tax(amount)
            
            info = f"""
**💰 حاسبة الضرائب - ProBot Style**

🔸 **المبلغ الأصلي:** `{ProBotTax.format_amount(original)}` كريدت
🔸 **نسبة الضريبة:** `{rate * 100:.0f}%`
🔸 **مبلغ الضريبة:** `{ProBotTax.format_amount(tax)}` كريدت
🔸 **المبلغ النهائي:** `{ProBotTax.format_amount(final)}` كريدت

📊 **الفئات الضريبية:**
• أقل من 1,000: 2%
• 1,000 - 9,999: 5%
• 10,000 - 99,999: 10%
• 100,000 - 999,999: 15%
• 1,000,000+: 20%
            """.strip()
            
            return info
            
        except ValueError as e:
            return f"❌ {str(e)}"
    
    @staticmethod
    def reverse_calculate(final_amount: Union[int, str]) -> Tuple[int, float, int, int]:
        """
        حساب المبلغ الأصلي من المبلغ النهائي (عكسي)
        Returns: (original_amount, tax_rate, tax_amount, final_amount)
        """
        if isinstance(final_amount, str):
            parsed_amount = ProBotTax.parse_amount(final_amount)
            if parsed_amount is None:
                raise ValueError("مبلغ غير صالح")
            final_amount = parsed_amount
        
        # محاولة العثور على المبلغ الأصلي
        for min_amount, rate in ProBotTax.TAX_BRACKETS:
            # حساب المبلغ الأصلي المحتمل
            original_estimate = int(final_amount / (1 + rate))
            
            # التحقق من صحة التقدير
            if original_estimate >= min_amount:
                tax_amount = int(original_estimate * rate)
                calculated_final = original_estimate + tax_amount
                
                # إذا كان التقدير قريب من المبلغ النهائي
                if abs(calculated_final - final_amount) <= 1:
                    return original_estimate, rate, tax_amount, calculated_final
        
        # إذا لم نجد تطابق دقيق، استخدم النسبة الافتراضية
        rate = 0.02
        original_estimate = int(final_amount / (1 + rate))
        tax_amount = int(original_estimate * rate)
        calculated_final = original_estimate + tax_amount
        
        return original_estimate, rate, tax_amount, calculated_final