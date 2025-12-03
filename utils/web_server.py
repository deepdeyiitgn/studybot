"""Web server integration for keeping the bot alive on Render and displaying status + Owner Chat + Music"""
from flask import Flask, jsonify, request
from threading import Thread
import logging
import os
import time
import asyncio
from collections import deque
from datetime import datetime
import discord
from utils import db 

# Disable Flask's default logging
logging.getLogger('werkzeug').setLevel(logging.ERROR)
logger = logging.getLogger(__name__)

app = Flask('')

# --- Shared State ---
bot = None 
stats = {
    'uptime_start': time.time(),
    'commands_used': 0
}

chat_cache = deque(maxlen=50)

def log_message_to_web(message):
    try:
        is_dm = message.guild is None
        is_mention = bot.user in message.mentions
        is_reply = (message.reference and message.reference.cached_message and 
                    message.reference.cached_message.author == bot.user)
        
        if is_dm or is_mention or is_reply:
            data = {
                'id': str(message.id),
                'author': message.author.name,
                'author_id': str(message.author.id),
                'content': message.content,
                'guild': message.guild.name if message.guild else "DM",
                'channel': message.channel.name if message.guild else "Direct Message",
                'timestamp': message.created_at.strftime("%H:%M"),
                'type': 'dm' if is_dm else ('mention' if is_mention else 'reply'),
                'avatar': message.author.display_avatar.url if message.author.display_avatar else ''
            }
            chat_cache.append(data)
    except Exception as e:
        print(f"Error logging to web: {e}")

def run_async_in_flask(coro):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)

# --- API Routes ---

@app.route('/stats')
def stats_json():
    if not bot: return jsonify({'ping': 0, 'uptime': '0:00:00'})
    try:
        ping = round(bot.latency * 1000) if hasattr(bot, 'latency') else 0
        uptime_seconds = int(time.time() - stats.get('uptime_start', time.time()))
        hours, remainder = divmod(uptime_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        uptime_str = f"{hours}:{minutes:02d}:{seconds:02d}"
        return jsonify({'ping': ping, 'uptime': uptime_str})
    except Exception:
        return jsonify({'ping': 0, 'uptime': '0:00:00'})

@app.route('/api/music/status')
def music_status():
    """Returns music status. Fixes the issue where music wasn't showing."""
    if not bot: return jsonify({'error': 'Bot not ready'})
    try:
        music_cog = bot.get_cog('Music')
        status = { 
            'playing': False, 
            'is_paused': False, # Added is_paused field
            'current_track': 'N/A', 
            'volume': 0, 
            'guild_name': 'N/A', 
            'artwork_url': 'https://i.postimg.cc/YSV9JqBD/Neon-Green-Circle-Frame-Fitness-You-Tube-Profile-Picturedurga-puja.png', 
            'elapsed': '0:00', 'duration': '0:00', 'progress_percent': 0 
        }

        # JADOO FIX: Check all voice clients to find the active one
        voice_client = None
        if hasattr(bot, 'voice_clients'):
            for vc in bot.voice_clients:
                if vc.is_connected() and (vc.is_playing() or vc.is_paused()):
                    voice_client = vc
                    break
        
        # Fallback to Cog's internal reference
        if not voice_client and hasattr(music_cog, 'voice_client'):
            voice_client = music_cog.voice_client

        if voice_client and voice_client.is_connected():
            status['playing'] = voice_client.is_playing() or voice_client.is_paused()
            status['is_paused'] = voice_client.is_paused() # Check if paused
            status['volume'] = round(getattr(music_cog, 'volume', 0.5) * 100)
            
            guild = voice_client.guild
            status['guild_name'] = guild.name
            status['guild_id'] = str(guild.id)
            
            # Fetch track info from Cog
            current_info = music_cog.current_track_info.get(guild.id)
            start_time = music_cog._track_start_time.get(guild.id, time.time())
            
            if current_info:
                elapsed_time = int(time.time() - start_time)
                status['current_track'] = current_info.get('title', 'Unknown Track')
                
                # Handle Artwork
                track_artwork = current_info.get('artwork')
                if track_artwork and track_artwork != 'invalid_url_placeholder':
                    status['artwork_url'] = track_artwork
                elif guild.icon:
                    status['artwork_url'] = guild.icon.url
                
                status['duration'] = music_cog._format_duration(current_info.get('duration'))
                status['elapsed'] = music_cog._format_duration(elapsed_time)
                
                total_duration = current_info.get('duration', 0)
                if total_duration > 0:
                    status['progress_percent'] = min(100, (elapsed_time / total_duration) * 100)

        return jsonify(status)
    except Exception as e:
        print(f"Music API Error: {e}")
        return jsonify({'error': str(e)})

@app.route('/api/stats')
def get_stats():
    if not bot: return jsonify({})
    try:
        ping = round(bot.latency * 1000) if hasattr(bot, 'latency') else 0
        return jsonify({
            'uptime': int(time.time() - stats['uptime_start']),
            'commands_used': stats.get('commands_used', 0),
            'latency': ping
        })
    except Exception:
        return jsonify({})

# --- CHAT API ROUTES ---

@app.route('/api/chat/auth', methods=['POST'])
def chat_auth():
    pwd = request.json.get('password')
    correct_pwd = os.getenv('WEB_ADMIN_PASSWORD', 'admin') 
    return jsonify({'success': pwd == correct_pwd})

@app.route('/api/chat/sync', methods=['POST'])
def chat_sync():
    if request.json.get('password') != os.getenv('WEB_ADMIN_PASSWORD', 'admin'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    channels = []
    if bot:
        for guild in bot.guilds:
            for ch in guild.text_channels:
                if ch.permissions_for(guild.me).send_messages:
                    channels.append({'id': str(ch.id), 'name': f"{guild.name} | #{ch.name}"})
    
    return jsonify({'history': list(chat_cache), 'channels': channels})

@app.route('/api/chat/send', methods=['POST'])
def chat_send():
    data = request.json
    if data.get('password') != os.getenv('WEB_ADMIN_PASSWORD', 'admin'):
        return jsonify({'error': 'Unauthorized'}), 401

    target_id = int(data.get('target_id'))
    msg_type = data.get('type')
    content = data.get('message')

    async def _send():
        try:
            if msg_type == 'dm':
                user = bot.get_user(target_id) or await bot.fetch_user(target_id)
                if user:
                    await user.send(content)
                    return True
            else:
                channel = bot.get_channel(target_id) or await bot.fetch_channel(target_id)
                if channel:
                    await channel.send(content)
                    return True
        except Exception as e:
            print(f"Send Error: {e}")
            return False
        return False

    future = asyncio.run_coroutine_threadsafe(_send(), bot.loop)
    success = future.result()
    
    if success:
        chat_cache.append({
            'author': '🤖 You (Bot)',
            'content': content,
            'guild': 'Sent',
            'channel': 'Outgoing',
            'timestamp': datetime.now().strftime("%H:%M"),
            'type': 'sent',
            'avatar': bot.user.display_avatar.url if bot.user.display_avatar else ''
        })
        return jsonify({'success': True})
    return jsonify({'error': 'Failed to send'}), 500

# --- Main Route ---

@app.route('/')
def home():
    ATTRIBUTION_BLOCK = """
        <div style="text-align: center; margin-top: 20px; border-top: 1px solid #3c3f41; padding-top: 15px;">
            <p><a href="https://studybots.vercel.app" target="_blank" style="color: inherit; text-decoration: none;">Made With <span class="heart">🩷</span> Deep</a></p>
            <p>Support: <a href="https://qlynk.vercel.app/insta/" target="_blank">@deepdey.official</a></p>
        </div>
    """

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Bot Status 🩷 Deep</title>
        <link rel="icon" type="image/png" href="https://i.postimg.cc/YSV9JqBD/Neon-Green-Circle-Frame-Fitness-You-Tube-Profile-Picturedurga-puja.png">
        <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;600&display=swap" rel="stylesheet">
        
        <style>
            :root {{ --bg: #0f172a; --card: #1a1f35; --text: #ffffff; --accent: #7289da; --danger: #ef4444; }}
            body {{
                font-family: 'Poppins', sans-serif;
                background-color: #0f172a; 
                color: #ffffff; 
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
                margin: 0;
                line-height: 1.6;
            }}
            .container {{
                background-color: #1a1f35; 
                padding: 30px 40px;
                border-radius: 12px;
                box-shadow: 0 4px 20px rgba(0, 0, 0, 0.4);
                width: 90%;
                max-width: 600px;
                position: relative;
            }}
            .container h2 {{ color: #7289da; margin-bottom: 20px; font-size: 1.8em; }}
            .heart {{ color: #e44d82; }}
            a {{ color: #00a8fc; text-decoration: none; }}
            
            /* Tabs */
            .tabs {{ display: flex; margin-bottom: 20px; border-bottom: 2px solid #3c3f41; }}
            .tab-btn {{
                background: none; border: none; padding: 10px 15px; cursor: pointer; color: #bbb;
                font-weight: 600; transition: 0.3s; font-size: 1.0em;
            }}
            .tab-btn.active {{ color: #7289da; border-bottom: 3px solid #7289da; margin-bottom: -2px; }}
            .tab-content {{ padding-top: 10px; display: none; }}
            .tab-content.active {{ display: block; }}
            
            .status-item {{ margin-bottom: 12px; font-size: 1.1em; }}
            .status-value {{ font-weight: 600; color: #4caf50; }}

            /* Chat UI */
            #login-overlay {{ display: flex; flex-direction: column; gap: 15px; margin-top: 20px; }}
            input, select, textarea {{ width: 100%; padding: 10px; background: #0f172a; border: 1px solid #3c3f41; color: white; border-radius: 8px; font-family: inherit; }}
            button {{ background: var(--accent); color: white; border: none; padding: 10px 20px; border-radius: 8px; font-weight: bold; cursor: pointer; }}
            
            #chat-ui {{ display: none; flex-direction: column; gap: 15px; }}
            #chat-feed {{ height: 300px; overflow-y: auto; background: #0f172a; border-radius: 12px; padding: 15px; border: 1px solid #3c3f41; }}
            .msg {{ margin-bottom: 10px; padding: 8px; border-radius: 8px; background: #232a45; border-left: 3px solid var(--accent); font-size: 0.9em; }}
            .msg.sent {{ border-color: #4caf50; background: #143020; text-align: right; }}
            .msg.dm {{ border-color: #ff9800; }}
            .msg-header {{ font-size: 0.8em; color: #bbb; margin-bottom: 4px; display: flex; justify-content: space-between; }}
            
            /* Music Styles */
            .music-details {{ display: flex; flex-direction: column; gap: 15px; padding: 10px 0; }}
            .track-info {{ display: flex; align-items: center; gap: 15px; }}
            .artwork {{ width: 80px; height: 80px; border-radius: 8px; object-fit: cover; border: 3px solid #7289da; }}
            .music-title {{ font-size: 1.2em; font-weight: 600; color: #ff9933; }}
            .progress-bar-container {{ width: 100%; background: #3c3f41; border-radius: 5px; height: 10px; overflow: hidden; }}
            .progress-bar {{ height: 100%; background: #4caf50; transition: width 0.5s linear; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2>Deep's StudyBot Status</h2>
            <div class="tabs">
                <button class="tab-btn active" onclick="showTab('status')">Status</button>
                <button class="tab-btn" onclick="showTab('details')">Music</button>
                <button class="tab-btn" onclick="showTab('chat')">🔐 Owner Chat</button>
            </div>

            <div id="status-content" class="tab-content active">
                 <div class="status-item">Bot Status: <span class="status-value" id="bot-status">🟢 ONLINE</span></div>
                 <div class="status-item">Latency: <span class="status-value" id="ping">Loading...</span></div>
                 <div class="status-item">Uptime: <span class="status-value" id="uptime">Loading...</span></div>
                 <div class="status-item">Total Commands: <span class="status-value" id="commands">Loading...</span></div>
                 {ATTRIBUTION_BLOCK}
            </div>

            <div id="details-content" class="tab-content">
                <div id="music-playing-status" class="status-item">
                    Playback: <span class="status-value" id="playback-status">🔴 STOPPED</span>
                </div>
                <div id="music-info-container" class="music-details">
                    <div class="track-info">
                        <img id="track-artwork" src="" alt="Art" class="artwork">
                        <div>
                            <div class="music-title" id="track-title">Not Playing</div>
                            <div style="color:#bbb; font-size:0.9em;" id="guild-playing">Server: N/A</div>
                        </div>
                    </div>
                    <div id="progress-text" style="color:#bbb; font-size:0.9em; text-align:center;">0:00 / 0:00</div>
                    <div class="progress-bar-container"><div class="progress-bar" id="progress-bar" style="width: 0%;"></div></div>
                </div>
                {ATTRIBUTION_BLOCK}
            </div>

            <div id="chat-content" class="tab-content">
                <div id="login-overlay" style="text-align:center;">
                    <h3>Security Check</h3>
                    <input type="password" id="admin-pass" placeholder="Enter Password (Render Env: WEB_ADMIN_PASSWORD)">
                    <br>
                    <button onclick="login()">Unlock Panel</button>
                    <p id="login-err" style="color:var(--danger); display:none;">Incorrect Password</p>
                </div>

                <div id="chat-ui">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <h3>💬 Live Feed</h3>
                        <button onclick="loadChats()" style="padding:5px 10px; font-size:0.8em;">🔄 Refresh</button>
                    </div>
                    <div id="chat-feed"><div style="text-align:center; padding:20px; color:#bbb;">Fetching messages...</div></div>
                    
                    <div style="background: #232a45; padding: 10px; border-radius: 8px; margin-top: 10px;">
                        <h4 style="margin:0 0 10px 0;">Send Message</h4>
                        <div style="display:grid; grid-template-columns: 1fr 2fr; gap:10px; margin-bottom:10px;">
                            <select id="target-type" onchange="toggleTargetInput()">
                                <option value="dm">👤 Direct Message (User ID)</option>
                                <option value="channel">📢 Server Channel</option>
                            </select>
                            <div id="target-container">
                                <input id="target-id" placeholder="Paste User ID here...">
                            </div>
                        </div>
                        <div style="display:flex; gap:10px;">
                            <textarea id="msg-content" rows="1" placeholder="Type message..."></textarea>
                            <button onclick="sendMessage()">Send</button>
                        </div>
                    </div>
                </div>
                {ATTRIBUTION_BLOCK}
            </div>
        </div>

        <script>
            function showTab(id) {{
                document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
                document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
                document.getElementById(id+'-content').classList.add('active');
                event.target.classList.add('active');
            }}

            async function updateData() {{
                try {{
                    const sRes = await fetch('/stats');
                    const sData = await sRes.json();
                    const dRes = await fetch('/api/stats');
                    const dData = await dRes.json();
                    
                    document.getElementById('ping').innerText = sData.ping + "ms";
                    document.getElementById('uptime').innerText = sData.uptime;
                    document.getElementById('commands').innerText = dData.commands_used || 0;

                    const mRes = await fetch('/api/music/status');
                    const mData = await mRes.json();
                    
                    const isPlaying = mData.playing;
                    const isPaused = mData.is_paused; // New Flag

                    let statusText = "🔴 STOPPED";
                    let statusColor = "#ef4444";

                    // Logic to show PAUSED
                    if (isPlaying) {{
                        if (isPaused) {{
                            statusText = "⏸ PAUSED";
                            statusColor = "#ff9800"; // Orange
                        }} else {{
                            statusText = "▶️ PLAYING";
                            statusColor = "#4caf50";
                        }}
                    }}

                    document.getElementById('playback-status').innerText = statusText;
                    document.getElementById('playback-status').style.color = statusColor;
                    
                    if(isPlaying) {{
                        document.getElementById('track-title').innerText = mData.current_track;
                        // NEW SERVER LINK
                        document.getElementById('guild-playing').innerHTML = `Server: <a href="https://qlynk.vercel.app/dc" target="_blank" style="color: inherit; text-decoration: none;">${{mData.guild_name}}</a>`;
                        document.getElementById('track-artwork').src = mData.artwork_url;
                        document.getElementById('progress-text').innerText = `${{mData.elapsed}} / ${{mData.duration}}`;
                        document.getElementById('progress-bar').style.width = `${{mData.progress_percent}}%`;
                    }} else {{
                        document.getElementById('track-artwork').src = "https://i.postimg.cc/YSV9JqBD/Neon-Green-Circle-Frame-Fitness-You-Tube-Profile-Picturedurga-puja.png";
                        document.getElementById('track-title').innerText = "Not Playing";
                        document.getElementById('guild-playing').innerHTML = `Server: N/A`;
                        document.getElementById('progress-bar').style.width = `0%`;
                    }}
                }} catch(e){{}}
            }}
            setInterval(updateData, 2000);

            // Chat Logic
            let SESSION_PASS = sessionStorage.getItem('web_pass');
            let availableChannels = [];

            if(SESSION_PASS) {{
                document.getElementById('login-overlay').style.display = 'none';
                document.getElementById('chat-ui').style.display = 'flex';
                loadChats();
            }}

            async function login() {{
                const pass = document.getElementById('admin-pass').value;
                const res = await fetch('/api/chat/auth', {{
                    method: 'POST', headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify({{password: pass}})
                }});
                const data = await res.json();
                if(data.success) {{
                    SESSION_PASS = pass;
                    sessionStorage.setItem('web_pass', pass);
                    document.getElementById('login-overlay').style.display = 'none';
                    document.getElementById('chat-ui').style.display = 'flex';
                    loadChats();
                }} else {{
                    document.getElementById('login-err').style.display = 'block';
                }}
            }}

            async function loadChats() {{
                if(!SESSION_PASS) return;
                const res = await fetch('/api/chat/sync', {{
                    method: 'POST', headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify({{password: SESSION_PASS}})
                }});
                if(res.status === 401) {{ sessionStorage.removeItem('web_pass'); location.reload(); return; }}
                const data = await res.json();
                availableChannels = data.channels || [];
                
                const feed = document.getElementById('chat-feed');
                feed.innerHTML = '';
                data.history.forEach(msg => {{
                    const isSent = msg.type === 'sent';
                    const cls = isSent ? 'msg sent' : (msg.type === 'dm' ? 'msg dm' : 'msg');
                    
                    feed.innerHTML += `
                        <div class="${{cls}}">
                            <div class="msg-header">
                                <span><strong>${{msg.author}}</strong> (${{msg.type.toUpperCase()}})</span>
                                <span>${{msg.timestamp}}</span>
                            </div>
                            <div>${{msg.content}}</div>
                            ${{!isSent ? `<button onclick="replyTo('${{msg.author_id}}')" style="font-size:0.7em; margin-top:5px; cursor:pointer;">Reply</button>` : ''}}
                        </div>
                    `;
                }});
                feed.scrollTop = feed.scrollHeight;
            }}

            function toggleTargetInput() {{
                const type = document.getElementById('target-type').value;
                const container = document.getElementById('target-container');
                if(type === 'channel') {{
                    let html = `<select id="target-id" style="width:100%; padding:10px; background:#0f172a; color:white; border:1px solid #3c3f41; border-radius:8px;">`;
                    availableChannels.forEach(ch => html += `<option value="${{ch.id}}">${{ch.name}}</option>`);
                    html += `</select>`;
                    container.innerHTML = html;
                }} else {{
                    container.innerHTML = `<input id="target-id" placeholder="Paste User ID here..." style="width:100%;">`;
                }}
            }}

            async function sendMessage() {{
                const id = document.getElementById('target-id').value;
                const type = document.getElementById('target-type').value;
                const content = document.getElementById('msg-content').value;
                if(!id || !content) return alert("ID and Message required");

                const res = await fetch('/api/chat/send', {{
                    method: 'POST', headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify({{password: SESSION_PASS, target_id: id, type: type, message: content}})
                }});
                const data = await res.json();
                if(data.success) {{
                    document.getElementById('msg-content').value = '';
                    loadChats();
                }} else {{
                    alert("Failed to send");
                }}
            }}

            function replyTo(id) {{
                document.getElementById('target-type').value = 'dm';
                toggleTargetInput();
                document.getElementById('target-id').value = id;
                document.getElementById('msg-content').focus();
            }}

            setInterval(() => {{
                if(SESSION_PASS && document.getElementById('chat-content').classList.contains('active')) loadChats();
            }}, 5000);
        </script>
    </body>
    </html>
    """
    return html_content

def run():
    port = int(os.environ.get('PORT', 5000))
    try:
        app.run(host='0.0.0.0', port=port)
    except Exception as e:
        print(f"Flask server failed: {e}")

def keep_alive():
    t = Thread(target=run, daemon=True)
    t.start()
    print("Web server started.")
