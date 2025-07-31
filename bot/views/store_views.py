import discord
import logging
from bot.emojis import Emojis


class StoreView(discord.ui.View):
    """Main store view with ticket creation"""
    
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(StoreDropdown())

    @discord.ui.button(label="إنشاء تذكرة دعم", style=discord.ButtonStyle.success, emoji="🎫", custom_id="store_create_ticket")
    async def create_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Create a support ticket"""
        try:
            # Create ticket channel
            category = interaction.guild.get_channel(interaction.client.config.get('ticket_category_id'))
            if not category:
                await interaction.response.send_message("❌ فئة التذاكر غير موجودة.", ephemeral=True)
                return
            
            ticket_name = f"ticket-{interaction.user.name}-{interaction.user.discriminator}"
            
            overwrites = {
                interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
                interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
                interaction.guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }
            
            # Add staff role permissions
            staff_role_id = interaction.client.config.get('staff_role_id')
            if staff_role_id:
                staff_role = interaction.guild.get_role(staff_role_id)
                if staff_role:
                    overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
            
            ticket_channel = await category.create_text_channel(
                name=ticket_name,
                overwrites=overwrites
            )
            
            # Create ticket in database
            await interaction.client.db.create_ticket(
                ticket_channel.id,
                interaction.user.id,
                interaction.user.display_name,
                ticket_channel.name
            )
            
            # Send welcome message
            welcome_embed = discord.Embed(
                title="🎫 مرحباً بك في تذكرة الدعم",
                description=f"مرحباً {interaction.user.mention}! \nيرجى اختيار المنتج المطلوب من القائمة أدناه:",
                color=discord.Color.blue()
            )
            
            welcome_embed.add_field(
                name="📋 خطوات الطلب",
                value="1. اختر نوع المنتج\n2. حدد المنتج المطلوب\n3. انتظر تواصل فريق العمل",
                inline=False
            )
            
            # Add product selection view
            product_view = ProductSelectionView()
            await ticket_channel.send(embed=welcome_embed, view=product_view)
            
            await interaction.response.send_message(
                f"✅ تم إنشاء تذكرة الدعم بنجاح! {ticket_channel.mention}",
                ephemeral=True
            )
            
            # Log ticket creation
            if hasattr(interaction.client, 'logging_manager'):
                await interaction.client.logging_manager.log_ticket_action(
                    "إنشاء تذكرة",
                    {'channel_name': ticket_channel.name},
                    interaction.user
                )
            
        except Exception as e:
            logging.error(f"خطأ في إنشاء التذكرة: {e}")
            await interaction.response.send_message("❌ حدث خطأ في إنشاء التذكرة.", ephemeral=True)


class StoreDropdown(discord.ui.Select):
    """Store navigation dropdown"""
    
    def __init__(self):
        options = [
            discord.SelectOption(
                label="معلومات المتجر",
                description="معلومات عامة حول المتجر وخدماتنا",
                emoji="ℹ️"
            ),
            discord.SelectOption(
                label="طرق الدفع",
                description="الطرق المتاحة للدفع والاستلام",
                emoji="💳"
            ),
            discord.SelectOption(
                label="اتصل بنا",
                description="معلومات التواصل والدعم الفني",
                emoji="📞"
            )
        ]
        
        super().__init__(placeholder="اختر من القائمة للمزيد من المعلومات...", options=options, custom_id="store_dropdown")
    
    async def callback(self, interaction: discord.Interaction):
        """Handle dropdown selection"""
        selected = self.values[0]
        
        if selected == "معلومات المتجر":
            embed = discord.Embed(
                title="🏪 معلومات المتجر",
                description="متجر شامل للخدمات الرقمية والمنتجات المتنوعة",
                color=discord.Color.blue()
            )
            embed.add_field(
                name="📦 منتجاتنا",
                value="• كردت الألعاب والمنصات\n• أكانت وتأثيرات التصميم\n• اشتراكات النيترو\n• خدمات الفيزا والدفع\n• بوستات وسائل التواصل\n• تحويل العملات",
                inline=False
            )
            
        elif selected == "طرق الدفع":
            embed = discord.Embed(
                title="💳 طرق الدفع المتاحة",
                description="نوفر عدة طرق دفع آمنة ومريحة",
                color=discord.Color.green()
            )
            embed.add_field(
                name="💰 الطرق المتاحة",
                value="• الكردت والرصيد\n• PayPal\n• التحويل البنكي\n• العملات المشفرة",
                inline=False
            )
            
        elif selected == "اتصل بنا":
            embed = discord.Embed(
                title="📞 اتصل بنا",
                description="نحن هنا لمساعدتك في أي وقت",
                color=discord.Color.orange()
            )
            embed.add_field(
                name="🕒 ساعات العمل",
                value="نعمل على مدار الساعة لخدمتكم",
                inline=False
            )
            embed.add_field(
                name="⚡ الرد السريع",
                value="نرد عادة خلال 24 ساعة كحد أقصى",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


class ProductSelectionView(discord.ui.View):
    """Product selection view for tickets"""
    
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(ProductDropdown())


class ProductDropdown(discord.ui.Select):
    """Product selection dropdown"""
    
    def __init__(self):
        options = [
            discord.SelectOption(
                label="كردت",
                description="كردت الألعاب والمنصات",
                emoji="💰"
            ),
            discord.SelectOption(
                label="أكانت",
                description="تأثيرات وموارد التصميم",
                emoji="📚"
            ),
            discord.SelectOption(
                label="نيتروهات",
                description="اشتراكات Discord Nitro",
                emoji="💎"
            ),
            discord.SelectOption(
                label="فيزا",
                description="خدمات الدفع والبطاقات البنكية",
                emoji="💳"
            ),
            discord.SelectOption(
                label="بوستات",
                description="منشورات وسائل التواصل",
                emoji="📢"
            ),
            discord.SelectOption(
                label="تحويل عملات",
                description="خدمات تحويل العملات",
                emoji="🔄"
            )
        ]
        
        super().__init__(placeholder="اختر نوع المنتج...", options=options, custom_id="product_dropdown")
    
    async def callback(self, interaction: discord.Interaction):
        """Handle product selection"""
        try:
            selected_product = self.values[0]
            
            # Check if channel is a ticket
            if not interaction.channel.name.startswith('ticket-'):
                await interaction.response.send_message(
                    "❌ يمكن اختيار المنتجات في التذاكر فقط.",
                    ephemeral=True
                )
                return
            
            # Send product-specific information as ephemeral (hidden) message
            if selected_product == "كردت":
                await self.handle_credit_selection_ephemeral(interaction)
            elif selected_product == "أكانت":
                await self.handle_effects_selection_ephemeral(interaction)
            elif selected_product == "نيتروهات":
                await self.handle_nitro_new_selection_ephemeral(interaction)
            elif selected_product == "فيزا":
                await self.handle_visa_selection_ephemeral(interaction)
            elif selected_product == "بوستات":
                await self.handle_posts_selection_ephemeral(interaction)
            elif selected_product == "تحويل عملات":
                await self.handle_currency_selection_ephemeral(interaction)
                
        except Exception as e:
            logging.error(f"خطأ في اختيار المنتج: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء معالجة طلبك.",
                ephemeral=True
            )

    # New product handlers for the 6 categories
    async def handle_credit_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle credit products selection"""
        embed = discord.Embed(
            title="💰 كردت الألعاب والمنصات",
            description="اختر نوع الكردت المطلوب:",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Steam Credit\n• PlayStation Credit\n• Xbox Credit\n• Nintendo eShop Credit",
            inline=False
        )
        
        view = GenericProductView("كردت")
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_effects_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle effects/accounts selection"""
        embed = discord.Embed(
            title="📚 أكانت وتأثيرات",
            description="اختر نوع التأثيرات أو الموارد المطلوبة:",
            color=discord.Color.purple()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Photoshop Actions\n• Design Templates\n• Stock Photos\n• Video Effects",
            inline=False
        )
        
        view = GenericProductView("أكانت")
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_nitro_new_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle new nitro products selection"""
        embed = discord.Embed(
            title="💎 نيتروهات",
            description="اختر نوع اشتراك النيترو:",
            color=discord.Color.purple()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Nitro Classic - شهري\n• Nitro Classic - سنوي\n• Nitro Plus - شهري\n• Nitro Plus - سنوي",
            inline=False
        )
        
        view = GenericProductView("نيتروهات")
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_visa_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle visa/payment cards selection"""
        embed = discord.Embed(
            title="💳 فيزا وخدمات الدفع",
            description="اختر نوع البطاقة أو الخدمة المطلوبة:",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Virtual Visa Card\n• Prepaid Card\n• PayPal Balance\n• Apple Pay Card",
            inline=False
        )
        
        view = GenericProductView("فيزا")
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_posts_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle social media posts selection"""
        embed = discord.Embed(
            title="📢 بوستات وسائل التواصل",
            description="اختر نوع المنشورات المطلوبة:",
            color=discord.Color.orange()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Instagram Posts\n• Facebook Posts\n• Twitter Posts\n• LinkedIn Posts",
            inline=False
        )
        
        view = GenericProductView("بوستات")
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_currency_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle currency exchange selection"""
        embed = discord.Embed(
            title="🔄 تحويل العملات",
            description="اختر نوع التحويل المطلوب:",
            color=discord.Color.gold()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• USD to Local Currency\n• Crypto Exchange\n• PayPal to Bank\n• Bank Transfer",
            inline=False
        )
        
        view = GenericProductView("تحويل عملات")
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class GenericProductView(discord.ui.View):
    """Generic view for new product categories"""
    
    def __init__(self, product_type: str):
        super().__init__(timeout=None)
        self.product_type = product_type
    
    @discord.ui.button(label="تم تحديد المنتج", style=discord.ButtonStyle.success, emoji="✅", custom_id="product_confirmed")
    async def product_confirmed(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm product selection and notify staff"""
        try:
            # Get staff role
            staff_role_id = interaction.client.config.get('staff_role_id')
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None
            
            embed = discord.Embed(
                title="✅ تم استلام طلبك",
                description=f"شكراً لك! تم إبلاغ فريق العمل بطلبك من قسم **{self.product_type}** وسيتواصلون معك قريباً.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="⏰ وقت الاستجابة المتوقع",
                value="عادة ما نرد خلال 24 ساعة",
                inline=False
            )
            
            # Update ticket with product info
            query = '''
                UPDATE tickets 
                SET product_name = ?, product_details = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                (self.product_type, f"طلب من قسم {self.product_type}", interaction.channel.id)
            )
            
            await interaction.response.edit_message(embed=embed, view=None)
            
            # Send notification to staff in the ticket channel
            if staff_role:
                notification_embed = discord.Embed(
                    title=f"🔔 طلب جديد من قسم {self.product_type}",
                    description=f"تم استلام طلب من قسم **{self.product_type}** من {interaction.user.mention}",
                    color=discord.Color.orange()
                )
                
                notification_embed.add_field(
                    name="📋 الإجراء المطلوب",
                    value="يرجى التواصل مع العميل لتحديد المنتج المطلوب والسعر.",
                    inline=False
                )
                
                await interaction.followup.send(
                    f"{staff_role.mention}",
                    embed=notification_embed
                )
            
        except Exception as e:
            logging.error(f"خطأ في تأكيد الطلب: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إرسال الطلب.",
                ephemeral=True
            )