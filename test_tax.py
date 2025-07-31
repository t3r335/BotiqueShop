#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for ProBot Tax Calculator
"""

from bot.utils.probot_tax import ProBotTax

def test_tax_calculator():
    """Test the ProBot tax calculator with various amounts"""
    
    test_cases = [
        "250k",      # 250,000
        "1m",        # 1,000,000
        "50000",     # 50,000
        "5k",        # 5,000
        "500",       # 500
        "1.5m",      # 1,500,000
        "999999",    # 999,999
    ]
    
    print("🧮 **ProBot Tax Calculator Test**\n")
    
    for amount in test_cases:
        try:
            original, rate, tax, final = ProBotTax.calculate_tax(amount)
            
            print(f"💰 **Amount:** {amount}")
            print(f"   Original: {ProBotTax.format_amount(original)} credits")
            print(f"   Tax Rate: {rate * 100:.0f}%")
            print(f"   Tax Amount: {ProBotTax.format_amount(tax)} credits")
            print(f"   Final Amount: {ProBotTax.format_amount(final)} credits")
            print("   " + "-" * 50)
            
        except Exception as e:
            print(f"❌ Error with {amount}: {e}")
    
    print("\n🔄 **Reverse Calculation Test**")
    reverse_test = "306000"  # Should be around 250k original
    try:
        original, rate, tax, final = ProBotTax.reverse_calculate(reverse_test)
        print(f"Final Amount: {ProBotTax.format_amount(final)} credits")
        print(f"Original Amount: {ProBotTax.format_amount(original)} credits")
        print(f"Tax Rate: {rate * 100:.0f}%")
        print(f"Tax Amount: {ProBotTax.format_amount(tax)} credits")
    except Exception as e:
        print(f"❌ Reverse calculation error: {e}")

if __name__ == "__main__":
    test_tax_calculator()