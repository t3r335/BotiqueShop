import discord
from discord.ext import commands
import asyncio
import os
import logging
from bot.database import Database
from bot.commands.slash_commands import SlashCommands
from bot.commands.prefix_commands import PrefixCommands
from bot.views.store_views import StoreView, ProductSelectionView
from bot.views.payment_confirmation import PaymentConfirmationView, PaymentInvoiceView
from bot.config import Config
from bot.privacy_config import PrivacySettings

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class DiscordStoreBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        
        super().__init__(
            command_prefix='-',
            intents=intents,
            help_command=None
        )
        
        self.config = Config()
        self.db = Database()
        self.privacy = PrivacySettings()
        
    async def setup_hook(self):
        """Called when the bot is starting up"""
        # Initialize database
        await self.db.initialize()
        
        # Add persistent views
        self.add_view(StoreView())
        self.add_view(ProductSelectionView())
        self.add_view(PaymentConfirmationView())
        self.add_view(PaymentInvoiceView())
        
        # Add cogs
        await self.add_cog(SlashCommands(self))
        await self.add_cog(PrefixCommands(self))
        
        # Sync slash commands
        try:
            synced = await self.tree.sync()
            logging.info(f"تم مزامنة {len(synced)} أمر slash")
        except Exception as e:
            logging.error(f"فشل في مزامنة أوامر slash: {e}")
    
    async def on_ready(self):
        """Called when the bot is ready"""
        logging.info(f'{self.user} متصل ومستعد!')
        if self.user:
            logging.info(f'Bot ID: {self.user.id}')
        
        # Set bot status
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="متجر ديسكورد | /shop"
            )
        )
    
    async def on_message(self, message):
        """Handle incoming messages"""
        # Ignore bot messages
        if message.author.bot:
            return
            
        # Check if message is in a ticket channel
        if (message.channel and 
            isinstance(message.channel, discord.TextChannel) and 
            message.channel.name.startswith('ticket-')):
            
            await self.handle_ticket_message(message)
        
        # Process commands
        await self.process_commands(message)
    
    async def handle_ticket_message(self, message):
        """Handle messages in ticket channels for effects tracking"""
        try:
            # Check if ticket is waiting for effects details
            query = '''
                SELECT product_name, product_details, effect_name, effect_price, effect_image_sent 
                FROM tickets 
                WHERE channel_id = ?
            '''
            result = await self.db.execute_query(query, (message.channel.id,), fetch=True)
            
            if not result:
                return
                
            ticket_data = result[0]
            product_name = ticket_data['product_name']
            product_details = ticket_data['product_details']
            effect_name = ticket_data['effect_name']
            effect_price = ticket_data['effect_price']
            effect_image_sent = ticket_data['effect_image_sent']
            
            logging.info(f"بيانات التذكرة: اسم المنتج={product_name}, اسم الافكت={effect_name}, سعر الافكت={effect_price}")
            
            # Only process if this is an effects ticket
            if product_name != "افكتات":
                return
            
            # Step 3: Image upload
            if message.attachments and effect_name and effect_price and not effect_image_sent:
                await self.handle_effect_image(message, effect_name, effect_price)
                return
            
            # Process text messages
            content = message.content.strip()
            if len(content) < 1:
                return
            
            # Step 1: Effect name (if not set)
            if not effect_name:
                await self.handle_effect_name(message, content)
                return
            
            # Step 2: Effect price (if name is set but price is not)
            if effect_name and not effect_price:
                logging.info(f"محاولة معالجة السعر: {content}")
                try:
                    price = float(content)
                    if 0 < price <= 1000:
                        logging.info(f"السعر صحيح: {price}")
                        await self.handle_effect_price(message, price)
                        return
                    else:
                        logging.info(f"السعر خارج النطاق: {price}")
                except ValueError as e:
                    logging.info(f"خطأ في تحويل السعر: {e}")
                    pass
                    
        except Exception as e:
            logging.error(f"خطأ في معالجة رسالة التذكرة: {e}")
    
    async def handle_effect_name(self, message, name):
        """Handle effect name input"""
        try:
            clean_name = self.clean_effect_name(name)
            
            # Update effect name
            await self.db.execute_query(
                'UPDATE tickets SET effect_name = ? WHERE channel_id = ?',
                (clean_name, message.channel.id)
            )
            
            # Delete user message
            try:
                await message.delete()
            except:
                pass
            
            # Send simple price request
            await message.channel.send("اكتب سعر الافكت")
                
        except Exception as e:
            logging.error(f"خطأ في تحديد اسم الافكت: {e}")
    
    async def handle_effect_price(self, message, price):
        """Handle effect price input"""
        try:
            # Update effect price
            await self.db.execute_query(
                'UPDATE tickets SET effect_price = ? WHERE channel_id = ?',
                (price, message.channel.id)
            )
            
            # Delete user message
            try:
                await message.delete()
            except:
                pass
            
            # Send simple image request
            await message.channel.send("ارسل صورة الافكت")
                
        except Exception as e:
            logging.error(f"خطأ في تحديد سعر الافكت: {e}")
    
    async def handle_effect_image(self, message, effect_name, effect_price):
        """Handle effect image upload and complete the process"""
        try:
            # Save image URL from the attachment
            image_url = message.attachments[0].url if message.attachments else None
            
            # Update that image was sent
            await self.db.execute_query(
                'UPDATE tickets SET effect_image_sent = 1 WHERE channel_id = ?',
                (message.channel.id,)
            )
            
            # Delete ALL messages in the channel except the initial ticket message
            await self.clear_ticket_messages(message.channel)
            
            # Rename ticket channel
            new_name = f"effect-{effect_name}-{int(effect_price)}"
            await message.channel.edit(name=new_name)
            
            # Create final summary embed with image
            embed = discord.Embed(
                title="✅ تم إكمال طلب الافكت بنجاح",
                description="جميع المعلومات المطلوبة تم استلامها",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="📝 تفاصيل الطلب",
                value=f"""
                **🏷️ اسم الافكت:** {effect_name}
                **💰 السعر:** ${int(effect_price)}
                **📸 الصورة:** تم الاستلام ✅
                **🎫 اسم التذكرة:** {new_name}
                """,
                inline=False
            )
            
            # Add the effect image to embed if available
            if image_url:
                embed.set_image(url=image_url)
            
            embed.add_field(
                name="⏭️ الخطوة التالية",
                value="سيقوم فريق العمل بمراجعة طلبك والرد عليك قريباً",
                inline=False
            )
            
            embed.set_footer(text="شكراً لاختيارك متجرنا!")
            
            await message.channel.send(embed=embed)
            
            # Update ticket details
            await self.db.execute_query(
                'UPDATE tickets SET product_details = ? WHERE channel_id = ?',
                (f"Effect: {effect_name} - ${int(effect_price)} - صورة مرفقة", message.channel.id)
            )
            
        except Exception as e:
            logging.error(f"خطأ في معالجة صورة الافكت: {e}")
    
    async def clear_ticket_messages(self, channel):
        """Clear all messages in ticket channel except initial ticket creation message"""
        try:
            # Get all messages from channel
            messages = []
            async for msg in channel.history(limit=100):
                # Keep the first message (ticket creation) and delete the rest
                if len(messages) > 0:  # Skip the first message
                    messages.append(msg)
            
            # Delete messages in batches
            for msg in messages:
                try:
                    await msg.delete()
                    await asyncio.sleep(0.1)  # Small delay to avoid rate limiting
                except:
                    pass
                    
        except Exception as e:
            logging.error(f"خطأ في حذف رسائل التذكرة: {e}")
    
    def clean_effect_name(self, name):
        """Clean effect name for channel naming"""
        # Remove special characters and spaces, keep only letters and numbers
        import re
        clean = re.sub(r'[^a-zA-Z0-9\u0600-\u06FF]', '', name.lower())
        # Limit length
        return clean[:15] if clean else "effect"
    
    async def rename_effect_ticket(self, channel, effect_name, price):
        """Rename ticket channel with effect name and price"""
        try:
            # Create new channel name
            new_name = f"effect-{effect_name}-{int(price)}"
            
            # Rename channel
            await channel.edit(name=new_name)
            
            # Send confirmation message
            embed = discord.Embed(
                title="✅ تم تحديث اسم التذكرة",
                description=f"تم تغيير اسم التذكرة إلى: **{new_name}**",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="تفاصيل الافكت",
                value=f"**الاسم:** {effect_name}\n**السعر:** ${int(price)}",
                inline=False
            )
            
            await channel.send(embed=embed)
            
            # Update ticket status
            await self.db.execute_query(
                'UPDATE tickets SET product_details = ? WHERE channel_id = ?',
                (f"Afkect: {effect_name} - ${int(price)}", channel.id)
            )
            
        except Exception as e:
            logging.error(f"خطأ في إعادة تسمية التذكرة: {e}")
    


    async def on_command_error(self, ctx, error):
        """Handle command errors"""
        if isinstance(error, commands.CommandNotFound):
            return
        elif isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ ليس لديك الصلاحيات المطلوبة لتنفيذ هذا الأمر.")
        elif isinstance(error, commands.MissingRole):
            await ctx.send("❌ ليس لديك الرتبة المطلوبة لتنفيذ هذا الأمر.")
        else:
            logging.error(f"خطأ في الأمر: {error}")
            await ctx.send("❌ حدث خطأ أثناء تنفيذ الأمر.")

async def main():
    """Main function to run the bot"""
    bot = DiscordStoreBot()
    
    # Get bot token from environment
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        logging.error("DISCORD_TOKEN غير موجود في متغيرات البيئة")
        return
    
    try:
        await bot.start(token)
    except KeyboardInterrupt:
        logging.info("تم إيقاف البوت بواسطة المستخدم")
    except Exception as e:
        logging.error(f"خطأ في تشغيل البوت: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())
