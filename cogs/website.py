"""Website stats updater for Discord bot."""

import discord
from discord.ext import commands, tasks
import time
import json
from pathlib import Path
import logging
from utils import db
# Import shared variables from web_server
import utils.web_server as web_server 

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Website(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Link the bot instance to the web server
        web_server.bot = bot 
        
        self._load_stats()
        # Start keep_alive only if not already running (handled by import usually, but good to be safe)
        try:
            web_server.keep_alive()
        except Exception:
            pass # Likely already running

    def _load_stats(self):
        """Load previous stats from file into the shared web_server stats."""
        stats_path = Path(__file__).parent.parent / 'data' / 'website_stats.json'
        # Reset uptime on load/reload
        web_server.stats['uptime_start'] = time.time()
        
        if stats_path.exists():
            try:
                with open(stats_path, 'r') as f:
                    saved_stats = json.load(f)
                    for key in web_server.stats:
                        if key in saved_stats and key != 'uptime_start':
                            web_server.stats[key] = saved_stats[key]
                logger.info("Loaded website stats.")
            except Exception as e:
                logger.error(f"Failed to load stats: {e}")

    def _save_stats(self):
        """Save shared stats to file."""
        stats_path = Path(__file__).parent.parent / 'data' / 'website_stats.json'
        try:
            stats_path.parent.mkdir(parents=True, exist_ok=True)
            with open(stats_path, 'w') as f:
                stats_to_save = web_server.stats.copy()
                if 'uptime_start' in stats_to_save:
                    del stats_to_save['uptime_start']
                json.dump(stats_to_save, f)
        except Exception as e:
            logger.error(f"Failed to save stats: {e}")

    def cog_unload(self):
        self.update_stats.cancel()
        self._save_stats()
        logger.info("Website cog unloaded.")

    @tasks.loop(minutes=5)
    async def update_stats(self):
        """Update shared statistics periodically."""
        try:
            if not hasattr(db, 'DB') or not db.DB.is_connected():
                 return

            # Helper to fetch one row
            async def _fetch_one(query, params=()):
                return await db.DB.fetchone(query, params)

            row_sessions = await _fetch_one('SELECT COUNT(*) as count FROM study_logs')
            web_server.stats['study_sessions'] = row_sessions['count'] if row_sessions else 0

            row_minutes = await _fetch_one('SELECT SUM(minutes) as total FROM study_logs')
            web_server.stats['total_study_minutes'] = row_minutes['total'] if row_minutes and row_minutes['total'] else 0

            day_ago = int(time.time() - (24 * 60 * 60))
            row_active = await _fetch_one(
                'SELECT COUNT(DISTINCT user_id) as count FROM study_logs WHERE ts >= ?',
                (day_ago,)
            )
            web_server.stats['active_users'] = row_active['count'] if row_active else 0

            self._save_stats()

        except Exception as e:
            logger.error(f"Failed to update stats: {e}")

    @update_stats.before_loop
    async def before_update_stats(self):
        await self.bot.wait_until_ready()
        self.update_stats.start()

async def setup(bot):
    await bot.add_cog(Website(bot))
