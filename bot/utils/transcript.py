import discord
import asyncio
from datetime import datetime
import html
import logging
from typing import List, Optional

class TranscriptManager:
    """Transcript generation for ticket channels"""
    
    def __init__(self, bot):
        self.bot = bot
    
    async def generate_transcript(self, channel: discord.TextChannel) -> Optional[str]:
        """Generate HTML transcript of a channel"""
        try:
            messages = []
            async for message in channel.history(limit=None, oldest_first=True):
                messages.append(message)
            
            html_content = self._generate_html(channel, messages)
            return html_content
            
        except Exception as e:
            logging.error(f"خطأ في إنشاء النسخة النصية: {e}")
            return None
    
    def _generate_html(self, channel: discord.TextChannel, messages: List[discord.Message]) -> str:
        """Generate HTML content from messages"""
        html_template = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>نسخة التذكرة - {channel_name}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #36393f;
            color: #dcddde;
            margin: 0;
            padding: 20px;
            direction: rtl;
        }}
        .header {{
            background-color: #7289da;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            color: white;
        }}
        .message {{
            margin-bottom: 15px;
            padding: 10px;
            background-color: #40444b;
            border-radius: 8px;
            border-left: 3px solid #7289da;
        }}
        .message-header {{
            display: flex;
            align-items: center;
            margin-bottom: 8px;
            justify-content: space-between;
        }}
        .author {{
            font-weight: bold;
            color: #7289da;
        }}
        .timestamp {{
            color: #72767d;
            font-size: 0.8em;
        }}
        .message-content {{
            word-wrap: break-word;
            line-height: 1.4;
        }}
        .embed {{
            background-color: #2f3136;
            border-left: 4px solid #7289da;
            padding: 12px;
            margin: 8px 0;
            border-radius: 4px;
        }}
        .embed-title {{
            font-weight: bold;
            margin-bottom: 8px;
        }}
        .attachment {{
            background-color: #2f3136;
            padding: 8px;
            border-radius: 4px;
            margin: 4px 0;
        }}
        .bot-message {{
            border-left-color: #00ff00;
        }}
        .system-message {{
            border-left-color: #faa61a;
            font-style: italic;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>نسخة التذكرة</h1>
        <p>القناة: {channel_name}</p>
        <p>تم الإنشاء في: {created_at}</p>
        <p>عدد الرسائل: {message_count}</p>
    </div>
    
    <div class="messages">
        {messages_html}
    </div>
</body>
</html>
        """
        
        messages_html = ""
        for message in messages:
            message_class = "message"
            if message.author.bot:
                message_class += " bot-message"
            elif message.type != discord.MessageType.default:
                message_class += " system-message"
            
            # Format timestamp
            timestamp = message.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")
            
            # Escape HTML in content
            content = html.escape(message.content) if message.content else ""
            
            # Handle embeds
            embeds_html = ""
            for embed in message.embeds:
                embed_html = f'<div class="embed">'
                if embed.title:
                    embed_html += f'<div class="embed-title">{html.escape(embed.title)}</div>'
                if embed.description:
                    embed_html += f'<div>{html.escape(embed.description)}</div>'
                for field in embed.fields:
                    embed_html += f'<div><strong>{html.escape(field.name)}:</strong> {html.escape(field.value)}</div>'
                embed_html += '</div>'
                embeds_html += embed_html
            
            # Handle attachments
            attachments_html = ""
            for attachment in message.attachments:
                if attachment.content_type and attachment.content_type.startswith('image/'):
                    attachments_html += f'<div class="attachment">📷 صورة: <a href="{attachment.url}" target="_blank">{attachment.filename}</a></div>'
                else:
                    attachments_html += f'<div class="attachment">📎 مرفق: <a href="{attachment.url}" target="_blank">{attachment.filename}</a></div>'
            
            message_html = f"""
            <div class="{message_class}">
                <div class="message-header">
                    <span class="author">{html.escape(message.author.display_name)}</span>
                    <span class="timestamp">{timestamp}</span>
                </div>
                <div class="message-content">
                    {content}
                    {embeds_html}
                    {attachments_html}
                </div>
            </div>
            """
            messages_html += message_html
        
        return html_template.format(
            channel_name=html.escape(channel.name),
            created_at=channel.created_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
            message_count=len(messages),
            messages_html=messages_html
        )
    
    async def save_and_send_transcript(self, channel: discord.TextChannel) -> bool:
        """Generate and send transcript to logs channel"""
        try:
            # Generate transcript
            html_content = await self.generate_transcript(channel)
            if not html_content:
                return False
            
            # Create file
            filename = f"transcript-{channel.name}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.html"
            
            # Send to logs channel
            logs_channel_id = self.bot.config.get('ticket_logs_channel_id')
            if not logs_channel_id:
                return False
            
            logs_channel = self.bot.get_channel(logs_channel_id)
            if not logs_channel:
                return False
            
            # Create file object
            file_obj = discord.File(
                fp=html_content.encode('utf-8'),
                filename=filename
            )
            
            embed = discord.Embed(
                title="📋 نسخة التذكرة",
                description=f"نسخة من محادثة {channel.mention}",
                color=discord.Color.blue(),
                timestamp=datetime.utcnow()
            )
            
            await logs_channel.send(embed=embed, file=file_obj)
            return True
            
        except Exception as e:
            logging.error(f"خطأ في حفظ وإرسال النسخة النصية: {e}")
            return False

def setup_transcript(bot):
    """Setup transcript manager for bot"""
    bot.transcript_manager = TranscriptManager(bot)
    logging.info("تم إعداد مدير النسخ النصية")
