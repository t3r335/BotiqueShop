import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
import logging
from bot.emojis import Emojis

class SlashCommands(commands.Cog):
    """Slash commands for the Discord store bot"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="shop", description="عرض لوحة المتجر الرئيسية")
    async def shop(self, interaction: discord.Interaction):
        """Display main store panel"""
        try:
            from bot.views.store_views import StoreView
            
            embed = discord.Embed(
                title=f"{Emojis.STORE} مرحباً بك في متجرنا",
                description="اضغط على الزر أدناه لفتح تذكرة شراء جديدة والبدء في رحلة التسوق!",
                color=discord.Color.blue()
            )
            
            embed.add_field(
                name="📋 المنتجات المتوفرة",
                value="• تصميم\n• نيترو\n• حسابات\n• أخرى",
                inline=True
            )
            
            embed.add_field(
                name="💳 طرق الدفع",
                value="• Credit\n• PayPal\n• تحويل بنكي",
                inline=True
            )
            
            embed.add_field(
                name="🎁 نظام النقاط",
                value="احصل على نقاط مع كل عملية شراء!\nكل 1$ = 1 نقطة",
                inline=False
            )
            
            embed.set_footer(text="استخدم /points لعرض رصيدك من النقاط")
            
            view = StoreView()
            await interaction.response.send_message(embed=embed, view=view)
            
        except Exception as e:
            logging.error(f"خطأ في أمر shop: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء عرض المتجر. يرجى المحاولة مرة أخرى.",
                ephemeral=True
            )
    
    @app_commands.command(name="points", description="عرض رصيد النقاط الخاص بك")
    async def points(self, interaction: discord.Interaction):
        """Display user's points balance"""
        try:
            user_points = await self.bot.db.get_user_points(interaction.user.id)
            
            embed = discord.Embed(
                title="🎁 رصيد النقاط",
                description=f"**رصيدك الحالي: {user_points} نقطة**",
                color=discord.Color.gold()
            )
            
            embed.add_field(
                name="💡 كيفية كسب النقاط",
                value="• كل 1$ من المشتريات = 1 نقطة\n• كل تقييم = 1 نقطة",
                inline=False
            )
            
            embed.add_field(
                name="🎯 استخدام النقاط",
                value="يمكن استخدام النقاط كخصم على المشتريات المستقبلية",
                inline=False
            )
            
            embed.set_footer(text=f"المستخدم: {interaction.user.display_name}")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logging.error(f"خطأ في أمر points: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء جلب رصيد النقاط.",
                ephemeral=True
            )
    
    @app_commands.command(name="setup", description="إعداد البوت للمرة الأولى (للإدارة فقط)")
    @app_commands.describe(
        ticket_category="قسم التذاكر",
        ticket_logs_channel="قناة لوق التذاكر",
        sales_logs_channel="قناة لوق المبيعات",
        feedback_channel="قناة التقييمات",
        staff_role="رتبة فريق العمل",
        admin_role="رتبة الإدارة",
        shop_channel="قناة المتجر",
        tax_percentage="نسبة الضريبة المئوية"
    )
    async def setup(
        self,
        interaction: discord.Interaction,
        ticket_category: discord.CategoryChannel,
        ticket_logs_channel: discord.TextChannel,
        sales_logs_channel: discord.TextChannel,
        staff_role: discord.Role,
        shop_channel: discord.TextChannel,
        feedback_channel: Optional[discord.TextChannel] = None,
        admin_role: Optional[discord.Role] = None,
        tax_percentage: Optional[float] = 5.0
    ):
        """Setup bot configuration (Admin only)"""
        try:
            # Check permissions - fix for guild_permissions access
            member = interaction.guild.get_member(interaction.user.id)
            if not member or not member.guild_permissions.administrator:
                await interaction.response.send_message(
                    "❌ هذا الأمر مخصص للإدارة فقط.",
                    ephemeral=True
                )
                return
            
            await interaction.response.defer(ephemeral=True)
            
            # Update configuration
            config_updates = {
                'ticket_category': ticket_category,
                'ticket_logs_channel': ticket_logs_channel,
                'sales_logs_channel': sales_logs_channel,
                'staff_role': staff_role,
                'shop_channel': shop_channel,
                'tax_percentage': tax_percentage
            }
            
            if feedback_channel:
                config_updates['feedback_channel'] = feedback_channel
            
            if admin_role:
                config_updates['admin_role'] = admin_role
            
            success = self.bot.config.update_setup(**config_updates)
            
            if not success:
                await interaction.followup.send("❌ فشل في حفظ الإعدادات.")
                return
            
            # Send store panel to shop channel
            from bot.views.store_views import StoreView
            
            embed = discord.Embed(
                title="🛒 مرحباً بك في متجرنا",
                description="اضغط على الزر أدناه لفتح تذكرة شراء جديدة والبدء في رحلة التسوق!",
                color=discord.Color.blue()
            )
            
            embed.add_field(
                name="📋 المنتجات المتوفرة",
                value="• تصميم\n• نيترو\n• حسابات\n• أخرى",
                inline=True
            )
            
            embed.add_field(
                name="💳 طرق الدفع",
                value="• Credit\n• PayPal\n• تحويل بنكي",
                inline=True
            )
            
            embed.add_field(
                name="🎁 نظام النقاط",
                value="احصل على نقاط مع كل عملية شراء!\nكل 1$ = 1 نقطة",
                inline=False
            )
            
            embed.set_footer(text="استخدم /points لعرض رصيدك من النقاط")
            
            view = StoreView()
            await shop_channel.send(embed=embed, view=view)
            
            # Send confirmation
            setup_embed = discord.Embed(
                title="✅ تم إعداد البوت بنجاح!",
                color=discord.Color.green()
            )
            
            setup_embed.add_field(
                name="الإعدادات المحفوظة",
                value=f"""
                **قسم التذاكر:** {ticket_category.mention}
                **لوق التذاكر:** {ticket_logs_channel.mention}
                **لوق المبيعات:** {sales_logs_channel.mention}
                **رتبة فريق العمل:** {staff_role.mention}
                **قناة المتجر:** {shop_channel.mention}
                **نسبة الضريبة:** {tax_percentage}%
                """,
                inline=False
            )
            
            if feedback_channel:
                setup_embed.add_field(
                    name="قناة التقييمات",
                    value=feedback_channel.mention,
                    inline=True
                )
            
            if admin_role:
                setup_embed.add_field(
                    name="رتبة الإدارة",
                    value=admin_role.mention,
                    inline=True
                )
            
            await interaction.followup.send(embed=setup_embed)
            
        except Exception as e:
            logging.error(f"خطأ في أمر setup: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "❌ حدث خطأ أثناء الإعداد.",
                    ephemeral=True
                )
            else:
                await interaction.followup.send("❌ حدث خطأ أثناء الإعداد.")
    
    @app_commands.command(name="set_product_availability", description="تحديد توفر منتج معين (للإدارة فقط)")
    @app_commands.describe(
        product_name="اسم المنتج",
        available="هل المنتج متوفر؟"
    )
    @app_commands.choices(product_name=[
        app_commands.Choice(name="تصميم", value="تصميم"),
        app_commands.Choice(name="نيترو", value="نيترو"),
        app_commands.Choice(name="حسابات", value="حسابات"),
        app_commands.Choice(name="أخرى", value="أخرى"),
        app_commands.Choice(name="Nitro Basic - شهري", value="Nitro Basic - شهري"),
        app_commands.Choice(name="Nitro Basic - سنوي", value="Nitro Basic - سنوي"),
        app_commands.Choice(name="Nitro Gaming - شهري", value="Nitro Gaming - شهري"),
        app_commands.Choice(name="Nitro Gaming - سنوي", value="Nitro Gaming - سنوي"),
    ])
    async def set_product_availability(
        self,
        interaction: discord.Interaction,
        product_name: str,
        available: bool
    ):
        """Set product availability (Admin only)"""
        try:
            # Check permissions - fix for guild_permissions access  
            member = interaction.guild.get_member(interaction.user.id)
            if not member or not member.guild_permissions.administrator:
                await interaction.response.send_message(
                    "❌ هذا الأمر مخصص للإدارة فقط.",
                    ephemeral=True
                )
                return
            
            # Update product availability
            success = await self.bot.db.set_product_availability(
                product_name,
                available,
                interaction.user.id
            )
            
            if success:
                status_text = "متوفر" if available else "غير متوفر"
                embed = discord.Embed(
                    title="✅ تم تحديث توفر المنتج",
                    description=f"المنتج: **{product_name}**\nالحالة: **{status_text}**",
                    color=discord.Color.green() if available else discord.Color.red()
                )
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(
                    "❌ فشل في تحديث توفر المنتج.",
                    ephemeral=True
                )
                
        except Exception as e:
            logging.error(f"خطأ في أمر set_product_availability: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء تحديث توفر المنتج.",
                ephemeral=True
            )

async def setup(bot):
    await bot.add_cog(SlashCommands(bot))
