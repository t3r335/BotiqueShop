import discord
from discord.ext import commands
from typing import Union, List
import logging

class PermissionManager:
    """Permission management utilities"""
    
    def __init__(self, bot):
        self.bot = bot
    
    def has_role(self, member: discord.Member, role_ids: Union[int, List[int]]) -> bool:
        """Check if member has any of the specified roles"""
        if isinstance(role_ids, int):
            role_ids = [role_ids]
        
        member_role_ids = [role.id for role in member.roles]
        return any(role_id in member_role_ids for role_id in role_ids)
    
    def is_admin(self, member: discord.Member) -> bool:
        """Check if member is admin"""
        # Check for administrator permission
        if member.guild_permissions.administrator:
            return True
        
        # Check for configured admin role
        admin_role_id = self.bot.config.get('admin_role_id')
        if admin_role_id and self.has_role(member, admin_role_id):
            return True
        
        # Check for owner
        if member.id == member.guild.owner_id:
            return True
        
        return False
    
    def is_staff(self, member: discord.Member) -> bool:
        """Check if member is staff"""
        # Admins are also staff
        if self.is_admin(member):
            return True
        
        # Check for configured staff role
        staff_role_id = self.bot.config.get('staff_role_id')
        if staff_role_id and self.has_role(member, staff_role_id):
            return True
        
        return False
    
    def can_use_command(self, member: discord.Member, command_level: str) -> bool:
        """Check if member can use command based on level"""
        if command_level == "admin":
            return self.is_admin(member)
        elif command_level == "staff":
            return self.is_staff(member)
        elif command_level == "everyone":
            return True
        else:
            return False

def require_role(role_level: str):
    """Decorator to require specific role level"""
    async def predicate(ctx):
        if not hasattr(ctx.bot, 'permission_manager'):
            ctx.bot.permission_manager = PermissionManager(ctx.bot)
        
        perm_manager = ctx.bot.permission_manager
        
        if not perm_manager.can_use_command(ctx.author, role_level):
            if role_level == "admin":
                await ctx.send("❌ هذا الأمر مخصص للإدارة فقط.")
            elif role_level == "staff":
                await ctx.send("❌ هذا الأمر مخصص لفريق العمل والإدارة فقط.")
            return False
        
        return True
    
    return commands.check(predicate)

def require_ticket_channel():
    """Decorator to require command to be used in ticket channel"""
    async def predicate(ctx):
        # Check if channel name starts with ticket pattern
        if not ctx.channel.name.startswith('ticket-'):
            await ctx.send("❌ هذا الأمر يمكن استخدامه في قنوات التذاكر فقط.")
            return False
        
        return True
    
    return commands.check(predicate)

class PermissionError(commands.CheckFailure):
    """Custom exception for permission errors"""
    pass

def setup_permissions(bot):
    """Setup permission manager for bot"""
    bot.permission_manager = PermissionManager(bot)
    logging.info("تم إعداد مدير الصلاحيات")
