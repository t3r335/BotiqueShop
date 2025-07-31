#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test ProBot Credit Transfer Tax System
"""

from bot.utils.probot_tax import ProBotTax

def test_credit_transfer_tax():
    """Test the ProBot credit transfer tax system"""
    
    amounts = ["500", "2k", "7k", "15k", "30k", "75k", "150k", "300k", "600k", "900k", "1.5m"]
    
    print("💳 **ProBot Credit Transfer Tax System Test**\n")
    
    for amount in amounts:
        try:
            original, rate, tax, final = ProBotTax.calculate_tax(amount)
            
            print(f"💰 **{amount}** → {ProBotTax.format_amount(original)} credits")
            print(f"📊 Tax Rate: {rate * 100:.0f}% | Tax: {ProBotTax.format_amount(tax)} | Total: {ProBotTax.format_amount(final)}")
            print(f"-tax: **{ProBotTax.format_amount(original)}** + **{ProBotTax.format_amount(tax)}** = **{ProBotTax.format_amount(final)}**")
            print(f"-t: **{ProBotTax.format_amount(final)}**")
            print("-" * 60)
            
        except Exception as e:
            print(f"❌ Error with {amount}: {e}")

if __name__ == "__main__":
    test_credit_transfer_tax()