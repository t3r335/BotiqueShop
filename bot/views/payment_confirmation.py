import discord
import random
import datetime
import logging
from typing import Optional

class PaymentConfirmationView(discord.ui.View):
    """View for handling payment confirmation with invoice generation"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="تأكيد استلام الدفع", style=discord.ButtonStyle.success, emoji="💰", custom_id="confirm_payment")
    async def confirm_payment(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle payment confirmation"""
        try:
            # Check if user has staff role
            staff_role_id = interaction.client.config.get('staff_role_id')
            if staff_role_id:
                staff_role = interaction.guild.get_role(staff_role_id)
                if not staff_role or staff_role not in interaction.user.roles:
                    await interaction.response.send_message(
                        "❌ هذا الأمر مخصص لفريق العمل فقط.",
                        ephemeral=True
                    )
                    return
            
            # Get ticket data
            ticket_data = await interaction.client.db.get_ticket(interaction.channel.id)
            if not ticket_data:
                await interaction.response.send_message(
                    "❌ لم يتم العثور على بيانات هذه التذكرة.",
                    ephemeral=True
                )
                return
            
            # Get customer
            customer = interaction.guild.get_member(ticket_data['customer_id'])
            if not customer:
                await interaction.response.send_message(
                    "❌ العميل غير موجود في السيرفر.",
                    ephemeral=True
                )
                return
            
            # Generate invoice
            invoice_embed = await self.generate_invoice(
                interaction, 
                customer, 
                ticket_data
            )
            
            # Send invoice privately to customer
            success = await self.send_invoice_privately(customer, invoice_embed)
            
            if success:
                await interaction.response.send_message(
                    f"✅ تم إرسال فاتورة تأكيد الدفع إلى {customer.mention} بشكل خاص.",
                    ephemeral=True
                )
            else:
                # If private message fails, send with auto-delete
                await interaction.response.send_message(
                    f"📋 فاتورة تأكيد الدفع للعميل {customer.mention}:",
                    embed=invoice_embed,
                    ephemeral=False,
                    delete_after=60
                )
                await interaction.followup.send(
                    "ℹ️ تم إرسال الفاتورة أعلاه وستختفي خلال دقيقة للخصوصية.",
                    ephemeral=True
                )
            
        except Exception as e:
            logging.error(f"خطأ في تأكيد الدفع: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء تأكيد الدفع.",
                ephemeral=True
            )
    
    async def generate_invoice(self, interaction: discord.Interaction, customer: discord.Member, ticket_data: dict) -> discord.Embed:
        """Generate invoice embed"""
        # Generate unique serial number
        current_year = datetime.datetime.now().year
        serial_number = f"INV-{current_year}-{random.randint(1000, 9999):04d}"
        
        # Create invoice embed
        invoice_embed = discord.Embed(
            title="📊 عملية بيع جديدة ناجحة!",
            color=discord.Color.green()
        )
        
        # Add serial number
        invoice_embed.add_field(
            name="رقم الفاتورة (Serial):",
            value=f"`{serial_number}#`",
            inline=False
        )
        
        # Product info
        product_name = ticket_data.get('product_name', 'غير محدد')
        price = ticket_data.get('price', 0)
        
        # Determine product type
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
        
        # Customer info
        invoice_embed.add_field(
            name="المشتري:",
            value=f"@{customer.display_name}\nID: {customer.id}",
            inline=False
        )
        
        # Staff info
        invoice_embed.add_field(
            name="البائع (عضو الفريق):",
            value=f"@{interaction.user.display_name}",
            inline=False
        )
        
        # Ticket link
        guild_id = interaction.guild.id
        channel_id = interaction.channel.id
        ticket_link = f"https://discord.com/channels/{guild_id}/{channel_id}"
        
        invoice_embed.add_field(
            name="رابط التذكرة:",
            value=ticket_link,
            inline=False
        )
        
        # Add timestamp
        invoice_embed.timestamp = datetime.datetime.now()
        invoice_embed.set_footer(text="شكراً لاختيارك خدماتنا!")
        
        return invoice_embed
    
    async def send_invoice_privately(self, customer: discord.Member, invoice_embed: discord.Embed) -> bool:
        """Try to send invoice privately to customer"""
        try:
            await customer.send(embed=invoice_embed)
            return True
        except discord.Forbidden:
            return False
        except Exception as e:
            logging.error(f"خطأ في إرسال الفاتورة خاصاً: {e}")
            return False


class PaymentInvoiceView(discord.ui.View):
    """Separate view for generating invoices without payment confirmation"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="إنشاء فاتورة", style=discord.ButtonStyle.primary, emoji="📋", custom_id="generate_invoice")
    async def generate_invoice_only(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Generate and send invoice without payment confirmation"""
        try:
            # Check staff permissions
            staff_role_id = interaction.client.config.get('staff_role_id')
            if staff_role_id:
                staff_role = interaction.guild.get_role(staff_role_id)
                if not staff_role or staff_role not in interaction.user.roles:
                    await interaction.response.send_message(
                        "❌ هذا الأمر مخصص لفريق العمل فقط.",
                        ephemeral=True
                    )
                    return
            
            # Get ticket data
            ticket_data = await interaction.client.db.get_ticket(interaction.channel.id)
            if not ticket_data:
                await interaction.response.send_message(
                    "❌ لم يتم العثور على بيانات هذه التذكرة.",
                    ephemeral=True
                )
                return
            
            # Get customer
            customer = interaction.guild.get_member(ticket_data['customer_id'])
            if not customer:
                await interaction.response.send_message(
                    "❌ العميل غير موجود في السيرفر.",
                    ephemeral=True
                )
                return
            
            # Generate invoice
            payment_confirmation_view = PaymentConfirmationView()
            invoice_embed = await payment_confirmation_view.generate_invoice(
                interaction, 
                customer, 
                ticket_data
            )
            
            # Send invoice as ephemeral message to staff
            await interaction.response.send_message(
                f"📋 فاتورة للعميل {customer.mention}:",
                embed=invoice_embed,
                ephemeral=True
            )
            
        except Exception as e:
            logging.error(f"خطأ في إنشاء الفاتورة: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إنشاء الفاتورة.",
                ephemeral=True
            )