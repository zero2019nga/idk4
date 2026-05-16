import os
import discord
from discord import app_commands
import asyncio

from x2re_engine.bloxflip import validate_token, get_active_game
from x2re_engine.runtime import RuntimeStore, CooldownStore
from x2re_engine.embeds import wrong_channel_embed, maintenance_embed, prediction_embed, update_embed
from x2re_engine.x2re_model import x2re_prediction
from x2re_engine.config import (
    BOT_TOKEN,
    ALLOWED_CHANNEL_ID,
    ANNOUNCEMENT_CHANNEL_ID,
    OWNER_ID,
    MAX_MINES,
    MAX_SAFE_SPOTS,
)

maintenance_mode = False
maintenance_reason = ""

class LimitsBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.runtime = RuntimeStore()
        self.cooldowns = CooldownStore(seconds=8)

    async def setup_hook(self):
        await self.tree.sync()

bot = LimitsBot()

@bot.tree.command(name="freelink", description="Link your Bloxflip account to limit's free prediction")
@app_commands.describe(token="Your app.at token from Bloxflip")
async def freelink(interaction: discord.Interaction, token: str):
    if interaction.channel_id != ALLOWED_CHANNEL_ID:
        return await interaction.response.send_message(embed=wrong_channel_embed(ALLOWED_CHANNEL_ID), ephemeral=True)
    if maintenance_mode:
        return await interaction.response.send_message(embed=maintenance_embed(maintenance_reason), ephemeral=True)

    await interaction.response.defer(ephemeral=True)
    token = token.strip()

    result = validate_token(token)
    if not result["valid"]:
        embed = discord.Embed(
            description="Token invalid or expired. Get a fresh app.at from Bloxflip.",
            color=discord.Color.red()
        )
        return await interaction.followup.send(embed=embed, ephemeral=True)

    bot.runtime.link_user(
        discord_id=str(interaction.user.id),
        token=token,
        username=result["username"],
        balance=result["balance"]
    )

    embed = discord.Embed(
        title="Successfully Linked",
        description=f"Yo, {interaction.user.mention} you have successfully linked to **limit's free prediction**",
        color=0x1a1aff
    )
    embed.add_field(name="Flipcoin", value=f"{result['balance']:,.2f}", inline=True)
    embed.add_field(name="Username", value=result["username"], inline=True)
    embed.set_thumbnail(url="https://media.tenor.com/5VW4_0Zru5YAAAAi/check-mark-check.gif")
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="freeunlink", description="Unlink your Bloxflip token from this bot session")
async def freeunlink(interaction: discord.Interaction):
    if interaction.channel_id != ALLOWED_CHANNEL_ID:
        return await interaction.response.send_message(embed=wrong_channel_embed(ALLOWED_CHANNEL_ID), ephemeral=True)
    removed = bot.runtime.unlink_user(str(interaction.user.id))
    if removed:
        msg = "Your linked token was removed from this bot session."
        color = discord.Color.green()
    else:
        msg = "You were not linked."
        color = discord.Color.red()
    await interaction.response.send_message(embed=discord.Embed(description=msg, color=color), ephemeral=True)

@bot.tree.command(name="setmethod", description="Choose prediction method")
@app_commands.describe(method="Select prediction model")
@app_commands.choices(method=[
    app_commands.Choice(name="x.2re", value="x2re")
])
async def setmethod(interaction: discord.Interaction, method: app_commands.Choice[str]):
    if interaction.channel_id != ALLOWED_CHANNEL_ID:
        return await interaction.response.send_message(embed=wrong_channel_embed(ALLOWED_CHANNEL_ID), ephemeral=True)
    if maintenance_mode:
        return await interaction.response.send_message(embed=maintenance_embed(maintenance_reason), ephemeral=True)

    bot.runtime.set_method(str(interaction.user.id), method.value)
    embed = discord.Embed(description=f"Method set to **{method.name}**", color=0x1a1aff)
    embed.set_footer(text="limits free")
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="freemines", description="free mines predictor for the people on limit")
@app_commands.describe(safespot=f"Number of safe spots, max {MAX_SAFE_SPOTS}")
async def freemines(interaction: discord.Interaction, safespot: int = 7):
    global maintenance_mode, maintenance_reason

    if interaction.channel_id != ALLOWED_CHANNEL_ID:
        return await interaction.response.send_message(embed=wrong_channel_embed(ALLOWED_CHANNEL_ID), ephemeral=True)
    if maintenance_mode:
        return await interaction.response.send_message(embed=maintenance_embed(maintenance_reason), ephemeral=True)

    user_id = str(interaction.user.id)
    cd_left = bot.cooldowns.remaining(user_id)
    if cd_left > 0:
        embed = discord.Embed(
            description=f"Slow down g. Try again in **{cd_left:.1f}s**.",
            color=discord.Color.red()
        )
        return await interaction.response.send_message(embed=embed, ephemeral=True)

    await interaction.response.defer(ephemeral=False)
    bot.cooldowns.touch(user_id)

    linked = bot.runtime.get_link(user_id)
    if not linked:
        embed = discord.Embed(description="You are not linked. Use `/freelink` first.", color=discord.Color.red())
        return await interaction.followup.send(embed=embed)

    method = bot.runtime.get_method(user_id)
    if not method:
        embed = discord.Embed(
            description="You haven't picked a prediction method. Run `/setmethod` first.",
            color=discord.Color.red()
        )
        embed.set_footer(text="limits free")
        return await interaction.followup.send(embed=embed)

    token = linked["token"]
    game = get_active_game(token)

    if not game:
        embed = discord.Embed(description="You do not have an active game, please start a game", color=discord.Color.red())
        embed.set_thumbnail(url="https://media.tenor.com/GI8sfHyex88AAAAi/red-cross.gif")
        embed.set_footer(text="limits free")
        return await interaction.followup.send(embed=embed)

    if int(game["mines"]) > MAX_MINES:
        embed = discord.Embed(
            description=f"Not able to analyze your game sir, maximum bombs is {MAX_MINES}",
            color=discord.Color.red()
        )
        embed.set_thumbnail(url="https://media.tenor.com/GI8sfHyex88AAAAi/red-cross.gif")
        embed.set_footer(text="limits free")
        return await interaction.followup.send(embed=embed)

    loading = discord.Embed(description="Generating your prediction...", color=0x1a1aff)
    loading.set_footer(text="limits free")
    await interaction.followup.send(embed=loading)
    await asyncio.sleep(2)

    safespot = max(1, min(int(safespot), MAX_SAFE_SPOTS))
    safespot = min(safespot, 25 - int(game["mines"]))

    safe, games_analyzed = x2re_prediction(
        token=token,
        num_bombs=int(game["mines"]),
        safe_count=safespot,
        round_id=str(game["round_id"]),
        nonce=int(game["nonce"] or 0),
        revealed=game["revealed"],
    )

    if safe is None:
        embed = discord.Embed(
            description=f"Need at least 25 past games for x.2re. You have {games_analyzed}. Play more games first.",
            color=discord.Color.red()
        )
        embed.set_footer(text="limits free")
        return await interaction.edit_original_response(embed=embed)

    embed = prediction_embed(
        safe=safe,
        method="x.2re",
        mines=game["mines"],
        bet=game["bet"],
    )
    await interaction.edit_original_response(embed=embed)

@bot.tree.command(name="update", description="Show the latest free bot update")
async def update(interaction: discord.Interaction):
    await interaction.response.send_message(embed=update_embed(), ephemeral=False)

@bot.tree.command(name="ping", description="Check if the free bot is alive")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(
        embed=discord.Embed(description=f"Online as **{bot.user}**", color=0x1a1aff),
        ephemeral=True
    )

@bot.tree.command(name="maintenancestart", description="Start maintenance mode (Owner only)")
@app_commands.describe(reason="Reason for maintenance", hours="Estimated downtime, example 2H")
async def maintenancestart(interaction: discord.Interaction, reason: str, hours: str):
    if interaction.user.id != OWNER_ID:
        embed = discord.Embed(description="You don't have permission to use this command.", color=discord.Color.red())
        return await interaction.response.send_message(embed=embed, ephemeral=True)

    global maintenance_mode, maintenance_reason
    maintenance_mode = True
    maintenance_reason = reason

    embed = discord.Embed(
        description=f"🍊 **maintenance mode has started**, {reason} we are gonna be up pretty soon. please use the paid bot for now.",
        color=discord.Color.orange()
    )
    await interaction.response.send_message(embed=embed)

    channel = bot.get_channel(ANNOUNCEMENT_CHANNEL_ID)
    if channel:
        announce_embed = discord.Embed(
            title="🍊 Maintenance Started",
            description=(
                f"**maintenance has started on free bot**, we detected an issue **({reason})**, "
                f"we are terribly sorry for this. limits dev team is gonna work on the issue as quick as possible, "
                f"we are the best on the market, buy premium for less maintenances.\n\n"
                f"**Estimated downtime:** {hours}\n\n"
                f"**Devs**\n- DHC0\n- x.2re\n- microp1to\n\n"
                f"**Media Manager**\n- xd_ekon\n\n"
                f"*our team is working on the issue.*"
            ),
            color=discord.Color.orange()
        )
        await channel.send(embed=announce_embed)

@bot.tree.command(name="maintenanceend", description="End maintenance mode (Owner only)")
async def maintenanceend(interaction: discord.Interaction):
    if interaction.user.id != OWNER_ID:
        embed = discord.Embed(description="You don't have permission to use this command.", color=discord.Color.red())
        return await interaction.response.send_message(embed=embed, ephemeral=True)

    global maintenance_mode, maintenance_reason
    maintenance_mode = False
    maintenance_reason = ""

    embed = discord.Embed(
        description="✅ **maintenance mode has ended**, everything is back to normal. use the free bot again.",
        color=discord.Color.green()
    )
    await interaction.response.send_message(embed=embed)

    channel = bot.get_channel(ANNOUNCEMENT_CHANNEL_ID)
    if channel:
        announce_embed = discord.Embed(
            title="✅ Maintenance Ended",
            description="The free bot is back online. Thank you for your patience.",
            color=discord.Color.green()
        )
        await channel.send(embed=announce_embed)

@bot.event
async def on_ready():
    print(f"Bot online: {bot.user}")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Add it in Railway Variables.")

bot.run(BOT_TOKEN)
