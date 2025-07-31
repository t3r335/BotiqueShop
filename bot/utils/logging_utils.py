import discord
from datetime import datetime
import logging
from typing import Optional, Dict, Any

class LoggingManager:
    """Logging utilities for the Discord store bot"""
    
    def __init__(self, bot):
        self.bot = bot
    
    async def log_ticket_action(self, action: str, ticket_data: Dict[str, Any], user: discord.Member = None):
        """Log ticket actions to ticket logs channel"""
        try:
            logs_channel_id = self.bot.config.get('ticket_logs_channel_id')
            if not logs_channel_id:
                return
            
            logs_channel = self.bot.get_channel(logs_channel_id)
            if not logs_channel:
                return
            
            embed = discord.Embed(
                title=f"🎫 {action}",
                color=discord.Color.blue() if action == "فتح تذكرة" else discord.Color.red(),
                timestamp=datetime.utcnow()
            )
            
            if action == "فتح تذكرة":
                embed.add_field(
                    name="العميل",
                    value=f"<@{ticket_data['customer_id']}> (ID: {ticket_data['customer_id']})",
                    inline=False
                )
                embed.add_field(
                    name="القناة",
                    value=f"<#{ticket_data['channel_id']}>",
                    inline=False
                )
            elif action == "إغلاق تذكرة":
                embed.add_field(
                    name="القناة",
                    value=ticket_data.get('channel_name', 'غير محدد'),
                    inline=False
                )
                if user:
                    embed.add_field(
                        name="تم الإغلاق بواسطة",
                        value=f"{user.mention} (ID: {user.id})",
                        inline=False
                    )
            
            await logs_channel.send(embed=embed)
            
        except Exception as e:
            logging.error(f"خطأ في تسجيل إجراء التذكرة: {e}")
    
    async def log_sale(self, sale_data: Dict[str, Any]):
        """Log sale to sales logs channel"""
        try:
            logs_channel_id = self.bot.config.get('sales_logs_channel_id')
            if not logs_channel_id:
                return
            
            logs_channel = self.bot.get_channel(logs_channel_id)
            if not logs_channel:
                return
            
            embed = discord.Embed(
                title="📈 عملية بيع ناجحة!",
                color=discord.Color.green(),
                timestamp=datetime.utcnow()
            )
            
            embed.add_field(
                name="المنتج",
                value=sale_data['product_name'],
                inline=True
            )
            
            embed.add_field(
                name="السعر",
                value=f"${sale_data['price']:.2f}",
                inline=True
            )
            
            embed.add_field(
                name="المشتري",
                value=f"<@{sale_data['customer_id']}> (ID: {sale_data['customer_id']})",
                inline=False
            )
            
            embed.add_field(
                name="البائع",
                value=f"<@{sale_data['staff_id']}> (ID: {sale_data['staff_id']})",
                inline=False
            )
            
            if sale_data.get('ticket_name'):
                embed.add_field(
                    name="رقم التذكرة",
                    value=sale_data['ticket_name'],
                    inline=True
                )
            
            embed.add_field(
                name="النقاط المكتسبة",
                value=f"{sale_data['points_awarded']} نقطة",
                inline=True
            )
            
            if sale_data.get('payment_method'):
                embed.add_field(
                    name="طريقة الدفع",
                    value=sale_data['payment_method'],
                    inline=True
                )
            
            await logs_channel.send(embed=embed)
            
        except Exception as e:
            logging.error(f"خطأ في تسجيل البيعة: {e}")
    
    async def log_feedback(self, user: discord.Member, feedback_content: str):
        """Log feedback submission"""
        try:
            feedback_channel_id = self.bot.config.get('feedback_channel_id')
            if not feedback_channel_id:
                return
            
            feedback_channel = self.bot.get_channel(feedback_channel_id)
            if not feedback_channel:
                return
            
            # Create embed for feedback
            embed = discord.Embed(
                description=feedback_content,
                color=discord.Color.gold(),
                timestamp=datetime.utcnow()
            )
            
            embed.set_footer(
                text=f"التقييم بواسطة: {user.display_name} ({user.name})",
                icon_url=user.display_avatar.url
            )
            
            await feedback_channel.send(embed=embed)
            
            # Award point for feedback
            await self.bot.db.update_user_points(user.id, 1, user.display_name)
            
        except Exception as e:
            logging.error(f"خطأ في تسجيل التقييم: {e}")
    
    async def log_system_event(self, event: str, details: str):
        """Log system events"""
        try:
            logs_channel_id = self.bot.config.get('ticket_logs_channel_id')  # Use ticket logs for system events
            if not logs_channel_id:
                return
            
            logs_channel = self.bot.get_channel(logs_channel_id)
            if not logs_channel:
                return
            
            embed = discord.Embed(
                title=f"🔧 {event}",
                description=details,
                color=discord.Color.orange(),
                timestamp=datetime.utcnow()
            )
            
            await logs_channel.send(embed=embed)
            
        except Exception as e:
            logging.error(f"خطأ في تسجيل حدث النظام: {e}")

def setup_logging(bot):
    """Setup logging manager for bot"""
    bot.logging_manager = LoggingManager(bot)
    logging.info("تم إعداد مدير التسجيل")
