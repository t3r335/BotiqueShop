#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
اختبار تقييد أوامر الضريبة للقنوات المحددة والتكت
"""

import asyncio
from bot.utils.probot_tax import ProBotTax

class MockChannel:
    def __init__(self, name, channel_id):
        self.name = name
        self.id = channel_id

class MockContext:
    def __init__(self, channel):
        self.channel = channel

def test_channel_restrictions():
    """اختبار نظام تقييد القنوات"""
    print("🔒 **اختبار تقييد أوامر الضريبة للقنوات**\n")
    
    # قنوات مختلفة للاختبار
    test_channels = [
        MockChannel("ticket-12345", 123456789),      # تكت (مسموح)
        MockChannel("ticket-67890", 987654321),      # تكت آخر (مسموح)
        MockChannel("general", 111111111),           # عام (غير مسموح)
        MockChannel("bot-commands", 222222222),      # أوامر (غير مسموح)
        MockChannel("staff-room", 333333333),        # طاقم (غير مسموح)
    ]
    
    # قائمة القنوات المسموح بها (فارغة في البداية)
    allowed_channels = []
    
    for channel in test_channels:
        # محاكاة شروط الأمر
        is_ticket = channel.name.startswith('ticket-')
        is_allowed = channel.id in allowed_channels
        can_use_tax = is_ticket or is_allowed
        
        status = "✅ مسموح" if can_use_tax else "❌ محظور"
        reason = "تكت" if is_ticket else ("قناة مسموح بها" if is_allowed else "قناة غير مسموح بها")
        
        print(f"📋 **{channel.name}** (ID: {channel.id})")
        print(f"   الحالة: {status}")
        print(f"   السبب: {reason}")
        print()
    
    # اختبار مع إضافة بعض القنوات للقائمة المسموح بها
    print("🔧 **إضافة قنوات للقائمة المسموح بها:**")
    allowed_channels = [222222222, 333333333]  # bot-commands و staff-room
    print(f"القنوات المضافة: {allowed_channels}\n")
    
    for channel in test_channels:
        is_ticket = channel.name.startswith('ticket-')
        is_allowed = channel.id in allowed_channels
        can_use_tax = is_ticket or is_allowed
        
        status = "✅ مسموح" if can_use_tax else "❌ محظور"
        if is_ticket:
            reason = "تكت"
        elif is_allowed:
            reason = "قناة مسموح بها"
        else:
            reason = "قناة غير مسموح بها"
        
        print(f"📋 **{channel.name}** (ID: {channel.id})")
        print(f"   الحالة: {status}")
        print(f"   السبب: {reason}")
        print()

def test_tax_output():
    """اختبار مخرجات أمر الضريبة المبسط"""
    print("💰 **اختبار مخرجات أمر الضريبة:**\n")
    
    test_amounts = ["1k", "10k", "100k", "1m"]
    
    for amount in test_amounts:
        original, rate, tax, final = ProBotTax.calculate_tax(amount)
        
        # المخرج الجديد - الضريبة فقط
        tax_only = f"**{ProBotTax.format_amount(tax)}**"
        
        # المخرج للمقارنة
        print(f"المبلغ: {ProBotTax.format_amount(original)}")
        print(f"أمر -tax: {tax_only}")
        print(f"أمر -t: **{ProBotTax.format_amount(final)}**")
        print("-" * 30)

if __name__ == "__main__":
    test_channel_restrictions()
    print("=" * 50)
    test_tax_output()