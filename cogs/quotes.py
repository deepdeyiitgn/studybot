"""Quotes cog: store and serve quotes, scheduled quote sending (Fixed Channel ID Issue)"""
from discord.ext import commands, tasks
from discord import app_commands
import discord
from pathlib import Path
from utils.helper import async_load_json, async_save_json
import random
import asyncio
import subprocess 
import sys
import os

# Paths setup
ROOT_DIR = Path(__file__).parent.parent
DATA_PATH = ROOT_DIR / 'data' / 'quotes.json'
QUOTES_TXT = ROOT_DIR / 'data' / 'quotes.txt'
GENERATE_SCRIPT = ROOT_DIR / 'generate_quotes.py'

class Quotes(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # Default interval set to 10 minutes as requested
        self.data = {'quotes': [], 'channel_id': None, 'interval_minutes': 10}
        self.quote_loop.start()

    async def cog_load(self):
        self.data = await async_load_json(DATA_PATH, default=self.data)
        
        # Sync timer with saved data
        saved_interval = self.data.get('interval_minutes', 10)
        # Ensure loop runs at correct speed
        self.quote_loop.change_interval(minutes=saved_interval)
        print(f"[QUOTES] Timer synced to {saved_interval} minutes.")

        # Seed from text file if json is empty
        if not self.data.get('quotes') and QUOTES_TXT.exists():
            try:
                text = QUOTES_TXT.read_text(encoding='utf-8')
                parts = [line.strip() for line in text.splitlines() if line.strip()]
                if parts:
                    self.data['quotes'] = parts
                    await async_save_json(DATA_PATH, self.data)
            except Exception as e:
                print(f"[QUOTES] Error seeding from txt: {e}")

    def cog_unload(self):
        self.quote_loop.cancel()

    # Loop set to 10 minutes default
    @tasks.loop(minutes=10)
    async def quote_loop(self):
        await self.bot.wait_until_ready()

        # --- Step 1: Backup Channel ID ---
        # Generator script might wipe the JSON, so we backup the Channel ID first.
        current_data = await async_load_json(DATA_PATH, default=self.data)
        backup_ch_id = current_data.get('channel_id')
        backup_interval = current_data.get('interval_minutes', 10)

        # --- Step 2: Auto-Generate Fresh Quotes ---
        try:
            if GENERATE_SCRIPT.exists():
                await asyncio.to_thread(subprocess.run, [sys.executable, str(GENERATE_SCRIPT)])
            else:
                print(f"[QUOTES] Generator script not found at: {GENERATE_SCRIPT}")
        except Exception as e:
            print(f"[QUOTES] Auto-generation failed: {e}")

        # --- Step 3: Reload and Restore ---
        # Reload new quotes
        self.data = await async_load_json(DATA_PATH, default={'quotes': []})
        
        # FIX: Restore the channel ID if it got wiped by the generator
        if backup_ch_id and not self.data.get('channel_id'):
            self.data['channel_id'] = backup_ch_id
            print(f"[QUOTES] Restored Channel ID: {backup_ch_id}")
        
        # Restore interval setting
        if not self.data.get('interval_minutes'):
            self.data['interval_minutes'] = backup_interval

        # Save the merged correct data back to file
        await async_save_json(DATA_PATH, self.data)

        # --- Step 4: Send Quote ---
        ch_id = self.data.get('channel_id')
        
        if not ch_id:
            print("[QUOTES] ⚠️ No Quote Channel set! Run /setquotechannel to start sending.")
            return

        channel = self.bot.get_channel(ch_id)
        if not channel:
            print(f"[QUOTES] ⚠️ Channel ID {ch_id} not found (deleted?).")
            return

        quotes = self.data.get('quotes', [])
        if not quotes:
            print("[QUOTES] No quotes available to send.")
            return

        try:
            quote_to_send = random.choice(quotes)
            # Sending the quote
            await channel.send(f"💡 **Motivation:**\n>>> {quote_to_send}")
            print(f"[QUOTES] Sent quote to #{channel.name}")
        except Exception as e:
            print(f"[QUOTES] Failed to send message: {e}")

    @commands.hybrid_command(name='addquote', description='Add a quote to the quote bank')
    @app_commands.describe(quote="The quote to add")
    async def add_quote(self, ctx, *, quote: str):
        """Add a quote to the quote bank"""
        data = await async_load_json(DATA_PATH, default=self.data)
        data.setdefault('quotes', []).append(quote)
        await async_save_json(DATA_PATH, data)
        await ctx.send('✅ Quote added successfully.')

    @commands.hybrid_command(name='listquotes')
    async def list_quotes(self, ctx):
        """List first 10 quotes"""
        data = await async_load_json(DATA_PATH, default=self.data)
        quotes = data.get('quotes', [])
        
        if not quotes:
            await ctx.send('No quotes saved. Use `/addquote` or wait for generator.')
            return
            
        out_lines = []
        for i, q in enumerate(quotes[:10]):
            q_display = q[:80].strip() + "..." if len(q) > 80 else q
            out_lines.append(f"**{i+1}.** {q_display}")
        
        total_quotes = len(quotes)
        final_output = f"📜 **Quote Bank (Total: {total_quotes})**\nShowing first 10:\n\n" + '\n'.join(out_lines)
        
        await ctx.send(final_output)

    @commands.hybrid_command(name='setquotechannel')
    @commands.has_permissions(manage_guild=True)
    async def set_quote_channel(self, ctx, interval_minutes: int = 10):
        """Set the channel for auto-quotes and the time interval (Default: 10 mins)"""
        data = await async_load_json(DATA_PATH, default=self.data)
        data['channel_id'] = ctx.channel.id
        data['interval_minutes'] = interval_minutes
        
        await async_save_json(DATA_PATH, data)
        
        # Update the running loop immediately
        self.quote_loop.change_interval(minutes=interval_minutes)
        
        await ctx.send(f'✅ Quote channel set to **#{ctx.channel.name}**. Timer updated to **{interval_minutes} minutes**.')

async def setup(bot: commands.Bot):
    cog = Quotes(bot)
    await cog.cog_load()
    await bot.add_cog(cog)
