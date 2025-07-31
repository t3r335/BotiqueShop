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
        
        # Add persistent views - simplified version
        # self.add_view(StoreView())
        # self.add_view(ProductSelectionView())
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
        
        # Set initial bot status to "Space world"
        await self.change_presence(
            activity=discord.Activity(type=discord.ActivityType.playing, name="Space world"),
            status=discord.Status.online
        )
        
        # After 10 seconds, change to "dev by lord"
        asyncio.create_task(self.change_status_after_delay())
    
    async def change_status_after_delay(self):
        """Change bot status to 'dev by lord' after 10 seconds"""
        await asyncio.sleep(10)
        await self.change_presence(
            activity=discord.Activity(type=discord.ActivityType.playing, name="dev by lord"),
            status=discord.Status.online
        )
    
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
