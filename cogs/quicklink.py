import discord
from discord.ext import commands, tasks
from discord import app_commands
import qrcode
import aiohttp
import asyncio
import os
import tempfile
from PIL import Image

# --- CONFIG ---
API_URL = "https://qlynk.vercel.app/api/v1/st"
API_KEY = os.getenv("QUICKLINK_API_KEY")

class QuickLink(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cleanup_temp.start()

    # --- 🧹 Auto delete temp files every 5 mins ---
    @tasks.loop(minutes=5)
    async def cleanup_temp(self):
        for f in os.listdir(tempfile.gettempdir()):
            path = os.path.join(tempfile.gettempdir(), f)
            if f.startswith("qr_") and os.path.isfile(path):
                try:
                    os.remove(path)
                except:
                    pass

    # --- QR GENERATOR ---
    @commands.hybrid_command(name="qrgen", description="Generate a QR code (text, link, wifi, email, whatsapp, etc.)")
    @app_commands.describe(
        qrtype="Type of QR you want to create",
        data1="Primary data (like text or SSID or email)",
        data2="Optional data (like password, subject, message)",
        data3="Optional data (for wifi security or body text)"
    )
    @app_commands.choices(
        qrtype=[
            app_commands.Choice(name="text", value="text"),
            app_commands.Choice(name="link", value="link"),
            app_commands.Choice(name="wifi", value="wifi"),
            app_commands.Choice(name="email", value="email"),
            app_commands.Choice(name="phone", value="phone"),
            app_commands.Choice(name="whatsapp", value="whatsapp"),
            app_commands.Choice(name="upi", value="upi"),
            app_commands.Choice(name="message", value="message"),
        ]
    )
    async def qrgen(self, ctx: commands.Context, qrtype: app_commands.Choice[str], data1: str, data2: str = None, data3: str = None):
        if ctx.interaction:
            await ctx.defer()
            
        qr_data = None
        if qrtype.value == "text":
            qr_data = data1
        elif qrtype.value == "link":
            qr_data = data1
        elif qrtype.value == "wifi":
            qr_data = f"WIFI:T:{data3 or 'WPA'};S:{data1};P:{data2};;"
        elif qrtype.value == "email":
            qr_data = f"mailto:{data1}?subject={data2 or ''}&body={data3 or ''}"
        elif qrtype.value == "phone":
            qr_data = f"tel:{data1}"
        elif qrtype.value == "whatsapp":
            qr_data = f"https://wa.me/{data1}?text={data2 or ''}"
        elif qrtype.value == "upi":
            qr_data = f"upi://pay?pa={data1}&pn={data2 or ''}&am={data3 or ''}"
        elif qrtype.value == "message":
            qr_data = f"SMSTO:{data1}:{data2 or ''}"

        temp_path = os.path.join(tempfile.gettempdir(), f"qr_{ctx.message.id if ctx.message else ctx.interaction.id}.png")
        qr_img = qrcode.make(qr_data)
        qr_img.save(temp_path)

        file = discord.File(temp_path, filename="qr.png")
        embed = discord.Embed(title="✅ QR Code Generated", color=0x00ff99)
        embed.add_field(name="Type", value=qrtype.name)
        embed.add_field(name="Encoded Data", value=f"```{qr_data}```", inline=False)
        embed.set_image(url="attachment://qr.png")

        await ctx.send(embed=embed, file=file)

    # --- QR SCANNER ---
    @commands.hybrid_command(name="qrscan", description="Scan and decode a QR image.")
    async def qrscan(self, ctx: commands.Context):
        # Initial prompt
        initial_msg = await ctx.send("📸 Please upload your QR image within **60 seconds**.", ephemeral=True)

        def check(m):
            return m.author == ctx.author and m.attachments and m.channel == ctx.channel

        try:
            msg = await self.bot.wait_for("message", timeout=60, check=check)
        except asyncio.TimeoutError:
            return await ctx.send("⏰ Time out! You didn’t send any image.", ephemeral=True)

        # Get file extension and save
        attachment = msg.attachments[0]
        file_ext = attachment.filename.split('.')[-1].lower()
        if file_ext not in ['png', 'jpg', 'jpeg', 'gif', 'bmp']:
            # Default to png if unknown
            file_ext = 'png'
            
        temp_filename = f"qr_{ctx.message.id if ctx.message else ctx.interaction.id}.{file_ext}"
        temp_path = os.path.join(tempfile.gettempdir(), temp_filename)
        
        await attachment.save(temp_path)

        # View for API confirmation
        view = discord.ui.View()
        
        async def yes_callback(interact: discord.Interaction):
            await interact.response.defer()
            try:
                if not os.path.exists(temp_path):
                    await interact.followup.send("❌ Error: Image file expired or missing. Please try again.")
                    return

                async with aiohttp.ClientSession() as session:
                    form = aiohttp.FormData()
                    # Open file safely within the request
                    with open(temp_path, "rb") as f:
                        form.add_field("file", f, filename=f"qr.{file_ext}")
                        async with session.post("https://api.qrserver.com/v1/read-qr-code/", data=form) as resp:
                            if resp.status != 200:
                                await interact.followup.send(f"❌ API Error: HTTP {resp.status}")
                                return
                                
                            data = await resp.json()
                            # Check response structure
                            try:
                                symbol = data[0]["symbol"][0]
                                text = symbol["data"]
                                error = symbol["error"]
                                
                                if text:
                                    embed = discord.Embed(title="✅ QR Code Decoded", description=f"```{text}```", color=0x00ffcc)
                                    embed.set_footer(text="Decoded via GoQR API")
                                    await interact.followup.send(embed=embed)
                                elif error:
                                    await interact.followup.send(f"⚠️ API could not find a QR code: `{error}`")
                                else:
                                    await interact.followup.send("❌ Unknown response from decoder API.")
                            except (IndexError, KeyError, TypeError):
                                await interact.followup.send("❌ Error parsing API response.")
                                
            except Exception as e:
                await interact.followup.send(f"❌ System Error: `{str(e)}`")
        
        async def no_callback(interact: discord.Interaction):
            await interact.response.send_message("🚫 Decode cancelled.", ephemeral=True)

        yes = discord.ui.Button(label="✅ Scan Now (Online API)", style=discord.ButtonStyle.green)
        no = discord.ui.Button(label="❌ Cancel", style=discord.ButtonStyle.red)
        yes.callback = yes_callback
        no.callback = no_callback
        view.add_item(yes)
        view.add_item(no)

        await ctx.send("❓ **Scan this image?**\n(Uses external API because local scanning is disabled on this server)", view=view)


    # --- URL SHORTENER ---
    @commands.hybrid_command(name="shorten", description="Shorten any long URL using QuickLink API with optional alias.")
    @app_commands.describe(
        url="The URL to shorten.",
        alias="Optional custom short link alias."
    )
    async def shorten(self, ctx: commands.Context, url: str, alias: str = None):
        if ctx.interaction:
            await ctx.defer()
        
        if not API_KEY:
             return await ctx.send("❌ API Key Missing: QUICKLINK_API_KEY environment variable is not set.", ephemeral=True)

        params = {
            "api": API_KEY,
            "url": url
        }
        if alias:
            params["alias"] = alias

        async with aiohttp.ClientSession() as session:
            async with session.get(API_URL, params=params) as resp:
                if resp.status != 200:
                    try:
                        data = await resp.json()
                        error_message = data.get('message', f'API Status {resp.status}')
                    except aiohttp.ContentTypeError:
                        error_message = f'API returned status {resp.status}. URL: {url}'
                        return await ctx.send(f"❌ Shorten Fail: {error_message}", ephemeral=True)
                else:
                    data = await resp.json()
                    error_message = None

                if data.get("status") == "success":
                    short_url = data["shortenedUrl"]
                    remaining_credits = data.get("remainingCredits", "N/A")
                    
                    # 🔥 NEW: Retrieve Expiry Date from API Response
                    expires_at = data.get("expiresAt", "Unknown")
                    
                    # Formating date just to look cleaner if it's not Permanent
                    expiry_display = expires_at
                    if expires_at != "Permanent" and "T" in str(expires_at):
                        # Convert 2025-06-01T12:00:00.000Z to 2025-06-01
                        expiry_display = str(expires_at).split("T")[0]

                    title = "✅ URL Shortened" + (f" (Alias: {alias})" if alias else "")
                    embed = discord.Embed(title=title, color=0x00ff99)
                    embed.add_field(name="🔗 Original", value=url, inline=False)
                    embed.add_field(name="🚀 Shortened", value=short_url, inline=False)
                    
                    # 🔥 NEW: Added Fields for Expiry and Credits
                    embed.add_field(name="📅 Expires On", value=f"`{expiry_display}`", inline=True)
                    embed.add_field(name="💳 Credits Left", value=f"`{remaining_credits}`", inline=True)
                    
                    embed.set_footer(text="QuickLink API • Developed by Deep Dey")
                    await ctx.send(embed=embed)
                else:
                    # Smart Error Handling
                    full_error_data = data
                    if data.get("message") == "Invalid API Key.":
                        error_message = "Invalid API Key. Check your Render Environment Variables."
                    elif data.get("message") == "Alias already taken.":
                        error_message = "Alias already taken. Try a different alias."
                    elif data.get("message") == "API Call Credits Exhausted.":
                        error_message = "API Call Credits Exhausted. Please renew your subscription."
                    elif data.get("message") == "API Key expired.":
                        error_message = "API Key expired. Please renew your subscription."
                    else:
                        error_message = data.get("message", "Unknown error")
                        
                    await ctx.send(f"❌ Shorten Fail: {error_message}", ephemeral=True)


async def setup(bot):
    await bot.add_cog(QuickLink(bot))
