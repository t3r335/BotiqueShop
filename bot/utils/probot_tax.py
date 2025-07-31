# -*- coding: utf-8 -*-
"""
ProBot Tax Calculator - نظام حساب الضرائب مثل ProBot
"""

import re
from typing import Union, Tuple

class ProBotTax:
    """فئة حساب الضرائب مثل ProBot"""
    
    # نظام ضرائب تحويل الكريديت (مثل ProBot)
    TRANSFER_TAX_BRACKETS = [
        (1000000, 0.20),      # 1M+ - 20%
        (750000, 0.18),       # 750k-999k - 18%
        (500000, 0.16),       # 500k-749k - 16%
        (250000, 0.14),       # 250k-499k - 14%
        (100000, 0.12),       # 100k-249k - 12%
        (50000, 0.10),        # 50k-99k - 10%
        (25000, 0.08),        # 25k-49k - 8%
        (10000, 0.06),        # 10k-24k - 6%
        (5000, 0.04),         # 5k-9k - 4%
        (1000, 0.02),         # 1k-4k - 2%
        (0, 0.01)             # أقل من 1k - 1%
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
        
        # العثور على نسبة الضريبة المناسبة حسب نظام تحويل الكريديت
        tax_rate = 0.01  # النسبة الافتراضية
        for min_amount, rate in ProBotTax.TRANSFER_TAX_BRACKETS:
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
**💳 ضريبة تحويل الكريديت**

💰 **المبلغ:** `{ProBotTax.format_amount(original)}` كريدت
📊 **الضريبة ({rate * 100:.0f}%):** `{ProBotTax.format_amount(tax)}` كريدت
💸 **المطلوب:** `{ProBotTax.format_amount(final)}` كريدت

📋 **نظام الضرائب:**
• 1k-4k: 2% | 5k-9k: 4% | 10k-24k: 6%
• 25k-49k: 8% | 50k-99k: 10% | 100k-249k: 12%
• 250k-499k: 14% | 500k-749k: 16% | 750k-999k: 18%
• 1M+: 20%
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
        
        # محاولة العثور على المبلغ الأصلي باستخدام نظام تحويل الكريديت
        for min_amount, rate in ProBotTax.TRANSFER_TAX_BRACKETS:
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
        rate = 0.01
        original_estimate = int(final_amount / (1 + rate))
        tax_amount = int(original_estimate * rate)
        calculated_final = original_estimate + tax_amount
        
        return original_estimate, rate, tax_amount, calculated_final