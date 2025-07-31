import discord
from discord.ext import commands
import asyncio
import logging
from bot.utils.permissions import require_role, require_ticket_channel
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
            
            # Calculate points
            points_per_dollar = self.bot.config.get('points_per_dollar', 1.0)
            points_awarded = int(ticket_data.get('price', 0) * points_per_dollar)
            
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
            
            # Create sale record
            sale_data = {
                'customer_id': ticket_data['customer_id'],
                'customer_username': ticket_data['customer_username'],
                'staff_id': ctx.author.id,
                'staff_username': ctx.author.display_name,
                'product_name': ticket_data.get('product_name', 'غير محدد'),
                'product_details': ticket_data.get('product_details', ''),
                'price': ticket_data.get('price', 0.0),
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
    
    @commands.command(name="tax")
    @require_role("staff")
    @require_ticket_channel()
    async def calculate_tax(self, ctx, amount: float):
        """Calculate price with tax (Staff only, in ticket channels)"""
        try:
            tax_percentage = self.bot.config.get('tax_percentage', 5.0)
            tax_amount = amount * (tax_percentage / 100)
            total_amount = amount + tax_amount
            
            embed = discord.Embed(
                title="🧮 حساب الضريبة",
                color=discord.Color.blue()
            )
            
            embed.add_field(
                name="المبلغ الأساسي",
                value=f"${amount:.2f}",
                inline=True
            )
            
            embed.add_field(
                name=f"الضريبة ({tax_percentage}%)",
                value=f"${tax_amount:.2f}",
                inline=True
            )
            
            embed.add_field(
                name="المبلغ الإجمالي",
                value=f"**${total_amount:.2f}**",
                inline=False
            )
            
            await ctx.send(embed=embed)
            
        except ValueError:
            await ctx.send("❌ يرجى إدخال مبلغ صحيح.")
        except Exception as e:
            logging.error(f"خطأ في أمر tax: {e}")
            await ctx.send("❌ حدث خطأ أثناء حساب الضريبة.")
    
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
        """Handle feedback messages"""
        try:
            # Ignore bot messages
            if message.author.bot:
                return
            
            # Check if message is in feedback channel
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
            logging.error(f"خطأ في معالجة رسالة التقييم: {e}")

async def setup(bot):
    await bot.add_cog(PrefixCommands(bot))
