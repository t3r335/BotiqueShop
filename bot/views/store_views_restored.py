import discord
import logging
from bot.config import Emojis


class StoreView(discord.ui.View):
    """Main store view with ticket creation"""
    
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(StoreDropdown())

    @discord.ui.button(label="إنشاء تذكرة دعم", style=discord.ButtonStyle.success, emoji="🎫", custom_id="create_ticket_btn")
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
            ticket_data = {
                'channel_id': ticket_channel.id,
                'customer_id': interaction.user.id,
                'customer_username': interaction.user.display_name
            }
            await interaction.client.db.create_ticket(ticket_data)
            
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
                value="• تصاميم احترافية\n• اشتراكات النيترو\n• حسابات المنصات\n• منتجات مخصصة",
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
        super().__init__(timeout=600)
        self.add_item(ProductDropdown())


class ProductDropdown(discord.ui.Select):
    """Product selection dropdown"""
    
    def __init__(self):
        options = [
            discord.SelectOption(
                label="تصميم",
                description="لوقو، بانر، أفاتار وأكثر",
                emoji=Emojis.DESIGN
            ),
            discord.SelectOption(
                label="نيترو",
                description="اشتراكات Discord Nitro",
                emoji=Emojis.NITRO
            ),
            discord.SelectOption(
                label="حسابات",
                description="حسابات المنصات المختلفة",
                emoji=Emojis.ACCOUNTS
            ),
            discord.SelectOption(
                label="أخرى",
                description="منتجات أخرى",
                emoji=Emojis.OTHER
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
            if selected_product == "تصميم":
                await self.handle_design_selection_ephemeral(interaction)
            elif selected_product == "نيترو":
                await self.handle_nitro_selection_ephemeral(interaction)
            elif selected_product == "حسابات":
                await self.handle_accounts_selection_ephemeral(interaction)
            elif selected_product == "أخرى":
                await self.handle_other_selection_ephemeral(interaction)
                
        except Exception as e:
            logging.error(f"خطأ في اختيار المنتج: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء معالجة طلبك.",
                ephemeral=True
            )

    async def handle_design_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle design products selection (ephemeral/hidden)"""
        embed = discord.Embed(
            title="🎨 تصميم",
            description="اختر نوع التصميم المطلوب:",
            color=discord.Color.purple()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة", 
            value="• لوقو (Logo)\n• بانر (Banner)\n• أفاتار (Avatar)\n• غلاف (Cover)",
            inline=False
        )
        
        embed.add_field(
            name="💰 الأسعار",
            value="• لوقو: $15\n• بانر: $12\n• أفاتار: $8\n• حسب الطلب",
            inline=False
        )
        
        view = DesignProductView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_accounts_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle accounts selection (ephemeral/hidden)"""
        embed = discord.Embed(
            title="👤 حسابات",
            description="اختر نوع الحساب المطلوب:",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Netflix\n• Spotify\n• Disney+\n• Amazon Prime\n• YouTube Premium",
            inline=False
        )
        
        embed.add_field(
            name="💰 الأسعار",
            value="• حسابات مشتركة: $5-8\n• حسابات خاصة: $15-25\n• فترات مختلفة متاحة",
            inline=False
        )
        
        view = AccountsProductView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_nitro_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle Nitro selection (ephemeral/hidden)"""
        embed = discord.Embed(
            title="💎 نيترو ديسكورد",
            description="اختر نوع اشتراك النيترو:",
            color=discord.Color.purple()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Nitro Basic - شهري ($3)\n• Nitro Basic - سنوي ($30)\n• Nitro Gaming - شهري ($10)\n• Nitro Gaming - سنوي ($100)",
            inline=False
        )
        
        embed.add_field(
            name="✨ المميزات",
            value="• ملفات أكبر\n• جودة فيديو أعلى\n• إيموجي مخصصة\n• البوست العالمي",
            inline=False
        )
        
        view = NitroProductView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_other_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle other products selection (ephemeral/hidden)"""
        embed = discord.Embed(
            title="🛍️ منتجات أخرى",
            description="لديك طلب مخصص؟ دعنا نساعدك!",
            color=discord.Color.orange()
        )
        
        embed.add_field(
            name="📝 كيفية الطلب",
            value="1. اضغط على 'طلب مخصص' أدناه\n2. اكتب تفاصيل ما تريده\n3. سيتواصل معك أحد أعضاء الفريق",
            inline=False
        )
        
        embed.add_field(
            name="💡 أمثلة على الطلبات",
            value="• خدمات تطوير\n• استشارات تقنية\n• خدمات تسويق\n• منتجات رقمية مخصصة",
            inline=False
        )
        
        view = OtherProductView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class DesignProductView(discord.ui.View):
    """Design product selection view"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="تم تحديد التصميم", style=discord.ButtonStyle.success, emoji="✅")
    async def design_confirmed(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm design selection and notify staff"""
        try:
            # Get staff role
            staff_role_id = interaction.client.config.get('staff_role_id')
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None
            
            embed = discord.Embed(
                title="✅ تم استلام طلب التصميم",
                description="شكراً لك! تم إبلاغ فريق التصميم بطلبك وسيتواصلون معك قريباً.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="⏰ وقت التسليم المتوقع",
                value="عادة ما نسلم التصاميم خلال 24-48 ساعة",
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
                ('تصميم', 'طلب تصميم مخصص', interaction.channel.id)
            )
            
            await interaction.response.edit_message(embed=embed, view=None)
            
            # Send notification to staff in the ticket channel
            if staff_role:
                notification_embed = discord.Embed(
                    title="🔔 طلب تصميم جديد",
                    description=f"تم استلام طلب تصميم من {interaction.user.mention}",
                    color=discord.Color.orange()
                )
                
                notification_embed.add_field(
                    name="📋 الإجراء المطلوب",
                    value="يرجى التواصل مع العميل لتحديد نوع التصميم والسعر.",
                    inline=False
                )
                
                await interaction.followup.send(
                    f"{staff_role.mention}",
                    embed=notification_embed
                )
            
        except Exception as e:
            logging.error(f"خطأ في تأكيد طلب التصميم: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إرسال الطلب.",
                ephemeral=True
            )


class AccountsProductView(discord.ui.View):
    """Accounts product selection view"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="تم تحديد الحساب", style=discord.ButtonStyle.success, emoji="✅")
    async def account_confirmed(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm account selection and notify staff"""
        try:
            # Get staff role
            staff_role_id = interaction.client.config.get('staff_role_id')
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None
            
            embed = discord.Embed(
                title="✅ تم استلام طلب الحساب",
                description="شكراً لك! تم إبلاغ فريق الحسابات بطلبك وسيتواصلون معك قريباً.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="⏰ وقت التسليم المتوقع",
                value="عادة ما نسلم الحسابات خلال 24 ساعة",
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
                ('حسابات', 'طلب حساب منصة', interaction.channel.id)
            )
            
            await interaction.response.edit_message(embed=embed, view=None)
            
            # Send notification to staff in the ticket channel
            if staff_role:
                notification_embed = discord.Embed(
                    title="🔔 طلب حساب جديد",
                    description=f"تم استلام طلب حساب من {interaction.user.mention}",
                    color=discord.Color.orange()
                )
                
                notification_embed.add_field(
                    name="📋 الإجراء المطلوب",
                    value="يرجى التواصل مع العميل لتحديد نوع الحساب والسعر.",
                    inline=False
                )
                
                await interaction.followup.send(
                    f"{staff_role.mention}",
                    embed=notification_embed
                )
            
        except Exception as e:
            logging.error(f"خطأ في تأكيد طلب الحساب: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إرسال الطلب.",
                ephemeral=True
            )


class NitroProductView(discord.ui.View):
    """Nitro product selection view"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="تم تحديد النيترو", style=discord.ButtonStyle.success, emoji="✅")
    async def nitro_confirmed(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm nitro selection and notify staff"""
        try:
            # Get staff role
            staff_role_id = interaction.client.config.get('staff_role_id')
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None
            
            embed = discord.Embed(
                title="✅ تم استلام طلب النيترو",
                description="شكراً لك! تم إبلاغ فريق النيترو بطلبك وسيتواصلون معك قريباً.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="⏰ وقت التسليم المتوقع",
                value="عادة ما نسلم النيترو خلال ساعات قليلة",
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
                ('نيترو', 'طلب اشتراك نيترو', interaction.channel.id)
            )
            
            await interaction.response.edit_message(embed=embed, view=None)
            
            # Send notification to staff in the ticket channel
            if staff_role:
                notification_embed = discord.Embed(
                    title="🔔 طلب نيترو جديد",
                    description=f"تم استلام طلب نيترو من {interaction.user.mention}",
                    color=discord.Color.orange()
                )
                
                notification_embed.add_field(
                    name="📋 الإجراء المطلوب",
                    value="يرجى التواصل مع العميل لتحديد نوع النيترو والسعر.",
                    inline=False
                )
                
                await interaction.followup.send(
                    f"{staff_role.mention}",
                    embed=notification_embed
                )
            
        except Exception as e:
            logging.error(f"خطأ في تأكيد طلب النيترو: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إرسال الطلب.",
                ephemeral=True
            )


class OtherProductView(discord.ui.View):
    """Other products view with custom order modal"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="طلب مخصص", style=discord.ButtonStyle.primary, emoji="📝")
    async def custom_order(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Open custom order modal"""
        modal = CustomOrderModal()
        await interaction.response.send_modal(modal)


class CustomOrderModal(discord.ui.Modal):
    """Custom order modal for 'أخرى' category"""
    
    def __init__(self):
        super().__init__(title="طلب مخصص")
        
        self.product_name = discord.ui.TextInput(
            label="اسم المنتج/الخدمة",
            placeholder="مثال: تطوير موقع، خدمة تسويق، منتج رقمي...",
            required=True,
            max_length=100
        )
        
        self.description = discord.ui.TextInput(
            label="وصف مفصل للطلب",
            placeholder="اكتب تفاصيل ما تريده بالضبط...",
            style=discord.TextStyle.paragraph,
            required=True,
            max_length=1000
        )
        
        self.budget = discord.ui.TextInput(
            label="الميزانية المتوقعة (اختياري)",
            placeholder="مثال: $50، 100$، حسب السعر...",
            required=False,
            max_length=50
        )
        
        self.add_item(self.product_name)
        self.add_item(self.description)
        self.add_item(self.budget)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle custom order submission"""
        try:
            # Get staff role
            staff_role_id = interaction.client.config.get('staff_role_id')
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None
            
            # Create confirmation embed for customer
            confirm_embed = discord.Embed(
                title="✅ تم استلام طلبك المخصص",
                description="شكراً لك! تم إرسال طلبك المخصص لفريق العمل وسيتواصلون معك قريباً.",
                color=discord.Color.green()
            )
            
            confirm_embed.add_field(
                name="📋 ملخص الطلب",
                value=f"**المنتج:** {self.product_name.value}\n**الوصف:** {self.description.value[:100]}{'...' if len(self.description.value) > 100 else ''}",
                inline=False
            )
            
            confirm_embed.add_field(
                name="⏰ وقت الاستجابة المتوقع",
                value="سيرد عليك أحد أعضاء الفريق خلال 24 ساعة لمناقشة التفاصيل والسعر",
                inline=False
            )
            
            # Update ticket with custom order info
            product_details = f"طلب مخصص: {self.product_name.value} - {self.description.value}"
            if self.budget.value:
                product_details += f" - الميزانية: {self.budget.value}"
            
            query = '''
                UPDATE tickets 
                SET product_name = ?, product_details = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                ('أخرى', product_details, interaction.channel.id)
            )
            
            await interaction.response.send_message(embed=confirm_embed)
            
            # Send detailed notification to staff
            if staff_role:
                staff_embed = discord.Embed(
                    title="🔔 طلب مخصص جديد",
                    description=f"تم استلام طلب مخصص جديد من {interaction.user.mention}",
                    color=discord.Color.orange()
                )
                
                staff_embed.add_field(
                    name="📦 اسم المنتج/الخدمة",
                    value=self.product_name.value,
                    inline=False
                )
                
                staff_embed.add_field(
                    name="📝 الوصف التفصيلي",
                    value=self.description.value,
                    inline=False
                )
                
                if self.budget.value:
                    staff_embed.add_field(
                        name="💰 الميزانية المتوقعة",
                        value=self.budget.value,
                        inline=True
                    )
                
                staff_embed.add_field(
                    name="👤 معلومات العميل",
                    value=f"**الاسم:** {interaction.user.display_name}\n**ID:** {interaction.user.id}",
                    inline=True
                )
                
                staff_embed.add_field(
                    name="📋 الإجراء المطلوب",
                    value="يرجى مراجعة الطلب والتواصل مع العميل لمناقشة التفاصيل والسعر",
                    inline=False
                )
                
                await interaction.followup.send(
                    f"{staff_role.mention}",
                    embed=staff_embed
                )
            
        except Exception as e:
            logging.error(f"خطأ في تأكيد الطلب المخصص: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إرسال الطلب.",
                ephemeral=True
            )