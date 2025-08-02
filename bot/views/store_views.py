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
                emoji="🏠"
            ),
            discord.SelectOption(
                label="نيتروهات",
                description="اشتراكات Discord Nitro",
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
                await self.handle_effects_selection_ephemeral(interaction)
            elif selected_product == "نيتروهات":
                await self.handle_nitro_new_selection_ephemeral(interaction)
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
    
    async def handle_design_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle design product selection with ephemeral message"""
        embed = discord.Embed(
            title=f"{Emojis.DESIGN} لقد اخترت قسم التصاميم",
            description="لإكمال طلبك، يرجى تزويدنا بالآتي:",
            color=discord.Color.purple()
        )
        
        embed.add_field(
            name="📋 المطلوب",
            value="""
            1. **صورة الأفاتار** التي تريد استخدامها في التصميم
            2. **الاسم أو النص** الذي تريد إضافته  
            3. **الألوان المفضلة** (اختياري)
            4. **نوع التصميم** (لوقو، بانر، أفاتار)
            """,
            inline=False
        )
        
        view = DesignDetailsView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def handle_nitro_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle nitro product selection with ephemeral message"""
        embed = discord.Embed(
            title="💎 اختر نوع ومدة اشتراك النيترو",
            color=discord.Color.purple()
        )
        
        view = NitroSelectionView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def handle_effects_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle effects product selection with public message"""
        embed = discord.Embed(
            title="🏠 لقد اخترت قسم الافكتات",
            description="الرجاء اتباع الخطوات التالية بالترتيب:",
            color=discord.Color.green()
        )
        
        # إضافة صورة القسم
        file_path = "bot/assets/category_images/features.jpg"
        try:
            file = discord.File(file_path, filename="features.jpg")
            embed.set_image(url="attachment://features.jpg")
        except:
            file = None
        
        embed.add_field(
            name="📝 الخطوات المطلوبة",
            value="""
            **1️⃣ اكتب اسم الافكت المطلوب**
            مثال: `Angry Birds Effect`
            
            **2️⃣ اكتب سعر الافكت**
            مثال: `5` (بالدولار)
            
            **3️⃣ ارسل صورة الافكت**
            صورة توضيحية للافكت المطلوب
            """,
            inline=False
        )
        
        embed.add_field(
            name="💡 ملاحظة مهمة",
            value="سيتم تغيير اسم التذكرة تلقائياً عند إرسال المعلومات\nمثال: `angry-5`",
            inline=False
        )
        
        # Update ticket with product info
        await self.update_ticket_product(interaction, "افكتات", "في انتظار تحديد نوع الافكت والسعر")
        
        # Send as public message instead of ephemeral
        if file:
            await interaction.response.send_message(embed=embed, file=file)
        else:
            await interaction.response.send_message(embed=embed)
    

    async def handle_nitro_new_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle new nitro products selection"""
        embed = discord.Embed(
            title="💎 نيترو",
            description="اختر نوع النيترو:",
            color=discord.Color.purple()
        )
        
        # إضافة صورة القسم
        file_path = "bot/assets/category_images/nitro.jpg"
        try:
            file = discord.File(file_path, filename="nitro.jpg")
            embed.set_image(url="attachment://nitro.jpg")
        except:
            file = None
        
        view = NitroSelectionView()
        if file:
            await interaction.response.send_message(embed=embed, view=view, file=file, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_visa_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle visa/payment cards selection"""
        embed = discord.Embed(
            title="💰 فيزا",
            description="اختر نوع التفعيل:",
            color=discord.Color.green()
        )
        
        # إضافة صورة القسم
        file_path = "bot/assets/category_images/visa.jpg"
        try:
            file = discord.File(file_path, filename="visa.jpg")
            embed.set_image(url="attachment://visa.jpg")
        except:
            file = None
        
        view = VisaSelectionView()
        if file:
            await interaction.response.send_message(embed=embed, view=view, file=file, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def handle_posts_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle Discord Server Boosts selection"""
        embed = discord.Embed(
            title="🚀 بوستات",
            description="اختر عدد البوستات:",
            color=discord.Color.purple()
        )
        
        # إضافة صورة القسم
        file_path = "bot/assets/category_images/boosts.jpg"
        try:
            file = discord.File(file_path, filename="boosts.jpg")
            embed.set_image(url="attachment://boosts.jpg")
        except:
            file = None
        
        view = BoostsSelectionView()
        if file:
            await interaction.response.send_message(embed=embed, view=view, file=file, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def handle_other_selection_ephemeral(self, interaction: discord.Interaction):
        """Handle other products selection with ephemeral message"""
        embed = discord.Embed(
            title="📦 منتجات أخرى",
            description="يرجى وصف المنتج أو الخدمة التي تريدها بالتفصيل.",
            color=discord.Color.orange()
        )
        
        # إضافة صورة القسم (سنستخدم صورة تحويل العملات للمنتجات الأخرى)
        file_path = "bot/assets/category_images/currency_transfer.jpg"
        try:
            file = discord.File(file_path, filename="currency_transfer.jpg")
            embed.set_image(url="attachment://currency_transfer.jpg")
        except:
            file = None
        
        embed.add_field(
            name="💡 يرجى تضمين",
            value="• وصف المنتج أو الخدمة\n• السعر المتوقع أو المتفق عليه\n• أي تفاصيل إضافية مهمة",
            inline=False
        )
        
        # Update ticket with product info
        await self.update_ticket_product(interaction, "أخرى", "في انتظار تحديد التفاصيل")
        
        view = OtherDetailsView()
        if file:
            await interaction.response.send_message(embed=embed, view=view, file=file, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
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
    """Nitro type selection"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="نيترو بيسك", style=discord.ButtonStyle.secondary, emoji="💜")
    async def nitro_basic(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_duration_selection(interaction, "نيترو بيسك")
    
    @discord.ui.button(label="قيمنق", style=discord.ButtonStyle.primary, emoji="🎮")
    async def nitro_gaming(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_duration_selection(interaction, "قيمنق")
    
    async def show_duration_selection(self, interaction: discord.Interaction, nitro_type: str):
        """Show duration selection for the chosen nitro type"""
        try:
            embed = discord.Embed(
                title=f"💎 {nitro_type}",
                description="اختر المدة:",
                color=discord.Color.purple()
            )
            
            view = NitroDurationView(nitro_type)
            await interaction.response.edit_message(embed=embed, view=view)
            
        except Exception as e:
            logging.error(f"خطأ في عرض خيارات المدة للنيترو: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء عرض خيارات المدة.",
                ephemeral=True
            )

class NitroDurationView(discord.ui.View):
    """Nitro duration selection"""
    
    def __init__(self, nitro_type: str):
        super().__init__(timeout=600)
        self.nitro_type = nitro_type
    
    @discord.ui.button(label="شهر", style=discord.ButtonStyle.secondary, emoji="📅")
    async def monthly(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.finalize_nitro_selection(interaction, "شهر")
    
    @discord.ui.button(label="سنة", style=discord.ButtonStyle.primary, emoji="📆")
    async def yearly(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.finalize_nitro_selection(interaction, "سنة")
    
    async def finalize_nitro_selection(self, interaction: discord.Interaction, duration: str):
        """Finalize the nitro selection and show payment options"""
        try:
            full_product_name = f"{self.nitro_type} - {duration}"
            
            # Get price from config
            config = interaction.client.config
            price = config.get(f'products.نيترو.subcategories.{full_product_name}.price', 0)
            
            embed = discord.Embed(
                title="✅ نيترو",
                description=f"**{full_product_name}** - **${price:.0f}**",
                color=discord.Color.green()
            )
            
            # Update ticket with nitro info
            query = '''
                UPDATE tickets 
                SET product_name = ?, product_details = ?, price = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                ("نيترو", f"{full_product_name}", price, interaction.channel.id)
            )
            
            # Show payment options
            view = PaymentSelectionView("نيترو", price)
            await interaction.response.edit_message(embed=embed, view=view)
            
        except Exception as e:
            logging.error(f"خطأ في إنهاء اختيار النيترو: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إنهاء اختيار النيترو.",
                ephemeral=True
            )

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

class EffectsDetailsView(discord.ui.View):
    """Effects details confirmation view"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="تم تحديد نوع الافكت", style=discord.ButtonStyle.primary, emoji="🏠")
    async def effect_specified(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm effect type is specified"""
        embed = discord.Embed(
            title="✅ تم استلام طلب الافكت",
            description="شكراً لك! سيقوم فريق العمل بمراجعة طلبك وتحديد توفر الافكت قريباً.",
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
            ("افكتات", "في انتظار مراجعة فريق العمل", interaction.channel.id)
        )
        
        await interaction.response.edit_message(embed=embed, view=None)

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

class BoostsSelectionView(discord.ui.View):
    """Discord Server Boosts selection view"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="7 بوست", style=discord.ButtonStyle.secondary, emoji="🚀")
    async def seven_boosts(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle 7 boosts selection"""
        await self.show_duration_selection(interaction, "7 بوست")
    
    @discord.ui.button(label="14 بوست", style=discord.ButtonStyle.primary, emoji="💎")
    async def fourteen_boosts(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle 14 boosts selection"""
        await self.show_duration_selection(interaction, "14 بوست")
    
    async def show_duration_selection(self, interaction: discord.Interaction, boost_count: str):
        """Show duration selection for the chosen boost count"""
        try:
            embed = discord.Embed(
                title=f"🚀 {boost_count}",
                description="اختر المدة:",
                color=discord.Color.purple()
            )
            
            view = BoostDurationView(boost_count)
            await interaction.response.edit_message(embed=embed, view=view)
            
        except Exception as e:
            logging.error(f"خطأ في عرض خيارات المدة للبوستات: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء عرض خيارات المدة.",
                ephemeral=True
            )

class BoostDurationView(discord.ui.View):
    """View for selecting boost duration"""
    
    def __init__(self, boost_count: str):
        super().__init__(timeout=600)
        self.boost_count = boost_count
    
    @discord.ui.button(label="شهر واحد", style=discord.ButtonStyle.secondary, emoji="📅")
    async def one_month(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle 1 month duration selection"""
        await self.finalize_boost_selection(interaction, "شهر واحد")
    
    @discord.ui.button(label="3 أشهر", style=discord.ButtonStyle.primary, emoji="📆")
    async def three_months(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle 3 months duration selection"""
        await self.finalize_boost_selection(interaction, "3 أشهر")
    
    async def finalize_boost_selection(self, interaction: discord.Interaction, duration: str):
        """Finalize the boost selection and show payment options"""
        try:
            full_product_name = f"{self.boost_count} - {duration}"
            
            # Get price from config
            config = interaction.client.config
            price = config.get(f'products.بوستات.subcategories.{full_product_name}.price', 0)
            
            embed = discord.Embed(
                title="✅ بوستات",
                description=f"**{full_product_name}** - **${price:.0f}**",
                color=discord.Color.green()
            )
            
            # Update ticket with boost info
            query = '''
                UPDATE tickets 
                SET product_name = ?, product_details = ?, price = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                ("بوستات", f"{full_product_name} - في انتظار رابط السيرفر", price, interaction.channel.id)
            )
            
            # Show payment options
            view = PaymentSelectionView("بوستات", price)
            await interaction.response.edit_message(embed=embed, view=view)
            
        except Exception as e:
            logging.error(f"خطأ في إنهاء اختيار البوستات: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إنهاء اختيار البوستات.",
                ephemeral=True
            )

class VisaSelectionView(discord.ui.View):
    """Visa activation type selection view"""
    
    def __init__(self):
        super().__init__(timeout=600)
    
    @discord.ui.button(label="تفعيل داخل حساب", style=discord.ButtonStyle.secondary, emoji="👤")
    async def inside_account(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle inside account activation"""
        await self.finalize_visa_selection(interaction, "تفعيل داخل حساب")
    
    @discord.ui.button(label="تفعيل لوحدك", style=discord.ButtonStyle.primary, emoji="🔐")
    async def solo_activation(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle solo activation"""
        await self.finalize_visa_selection(interaction, "تفعيل لوحدك")
    
    async def finalize_visa_selection(self, interaction: discord.Interaction, visa_type: str):
        """Finalize the visa selection and show payment options"""
        try:
            # Get price from config
            config = interaction.client.config
            price = config.get(f'products.فيزا.subcategories.{visa_type}.price', 0)
            
            embed = discord.Embed(
                title="✅ فيزا",
                description=f"**{visa_type}** - **${price:.0f}**",
                color=discord.Color.green()
            )
            
            # Update ticket with visa info
            query = '''
                UPDATE tickets 
                SET product_name = ?, product_details = ?, price = ?
                WHERE channel_id = ?
            '''
            await interaction.client.db.execute_query(
                query, 
                ("فيزا", f"{visa_type}", price, interaction.channel.id)
            )
            
            # Show payment options
            view = PaymentSelectionView("فيزا", price)
            await interaction.response.edit_message(embed=embed, view=view)
            
        except Exception as e:
            logging.error(f"خطأ في إنهاء اختيار الفيزا: {e}")
            await interaction.response.send_message(
                "❌ حدث خطأ أثناء إنهاء اختيار الفيزا.",
                ephemeral=True
            )
