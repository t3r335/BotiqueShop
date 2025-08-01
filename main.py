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
        """Handle messages and auto-rename tickets based on price"""
        if message.author.bot:
            return
            
        # Check if this is a ticket channel
        if message.channel.name.startswith('ticket-'):
            await self.handle_ticket_price_detection(message)
        
        # Process commands
        await self.process_commands(message)
    
    async def handle_ticket_price_detection(self, message):
        """Detect price in message and rename ticket accordingly"""
        try:
            import re
            
            # Get ticket info from database
            query = "SELECT product_name FROM tickets WHERE channel_id = ?"
            result = await self.db.execute_query(query, (message.channel.id,))
            
            if not result:
                return
                
            product_name = result[0]['product_name']
            if not product_name:
                return
            
            # Extract numbers from message (looking for prices)
            price_patterns = [
                r'(\d+)\s*(?:دولار|dollar|د|$)',  # X dollar/دولار
                r'(\d+)\s*(?:ريال|sr|ر)',          # X riyal
                r'(\d+)k',                          # Xk (thousands)
                r'(\d+)',                           # Any number
            ]
            
            price = None
            for pattern in price_patterns:
                match = re.search(pattern, message.content.lower())
                if match:
                    price = match.group(1)
                    break
            
            if price:
                # Create new channel name based on product type
                new_name = None
                if product_name == "افكتات":
                    new_name = f"effect-{price}"
                elif product_name == "نيتروهات":
                    new_name = f"nitro-{price}"
                elif product_name == "فيزا":
                    new_name = f"visa-{price}"
                elif product_name == "بوستات":
                    new_name = f"post-{price}"
                elif product_name == "أخرى":
                    new_name = f"other-{price}"
                
                if new_name and new_name != message.channel.name:
                    # Rename the channel
                    await message.channel.edit(name=new_name)
                    
                    # Send confirmation
                    embed = discord.Embed(
                        title="✅ تم تحديث اسم التذكرة",
                        description=f"تم تغيير اسم التذكرة إلى `{new_name}` بناءً على السعر المذكور ({price})",
                        color=discord.Color.green()
                    )
                    await message.channel.send(embed=embed, delete_after=10)
                    
        except Exception as e:
            logging.error(f"خطأ في تحديد السعر وتغيير اسم التذكرة: {e}")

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
