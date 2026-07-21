import discord
from discord import app_commands
from discord.ext import commands
import random
import datetime
import asyncio
import os
import time
import re
from collections import defaultdict
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"), override=False)
TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    print("ERROR: DISCORD_TOKEN not set!", flush=True)
GUILD_ID = 1515349136197550212

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True
print(f"Intents: msg={intents.message_content}, mem={intents.members}", flush=True)
bot = commands.Bot(command_prefix="!", intents=intents, case_insensitive=True, help_command=None)

message_history = defaultdict(list)
spam_warnings = defaultdict(int)
SPAM_LIMIT = 5
SPAM_WINDOW = 5

PHISHING_DOMAINS = ["discord.gift/", "discord-nitro", "free-nitro", "steamcommunlty", "dlscord", "free-robux", "discord-airdrop"]
SHORTENER_DOMAINS = ["bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "rb.gy"]

def check_phishing(content):
    text = content.lower()
    for d in PHISHING_DOMAINS:
        if d in text:
            return True, f"Phishing: `{d}`"
    for d in SHORTENER_DOMAINS:
        if d in text:
            return True, f"Shortener: `{d}`"
    return False, ""

def parse_time(time_str):
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    time_str = time_str.strip().lower()
    if time_str and time_str[-1] in units:
        try: return int(time_str[:-1]) * units[time_str[-1]]
        except: return None
    try: return int(time_str)
    except: return None

async def log_action(guild, title, desc, color):
    ch = discord.utils.get(guild.text_channels, name="bot-logs")
    if ch:
        try:
            embed = discord.Embed(title=title, description=desc, color=color)
            embed.timestamp = datetime.datetime.now(datetime.UTC)
            await ch.send(embed=embed)
        except: pass

# ========= EVENTS ==========

@bot.event
async def on_ready():
    print(f"✅ Bot ONLINE: {bot.user} | {len(bot.guilds)} servers", flush=True)
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.playing, name="/help | !help"))
    tree_cmds = bot.tree.get_commands()
    print(f"📋 {len(tree_cmds)} slash + {len(bot.commands)} prefix commands", flush=True)
    try:
        synced = await bot.tree.sync(guild=discord.Object(id=GUILD_ID))
        print(f"🔗 Synced {len(synced)} slash commands to guild", flush=True)
    except Exception as e:
        print(f"⚠️ Guild sync: {e}", flush=True)

@bot.event
async def on_message(message):
    if message.author.bot:
        await bot.process_commands(message)
        return

    uid = message.author.id
    now = time.time()

    is_phish, reason = check_phishing(message.content)
    if is_phish:
        try: await message.delete()
        except: pass
        embed = discord.Embed(title="🚨 Phishing", description=f"{message.author.mention}\n**{reason}**", color=0xff0000)
        await message.channel.send(embed=embed, delete_after=10)
        spam_warnings[uid] += 1
        if spam_warnings[uid] >= 3:
            try: await message.author.timeout(datetime.timedelta(minutes=30), reason="Repeated phishing")
            except: pass
            spam_warnings[uid] = 0
        return

    message_history[uid].append(now)
    message_history[uid] = [t for t in message_history[uid] if now - t < SPAM_WINDOW]
    if len(message_history[uid]) >= SPAM_LIMIT:
        try: await message.delete()
        except: pass
        spam_warnings[uid] += 1
        if spam_warnings[uid] >= 3:
            try: await message.author.timeout(datetime.timedelta(minutes=10), reason="Spam")
            except: pass
            await message.channel.send(f"🔇 {message.author.mention} muted 10min", delete_after=5)
            spam_warnings[uid] = 0
        else:
            await message.channel.send(f"⚠️ {message.author.mention} Stop spamming! ({spam_warnings[uid]}/3)", delete_after=5)
        message_history[uid] = []
        return

    await bot.process_commands(message)

@bot.event
async def on_message_delete(message):
    if not message.author.bot:
        await log_action(message.guild, "🗑️ Deleted", f"**{message.author}** in {message.channel.mention}: ||{message.content[:200]}||", 0xff6b6b)

@bot.event
async def on_member_join(member):
    ch = discord.utils.get(member.guild.text_channels, name="welcome") or discord.utils.get(member.guild.text_channels, name="chat")
    if ch:
        embed = discord.Embed(title="🎉 Welcome!", description=f"Hello {member.mention}!\nYou are member **#{member.guild.member_count}**!", color=0x667eea)
        embed.set_thumbnail(url=member.display_avatar.url)
        try: await ch.send(embed=embed)
        except: pass

# ========== PREFIX COMMANDS ==========
@bot.command(name="help")
async def help_cmd(ctx):
    e = discord.Embed(title="📖 MA BOT Commands", color=0x667eea)
    e.add_field(name="🎮 Fun", value="`!hello` `!joke` `!meme` `!8ball` `!coinflip` `!roll` `!rps`", inline=False)
    e.add_field(name="📢 Admin", value="`!announce` `!clear` `!mute` `!unmute` `!kick` `!ban` `!lock` `!unlock`", inline=False)
    e.add_field(name="🎁 Giveaway", value="`!giveaway <prize> <time>` `!reroll`", inline=False)
    e.add_field(name="📊 Info", value="`!serverinfo` `!stats` `!userinfo` `!avatar` `!role` `!ping` `!phishing`", inline=False)
    await ctx.send(embed=e)

@bot.command(name="ping")
async def ping_cmd(ctx):
    ms = round(bot.latency * 1000)
    await ctx.send(f"🏓 Pong! **{ms}ms**")

@bot.command(name="hello")
async def hello_cmd(ctx):
    await ctx.send(random.choice([f"Hey {ctx.author.mention}! 👋", f"Hello {ctx.author.mention}! ✨", f"What's up {ctx.author.mention}! 😊"]))

@bot.command(name="joke")
async def joke_cmd(ctx):
    jokes = ["Why do programmers prefer dark mode? Because light attracts bugs! 🐛", "Why did the developer go broke? He used up all his cache! 💸", "What's a programmer's favorite hangout? Foo Bar! 🍺", "Why do Java developers wear glasses? They can't C#! 👓", "A SQL query walks into a bar... Can I JOIN you? 🍻"]
    await ctx.send(random.choice(jokes))

@bot.command(name="meme")
async def meme_cmd(ctx):
    memes = ["🐸 When you think the bug is fixed... it's not", "🔥 Programmer life: write bug → fix bug → write new bug", "☕ No coffee, no code", "🎭 PM: small change → Dev: rewrite entire project"]
    await ctx.send(random.choice(memes))

@bot.command(name="8ball")
async def eightball_cmd(ctx, *, q: str):
    await ctx.send(f"🎱 **Q:** {q}\n**A:** {random.choice(['✅ Yes!', '❌ No.', '🤔 Maybe...', '🌟 Absolutely!', '💀 No way.', '🔮 Very likely!', '🤷 Who knows?'])}")

@bot.command(name="coinflip")
async def coinflip_cmd(ctx):
    await ctx.send(f"🪙 **{random.choice(['Heads', 'Tails'])}**")

@bot.command(name="roll")
async def roll_cmd(ctx, sides: int = 6):
    await ctx.send(f"🎲 **{random.randint(1, sides)}** on {sides} sides")

@bot.command(name="rps")
async def rps_cmd(ctx, choice: str):
    e = {"rock": "🪨", "scissors": "✂️", "paper": "🖐️"}
    a = {"石头": "rock", "剪刀": "scissors", "布": "paper"}
    c = a.get(choice.lower(), choice.lower())
    if c not in e:
        return await ctx.send("rock, scissors, or paper?")
    b = random.choice(list(e.keys()))
    r = "Tie! 🤝" if c == b else ("You win! 🎉" if (c=="rock" and b=="scissors") or (c=="scissors" and b=="paper") or (c=="paper" and b=="rock") else "You lose! 😢")
    await ctx.send(f"✊ {e[c]} vs {e[b]} — {r}")

@bot.command(name="avatar")
async def avatar_cmd(ctx, member: discord.Member = None):
    member = member or ctx.author
    e = discord.Embed(color=0x667eea)
    e.set_image(url=member.display_avatar.url)
    await ctx.send(embed=e)

@bot.command(name="userinfo")
async def userinfo_cmd(ctx, member: discord.Member = None):
    m = member or ctx.author
    e = discord.Embed(title=str(m), color=0x764ba2)
    e.set_thumbnail(url=m.display_avatar.url)
    e.add_field(name="ID", value=m.id, inline=True)
    e.add_field(name="Created", value=f"<t:{int(m.created_at.timestamp())}:D>", inline=True)
    if m.joined_at:
        e.add_field(name="Joined", value=f"<t:{int(m.joined_at.timestamp())}:D>", inline=True)
    await ctx.send(embed=e)

@bot.command(name="serverinfo")
async def serverinfo_cmd(ctx):
    g = ctx.guild
    e = discord.Embed(title=g.name, color=0x667eea)
    if g.icon: e.set_thumbnail(url=g.icon.url)
    e.add_field(name="Members", value=g.member_count, inline=True)
    e.add_field(name="Channels", value=len(g.channels), inline=True)
    e.add_field(name="Roles", value=len(g.roles), inline=True)
    e.add_field(name="Boosts", value=g.premium_subscription_count, inline=True)
    await ctx.send(embed=e)

@bot.command(name="stats")
async def stats_cmd(ctx):
    g = ctx.guild
    h = sum(1 for m in g.members if not m.bot)
    o = sum(1 for m in g.members if m.status != discord.Status.offline)
    await ctx.send(f"📊 **{g.name}**\n👥 {g.member_count} members ({h} humans)\n🟢 {o} online\n📁 {len(g.text_channels)} text · {len(g.voice_channels)} voice\n🏷️ {len(g.roles)} roles")

@bot.command(name="role")
async def role_cmd(ctx, *, name: str):
    role = discord.utils.get(ctx.guild.roles, name=name)
    if not role or role.managed:
        return await ctx.send("❌ Role not found or is bot-managed")
    if role in ctx.author.roles:
        await ctx.author.remove_roles(role)
        await ctx.send(f"✅ Removed **{role.name}**")
    else:
        await ctx.author.add_roles(role)
        await ctx.send(f"✅ Added **{role.name}**")

@bot.command(name="phishing")
async def phishing_cmd(ctx):
    await ctx.send(f"🛡️ **Anti-Phishing Active**\n🔍 {len(PHISHING_DOMAINS)} domains monitored\n🚫 {len(SHORTENER_DOMAINS)} shorteners blocked\n⚡ Delete → Warn → Timeout (3 strikes)")

# ========== ADMIN ==========
@bot.command(name="announce")
@commands.has_permissions(administrator=True)
async def announce_cmd(ctx, *, msg: str):
    embed = discord.Embed(title="📢 Announcement", description=msg, color=0x667eea)
    embed.set_footer(text=f"By {ctx.author}")
    await ctx.message.delete()
    await ctx.send("@everyone", embed=embed)

@bot.command(name="clear")
@commands.has_permissions(manage_messages=True)
async def clear_cmd(ctx, amount: int = 5):
    deleted = await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"🧹 Deleted {len(deleted)-1}", delete_after=3)

@bot.command(name="mute")
@commands.has_permissions(moderate_members=True)
async def mute_cmd(ctx, member: discord.Member, duration: str = "10m", *, reason: str = "No reason"):
    u = {"s":1,"m":60,"h":3600,"d":86400}
    try: s = int(duration[:-1]) * u[duration[-1]]
    except: return await ctx.send("❌ Time: `10m`, `1h`, `1d`")
    try: await member.send(f"🔇 You've been muted in **{ctx.guild.name}** for {duration}: {reason}")
    except: pass
    await member.timeout(datetime.timedelta(seconds=s), reason=reason)
    await ctx.send(f"🔇 {member.mention} muted {duration}: {reason}")

@bot.command(name="unmute")
@commands.has_permissions(moderate_members=True)
async def unmute_cmd(ctx, member: discord.Member):
    await member.timeout(None)
    await ctx.send(f"✅ {member.mention} unmuted")

@bot.command(name="kick")
@commands.has_permissions(kick_members=True)
async def kick_cmd(ctx, member: discord.Member, *, reason: str = "No reason"):
    try:
        e = discord.Embed(title="👢 Kicked", color=0xff9900)
        e.add_field(name="Server", value=ctx.guild.name)
        e.add_field(name="Reason", value=reason)
        await member.send(embed=e)
    except: pass
    await member.kick(reason=reason)
    await ctx.send(f"👢 {member} kicked: {reason}")

@bot.command(name="ban")
@commands.has_permissions(ban_members=True)
async def ban_cmd(ctx, member: discord.Member, *, reason: str = "No reason"):
    try:
        e = discord.Embed(title="🔨 Banned", color=0xff0000)
        e.add_field(name="Server", value=ctx.guild.name)
        e.add_field(name="Reason", value=reason)
        await member.send(embed=e)
    except: pass
    await member.ban(reason=reason)
    await ctx.send(f"🔨 {member} banned: {reason}")

@bot.command(name="lock")
@commands.has_permissions(manage_channels=True)
async def lock_cmd(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
    await ctx.send("🔒 Locked")

@bot.command(name="unlock")
@commands.has_permissions(manage_channels=True)
async def unlock_cmd(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=None)
    await ctx.send("🔓 Unlocked")

# ========== GIVEAWAY ==========
@bot.command(name="giveaway")
@commands.has_permissions(administrator=True)
async def giveaway_cmd(ctx, prize: str, time_str: str):
    seconds = parse_time(time_str)
    if not seconds: return await ctx.send("❌ Time: `10m`, `1h`, `1d`")
    end = datetime.datetime.now(datetime.UTC) + datetime.timedelta(seconds=seconds)
    e = discord.Embed(title="🎁 GIVEAWAY!", color=0xf093fb)
    e.add_field(name="Prize", value=prize, inline=False)
    e.add_field(name="Host", value=ctx.author.mention)
    e.add_field(name="Ends", value=f"<t:{int(end.timestamp())}:R>")
    e.set_footer(text="React 🎉 to enter!")
    await ctx.message.delete()
    msg = await ctx.send(embed=e)
    await msg.add_reaction("🎉")
    await asyncio.sleep(seconds)
    try: msg = await ctx.channel.fetch_message(msg.id)
    except: return
    r = discord.utils.get(msg.reactions, emoji="🎉")
    if not r or r.count <= 1:
        return await msg.edit(embed=discord.Embed(title="🎁 ENDED", description=f"**{prize}**\n❌ No participants!", color=0xff0000))
    users = [u async for u in r.users() if not u.bot]
    if not users: return
    winners = random.sample(users, min(3, len(users)))
    mentions = ", ".join([w.mention for w in winners])
    await msg.edit(embed=discord.Embed(title="🎁 ENDED!", description=f"**{prize}**\n🎉 {mentions}", color=0x00ff00))
    await ctx.send(f"🎉 {mentions} won **{prize}**!")

@bot.command(name="reroll")
@commands.has_permissions(administrator=True)
async def reroll_cmd(ctx):
    async for m in ctx.channel.history(limit=50):
        if m.author == bot.user and m.embeds and "GIVEAWAY" in (m.embeds[0].title or ""):
            r = discord.utils.get(m.reactions, emoji="🎉")
            if r:
                users = [u async for u in r.users() if not u.bot]
                if users:
                    return await ctx.send(f"🎉 New winner: {random.choice(users).mention}!")
    await ctx.send("❌ No giveaway found")

# ========== ERRORS ==========
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions): await ctx.send("❌ No permission!")
    elif isinstance(error, commands.MemberNotFound): await ctx.send("❌ Member not found!")
    elif isinstance(error, commands.MissingRequiredArgument): await ctx.send(f"❌ Missing: `{error.param.name}`")
    elif isinstance(error, commands.CommandNotFound): pass
    else: print(f"❌ {error}", flush=True)

# ========== SLASH COMMANDS ==========
@bot.tree.command(name="help", description="Show all commands")
async def s_help(i: discord.Interaction):
    e = discord.Embed(title="📖 MA BOT Commands", color=0x667eea)
    e.add_field(name="🎮 Fun", value="`/hello` `/joke` `/meme` `/8ball` `/coinflip` `/roll` `/rps`", inline=False)
    e.add_field(name="📢 Admin", value="`/announce` `/clear` `/mute` `/unmute` `/kick` `/ban`", inline=False)
    e.add_field(name="🎁 Giveaway", value="`/giveaway` `/reroll`", inline=False)
    e.add_field(name="📊 Info", value="`/serverinfo` `/stats` `/userinfo` `/avatar` `/role` `/ping`", inline=False)
    await i.response.send_message(embed=e)

@bot.tree.command(name="ping", description="Check latency")
async def s_ping(i: discord.Interaction):
    await i.response.send_message(f"🏓 **{round(bot.latency*1000)}ms**")

@bot.tree.command(name="hello", description="Say hi")
async def s_hello(i: discord.Interaction):
    await i.response.send_message(f"Hey {i.user.mention}! 👋")

@bot.tree.command(name="joke", description="Random joke")
async def s_joke(i: discord.Interaction):
    await i.response.send_message(random.choice(["Why do programmers prefer dark mode? Because light attracts bugs! 🐛", "Why did the dev go broke? Used up all his cache! 💸", "Foo Bar: a programmer's favorite hangout! 🍺"]))

@bot.tree.command(name="meme", description="Random meme")
async def s_meme(i: discord.Interaction):
    await i.response.send_message(random.choice(["🐸 Bug not fixed...", "🔥 Write bug → fix bug → new bug", "☕ No coffee no code"]))

@bot.tree.command(name="8ball", description="Magic 8-ball")
@app_commands.describe(question="Your question")
async def s_8ball(i: discord.Interaction, question: str):
    await i.response.send_message(f"🎱 **{question}**\n{random.choice(['✅ Yes!', '❌ No.', '🤔 Maybe...', '🌟 Definitely!', '💀 No way.'])}")

@bot.tree.command(name="coinflip", description="Flip a coin")
async def s_coinflip(i: discord.Interaction):
    await i.response.send_message(f"🪙 **{random.choice(['Heads', 'Tails'])}**")

@bot.tree.command(name="roll", description="Roll a die")
@app_commands.describe(sides="Number of sides")
async def s_roll(i: discord.Interaction, sides: int = 6):
    await i.response.send_message(f"🎲 **{random.randint(1, sides)}**")

@bot.tree.command(name="rps", description="Rock Paper Scissors")
@app_commands.describe(choice="Your choice")
@app_commands.choices(choice=[app_commands.Choice(name="🪨 Rock", value="rock"), app_commands.Choice(name="✂️ Scissors", value="scissors"), app_commands.Choice(name="🖐️ Paper", value="paper")])
async def s_rps(i: discord.Interaction, choice: app_commands.Choice[str]):
    e = {"rock": "🪨", "scissors": "✂️", "paper": "🖐️"}
    b = random.choice(list(e.keys()))
    r = "Tie!" if choice.value == b else ("Win! 🎉" if (choice.value=="rock" and b=="scissors") or (choice.value=="scissors" and b=="paper") or (choice.value=="paper" and b=="rock") else "Lose! 😢")
    await i.response.send_message(f"You: {e[choice.value]} vs Bot: {e[b]} — {r}")

@bot.tree.command(name="avatar", description="View avatar")
@app_commands.describe(user="Target user")
async def s_avatar(i: discord.Interaction, user: discord.Member = None):
    u = user or i.user
    e = discord.Embed(color=0x667eea)
    e.set_image(url=u.display_avatar.url)
    await i.response.send_message(embed=e)

@bot.tree.command(name="userinfo", description="User info")
@app_commands.describe(user="Target user")
async def s_userinfo(i: discord.Interaction, user: discord.Member = None):
    u = user or i.user
    e = discord.Embed(title=str(u), color=0x764ba2)
    e.set_thumbnail(url=u.display_avatar.url)
    e.add_field(name="ID", value=u.id, inline=True)
    await i.response.send_message(embed=e)

@bot.tree.command(name="serverinfo", description="Server info")
async def s_serverinfo(i: discord.Interaction):
    g = i.guild
    e = discord.Embed(title=g.name, color=0x667eea)
    if g.icon: e.set_thumbnail(url=g.icon.url)
    e.add_field(name="Members", value=g.member_count, inline=True)
    e.add_field(name="Channels", value=len(g.channels), inline=True)
    await i.response.send_message(embed=e)

@bot.tree.command(name="stats", description="Server stats")
async def s_stats(i: discord.Interaction):
    g = i.guild
    h = sum(1 for m in g.members if not m.bot)
    await i.response.send_message(f"📊 {g.member_count} members ({h} humans)\n📁 {len(g.text_channels)} text · {len(g.voice_channels)} voice\n🏷️ {len(g.roles)} roles")

@bot.tree.command(name="role", description="Toggle a role")
@app_commands.describe(role_name="Role name")
async def s_role(i: discord.Interaction, role_name: str):
    role = discord.utils.get(i.guild.roles, name=role_name)
    if not role or role.managed: return await i.response.send_message("❌ Role not found", ephemeral=True)
    if role in i.user.roles:
        await i.user.remove_roles(role)
        await i.response.send_message(f"✅ Removed **{role.name}**")
    else:
        await i.user.add_roles(role)
        await i.response.send_message(f"✅ Added **{role.name}**")

@bot.tree.command(name="announce", description="Send announcement")
@app_commands.describe(message="Content", title="Title")
@app_commands.checks.has_permissions(administrator=True)
async def s_announce(i: discord.Interaction, message: str, title: str = None):
    e = discord.Embed(description=message, color=0x667eea)
    e.title = f"📢 {title}" if title else "📢 Announcement"
    e.set_footer(text=f"By {i.user}")
    await i.response.send_message("@everyone", embed=e)

@bot.tree.command(name="clear", description="Delete messages")
@app_commands.describe(amount="Number")
@app_commands.checks.has_permissions(manage_messages=True)
async def s_clear(i: discord.Interaction, amount: int = 5):
    await i.response.send_message(f"🧹 Clearing...", ephemeral=True)
    d = await i.channel.purge(limit=amount + 1)
    await i.followup.send(f"✅ Deleted {len(d)-1}", ephemeral=True)

@bot.tree.command(name="mute", description="Mute a member")
@app_commands.describe(user="Member", duration="Duration", reason="Reason")
@app_commands.checks.has_permissions(moderate_members=True)
async def s_mute(i: discord.Interaction, user: discord.Member, duration: str = "10m", reason: str = "No reason"):
    u = {"s":1,"m":60,"h":3600,"d":86400}
    try: s = int(duration[:-1]) * u[duration[-1]]
    except: return await i.response.send_message("❌ Time: 10m, 1h, 1d", ephemeral=True)
    try: await user.send(f"🔇 Muted in **{i.guild.name}** for {duration}: {reason}")
    except: pass
    await user.timeout(datetime.timedelta(seconds=s), reason=reason)
    await i.response.send_message(f"🔇 {user.mention} muted {duration}")

@bot.tree.command(name="unmute", description="Unmute a member")
@app_commands.describe(user="Member")
@app_commands.checks.has_permissions(moderate_members=True)
async def s_unmute(i: discord.Interaction, user: discord.Member):
    await user.timeout(None)
    await i.response.send_message(f"✅ {user.mention} unmuted")

@bot.tree.command(name="kick", description="Kick a member")
@app_commands.describe(user="Member", reason="Reason")
@app_commands.checks.has_permissions(kick_members=True)
async def s_kick(i: discord.Interaction, user: discord.Member, reason: str = "No reason"):
    try:
        e = discord.Embed(title="👢 Kicked", color=0xff9900)
        e.add_field(name="Server", value=i.guild.name)
        e.add_field(name="Reason", value=reason)
        await user.send(embed=e)
    except: pass
    await user.kick(reason=reason)
    await i.response.send_message(f"👢 {user} kicked: {reason}")

@bot.tree.command(name="ban", description="Ban a member")
@app_commands.describe(user="Member", reason="Reason")
@app_commands.checks.has_permissions(ban_members=True)
async def s_ban(i: discord.Interaction, user: discord.Member, reason: str = "No reason"):
    try:
        e = discord.Embed(title="🔨 Banned", color=0xff0000)
        e.add_field(name="Server", value=i.guild.name)
        e.add_field(name="Reason", value=reason)
        await user.send(embed=e)
    except: pass
    await user.ban(reason=reason)
    await i.response.send_message(f"🔨 {user} banned: {reason}")

@bot.tree.command(name="lock", description="Lock channel")
@app_commands.checks.has_permissions(manage_channels=True)
async def s_lock(i: discord.Interaction):
    await i.channel.set_permissions(i.guild.default_role, send_messages=False)
    await i.response.send_message("🔒 Locked")

@bot.tree.command(name="unlock", description="Unlock channel")
@app_commands.checks.has_permissions(manage_channels=True)
async def s_unlock(i: discord.Interaction):
    await i.channel.set_permissions(i.guild.default_role, send_messages=None)
    await i.response.send_message("🔓 Unlocked")

@bot.tree.command(name="giveaway", description="Start giveaway")
@app_commands.describe(prize="Prize", time="Duration (10m, 1h, 1d)")
@app_commands.checks.has_permissions(administrator=True)
async def s_giveaway(i: discord.Interaction, prize: str, time: str):
    seconds = parse_time(time)
    if not seconds: return await i.response.send_message("❌ Invalid time", ephemeral=True)
    end = datetime.datetime.now(datetime.UTC) + datetime.timedelta(seconds=seconds)
    e = discord.Embed(title="🎁 GIVEAWAY!", color=0xf093fb)
    e.add_field(name="Prize", value=prize, inline=False)
    e.add_field(name="Host", value=i.user.mention)
    e.add_field(name="Ends", value=f"<t:{int(end.timestamp())}:R>")
    e.set_footer(text="React 🎉 to enter!")
    await i.response.send_message(embed=e)
    msg = await i.original_response()
    await msg.add_reaction("🎉")
    await asyncio.sleep(seconds)
    try: msg = await i.channel.fetch_message(msg.id)
    except: return
    r = discord.utils.get(msg.reactions, emoji="🎉")
    if not r or r.count <= 1:
        return await msg.edit(embed=discord.Embed(title="🎁 ENDED", description="❌ No participants!", color=0xff0000))
    users = [u async for u in r.users() if not u.bot]
    if not users: return
    winners = random.sample(users, min(3, len(users)))
    mentions = ", ".join([w.mention for w in winners])
    await msg.edit(embed=discord.Embed(title="🎁 ENDED!", description=f"**{prize}**\n🎉 {mentions}", color=0x00ff00))
    await i.channel.send(f"🎉 {mentions} won **{prize}**!")

@bot.tree.command(name="reroll", description="Reroll giveaway winner")
@app_commands.checks.has_permissions(administrator=True)
async def s_reroll(i: discord.Interaction):
    async for m in i.channel.history(limit=50):
        if m.author == bot.user and m.embeds and "GIVEAWAY" in (m.embeds[0].title or ""):
            r = discord.utils.get(m.reactions, emoji="🎉")
            if r:
                users = [u async for u in r.users() if not u.bot]
                if users:
                    return await i.response.send_message(f"🎉 New winner: {random.choice(users).mention}!")
    await i.response.send_message("❌ No giveaway found", ephemeral=True)

@bot.tree.error
async def s_error(i: discord.Interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        await i.response.send_message("❌ No permission!", ephemeral=True)
    elif isinstance(error, app_commands.CommandInvokeError):
        inner = error.original
        if hasattr(inner, 'status') and inner.status == 403:
            await i.response.send_message("❌ Bot missing permissions for this action!", ephemeral=True)
        else:
            await i.response.send_message(f"❌ {inner}", ephemeral=True)
    else:
        try: await i.response.send_message(f"❌ {error}", ephemeral=True)
        except: pass

print("🚀 Starting MA BOT...", flush=True)
bot.run(TOKEN)
