#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test simple tax commands
"""

from bot.utils.probot_tax import ProBotTax

def test_simple_commands():
    """Test the simplified tax commands"""
    
    amounts = ["250k", "1m", "50k", "5k"]
    
    print("🔥 **Simplified Tax Commands Test**\n")
    
    for amount in amounts:
        original, rate, tax, final = ProBotTax.calculate_tax(amount)
        
        # -tax command output (shows calculation)
        tax_output = f"**{ProBotTax.format_amount(original)}** + **{ProBotTax.format_amount(tax)}** = **{ProBotTax.format_amount(final)}**"
        
        # -t command output (just final amount)
        t_output = f"**{ProBotTax.format_amount(final)}**"
        
        print(f"Input: {amount}")
        print(f"-tax: {tax_output}")
        print(f"-t: {t_output}")
        print("-" * 40)

if __name__ == "__main__":
    test_simple_commands()