import discord
from discord.ext import commands
import asyncio
import logging
import aiosqlite
import datetime
from bot.utils.permissions import require_role, require_ticket_channel
from bot.utils.probot_tax import ProBotTax
from bot.views.payment_confirmation import PaymentConfirmationView, PaymentInvoiceView
from typing import Optional

class PrefixCommands(commands.Cog):
    """Prefix commands for the Discord store bot"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @commands.command(name="dn")
    @require_role("staff")
    @require_ticket_channel()
    async def deliver_now(self, ctx, member: discord.Member):
        """Complete sale and deliver product (Staff only, in ticket channels)"""
        try:
            # Get ticket data
            ticket_data = await self.bot.db.get_ticket(ctx.channel.id)
            if not ticket_data:
                await ctx.send("❌ لم يتم العثور على بيانات هذه التذكرة.")
                return
            
            # Ensure the mentioned member is the ticket customer
            if member.id != ticket_data['customer_id']:
                await ctx.send("❌ العضو المذكور ليس صاحب هذه التذكرة.")
                return
            
            # Send thank you message
            thank_embed = discord.Embed(
                title="✅ تم تسليم المنتج بنجاح!",
                description=f"شكراً لك {member.mention} على التعامل معنا!",
                color=discord.Color.green()
            )
            
            thank_embed.add_field(
                name="المنتج",
                value=ticket_data.get('product_name', 'غير محدد'),
                inline=True
            )
            
            if ticket_data.get('price'):
                thank_embed.add_field(
                    name="السعر",
                    value=f"${ticket_data['price']:.2f}",
                    inline=True
                )
            
            # Calculate commission and net amount
            original_price = ticket_data.get('price', 0)
            commission_percentage = self.bot.config.get('commission_percentage', 10.0)
            commission_amount = original_price * (commission_percentage / 100)
            net_amount = original_price - commission_amount
            
            # Calculate points based on original price
            points_per_dollar = self.bot.config.get('points_per_dollar', 1.0)
            points_awarded = int(original_price * points_per_dollar)
            
            if points_awarded > 0:
                thank_embed.add_field(
                    name="النقاط المكتسبة",
                    value=f"{points_awarded} نقطة",
                    inline=True
                )
                
                # Add points to user
                await self.bot.db.update_user_points(
                    member.id,
                    points_awarded,
                    member.display_name
                )
            
            thank_embed.set_footer(text="نتطلع لخدمتك مرة أخرى!")
            
            await ctx.send(embed=thank_embed)
            
            # Generate and send invoice privately to customer
            await self.send_private_invoice(ctx, member, ticket_data, original_price)
            
            # Send log to logging channel
            await self.send_sale_log(ctx, member, ticket_data, original_price, commission_amount, net_amount, points_awarded)
            
            # Create sale record with commission
            sale_data = {
                'customer_id': ticket_data['customer_id'],
                'customer_username': ticket_data['customer_username'],
                'staff_id': ctx.author.id,
                'staff_username': ctx.author.display_name,
                'product_name': ticket_data.get('product_name', 'غير محدد'),
                'product_details': ticket_data.get('product_details', ''),
                'price': original_price,
                'commission_amount': commission_amount,
                'net_amount': net_amount,
                'points_awarded': points_awarded,
                'ticket_id': ctx.channel.id,
                'ticket_name': ctx.channel.name,
                'payment_method': ticket_data.get('payment_method', 'غير محدد')
            }
            
            await self.bot.db.create_sale(sale_data)
            
            # Log sale
            if hasattr(self.bot, 'logging_manager'):
                await self.bot.logging_manager.log_sale(sale_data)
            
            # Generate transcript
            if hasattr(self.bot, 'transcript_manager'):
                await self.bot.transcript_manager.save_and_send_transcript(ctx.channel)
            
            # Close ticket after delay
            await ctx.send("سيتم إغلاق التذكرة خلال 30 ثانية...")
            await asyncio.sleep(30)
            
            # Close ticket in database
            await self.bot.db.close_ticket(ctx.channel.id, ctx.author.id)
            
            # Log ticket closure
            if hasattr(self.bot, 'logging_manager'):
                await self.bot.logging_manager.log_ticket_action(
                    "إغلاق تذكرة",
                    {'channel_name': ctx.channel.name},
                    ctx.author
                )
            
            # Delete channel
            await ctx.channel.delete()
            
        except Exception as e:
            logging.error(f"خطأ في أمر dn: {e}")
            await ctx.send("❌ حدث خطأ أثناء تسليم المنتج.")
    
    async def send_private_invoice(self, ctx, member: discord.Member, ticket_data: dict, price: float):
        """Send private invoice to customer"""
        try:
            import random, datetime
            current_year = datetime.datetime.now().year
            serial_number = f"INV-{current_year}-{random.randint(1000, 9999):04d}"
            
            # Create enhanced invoice embed matching the design
            invoice_embed = discord.Embed(
                title="📊 فاتورة البيع",
                description=f"```yaml\n.(confirm-payment/\n\n محتوى رسالة اللوق:\n```",
                color=0x2F3136
            )
            
            # Add invoice details
            invoice_embed.add_field(
                name="📈 عملية بيع جديدة ناجحة!",
                value=f"**رقم الفاتورة (Serial):**\n`{serial_number}#`",
                inline=False
            )
            
            invoice_embed.add_field(
                name="المنتج: Effect تصميم",
                value=f"@اسم_العميل",
                inline=True
            )
            
            invoice_embed.add_field(
                name=f"السعر: ${price}",
                value="المشتري:",
                inline=True
            )
            
            invoice_embed.add_field(
                name="",
                value=f"({member.id} :ID)",
                inline=False
            )
            
            invoice_embed.add_field(
                name="البائع (عضو الفريق):",
                value=f"@اسم_البائع",
                inline=False
            )
            
            invoice_embed.add_field(
                name="رابط التذكرة:",
                value=f"https://discord.com/channels/{ctx.guild.id}/{ctx.channel.id}",
                inline=False
            )
            
            invoice_embed.set_footer(text=f"تم الإنشاء في {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Send invoice to customer privately
            try:
                await member.send(embed=invoice_embed)
                await ctx.send(f"✅ تم إرسال الفاتورة إلى {member.mention} في الرسائل الخاصة.")
            except discord.Forbidden:
                # If DM is blocked, send in channel with ephemeral-like behavior
                await ctx.send(f"{member.mention} الفاتورة أدناه:", embed=invoice_embed)
                
        except Exception as e:
            logging.error(f"خطأ في إرسال الفاتورة: {e}")
            await ctx.send("❌ حدث خطأ في إرسال الفاتورة.")
            invoice_embed = discord.Embed(
                title="📊 عملية بيع جديدة ناجحة!",
                color=discord.Color.green()
            )
            
            invoice_embed.add_field(
                name="رقم الفاتورة (Serial):",
                value=f"`{serial_number}#`",
                inline=False
            )
            
            product_name = ticket_data.get('product_name', 'غير محدد')
            
            # Determine product display name
            if 'تصميم' in product_name.lower() or 'design' in product_name.lower():
                product_display = f"تصميم {product_name}"
            elif 'نيترو' in product_name.lower() or 'nitro' in product_name.lower():
                product_display = f"اشتراك {product_name}"
            else:
                product_display = product_name
            
            invoice_embed.add_field(
                name="المنتج:",
                value=product_display,
                inline=False
            )
            
            invoice_embed.add_field(
                name="السعر:",
                value=f"${price}",
                inline=True
            )
            
            invoice_embed.add_field(
                name="المشتري:",
                value=f"@{member.display_name}\nID: {member.id}",
                inline=False
            )
            
            invoice_embed.add_field(
                name="البائع (عضو الفريق):",
                value=f"@{ctx.author.display_name}",
                inline=False
            )
            
            # Add ticket link
            guild_id = ctx.guild.id
            channel_id = ctx.channel.id
            ticket_link = f"https://discord.com/channels/{guild_id}/{channel_id}"
            
            invoice_embed.add_field(
                name="رابط التذكرة:",
                value=ticket_link,
                inline=False
            )
            
            invoice_embed.timestamp = datetime.datetime.now()
            invoice_embed.set_footer(text="شكراً لاختيارك خدماتنا!")
            
            # Try to send privately
            try:
                await member.send(embed=invoice_embed)
                await ctx.send(f"📋 تم إرسال الفاتورة إلى {member.mention} خاصاً.", delete_after=10)
            except discord.Forbidden:
                await ctx.send(f"📋 فاتورة العميل {member.mention}:", embed=invoice_embed, delete_after=60)
                await ctx.send("ℹ️ الفاتورة ستختفي خلال دقيقة للخصوصية.", delete_after=10)
                
        except Exception as e:
            logging.error(f"خطأ في إرسال الفاتورة الخاصة: {e}")
    
    async def send_sale_log(self, ctx, member: discord.Member, ticket_data: dict, price: float, commission: float, net: float, points: int):
        """Send sale log to logging channel"""
        try:
            # Get logging channel from config (try multiple possible keys)
            log_channel_id = (self.bot.config.get('sales_logs_channel_id') or 
                            self.bot.config.get('sales_log_channel_id') or
                            self.bot.config.get('ticket_logs_channel_id'))
            if not log_channel_id:
                return  # No logging channel configured
            
            log_channel = ctx.guild.get_channel(log_channel_id)
            if not log_channel:
                return  # Channel not found
            
            # Create log embed
            log_embed = discord.Embed(
                title="💰 عملية بيع جديدة",
                color=discord.Color.gold(),
                timestamp=datetime.datetime.now()
            )
            
            log_embed.add_field(
                name="العميل",
                value=f"{member.mention} ({member.display_name})\nID: `{member.id}`",
                inline=True
            )
            
            log_embed.add_field(
                name="الموظف",
                value=f"{ctx.author.mention} ({ctx.author.display_name})\nID: `{ctx.author.id}`",
                inline=True
            )
            
            log_embed.add_field(
                name="التذكرة",
                value=f"[{ctx.channel.name}]({f'https://discord.com/channels/{ctx.guild.id}/{ctx.channel.id}'})",
                inline=True
            )
            
            product_name = ticket_data.get('product_name', 'غير محدد')
            log_embed.add_field(
                name="المنتج",
                value=product_name,
                inline=True
            )
            
            log_embed.add_field(
                name="السعر الإجمالي",
                value=f"${price:.2f}",
                inline=True
            )
            
            log_embed.add_field(
                name="العمولة ({:.1f}%)".format(self.bot.config.get('commission_percentage', 10.0)),
                value=f"${commission:.2f}",
                inline=True
            )
            
            log_embed.add_field(
                name="صافي الربح",
                value=f"${net:.2f}",
                inline=True
            )
            
            log_embed.add_field(
                name="النقاط الممنوحة",
                value=f"{points} نقطة",
                inline=True
            )
            
            payment_method = ticket_data.get('payment_method', 'غير محدد')
            log_embed.add_field(
                name="طريقة الدفع",
                value=payment_method,
                inline=True
            )
            
            log_embed.set_footer(text="نظام تسجيل المبيعات")
            
            await log_channel.send(embed=log_embed)
            
        except Exception as e:
            logging.error(f"خطأ في إرسال لوق المبيعات: {e}")
    
    @commands.command(name="confirm-payment", aliases=["cp"])
    @require_role("staff")
    @require_ticket_channel()
    async def confirm_payment(self, ctx, member: discord.Member):
        """تأكيد الدفع وإرسال فاتورة (للموظفين فقط)"""
        try:
            # Get ticket data
            ticket_data = await self.bot.db.get_ticket(ctx.channel.id)
            if not ticket_data:
                await ctx.send("❌ لم يتم العثور على بيانات هذه التذكرة.", delete_after=5)
                return
            
            # Ensure the mentioned member is the ticket customer
            if member.id != ticket_data['customer_id']:
                await ctx.send("❌ العضو المذكور ليس صاحب هذه التذكرة.", delete_after=5)
                return
            
            # Generate invoice serial number
            import random, datetime
            current_year = datetime.datetime.now().year
            serial_number = f"INV-{current_year}-{random.randint(1000, 9999):04d}"
            
            # Create invoice embed
            invoice_embed = discord.Embed(
                title="📊 عملية بيع جديدة ناجحة!",
                color=discord.Color.green()
            )
            
            # Add invoice details
            invoice_embed.add_field(
                name="رقم الفاتورة (Serial):",
                value=f"`{serial_number}#`",
                inline=False
            )
            
            product_name = ticket_data.get('product_name', 'غير محدد')
            price = ticket_data.get('price', 0)
            
            invoice_embed.add_field(
                name="المنتج:",
                value=f"تصميم {product_name}",
                inline=False
            )
            
            invoice_embed.add_field(
                name="السعر:",
                value=f"${price}",
                inline=True
            )
            
            invoice_embed.add_field(
                name="المشتري:",
                value=f"@{member.display_name}\nID: {member.id})",
                inline=False
            )
            
            invoice_embed.add_field(
                name="البائع (عضو الفريق):",
                value=f"@{ctx.author.display_name}",
                inline=False
            )
            
            # Add ticket link
            guild_id = ctx.guild.id
            channel_id = ctx.channel.id
            ticket_link = f"https://discord.com/channels/{guild_id}/{channel_id}"
            
            invoice_embed.add_field(
                name="رابط التذكرة:",
                value=f"{ticket_link}",
                inline=False
            )
            
            # Send invoice as ephemeral message to customer
            try:
                await member.send(embed=invoice_embed)
                await ctx.send(f"✅ تم إرسال فاتورة تأكيد الدفع إلى {member.mention} خاصاً.", delete_after=10)
            except discord.Forbidden:
                # If can't DM, send ephemeral in channel
                await ctx.send(f"{member.mention}", embed=invoice_embed, delete_after=30)
                await ctx.send("📋 تم إرسال الفاتورة أعلاه (ستختفي خلال 30 ثانية للخصوصية)", delete_after=5)
            
            # Log the payment confirmation
            logging.info(f"تأكيد دفع - العميل: {member.display_name} ({member.id}), الفاتورة: {serial_number}, المنتج: {product_name}")
            
        except Exception as e:
            logging.error(f"خطأ في تأكيد الدفع: {e}")
            await ctx.send("❌ حدث خطأ أثناء تأكيد الدفع.", delete_after=5)
    
    @commands.command(name="payment-panel", aliases=["pp"])
    @require_role("staff")
    @require_ticket_channel()
    async def payment_panel(self, ctx):
        """إضافة لوحة تأكيد الدفع (للموظفين فقط)"""
        try:
            embed = discord.Embed(
                title="💰 لوحة إدارة المدفوعات",
                description="استخدم الأزرار أدناه لإدارة عمليات الدفع:",
                color=discord.Color.gold()
            )
            
            embed.add_field(
                name="✅ تأكيد استلام الدفع",
                value="يرسل فاتورة للعميل ويؤكد استلام الدفع",
                inline=False
            )
            
            embed.add_field(
                name="📋 إنشاء فاتورة",
                value="ينشئ فاتورة فقط بدون تأكيد الدفع",
                inline=False
            )
            
            # Create view with both options
            view = PaymentConfirmationView()
            view.add_item(
                discord.ui.Button(
                    label="إنشاء فاتورة فقط",
                    style=discord.ButtonStyle.secondary,
                    emoji="📋",
                    custom_id="generate_invoice"
                )
            )
            
            await ctx.send(embed=embed, view=view)
            
        except Exception as e:
            logging.error(f"خطأ في إنشاء لوحة الدفع: {e}")
            await ctx.send("❌ حدث خطأ أثناء إنشاء لوحة الدفع.")

    @commands.command(name="come")
    @require_role("staff")
    async def send_dm(self, ctx, member: discord.Member, *, message: str):
        """Send DM to a member (Staff only)"""
        try:
            dm_embed = discord.Embed(
                title="📧 رسالة من فريق العمل",
                description=message,
                color=discord.Color.blue()
            )
            
            dm_embed.set_footer(
                text=f"من: {ctx.author.display_name}",
                icon_url=ctx.author.display_avatar.url
            )
            
            await member.send(embed=dm_embed)
            
            # Confirmation
            await ctx.send(f"✅ تم إرسال الرسالة إلى {member.mention}")
            
        except discord.Forbidden:
            await ctx.send(f"❌ لا يمكن إرسال رسالة خاصة إلى {member.mention} (الرسائل الخاصة مغلقة)")
        except Exception as e:
            logging.error(f"خطأ في أمر come: {e}")
            await ctx.send("❌ حدث خطأ أثناء إرسال الرسالة.")
    
    @commands.command(name="close")
    @require_role("staff")
    @require_ticket_channel()
    async def close_ticket(self, ctx):
        """Close ticket manually (Staff only, in ticket channels)"""
        try:
            # Generate transcript
            if hasattr(self.bot, 'transcript_manager'):
                await ctx.send("جاري حفظ نسخة من المحادثة...")
                await self.bot.transcript_manager.save_and_send_transcript(ctx.channel)
            
            # Close ticket in database
            await self.bot.db.close_ticket(ctx.channel.id, ctx.author.id)
            
            # Log ticket closure
            if hasattr(self.bot, 'logging_manager'):
                await self.bot.logging_manager.log_ticket_action(
                    "إغلاق تذكرة",
                    {'channel_name': ctx.channel.name},
                    ctx.author
                )
            
            await ctx.send("✅ تم إغلاق التذكرة. سيتم حذف القناة خلال 5 ثوان...")
            await asyncio.sleep(5)
            
            # Delete channel
            await ctx.channel.delete()
            
        except Exception as e:
            logging.error(f"خطأ في أمر close: {e}")
            await ctx.send("❌ حدث خطأ أثناء إغلاق التذكرة.")
    
    @commands.command(name="say")
    @require_role("admin")
    async def say(self, ctx, channel: discord.TextChannel, *, message: str):
        """Make bot send a message in a channel (Admin only)"""
        try:
            await channel.send(message)
            await ctx.send(f"✅ تم إرسال الرسالة في {channel.mention}")
            
        except discord.Forbidden:
            await ctx.send(f"❌ ليس لدي صلاحية الكتابة في {channel.mention}")
        except Exception as e:
            logging.error(f"خطأ في أمر say: {e}")
            await ctx.send("❌ حدث خطأ أثناء إرسال الرسالة.")
    
    @commands.command(name="embed")
    @require_role("admin")
    async def send_embed(self, ctx, channel: discord.TextChannel, title: str, description: str, color: str = "0x00FF00"):
        """Make bot send an embed message (Admin only)"""
        try:
            # Parse color
            if color.startswith('#'):
                color = color.replace('#', '0x')
            elif not color.startswith('0x'):
                color = f"0x{color}"
            
            embed_color = int(color, 16)
            
            embed = discord.Embed(
                title=title,
                description=description,
                color=embed_color
            )
            
            await channel.send(embed=embed)
            await ctx.send(f"✅ تم إرسال الإمبد في {channel.mention}")
            
        except ValueError:
            await ctx.send("❌ لون غير صحيح. استخدم صيغة hex مثل #00FF00 أو 00FF00")
        except discord.Forbidden:
            await ctx.send(f"❌ ليس لدي صلاحية الكتابة في {channel.mention}")
        except Exception as e:
            logging.error(f"خطأ في أمر embed: {e}")
            await ctx.send("❌ حدث خطأ أثناء إرسال الإمبد.")
    
    @commands.Cog.listener()
    async def on_message(self, message):
        """Handle feedback messages and tax command without prefix"""
        try:
            # Ignore bot messages
            if message.author.bot:
                return
            
            # Handle tax command without prefix
            if message.content.lower().startswith('tax '):
                # استخراج المبلغ
                try:
                    amount_text = message.content[4:].strip()  # إزالة "tax "
                    if not amount_text:
                        return
                except:
                    return
                
                # التحقق من الصلاحيات والقنوات
                is_ticket = message.channel.name.startswith('ticket-')
                is_allowed_channel = message.channel.id in self.bot.config.get('allowed_tax_channels', [])
                has_admin_role = any(role.name.lower() in ['administration', 'administrator', 'admin'] 
                                   for role in message.author.roles)
                
                # السماح إذا كان في تكت، قناة مسموح بها، أو لديه رتبة إدارية
                if not (is_ticket or is_allowed_channel or has_admin_role):
                    return
                
                try:
                    original, rate, tax, final = ProBotTax.calculate_tax(amount_text)
                    await message.channel.send(f"**{ProBotTax.format_amount(final)}**")
                except Exception as e:
                    logging.error(f"خطأ في أمر tax: {e}")
                    await message.channel.send("❌")
                
                return
            
            # Handle feedback messages
            feedback_channel_id = self.bot.config.get('feedback_channel_id')
            if not feedback_channel_id or message.channel.id != feedback_channel_id:
                return
            
            # Delete original message
            try:
                await message.delete()
            except:
                pass  # Ignore if can't delete
            
            # Create feedback record
            await self.bot.db.create_feedback(
                message.author.id,
                message.author.display_name,
                message.content
            )
            
            # Log feedback (will repost as embed)
            if hasattr(self.bot, 'logging_manager'):
                await self.bot.logging_manager.log_feedback(message.author, message.content)
            
        except Exception as e:
            logging.error(f"خطأ في معالجة الرسالة: {e}")
    
    @commands.command(name="commission", aliases=["عمولة"])
    @require_role("staff")
    async def commission_stats(self, ctx):
        """عرض إحصائيات العمولة والأرباح"""
        try:
            # جلب إحصائيات المبيعات
            async with aiosqlite.connect(self.bot.db.db_path) as db:
                cursor = await db.cursor()
                
                # إجمالي المبيعات
                await cursor.execute("SELECT SUM(price), SUM(commission_amount), SUM(net_amount), COUNT(*) FROM sales")
                total_stats = await cursor.fetchone()
                
                # إحصائيات هذا الشهر
                await cursor.execute("""
                    SELECT SUM(price), SUM(commission_amount), SUM(net_amount), COUNT(*) 
                    FROM sales 
                    WHERE strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now')
                """)
                month_stats = await cursor.fetchone()
                
                # أفضل الموظفين بالعمولة
                await cursor.execute("""
                    SELECT staff_username, SUM(commission_amount), COUNT(*) 
                    FROM sales 
                    GROUP BY staff_id 
                    ORDER BY SUM(commission_amount) DESC 
                    LIMIT 5
                """)
                top_staff = await cursor.fetchall()
            
            commission_percentage = self.bot.config.get('commission_percentage', 10.0)
            
            embed = discord.Embed(
                title="📊 إحصائيات العمولة والأرباح",
                color=discord.Color.green()
            )
            
            # إجمالي الإحصائيات
            if total_stats:
                total_sales = total_stats[0] or 0
                total_commission = total_stats[1] or 0
                total_net = total_stats[2] or 0
                total_count = total_stats[3] or 0
            else:
                total_sales = total_commission = total_net = total_count = 0
            
            embed.add_field(
                name="📈 الإحصائيات الإجمالية",
                value=f"**المبيعات:** ${total_sales:.2f}\n**العمولة ({commission_percentage}%):** ${total_commission:.2f}\n**الصافي:** ${total_net:.2f}\n**عدد البيعات:** {total_count}",
                inline=True
            )
            
            # إحصائيات الشهر الحالي
            if month_stats:
                month_sales = month_stats[0] or 0
                month_commission = month_stats[1] or 0
                month_net = month_stats[2] or 0
                month_count = month_stats[3] or 0
            else:
                month_sales = month_commission = month_net = month_count = 0
            
            embed.add_field(
                name="📅 هذا الشهر",
                value=f"**المبيعات:** ${month_sales:.2f}\n**العمولة:** ${month_commission:.2f}\n**الصافي:** ${month_net:.2f}\n**عدد البيعات:** {month_count}",
                inline=True
            )
            
            # أفضل الموظفين
            if top_staff:
                staff_text = ""
                for i, (username, commission, count) in enumerate(top_staff, 1):
                    staff_text += f"{i}. **{username}**: ${commission:.2f} ({count} بيعة)\n"
                
                embed.add_field(
                    name="🏆 أفضل الموظفين (بالعمولة)",
                    value=staff_text[:1024],
                    inline=False
                )
            
            embed.set_footer(text=f"نسبة العمولة الحالية: {commission_percentage}%")
            await ctx.send(embed=embed)
            
        except Exception as e:
            logging.error(f"خطأ في أمر commission: {e}")
            await ctx.send("❌ حدث خطأ أثناء جلب إحصائيات العمولة.")
    
    @commands.command(name="setcommission", aliases=["تعيين_عمولة"])
    @require_role("admin")
    async def set_commission(self, ctx, percentage: float):
        """تعيين نسبة العمولة الجديدة (للإدارة فقط)"""
        try:
            if not 0 <= percentage <= 50:
                await ctx.send("❌ يجب أن تكون نسبة العمولة بين 0% و 50%")
                return
            
            # تحديث نسبة العمولة في الإعدادات
            self.bot.config.set('commission_percentage', percentage)
            
            embed = discord.Embed(
                title="✅ تم تحديث نسبة العمولة",
                description=f"تم تعيين نسبة العمولة إلى **{percentage}%**",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="ملاحظة",
                value="ستطبق النسبة الجديدة على جميع المبيعات القادمة",
                inline=False
            )
            
            await ctx.send(embed=embed)
            
        except ValueError:
            await ctx.send("❌ يرجى إدخال رقم صحيح للنسبة المئوية")
        except Exception as e:
            logging.error(f"خطأ في أمر setcommission: {e}")
            await ctx.send("❌ حدث خطأ أثناء تحديث نسبة العمولة.")
    

    
    @commands.command(name="taxcalc", aliases=["حساب_ضريبة"])
    async def tax_calculator(self, ctx, *, amount: str):
        """حساب الضريبة مع تفاصيل إضافية"""
        try:
            original, rate, tax, final = ProBotTax.calculate_tax(amount)
            
            embed = discord.Embed(
                title="🧮 حاسبة الضرائب المتقدمة",
                color=discord.Color.blue()
            )
            
            embed.add_field(
                name="💵 المبلغ الأصلي",
                value=f"`{ProBotTax.format_amount(original)}` كريدت",
                inline=True
            )
            
            embed.add_field(
                name="📊 نسبة الضريبة",
                value=f"`{rate * 100:.0f}%`",
                inline=True
            )
            
            embed.add_field(
                name="💸 مبلغ الضريبة",
                value=f"`{ProBotTax.format_amount(tax)}` كريدت",
                inline=True
            )
            
            embed.add_field(
                name="💰 المبلغ النهائي",
                value=f"`{ProBotTax.format_amount(final)}` كريدت",
                inline=False
            )
            
            # إضافة معلومات نظام ضريبة الكريديت الثابت
            tax_info = """
💳 **نظام ضريبة تحويل الكريديت:**
• نسبة ثابتة 5% على جميع المبالغ
• بساطة وعدالة في الحساب
            """.strip()
            
            embed.add_field(
                name="📋 نظام الضرائب",
                value=tax_info,
                inline=False
            )
            
            embed.set_footer(text="يدعم الاختصارات: k للآلاف، m للملايين")
            await ctx.send(embed=embed)
            
        except Exception as e:
            logging.error(f"خطأ في أمر taxcalc: {e}")
            await ctx.send("❌ خطأ في حساب الضريبة. تأكد من صحة المبلغ.")
    
    @commands.command(name="setprice", aliases=["سعر"])
    @require_role("staff")
    async def set_price(self, ctx, product_category: str, subcategory: str, new_price: float):
        """تغيير سعر منتج معين (للموظفين)"""
        try:
            # التحقق من وجود الفئة الرئيسية
            if product_category not in self.bot.config.get('products', {}):
                available_categories = list(self.bot.config.get('products', {}).keys())
                await ctx.send(f"❌ فئة المنتج غير موجودة. الفئات المتوفرة: {', '.join(available_categories)}")
                return
            
            # التحقق من وجود الفئة الفرعية
            subcategories = self.bot.config.get(f'products.{product_category}.subcategories', {})
            if subcategory not in subcategories:
                available_subs = list(subcategories.keys())
                await ctx.send(f"❌ المنتج غير موجود في فئة {product_category}. المنتجات المتوفرة: {', '.join(available_subs)}")
                return
            
            # التحقق من صحة السعر
            if new_price < 0:
                await ctx.send("❌ السعر يجب أن يكون رقم موجب.")
                return
            
            # الحصول على السعر القديم
            old_price = self.bot.config.get(f'products.{product_category}.subcategories.{subcategory}.price', 0)
            
            # تحديث السعر
            self.bot.config.set(f'products.{product_category}.subcategories.{subcategory}.price', new_price)
            
            # إنشاء رسالة تأكيد
            embed = discord.Embed(
                title="✅ تم تحديث السعر بنجاح",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="المنتج",
                value=f"{product_category} - {subcategory}",
                inline=False
            )
            
            embed.add_field(
                name="السعر القديم",
                value=f"${old_price:.2f}",
                inline=True
            )
            
            embed.add_field(
                name="السعر الجديد", 
                value=f"${new_price:.2f}",
                inline=True
            )
            
            embed.add_field(
                name="تم التحديث بواسطة",
                value=ctx.author.mention,
                inline=False
            )
            
            embed.timestamp = datetime.datetime.now()
            await ctx.send(embed=embed)
            
            # لوق التغيير
            logging.info(f"تحديث سعر - المنتج: {product_category}/{subcategory}, السعر القديم: ${old_price}, السعر الجديد: ${new_price}, بواسطة: {ctx.author.display_name}")
            
        except ValueError:
            await ctx.send("❌ يرجى إدخال سعر صحيح (رقم).")
        except Exception as e:
            logging.error(f"خطأ في أمر setprice: {e}")
            await ctx.send("❌ حدث خطأ أثناء تحديث السعر.")
    
    @commands.command(name="prices", aliases=["أسعار"])
    @require_role("staff") 
    async def show_prices(self, ctx, category: str = None):
        """عرض أسعار المنتجات (للموظفين)"""
        try:
            products = self.bot.config.get('products', {})
            
            if category:
                # عرض منتجات فئة معينة
                if category not in products:
                    available_categories = list(products.keys())
                    await ctx.send(f"❌ فئة غير موجودة. الفئات المتوفرة: {', '.join(available_categories)}")
                    return
                
                embed = discord.Embed(
                    title=f"💰 أسعار منتجات: {category}",
                    color=discord.Color.blue()
                )
                
                subcategories = products[category].get('subcategories', {})
                if subcategories:
                    price_list = ""
                    for sub_name, sub_data in subcategories.items():
                        price = sub_data.get('price', 0)
                        available = "✅" if sub_data.get('available', True) else "❌"
                        price_list += f"{available} **{sub_name}**: ${price:.2f}\n"
                    
                    embed.add_field(
                        name="المنتجات والأسعار",
                        value=price_list,
                        inline=False
                    )
                else:
                    embed.add_field(
                        name="ملاحظة",
                        value="لا توجد منتجات في هذه الفئة",
                        inline=False
                    )
                
            else:
                # عرض جميع الفئات
                embed = discord.Embed(
                    title="💰 جميع أسعار المنتجات",
                    color=discord.Color.blue()
                )
                
                for cat_name, cat_data in products.items():
                    subcategories = cat_data.get('subcategories', {})
                    if subcategories:
                        price_list = ""
                        for sub_name, sub_data in subcategories.items():
                            price = sub_data.get('price', 0)
                            available = "✅" if sub_data.get('available', True) else "❌"
                            price_list += f"{available} {sub_name}: ${price:.2f}\n"
                        
                        embed.add_field(
                            name=f"🏷️ {cat_name}",
                            value=price_list[:1024],  # حد الحقل
                            inline=True
                        )
            
            embed.add_field(
                name="📝 كيفية تحديث الأسعار",
                value="استخدم: `-setprice فئة منتج سعر_جديد`\nمثال: `-setprice نيترو \"نيترو بيسك - شهر\" 5.0`",
                inline=False
            )
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            logging.error(f"خطأ في أمر prices: {e}")
            await ctx.send("❌ حدث خطأ أثناء عرض الأسعار.")
    
    @commands.command(name="reverse", aliases=["عكسي"])
    async def reverse_tax(self, ctx, *, final_amount: str):
        """حساب المبلغ الأصلي من المبلغ النهائي (بعد الضريبة)"""
        try:
            original, rate, tax, final = ProBotTax.reverse_calculate(final_amount)
            
            embed = discord.Embed(
                title="🔄 الحساب العكسي للضريبة",
                description="حساب المبلغ الأصلي من المبلغ النهائي",
                color=discord.Color.purple()
            )
            
            embed.add_field(
                name="💰 المبلغ النهائي (مُدخل)",
                value=f"`{ProBotTax.format_amount(final)}` كريدت",
                inline=True
            )
            
            embed.add_field(
                name="💵 المبلغ الأصلي",
                value=f"`{ProBotTax.format_amount(original)}` كريدت",
                inline=True
            )
            
            embed.add_field(
                name="📊 نسبة الضريبة",
                value=f"`{rate * 100:.0f}%`",
                inline=True
            )
            
            embed.add_field(
                name="💸 مبلغ الضريبة",
                value=f"`{ProBotTax.format_amount(tax)}` كريدت",
                inline=True
            )
            
            embed.set_footer(text="مثال: -reverse 120k لمعرفة المبلغ الأصلي")
            await ctx.send(embed=embed)
            
        except Exception as e:
            logging.error(f"خطأ في أمر reverse: {e}")
            await ctx.send("❌ خطأ في الحساب العكسي. تأكد من صحة المبلغ.")
    

    @commands.command(name="t")
    async def tax_short(self, ctx, *, amount: str):
        """حساب المبلغ النهائي - للتكت والغرف المحددة والإداريين"""
        
        # التحقق من الصلاحيات والقنوات
        is_ticket = ctx.channel.name.startswith('ticket-')
        is_allowed_channel = ctx.channel.id in self.bot.config.get('allowed_tax_channels', [])
        has_admin_role = any(role.name.lower() in ['administration', 'administrator', 'admin'] 
                           for role in ctx.author.roles)
        
        # السماح إذا كان في تكت، قناة مسموح بها، أو لديه رتبة إدارية
        if not (is_ticket or is_allowed_channel or has_admin_role):
            return
            
        try:
            original, rate, tax, final = ProBotTax.calculate_tax(amount)
            await ctx.send(f"**{ProBotTax.format_amount(final)}**")
        except:
            await ctx.send("❌")
    
    @commands.command(name="addtaxchannel", aliases=["اضافة_قناة_ضريبة"])
    @require_role("admin")
    async def add_tax_channel(self, ctx, channel: discord.TextChannel = None):
        """إضافة قناة مسموح بها لأوامر الضريبة (للإدارة فقط)"""
        try:
            if channel is None:
                channel = ctx.channel
            
            allowed_channels = self.bot.config.get('allowed_tax_channels', [])
            
            if channel.id in allowed_channels:
                await ctx.send(f"❌ القناة {channel.mention} مضافة مسبقاً لأوامر الضريبة.")
                return
            
            allowed_channels.append(channel.id)
            self.bot.config.set('allowed_tax_channels', allowed_channels)
            
            await ctx.send(f"✅ تم إضافة القناة {channel.mention} لأوامر الضريبة.\nالآن يمكن استخدام `-tax` و `-t` في هذه القناة.")
            
        except Exception as e:
            logging.error(f"خطأ في إضافة قناة الضريبة: {e}")
            await ctx.send("❌ حدث خطأ أثناء إضافة القناة.")
    
    @commands.command(name="removetaxchannel", aliases=["حذف_قناة_ضريبة"])
    @require_role("admin")
    async def remove_tax_channel(self, ctx, channel: discord.TextChannel = None):
        """حذف قناة من أوامر الضريبة المسموحة (للإدارة فقط)"""
        try:
            if channel is None:
                channel = ctx.channel
            
            allowed_channels = self.bot.config.get('allowed_tax_channels', [])
            
            if channel.id not in allowed_channels:
                await ctx.send(f"❌ القناة {channel.mention} غير مضافة لأوامر الضريبة.")
                return
            
            allowed_channels.remove(channel.id)
            self.bot.config.set('allowed_tax_channels', allowed_channels)
            
            await ctx.send(f"✅ تم حذف القناة {channel.mention} من أوامر الضريبة.")
            
        except Exception as e:
            logging.error(f"خطأ في حذف قناة الضريبة: {e}")
            await ctx.send("❌ حدث خطأ أثناء حذف القناة.")

async def setup(bot):
    await bot.add_cog(PrefixCommands(bot))
