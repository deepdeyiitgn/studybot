"""Chat logging utility for StudyBot (MongoDB Version)"""
import datetime
import asyncio
from utils.mongo import mongo

class ChatLogger:
    def __init__(self, log_dir='logs'):
        # MongoDB version: No need to create local files
        pass

    def setup_new_log_file(self):
        # Empty method for compatibility with old code calls
        pass

    def log_message(self, author, content, channel=None, guild=None, message_type="MESSAGE", is_bot=False):
        """Log a chat message directly to MongoDB"""
        if mongo.db is None: return
        
        # Async task to prevent blocking the bot
        asyncio.create_task(self._save_to_mongo(author, content, channel, guild, message_type, is_bot))

    async def _save_to_mongo(self, author, content, channel, guild, message_type, is_bot):
        try:
            # FIX: Using direct DB access 'mongo.db.chat_logs' to avoid attribute error
            await mongo.db.chat_logs.insert_one({
                "timestamp": datetime.datetime.utcnow(),
                "author_name": str(author),
                "author_id": author.id if hasattr(author, 'id') else None,
                "content": content,
                "channel": str(channel),
                "guild": str(guild),
                "type": message_type,
                "is_bot": is_bot
            })
        except Exception as e:
            print(f"[LOGGER ERROR] Cloud Save Failed: {e}")

    def log_command(self, ctx, command_name):
        """Log a command usage"""
        self.log_message(
            ctx.author, 
            f"Used command: {command_name} {ctx.message.content}",
            ctx.channel,
            ctx.guild,
            "COMMAND"
        )

    def log_error(self, error, context=None):
        """Log an error"""
        self.log_message(
            "SYSTEM",
            f"Error: {str(error)} | Context: {context}",
            message_type="ERROR",
            is_bot=True
        )
