"""Welcome and Goodbye message cog

Features:
- Welcome messages when bot joins a server
- Welcome messages when new members join
- Goodbye messages when members leave/are kicked/banned
- Includes sponsor information and study tips
- Configurable channel and toggle status via /welcome_setup
"""
import discord
from discord.ext import commands
from discord import app_commands
from pathlib import Path
import random
import json
import os
from cogs.ads import PROMOTIONAL_AD, STUDY_TIPS

class WelcomeGoodbye(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config_path = Path(__file__).parent.parent / 'data' / 'welcome_config.json'
        self.config = self._load_config()

    def _load_config(self):
        """Load guild-specific config from JSON"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading welcome config: {e}")
                return {}
        return {}

    def _save_config(self):
        """Save current config to JSON"""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"Error saving welcome config: {e}")

    # --- Configuration Command ---
    @app_commands.command(name="welcome_setup", description="Configure welcome/goodbye messages for this server.")
    @app_commands.describe(
        status="Turn messages ON or OFF",
        channel="Select the channel for welcome/goodbye messages"
    )
    @app_commands.choices(status=[
        app_commands.Choice(name="ON (Enable)", value="on"),
        app_commands.Choice(name="OFF (Disable)", value="off")
    ])
    @app_commands.checks.has_permissions(manage_guild=True)
    async def welcome_setup(self, interaction: discord.Interaction, status: app_commands.Choice[str] = None, channel: discord.TextChannel = None):
        """Set up welcome channel and toggle status."""
        await interaction.response.defer(ephemeral=True)
        
        guild_id = str(interaction.guild_id)
        if guild_id not in self.config:
            self.config[guild_id] = {"enabled": True, "channel_id": None}

        changes = []
        
        if status:
            is_enabled = (status.value == "on")
            self.config[guild_id]["enabled"] = is_enabled
            state_str = "Enabled" if is_enabled else "Disabled"
            changes.append(f"✅ **Status:** {state_str}")

        if channel:
            self.config[guild_id]["channel_id"] = channel.id
            changes.append(f"✅ **Channel:** {channel.mention}")

        self._save_config()

        if not changes:
            # Just showing current config if no args provided
            curr_enabled = self.config[guild_id].get("enabled", True)
            curr_channel_id = self.config[guild_id].get("channel_id")
            curr_channel = f"<#{curr_channel_id}>" if curr_channel_id else "Default (System Channel)"
            status_emoji = "🟢" if curr_enabled else "🔴"
            
            embed = discord.Embed(title="⚙️ Welcome/Goodbye Settings", color=discord.Color.blue())
            embed.add_field(name="Status", value=f"{status_emoji} {'Enabled' if curr_enabled else 'Disabled'}", inline=True)
            embed.add_field(name="Channel", value=curr_channel, inline=True)
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("\n".join(changes))

    # --- Helper to get target channel ---
    def get_target_channel(self, guild):
        """Determine the channel to send messages to based on config."""
        guild_id = str(guild.id)
        settings = self.config.get(guild_id, {})
        
        # 1. Check if disabled
        if not settings.get("enabled", True): # Default is True if not set
            return None

        # 2. Check configured channel
        channel_id = settings.get("channel_id")
        if channel_id:
            channel = guild.get_channel(channel_id)
            if channel:
                return channel

        # 3. Fallback to System Channel or First Writable Channel
        return guild.system_channel or next(
            (ch for ch in guild.text_channels if ch.permissions_for(guild.me).send_messages),
            None
        )

    # --- Embed Creators (Same as before) ---
    async def create_welcome_embed(self, member: discord.Member) -> discord.Embed:
        """Create a welcome embed with sponsor info"""
        embed = discord.Embed(
            title=f"Welcome to {member.guild.name}! 👋",
            description=(
                f"Hey {member.mention}! Welcome to our study community!\n\n"
                f"🌟 Get started with a random study tip:\n"
                f"{random.choice(STUDY_TIPS)['description']}\n\n"
                f"Use `/help` or `!help` to see all available commands."
            ),
            color=discord.Color.green()
        )
        embed.add_field(
            name="📚 Quick Start",
            value=(
                "• Use `/suggest` for AI study help\n"
                "• Track progress with `/streak`\n"
                "• Join study sessions with others\n"
                "• Set reminders with `/remind`"
            ),
            inline=False
        )
        embed.add_field(
            name="🎯 Sponsored By",
            value=PROMOTIONAL_AD,
            inline=False
        )
        if member.avatar:
            embed.set_thumbnail(url=member.avatar.url)
        return embed

    async def create_goodbye_embed(self, member: discord.Member) -> discord.Embed:
        """Create a goodbye embed"""
        embed = discord.Embed(
            title=f"Goodbye, {member.display_name} 👋",
            description=f"{member.mention} has left the server. We hope to see you again!",
            color=discord.Color.red()
        )
        return embed

    # --- Listeners (Updated with Logic) ---
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        """Handle new member join"""
        channel = self.get_target_channel(member.guild)
        if not channel:
            return # Feature disabled or no channel found

        embed = await self.create_welcome_embed(member)
        try:
            await channel.send(embed=embed)
        except discord.Forbidden:
            pass # Missing permissions

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        """Handle member leaves/kicks/bans"""
        channel = self.get_target_channel(member.guild)
        if not channel:
            return # Feature disabled or no channel found

        embed = await self.create_goodbye_embed(member)
        try:
            await channel.send(embed=embed)
        except discord.Forbidden:
            pass

        # Try to send a goodbye DM (This part remains same as your request)
        try:
            personal_embed = discord.Embed(
                title=f"Goodbye from {member.guild.name} 👋",
                description=(
                    f"We're sad to see you go! Remember to keep up your studies.\n\n"
                    f"Here's one last study tip from me:\n"
                    f"{random.choice(STUDY_TIPS)['description']}"
                ),
                color=discord.Color.blue()
            )
            personal_embed.add_field(
                name="🎯 Stay Connected",
                value=PROMOTIONAL_AD,
                inline=False
            )
            await member.send(embed=personal_embed)
        except discord.Forbidden:
            pass  # Can't send DM, that's ok

async def setup(bot: commands.Bot):
    await bot.add_cog(WelcomeGoodbye(bot))
