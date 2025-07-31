import discord
from discord import ui
import logging
import asyncio
from typing import Optional, Dict, Any
from bot.emojis import Emojis

class StoreView(discord.ui.View):
    """Main store view with open ticket button"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(
        label="فتح تذكرة شراء",
        style=discord.ButtonStyle.primary,
        emoji=Emojis.OPEN_TICKET,
        custom_id="open_ticket_button"
    )
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Open new ticket"""
        try:
            # Check if bot is set up
            if not interaction.client.config.is_setup_complete():
                await interaction.response.send_message(
                    "❌ البوت غير مُعدّ بالكامل بعد. يرجى إبلاغ الإدارة.",
                    ephemeral=True
                )
                return
            
            # Check if user already has an open ticket
            guild = interaction.guild
            user = interaction.user
            
            # Find existing ticket
            for channel in guild.channels:
                if (isinstance(channel, discord.TextChannel) and 
                    channel.name.startswith(f'ticket-{user.name.lower()}')):
                    await interaction.response.send_message(
                        f"❌ لديك تذكرة مفتوحة بالفعل: {channel.mention}",
                        ephemeral=True
                    )
                    return
            
            await interaction.response.defer(ephemeral=True)
            
            # Get configuration
            ticket_category_id = interaction.client.config.get('ticket_category_id')
            staff_role_id = interaction.client.config.get('staff_role_id')
            
            ticket_category = guild.get_channel(ticket_category_id)
            staff_role = guild.get_role(staff_role_id)
            
            if not ticket_category or not staff_role:
                await interaction.followup.send(
                    "❌ إعدادات البوت غير مكتملة. يرجى إبلاغ الإدارة.",
                    ephemeral=True
                )
                return
            
            # Create ticket channel
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                user: discord.PermissionOverwrite(
                    read_messages=True,
                    send_messages=True,
                    attach_files=True,
                    embed_links=True
                ),
                staff_role: discord.PermissionOverwrite(
                    read_messages=True,
                    send_messages=True,
                    manage_messages=True,
                    attach_files=True,
                    embed_links=True
                ),
                guild.me: discord.PermissionOverwrite(
                    read_messages=True,
                    send_messages=True,
                    manage_messages=True,
                    attach_files=True,
                    embed_links=True
                )
            }
            
            channel_name = f"ticket-{user.name.lower()}-{user.discriminator}"
            ticket_channel = await ticket_category.create_text_channel(
                name=channel_name,
                overwrites=overwrites
            )
            
            # Create ticket record in database
            ticket_data = {
                'channel_id': ticket_channel.id,
                'customer_id': user.id,
                'customer_username': user.display_name
            }
            await interaction.client.db.create_ticket(ticket_data)
            
            # Send welcome message
            welcome_embed = discord.Embed(
                title=f"{Emojis.STORE} أهلاً بك في متجرنا!",
                description=f"مرحباً {user.mention}!\nالرجاء اختيار نوع المنتج الذي ترغب في شرائه من القائمة أدناه.",
                color=discord.Color.blue()
            )
            
            welcome_embed.add_field(
                name="📋 تعليمات",
                value="1. اختر نوع المنتج من القائمة\n2. حدد التفاصيل المطلوبة\n3. اختر طريقة الدفع\n4. ارفع إثبات الدفع",
                inline=False
            )
            
            welcome_embed.set_footer(text="فريق العمل سيساعدك قريباً!")
            
            # Add product selection view
            product_view = ProductSelectionView()
            
            await ticket_channel.send(
                f"{user.mention}",
                embed=welcome_embed,
                view=product_view
            )
            
            # Log ticket creation
            if hasattr(interaction.client, 'logging_manager'):
                await interaction.client.logging_manager.log_ticket_action(
                    "فتح تذكرة",
                    {
                        'customer_id': user.id,
                        'channel_id': ticket_channel.id
                    }
                )
            
            await interaction.followup.send(
                f"✅ تم إنشاء تذكرتك بنجاح! {ticket_channel.mention}",
                ephemeral=True
            )
            
        except Exception as e:
            logging.error(f"خطأ في فتح التذكرة: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "❌ حدث خطأ أثناء فتح التذكرة.",
                    ephemeral=True
                )
            else:
                await interaction.followup.send("❌ حدث خطأ أثناء فتح التذكرة.")

class ProductSelectionView(discord.ui.View):
    """Product selection view"""
    
    def __init__(self):
        super().__init__(timeout=None)
        
        # Add product selection dropdown
        self.add_item(ProductDropdown())

class ProductDropdown(discord.ui.Select):
    """Product selection dropdown"""
    
    def __init__(self):
        options = [
            discord.SelectOption(
                label="افكتات",
                description="تأثيرات وموارد التصميم",
                emoji="📚"
            ),
            discord.SelectOption(
                label="نيتروهات",
                description="Discord Nitro اشتراكات",
                emoji="💎"
            ),
            discord.SelectOption(
                label="فيزا",
                description="خدمات الدفع والبطاقات البنكية",
                emoji="💰"
            ),
            discord.SelectOption(
                label="بوستات",
                description="منشورات ومحتوى وسائل التواصل",
                emoji="📢"
            ),
            discord.SelectOption(
                label="أخرى",
                description="كردت، تحويل عملات، وعروض السيرفر",
                emoji="📦"
            )
        ]
        
        super().__init__(
            placeholder="اختر نوع المنتج...",
            options=options,
            custom_id="product_selection"
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Handle product selection"""
        try:
            selected_product = self.values[0]
            
            # Check product availability
            is_available = await interaction.client.db.is_product_available(selected_product)
            if not is_available:
                await interaction.response.send_message(
                    f"❌ عذراً، {selected_product} غير متوفر حالياً. يرجى اختيار منتج آخر.",
                    ephemeral=True
                )
                return
            
            # Send product-specific information as ephemeral (hidden) message
            if selected_product == "افكتات":
                await self.handle_accounts_selection_ephemeral(interaction)
            elif selected_product == "نيتروهات":
                await self.handle_nitro_selection_ephemeral(interaction)
            elif selected_product == "فيزا":
                await self.handle_visa_selection_ephemeral(interaction)
            elif selected_product == "بوستات":
                await self.handle_posts_selection_ephemeral(interaction)
            elif selected_product == "أخرى":
                await self.handle_other_selection_ephemeral(interaction)
                
        except Exception as e:
            logging.error(f"خطأ في اختيار المنتج: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء معالجة اختيارك.",
                ephemeral=True
            )
    
    async def update_ticket_product(self, interaction: discord.Interaction, product_name: str, details: str):
        """Update ticket with product information"""
        try:
            query = '''
                UPDATE tickets 
                SET product_name = ?, product_details = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                (product_name, details, interaction.channel.id)
            )
        except Exception as e:
            logging.error(f"خطأ في تحديث معلومات التذكرة: {e}")
    
    async def handle_credit_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle credit product selection with ephemeral message"""
        embed = discord.Embed(
            title="💳 كردت الألعاب والمنصات",
            description="اختر نوع الكردت المطلوب:",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Steam Credit\n• PlayStation Credit\n• Xbox Credit\n• Nintendo eShop Credit\n• وأكثر...",
            inline=False
        )
        
        embed.add_field(
            name="💡 ملاحظة",
            value="يرجى ذكر نوع الكردت والمبلغ المطلوب في رسالتك القادمة.",
            inline=False
        )
        
        await self.update_ticket_product(interaction, "كردت", "في انتظار تحديد نوع الكردت")
        view = GenericProductView("كردت")
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def handle_nitro_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle nitro product selection with ephemeral message"""
        embed = discord.Embed(
            title="💎 نيتروهات Discord",
            description="اختر نوع ومدة اشتراك النيترو:",
            color=discord.Color.purple()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Discord Nitro Basic\n• Discord Nitro Classic\n• Discord Nitro (كامل)",
            inline=False
        )
        
        embed.add_field(
            name="⏰ المدد المتاحة",
            value="• شهري\n• سنوي",
            inline=False
        )
        
        await self.update_ticket_product(interaction, "نيتروهات", "في انتظار تحديد نوع النيترو")
        view = GenericProductView("نيتروهات")
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def handle_visa_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle visa product selection with ephemeral message"""
        embed = discord.Embed(
            title="💰 فيزا - خدمات الدفع",
            description="خدمات الدفع والبطاقات البنكية:",
            color=discord.Color.gold()
        )
        
        embed.add_field(
            name="📋 الخدمات المتوفرة",
            value="• بطاقات فيزا مسبقة الدفع\n• خدمات الدفع الإلكتروني\n• بطاقات هدايا\n• وأكثر...",
            inline=False
        )
        
        embed.add_field(
            name="💡 ملاحظة",
            value="يرجى ذكر نوع الخدمة والمبلغ المطلوب في رسالتك القادمة.",
            inline=False
        )
        
        await self.update_ticket_product(interaction, "فيزا", "في انتظار تحديد نوع الخدمة")
        view = GenericProductView("فيزا")
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def handle_posts_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle posts product selection with ephemeral message"""
        embed = discord.Embed(
            title="📢 بوستات - منشورات وسائل التواصل",
            description="خدمات المحتوى والمنشورات:",
            color=discord.Color.red()
        )
        
        embed.add_field(
            name="📋 الخدمات المتوفرة",
            value="• منشورات Instagram\n• منشورات Twitter\n• محتوى TikTok\n• تصاميم منشورات\n• وأكثر...",
            inline=False
        )
        
        embed.add_field(
            name="💡 ملاحظة",
            value="يرجى وصف نوع المحتوى المطلوب والمنصة المستهدفة.",
            inline=False
        )
        
        await self.update_ticket_product(interaction, "بوستات", "في انتظار تحديد نوع المحتوى")
        view = GenericProductView("بوستات") 
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def handle_accounts_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle accounts (effects) product selection with ephemeral message"""
        embed = discord.Embed(
            title="📚 طلب افكت",
            description="ابعت سعر الافكت + صورة + اسم حقك",
            color=discord.Color.blue()
        )
        
        await self.update_ticket_product(interaction, "افكتات", "في انتظار إرسال تفاصيل الافكت")
        view = EffectRequestView(interaction.channel)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def handle_other_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle other products selection with ephemeral message"""
        embed = discord.Embed(
            title="📦 أخرى - خدمات إضافية",
            description="اختر نوع الخدمة المطلوبة:",
            color=discord.Color.orange()
        )
        
        # Create view with sub-options
        view = OtherCategoryView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

class OtherCategoryView(discord.ui.View):
    """View for other category sub-options"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="💳 كردت", style=discord.ButtonStyle.secondary)
    async def credit_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle credit selection"""
        embed = discord.Embed(
            title="💳 كردت الألعاب والمنصات",
            description="اختر نوع الكردت المطلوب:",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="📋 الأنواع المتوفرة",
            value="• Steam Credit\n• PlayStation Credit\n• Xbox Credit\n• Nintendo eShop Credit\n• وأكثر...",
            inline=False
        )
        
        embed.add_field(
            name="💡 ملاحظة",
            value="يرجى ذكر نوع الكردت والمبلغ المطلوب في رسالتك القادمة.",
            inline=False
        )
        
        # Update ticket with product info
        await self.update_ticket_product(interaction, "كردت", "في انتظار تحديد نوع الكردت")
        view = GenericProductView("كردت")
        await interaction.response.edit_message(embed=embed, view=view)
    
    @discord.ui.button(label="🔄 تحويل عملات", style=discord.ButtonStyle.secondary)
    async def currency_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle currency exchange selection"""
        embed = discord.Embed(
            title="🔄 تحويل عملات",
            description="خدمات تحويل العملات:",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="📋 الخدمات المتوفرة",
            value="• تحويل دولار إلى جنيه\n• تحويل يورو إلى دولار\n• خدمات صرافة\n• وأكثر...",
            inline=False
        )
        
        embed.add_field(
            name="💡 ملاحظة",  
            value="يرجى ذكر المبلغ ونوع العملة المراد التحويل منها وإليها.",
            inline=False
        )
        
        # Update ticket with product info
        await self.update_ticket_product(interaction, "تحويل عملات", "في انتظار تحديد تفاصيل التحويل")
        view = GenericProductView("تحويل عملات")
        await interaction.response.edit_message(embed=embed, view=view)
    
    @discord.ui.button(label="📺 عرض موجود في سيرفر", style=discord.ButtonStyle.secondary)
    async def server_offer_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle server offer selection"""
        embed = discord.Embed(
            title="📺 عرض موجود في سيرفر",
            description="اختيار عرض من العروض المتاحة في السيرفر:",
            color=discord.Color.purple()
        )
        
        embed.add_field(
            name="📋 العروض المتوفرة",
            value="• عروض خاصة\n• خصومات موسمية\n• باقات مجمعة\n• عروض محدودة الوقت",
            inline=False
        )
        
        embed.add_field(
            name="💡 ملاحظة",
            value="يرجى ذكر العرض المحدد الذي تريد الاستفادة منه.",
            inline=False
        )
        
        # Update ticket with product info
        await self.update_ticket_product(interaction, "عرض موجود في سيرفر", "في انتظار تحديد العرض المطلوب")
        view = GenericProductView("عرض موجود في سيرفر")
        await interaction.response.edit_message(embed=embed, view=view)
    
    async def update_ticket_product(self, interaction: discord.Interaction, product_name: str, details: str):
        """Update ticket with product information"""
        try:
            query = '''
                UPDATE tickets 
                SET product_name = ?, product_details = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                (product_name, details, interaction.channel.id)
            )
        except Exception as e:
            logging.error(f"خطأ في تحديث معلومات التذكرة: {e}")

class EffectRequestView(discord.ui.View):
    """View for effect requests with automatic processing"""
    
    def __init__(self, channel):
        super().__init__(timeout=1800)  # 30 minutes timeout
        self.effect_image = None
        self.effect_price = None
        self.buyer_name = None
        self.processed = False
        self.channel = channel
        self.messages_to_delete = []
        
        # Start monitoring for messages after a brief delay
        self.monitor_task = asyncio.create_task(self.start_monitoring())
    
    async def start_monitoring(self):
        """Start monitoring after a short delay"""
        await asyncio.sleep(3)  # Give time for the view to be sent
        await self.monitor_messages()
    
    async def monitor_messages(self):
        """Monitor channel for user messages and auto-process when complete"""
        while not self.processed:
            try:
                has_image = False
                has_price = False  
                has_name = False
                self.messages_to_delete = []
                
                # Check recent messages from user (not bot)
                async for message in self.channel.history(limit=30):
                    if message.author.bot:
                        continue
                        
                    # Check for image
                    if message.attachments and not has_image:
                        for attachment in message.attachments:
                            if any(attachment.filename.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp']):
                                self.effect_image = attachment.url
                                self.messages_to_delete.append(message)
                                has_image = True
                                break
                    
                    # Check for price in message content
                    content = message.content.lower()
                    if ('$' in content or 'دولار' in content or 'سعر' in content) and not has_price:
                        self.effect_price = message.content
                        self.messages_to_delete.append(message)
                        has_price = True
                    
                    # Check for name (simple heuristic - short text without price indicators)
                    elif (len(message.content.split()) <= 3 and 
                          len(message.content) < 50 and 
                          not ('$' in content or 'سعر' in content or 'دولار' in content) and 
                          not has_name and
                          message.content.strip()):  # Not empty
                        self.buyer_name = message.content
                        self.messages_to_delete.append(message)
                        has_name = True
                
                # If all three components are found, process automatically
                if has_image and has_price and has_name:
                    await self.auto_process_order()
                    break
                    
                await asyncio.sleep(5)  # Check every 5 seconds
                
            except Exception as e:
                logging.error(f"خطأ في مراقبة الرسائل: {e}")
                await asyncio.sleep(10)
    
    async def auto_process_order(self):
        """Automatically process the order when all info is collected"""
        try:
            self.processed = True
            
            # Change channel name to include effect status
            try:
                # Get first user (ticket owner) from channel name
                channel_parts = self.channel.name.split('-')
                if len(channel_parts) >= 2:
                    username = channel_parts[1]
                    discriminator = channel_parts[2] if len(channel_parts) > 2 else "0"
                    new_channel_name = f"effect-{username}-{discriminator}"
                    await self.channel.edit(name=new_channel_name)
            except Exception as e:
                logging.error(f"خطأ في تغيير اسم القناة: {e}")
            
            # Create order summary embed
            order_embed = discord.Embed(
                title="📦 Lava Store",
                color=discord.Color.blue()
            )
            
            order_embed.add_field(
                name="Product",
                value="effect",
                inline=True
            )
            
            order_embed.add_field(
                name="Price", 
                value=self.effect_price if self.effect_price else "9$",
                inline=True
            )
            
            order_embed.add_field(
                name="Buyer Name",
                value=self.buyer_name,
                inline=True
            )
            
            if self.effect_image:
                order_embed.set_image(url=self.effect_image)
            
            # Send order summary with admin mention
            await self.channel.send(embed=order_embed)
            
            # Delete user's messages after sending the summary
            for msg in self.messages_to_delete:
                try:
                    await msg.delete()
                except Exception as e:
                    logging.error(f"خطأ في حذف الرسالة: {e}")
            
        except Exception as e:
            logging.error(f"خطأ في المعالجة التلقائية للطلب: {e}")

class GenericProductView(discord.ui.View):
    """Generic view for product completion"""
    
    def __init__(self, product_name: str):
        super().__init__(timeout=600)
        self.product_name = product_name
    
    @discord.ui.button(label="تم", style=discord.ButtonStyle.success, emoji="✅")
    async def done_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle product completion"""
        try:
            embed = discord.Embed(
                title="✅ تم استلام طلبك",
                description=f"شكراً لك! تم تسجيل طلبك من قسم **{self.product_name}** وسيقوم فريق العمل بمراجعته قريباً.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="⏰ وقت الاستجابة المتوقع",
                value="عادة ما نرد خلال 24 ساعة",
                inline=False
            )
            
            # Update ticket in database
            query = '''UPDATE tickets SET product_name = ?, product_details = ? WHERE channel_id = ?'''
            await interaction.client.db.execute_query(
                query, (self.product_name, "في انتظار مراجعة فريق العمل", interaction.channel.id)
            )
            
            # Send notification to staff
            staff_role_id = interaction.client.config.get('staff_role_id')
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None
            
            await interaction.response.edit_message(embed=embed, view=None)
            
            if staff_role:
                notification_embed = discord.Embed(
                    title="🔔 طلب منتج جديد",
                    description=f"تم استلام طلب جديد من {interaction.user.mention}\n**المنتج:** {self.product_name}",
                    color=discord.Color.orange()
                )
                
                await interaction.followup.send(
                    f"{staff_role.mention}",
                    embed=notification_embed
                )
            
        except Exception as e:
            logging.error(f"خطأ في إتمام الطلب: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء معالجة طلبك.",
                ephemeral=True
            )
    
    async def handle_accounts_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle accounts product selection with ephemeral message"""
        embed = discord.Embed(
            title="💻 لقد اخترت قسم الحسابات",
            description="الرجاء كتابة نوع الحساب المطلوب والسعر المتفق عليه مع البائع.",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="📋 أمثلة على الحسابات المتوفرة",
            value="• Netflix\n• Spotify\n• Disney+\n• Adobe Creative Suite\n• وأكثر...",
            inline=False
        )
        
        embed.add_field(
            name="💡 ملاحظة",
            value="يرجى ذكر نوع الحساب والسعر المتفق عليه في رسالتك القادمة.",
            inline=False
        )
        
        # Update ticket with product info
        await self.update_ticket_product(interaction, "حسابات", "في انتظار تحديد نوع الحساب")
        
        view = AccountsDetailsView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def handle_other_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle other products selection with ephemeral message"""
        embed = discord.Embed(
            title="📦 منتجات أخرى",
            description="يرجى وصف المنتج أو الخدمة التي تريدها بالتفصيل.",
            color=discord.Color.orange()
        )
        
        embed.add_field(
            name="💡 يرجى تضمين",
            value="• وصف المنتج أو الخدمة\n• السعر المتوقع أو المتفق عليه\n• أي تفاصيل إضافية مهمة",
            inline=False
        )
        
        # Update ticket with product info
        await self.update_ticket_product(interaction, "أخرى", "في انتظار تحديد التفاصيل")
        
        # Show modal for custom product request
        modal = CustomProductModal()
        await interaction.response.send_modal(modal)
    
    async def design_done_callback(self, interaction: discord.Interaction):
        """Handle design completion"""
        embed = discord.Embed(
            title="✅ تم استلام طلب التصميم",
            description="شكراً لك! سيقوم فريق العمل بمراجعة طلبك وتحديد السعر قريباً.",
            color=discord.Color.green()
        )
        
        query = '''UPDATE tickets SET product_name = ?, product_details = ? WHERE channel_id = ?'''
        await interaction.client.db.execute_query(
            query, ("تصميم", "في انتظار مراجعة فريق العمل", interaction.channel.id)
        )
        
        new_view = ProductSelectionView()
        await interaction.response.edit_message(embed=embed, view=new_view)
    
    async def accounts_done_callback(self, interaction: discord.Interaction):
        """Handle accounts completion"""
        embed = discord.Embed(
            title="✅ تم استلام طلب الحساب",
            description="شكراً لك! سيقوم فريق العمل بمراجعة طلبك وتحديد توفر الحساب قريباً.",
            color=discord.Color.green()
        )
        
        query = '''UPDATE tickets SET product_name = ?, product_details = ? WHERE channel_id = ?'''
        await interaction.client.db.execute_query(
            query, ("حسابات", "في انتظار مراجعة فريق العمل", interaction.channel.id)
        )
        
        new_view = ProductSelectionView()
        await interaction.response.edit_message(embed=embed, view=new_view)
    
    async def other_done_callback(self, interaction: discord.Interaction):
        """Handle other products completion"""
        embed = discord.Embed(
            title="✅ تم استلام طلب المنتج",
            description="شكراً لك! سيقوم فريق العمل بمراجعة طلبك وتحديد السعر والتوفر قريباً.",
            color=discord.Color.green()
        )
        
        query = '''UPDATE tickets SET product_name = ?, product_details = ? WHERE channel_id = ?'''
        await interaction.client.db.execute_query(
            query, ("منتجات أخرى", "في انتظار مراجعة فريق العمل", interaction.channel.id)
        )
        
        new_view = ProductSelectionView()
        await interaction.response.edit_message(embed=embed, view=new_view)
    
    async def nitro_callback(self, interaction: discord.Interaction, nitro_type: str):
        """Handle nitro type selection"""
        # Create duration selection embed
        embed = discord.Embed(
            title=f"💎 {nitro_type}",
            description="اختر مدة الاشتراك:",
            color=discord.Color.purple()
        )
        
        # Create new view with duration buttons and keep product selection
        view = ProductSelectionView()
        
        monthly_btn = discord.ui.Button(label="شهري", style=discord.ButtonStyle.secondary, emoji="📅")
        yearly_btn = discord.ui.Button(label="سنوي", style=discord.ButtonStyle.primary, emoji="📆")
        
        monthly_btn.callback = lambda i: self.nitro_duration_callback(i, nitro_type, "شهري")
        yearly_btn.callback = lambda i: self.nitro_duration_callback(i, nitro_type, "سنوي")
        
        view.add_item(monthly_btn)
        view.add_item(yearly_btn)
        
        await interaction.response.edit_message(embed=embed, view=view)
    
    async def nitro_duration_callback(self, interaction: discord.Interaction, nitro_type: str, duration: str):
        """Handle nitro duration selection"""
        product_name = f"{nitro_type} - {duration}"
        
        # Show payment selection embed
        embed = discord.Embed(
            title="✅ تم اختيار النيترو",
            description=f"لقد اخترت: **{product_name}**\n\nاختر طريقة الدفع:",
            color=discord.Color.green()
        )
        
        # Update ticket
        query = '''UPDATE tickets SET product_name = ?, product_details = ? WHERE channel_id = ?'''
        await interaction.client.db.execute_query(
            query, (product_name, f"نوع: {nitro_type}, المدة: {duration}", interaction.channel.id)
        )
        
        # Create view with payment options and product selection
        view = ProductSelectionView()
        
        credit_btn = discord.ui.Button(label="Credit", style=discord.ButtonStyle.primary, emoji="💳")
        paypal_btn = discord.ui.Button(label="PayPal", style=discord.ButtonStyle.secondary, emoji="🏦")
        bank_btn = discord.ui.Button(label="Bank Transfer", style=discord.ButtonStyle.secondary, emoji="🏧")
        
        credit_btn.callback = lambda i: self.payment_callback(i, "Credit", product_name, 10.0)
        paypal_btn.callback = lambda i: self.payment_callback(i, "PayPal", product_name, 10.0)
        bank_btn.callback = lambda i: self.payment_callback(i, "Bank Transfer", product_name, 10.0)
        
        view.add_item(credit_btn)
        view.add_item(paypal_btn)
        view.add_item(bank_btn)
        
        await interaction.response.edit_message(embed=embed, view=view)
    
    async def payment_callback(self, interaction: discord.Interaction, payment_method: str, product_name: str, price: float):
        """Handle payment method selection"""
        embed = discord.Embed(
            title="💰 طريقة الدفع المختارة",
            description=f"المنتج: **{product_name}**\nطريقة الدفع: **{payment_method}**\nالسعر: **${price:.2f}**",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="📋 الخطوات التالية",
            value="يرجى إرسال إثبات الدفع كصورة في الدردشة، وسيقوم فريق العمل بمراجعته.",
            inline=False
        )
        
        # Update ticket with payment method
        query = '''UPDATE tickets SET payment_method = ?, price = ? WHERE channel_id = ?'''
        await interaction.client.db.execute_query(
            query, (payment_method, price, interaction.channel.id)
        )
        
        # Keep product selection available
        view = ProductSelectionView()
        proof_btn = discord.ui.Button(label="تم إرسال إثبات الدفع", style=discord.ButtonStyle.success, emoji="✅")
        proof_btn.callback = lambda i: self.proof_callback(i, product_name, price, payment_method)
        view.add_item(proof_btn)
        
        await interaction.response.edit_message(embed=embed, view=view)
    
    async def proof_callback(self, interaction: discord.Interaction, product_name: str, price: float, payment_method: str):
        """Handle payment proof confirmation"""
        staff_role_id = interaction.client.config.get('staff_role_id')
        staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None
        
        embed = discord.Embed(
            title="✅ تم استلام إثبات الدفع",
            description="شكراً لك! تم إبلاغ فريق العمل وسيتم مراجعة إثبات الدفع قريباً.",
            color=discord.Color.green()
        )
        
        if staff_role:
            embed.add_field(
                name="👥 فريق العمل",
                value=f"{staff_role.mention} يرجى مراجعة إثبات الدفع أعلاه.",
                inline=False
            )
        
        embed.add_field(
            name="📋 تفاصيل الطلب",
            value=f"**المنتج:** {product_name}\n**السعر:** ${price:.2f}\n**طريقة الدفع:** {payment_method}",
            inline=False
        )
        
        # Keep product selection for future orders
        view = ProductSelectionView()
        await interaction.response.edit_message(embed=embed, view=view)
        
        # Mention staff in a separate message
        if staff_role:
            await interaction.followup.send(
                f"{staff_role.mention} **تنبيه:** تم رفع إثبات دفع جديد في هذه التذكرة، يرجى المراجعة."
            )
    
    async def create_design_selection(self, interaction: discord.Interaction):
        """Create design product selection embed and view"""
        embed = discord.Embed(
            title=f"{Emojis.DESIGN} لقد اخترت قسم التصاميم",
            description="لإكمال طلبك، يرجى تزويدنا بالآتي:",
            color=discord.Color.purple()
        )
        
        embed.add_field(
            name="📋 المطلوب",
            value="""
            1. **صورة الأفاتার** التي تريد استخدامها في التصميم
            2. **الاسم أو النص** الذي تريد إضافته  
            3. **الألوان المفضلة** (اختياري)
            4. **نوع التصميم** (لوقو، بانر، أفاتار)
            """,
            inline=False
        )
        
        view = DesignDetailsView()
        return embed, view
    
    async def create_nitro_selection(self, interaction: discord.Interaction):
        """Create nitro product selection embed and view"""
        embed = discord.Embed(
            title="💎 اختر نوع ومدة اشتراك النيترو",
            color=discord.Color.purple()
        )
        
        view = NitroSelectionView()
        return embed, view
    
    async def create_accounts_selection(self, interaction: discord.Interaction):
        """Create accounts product selection embed and view"""
        embed = discord.Embed(
            title="💻 لقد اخترت قسم الحسابات",
            description="الرجاء كتابة نوع الحساب المطلوب والسعر المتفق عليه مع البائع.",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="📋 أمثلة على الحسابات المتوفرة",
            value="• Netflix\n• Spotify\n• Disney+\n• Adobe Creative Suite\n• وأكثر...",
            inline=False
        )
        
        embed.add_field(
            name="💡 ملاحظة",
            value="يرجى ذكر نوع الحساب والسعر المتفق عليه في رسالتك القادمة.",
            inline=False
        )
        
        # Update ticket with product info
        await self.update_ticket_product(interaction, "حسابات", "في انتظار تحديد نوع الحساب")
        
        view = AccountsDetailsView()
        return embed, view
    
    async def create_other_selection(self, interaction: discord.Interaction):
        """Create other products selection embed and view"""
        embed = discord.Embed(
            title="📦 منتجات أخرى",
            description="يرجى وصف المنتج أو الخدمة التي تريدها بالتفصيل.",
            color=discord.Color.orange()
        )
        
        embed.add_field(
            name="💡 يرجى تضمين",
            value="• وصف المنتج أو الخدمة\n• السعر المتوقع أو المتفق عليه\n• أي تفاصيل إضافية مهمة",
            inline=False
        )
        
        # Update ticket with product info
        await self.update_ticket_product(interaction, "أخرى", "في انتظار تحديد التفاصيل")
        
        view = OtherDetailsView()
        return embed, view
    
    async def update_ticket_product(self, interaction: discord.Interaction, product_name: str, details: str):
        """Update ticket with product information"""
        try:
            query = '''
                UPDATE tickets 
                SET product_name = ?, product_details = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                (product_name, details, interaction.channel.id)
            )
        except Exception as e:
            logging.error(f"خطأ في تحديث معلومات التذكرة: {e}")

class NitroSelectionView(discord.ui.View):
    """Nitro type and duration selection"""
    
    def __init__(self):
        super().__init__(timeout=300)
    
    @discord.ui.button(label="Nitro Basic", style=discord.ButtonStyle.secondary, emoji="💜")
    async def nitro_basic(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_nitro_type(interaction, "Nitro Basic")
    
    @discord.ui.button(label="Nitro Gaming", style=discord.ButtonStyle.primary, emoji="🎮")
    async def nitro_gaming(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_nitro_type(interaction, "Nitro Gaming")
    
    async def handle_nitro_type(self, interaction: discord.Interaction, nitro_type: str):
        """Handle nitro type selection"""
        view = NitroDurationView(nitro_type)
        
        embed = discord.Embed(
            title=f"💎 {nitro_type}",
            description="اختر مدة الاشتراك:",
            color=discord.Color.purple()
        )
        
        await interaction.response.edit_message(embed=embed, view=view)

class NitroDurationView(discord.ui.View):
    """Nitro duration selection"""
    
    def __init__(self, nitro_type: str):
        super().__init__(timeout=300)
        self.nitro_type = nitro_type
    
    @discord.ui.button(label="شهري", style=discord.ButtonStyle.secondary, emoji="📅")
    async def monthly(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_duration(interaction, "شهري")
    
    @discord.ui.button(label="سنوي", style=discord.ButtonStyle.primary, emoji="📆")
    async def yearly(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_duration(interaction, "سنوي")
    
    async def handle_duration(self, interaction: discord.Interaction, duration: str):
        """Handle duration selection"""
        product_name = f"{self.nitro_type} - {duration}"
        
        # Check availability
        is_available = await interaction.client.db.is_product_available(product_name)
        if not is_available:
            await interaction.response.send_message(
                f"❌ عذراً، {product_name} غير متوفر حالياً. يرجى اختيار خيار آخر.",
                ephemeral=True
            )
            return
        
        # Get price from config
        price = interaction.client.config.get(f'products.نيترو.subcategories.{product_name}.price', 0.0)
        
        embed = discord.Embed(
            title="✅ تم تأكيد اختيارك",
            description=f"**المنتج:** {product_name}\n**السعر:** ${price:.2f}",
            color=discord.Color.green()
        )
        
        # Update ticket with product info
        query = '''
            UPDATE tickets 
            SET product_name = ?, product_details = ?, price = ?
            WHERE channel_id = ?
        '''
        await interaction.client.db.execute_query(
            query, 
            (product_name, f"نوع: {self.nitro_type}, المدة: {duration}", price, interaction.channel.id)
        )
        
        # Show payment options
        payment_view = PaymentSelectionView(product_name, price)
        
        await interaction.response.edit_message(embed=embed, view=payment_view)

class DesignDetailsView(discord.ui.View):
    """Design details collection"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="تم إرفاق التفاصيل", style=discord.ButtonStyle.primary, emoji=Emojis.SUCCESS)
    async def details_provided(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm design details are provided"""
        embed = discord.Embed(
            title="✅ تم استلام طلب التصميم",
            description="شكراً لك! سيقوم فريق العمل بمراجعة طلبك وتحديد السعر قريباً.",
            color=discord.Color.green()
        )
        
        # Update ticket
        query = '''
            UPDATE tickets 
            SET product_name = ?, product_details = ?
            WHERE channel_id = ?
        '''
        await interaction.client.db.execute_query(
            query, 
            ("تصميم", "في انتظار مراجعة فريق العمل", interaction.channel.id)
        )
        
        await interaction.response.edit_message(embed=embed, view=None)

class PaymentSelectionView(discord.ui.View):
    """Payment method selection"""
    
    def __init__(self, product_name: str, price: float):
        super().__init__(timeout=600)
        self.product_name = product_name
        self.price = price
    
    @discord.ui.button(label=f"{Emojis.CREDIT} Credit", style=discord.ButtonStyle.primary)
    async def credit_payment(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_payment_method(interaction, "Credit")
    
    @discord.ui.button(label=f"{Emojis.PAYPAL} PayPal", style=discord.ButtonStyle.secondary)
    async def paypal_payment(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_payment_method(interaction, "PayPal")
    
    @discord.ui.button(label=f"{Emojis.BANK} تحويل بنكي", style=discord.ButtonStyle.secondary)
    async def bank_transfer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_payment_method(interaction, "تحويل بنكي")
    
    async def handle_payment_method(self, interaction: discord.Interaction, payment_method: str):
        """Handle payment method selection"""
        try:
            # Update ticket with payment method
            query = '''
                UPDATE tickets 
                SET payment_method = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                (payment_method, interaction.channel.id)
            )
            
            # Get payment information
            payment_info = interaction.client.config.get(f'payment_methods.{payment_method.lower()}', {})
            
            embed = discord.Embed(
                title=f"💰 معلومات الدفع - {payment_method}",
                description="يرجى إتمام الدفع ثم إرفاق إثبات الدفع في هذه التذكرة.",
                color=discord.Color.gold()
            )
            
            embed.add_field(
                name="المنتج",
                value=self.product_name,
                inline=True
            )
            
            embed.add_field(
                name="السعر",
                value=f"${self.price:.2f}",
                inline=True
            )
            
            if payment_method == "Credit":
                responsible_user = payment_info.get('responsible_user', '@اسم_المسؤول')
                channel_id = payment_info.get('channel_id')
                channel_mention = f"<#{channel_id}>" if channel_id else "#credits-room"
                
                embed.add_field(
                    name="تعليمات الدفع",
                    value=f"للدفع عبر Credit، يرجى تحويل المبلغ إلى الشخص التالي في قناة {channel_mention}:\nالشخص المسؤول: {responsible_user}",
                    inline=False
                )
                
            elif payment_method == "PayPal":
                email = payment_info.get('email', 'your-paypal@email.com')
                embed.add_field(
                    name="تعليمات الدفع",
                    value=f"للدفع عبر PayPal، يرجى التحويل إلى الإيميل التالي:\n**{email}**",
                    inline=False
                )
                
            elif payment_method == "تحويل بنكي":
                bank_name = payment_info.get('bank_name', 'اسم البنك')
                account_number = payment_info.get('account_number', 'رقم الحساب')
                account_holder = payment_info.get('account_holder', 'اسم المستفيد')
                
                embed.add_field(
                    name="تعليمات الدفع",
                    value=f"""
                    للدفع عبر التحويل البنكي، يرجى التحويل إلى:
                    **اسم البنك:** {bank_name}
                    **رقم الحساب:** {account_number}
                    **اسم المستفيد:** {account_holder}
                    """,
                    inline=False
                )
            
            embed.add_field(
                name="⚠️ مهم",
                value="بعد إتمام الدفع، يرجى إرفاق صورة إثبات الدفع في هذه التذكرة ليتم مراجعتها من قبل فريق العمل.",
                inline=False
            )
            
            await interaction.response.edit_message(embed=embed, view=None)
            
            # Send notification about payment proof requirement
            proof_embed = discord.Embed(
                title="📸 في انتظار إثبات الدفع",
                description="يرجى إرفاق صورة إثبات الدفع لإكمال العملية.",
                color=discord.Color.orange()
            )
            
            # Setup payment proof listener
            view = PaymentProofView(self.product_name, self.price, payment_method)
            await interaction.followup.send(embed=proof_embed, view=view)
            
        except Exception as e:
            logging.error(f"خطأ في معالجة طريقة الدفع: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء معالجة طريقة الدفع.",
                ephemeral=True
            )

class PaymentProofView(discord.ui.View):
    """Payment proof handling"""
    
    def __init__(self, product_name: str, price: float, payment_method: str):
        super().__init__(timeout=None)
        self.product_name = product_name
        self.price = price
        self.payment_method = payment_method
    
    @discord.ui.button(label="تم إرفاق إثبات الدفع", style=discord.ButtonStyle.success, emoji="✅")
    async def payment_proof_uploaded(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle payment proof confirmation"""
        try:
            # Get staff role
            staff_role_id = interaction.client.config.get('staff_role_id')
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None
            
            embed = discord.Embed(
                title="✅ تم استلام إثبات الدفع",
                description="شكراً لك! تم إبلاغ فريق العمل وسيتم مراجعة إثبات الدفع قريباً.",
                color=discord.Color.green()
            )
            
            if staff_role:
                embed.add_field(
                    name="👥 فريق العمل",
                    value=f"{staff_role.mention} يرجى مراجعة إثبات الدفع أعلاه.",
                    inline=False
                )
            
            embed.add_field(
                name="📋 تفاصيل الطلب",
                value=f"**المنتج:** {self.product_name}\n**السعر:** ${self.price:.2f}\n**طريقة الدفع:** {self.payment_method}",
                inline=False
            )
            
            await interaction.response.edit_message(embed=embed, view=None)
            
            # Mention staff in a separate message
            if staff_role:
                await interaction.followup.send(
                    f"{staff_role.mention} **تنبيه:** تم رفع إثبات دفع جديد في هذه التذكرة، يرجى المراجعة."
                )
                
        except Exception as e:
            logging.error(f"خطأ في معالجة إثبات الدفع: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء معالجة إثبات الدفع.",
                ephemeral=True
            )

class AccountsDetailsView(discord.ui.View):
    """Accounts details confirmation view"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="تم تحديد نوع الحساب", style=discord.ButtonStyle.primary, emoji="💻")
    async def account_specified(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm account type is specified"""
        embed = discord.Embed(
            title="✅ تم استلام طلب الحساب",
            description="شكراً لك! سيقوم فريق العمل بمراجعة طلبك وتحديد توفر الحساب قريباً.",
            color=discord.Color.green()
        )
        
        # Update ticket
        query = '''
            UPDATE tickets 
            SET product_name = ?, product_details = ?
            WHERE channel_id = ?
        '''
        await interaction.client.db.execute_query(
            query, 
            ("حسابات", "في انتظار مراجعة فريق العمل", interaction.channel.id)
        )
        
        await interaction.response.edit_message(embed=embed, view=None)

class OtherDetailsView(discord.ui.View):
    """Other products details confirmation view"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="تم توضيح التفاصيل", style=discord.ButtonStyle.primary, emoji="📦")
    async def details_specified(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm product details are specified"""
        embed = discord.Embed(
            title="✅ تم استلام طلب المنتج",
            description="شكراً لك! سيقوم فريق العمل بمراجعة طلبك وتحديد السعر والتوفر قريباً.",
            color=discord.Color.green()
        )
        
        # Update ticket
        query = '''
            UPDATE tickets 
            SET product_name = ?, product_details = ?
            WHERE channel_id = ?
        '''
        await interaction.client.db.execute_query(
            query, 
            ("منتجات أخرى", "في انتظار مراجعة فريق العمل", interaction.channel.id)
        )
        
        await interaction.response.edit_message(embed=embed, view=None)

class CustomProductModal(discord.ui.Modal):
    """Modal for custom product requests"""
    
    def __init__(self):
        super().__init__(title="طلب منتج مخصص", timeout=300)
        
        self.product_name = discord.ui.TextInput(
            label="اسم المنتج أو الخدمة",
            placeholder="مثال: تطبيق جوال، موقع ويب، خدمة تصميم خاصة...",
            max_length=100,
            required=True
        )
        
        self.product_description = discord.ui.TextInput(
            label="وصف تفصيلي للطلب",
            placeholder="يرجى وصف ما تريده بالتفصيل، المميزات المطلوبة، أي ملاحظات خاصة...",
            style=discord.TextStyle.paragraph,
            max_length=1000,
            required=True
        )
        
        self.expected_price = discord.ui.TextInput(
            label="السعر المتوقع أو المتفق عليه (اختياري)",
            placeholder="مثال: $50، 100 دولار، حسب الاتفاق...",
            max_length=50,
            required=False
        )
        
        self.add_item(self.product_name)
        self.add_item(self.product_description)
        self.add_item(self.expected_price)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle modal submission"""
        try:
            # Create detailed product request
            product_details = f"""
**اسم المنتج/الخدمة:** {self.product_name.value}

**الوصف التفصيلي:**
{self.product_description.value}

**السعر المتوقع:** {self.expected_price.value if self.expected_price.value else "لم يحدد"}
            """
            
            # Update ticket with custom product details
            query = '''
                UPDATE tickets 
                SET product_name = ?, product_details = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                ("منتجات أخرى", product_details, interaction.channel.id)
            )
            
            # Create confirmation view with "Done" button
            view = CustomProductConfirmView()
            
            embed = discord.Embed(
                title="📝 تم استلام طلبك المخصص",
                description=f"شكراً لك! تم تسجيل طلبك بالتفاصيل التالية:",
                color=discord.Color.blue()
            )
            
            embed.add_field(
                name="🏷️ اسم المنتج/الخدمة",
                value=self.product_name.value,
                inline=False
            )
            
            embed.add_field(
                name="📋 الوصف التفصيلي", 
                value=self.product_description.value[:500] + ("..." if len(self.product_description.value) > 500 else ""),
                inline=False
            )
            
            if self.expected_price.value:
                embed.add_field(
                    name="💰 السعر المتوقع",
                    value=self.expected_price.value,
                    inline=True
                )
            
            embed.add_field(
                name="📌 الخطوة التالية",
                value="اضغط على زر 'تم' بالأسفل لإشعار فريق العمل بطلبك",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logging.error(f"خطأ في معالجة الطلب المخصص: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء معالجة طلبك. يرجى المحاولة مرة أخرى.",
                ephemeral=True
            )

class CustomProductConfirmView(discord.ui.View):
    """Confirmation view for custom product requests"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="تم", style=discord.ButtonStyle.success, emoji="✅")
    async def confirm_custom_product(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm custom product request and notify staff"""
        try:
            # Get staff role
            staff_role_id = interaction.client.config.get('staff_role_id')
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None
            
            embed = discord.Embed(
                title="✅ تم إرسال طلبك بنجاح",
                description="شكراً لك! تم إبلاغ فريق العمل بطلبك المخصص وسيتواصلون معك قريباً لمناقشة التفاصيل والسعر.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="⏰ وقت الاستجابة المتوقع",
                value="عادة ما نرد خلال 24 ساعة",
                inline=False
            )
            
            await interaction.response.edit_message(embed=embed, view=None)
            
            # Send notification to staff in the ticket channel
            if staff_role:
                notification_embed = discord.Embed(
                    title="🔔 طلب منتج مخصص جديد",
                    description=f"تم استلام طلب منتج مخصص من {interaction.user.mention}",
                    color=discord.Color.orange()
                )
                
                notification_embed.add_field(
                    name="📋 الإجراء المطلوب",
                    value="يرجى مراجعة تفاصيل الطلب أعلاه والرد على العميل بالسعر والتوفر.",
                    inline=False
                )
                
                await interaction.followup.send(
                    f"{staff_role.mention}",
                    embed=notification_embed
                )
            
        except Exception as e:
            logging.error(f"خطأ في تأكيد الطلب المخصص: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إرسال الطلب.",
                ephemeral=True
            )

    # New product handlers for the additional categories
    async def handle_credit_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle credit products selection"""
        embed = discord.Embed(
            title="💳 كردت الألعاب والمنصات",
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
            title="🎨 أكانت وتأثيرات",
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
            title="💰 فيزا وخدمات الدفع",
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
        super().__init__(timeout=600)
        self.product_type = product_type
    
    @discord.ui.button(label="تم تحديد المنتج", style=discord.ButtonStyle.success, emoji="✅")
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
