#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
اختبار نظام الضريبة الجديد بدون بريفكس
"""

from bot.utils.probot_tax import ProBotTax

def test_new_tax_system():
    """اختبار النظام الجديد لأمر الضريبة"""
    print("💰 **نظام الضريبة الجديد - بدون بريفكس**\n")
    
    test_amounts = ["1k", "5k", "10k", "50k", "100k", "500k", "1m"]
    
    print("🔤 **طريقة الاستخدام الجديدة:**")
    print("tax 10k  → المبلغ المطلوب للتحويل")
    print("-t 10k   → المبلغ المطلوب للتحويل")
    print()
    
    for amount in test_amounts:
        original, rate, tax, final = ProBotTax.calculate_tax(amount)
        
        print(f"📊 **{amount.upper()}** ({ProBotTax.format_amount(original)} كريديت)")
        print(f"   tax {amount}  → **{ProBotTax.format_amount(final)}** (احول هذا المبلغ)")
        print(f"   -t {amount}   → **{ProBotTax.format_amount(final)}** (نفس الناتج)")
        print()

def test_permissions():
    """اختبار صلاحيات الاستخدام"""
    print("🔐 **صلاحيات استخدام أوامر الضريبة:**\n")
    
    scenarios = [
        {
            "channel": "ticket-12345",
            "user_roles": ["Member"],
            "description": "عضو عادي في تكت"
        },
        {
            "channel": "general",
            "user_roles": ["Member"],
            "description": "عضو عادي في قناة عامة"
        },
        {
            "channel": "general", 
            "user_roles": ["Administration"],
            "description": "إداري في قناة عامة"
        },
        {
            "channel": "staff-room",
            "user_roles": ["Staff"],
            "description": "طاقم في قناة الطاقم (مضافة للقائمة)"
        }
    ]
    
    allowed_channels = [333333333]  # staff-room ID
    
    for scenario in scenarios:
        is_ticket = scenario["channel"].startswith('ticket-')
        is_allowed_channel = scenario["channel"] == "staff-room"  # محاكاة
        has_admin_role = any(role.lower() in ['administration', 'administrator', 'admin'] 
                           for role in scenario["user_roles"])
        
        can_use = is_ticket or is_allowed_channel or has_admin_role
        
        status = "✅ مسموح" if can_use else "❌ محظور"
        
        print(f"📋 **{scenario['description']}**")
        print(f"   القناة: {scenario['channel']}")
        print(f"   الرتب: {', '.join(scenario['user_roles'])}")
        print(f"   النتيجة: {status}")
        print()

if __name__ == "__main__":
    test_new_tax_system()
    print("=" * 50)
    test_permissions()