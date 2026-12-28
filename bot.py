import asyncio
import random
import discord
from discord import app_commands
from discord.ext import commands

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# --- RULES CONSTANTS ---
GENERAL_RULES = (
    "**Surge Bases and boxed up players**\n"
    "• If a base is occupied, DO NOT break the builds, doing so will result in an immediate ban from the server.\n"
    "• If someone has broken your builds you have the right to kill them unless you are hiding and do not realize you are in there.\n\n"
    "**Loot**\n"
    "• Do not steal people's loot. This includes but is not limited to: breaking into boxes and taking loot or stealing items if a player temporarily drops an item.\n"
    "• If you see other players fighting while zone rules are active, do not interfere or 3rd party, doing so could result in you being banned yourself.\n\n"
    "**Grief Baiting**\n"
    "• Do not intentionally drop loot then kill a guy because he \"stole your loot.\" Doing so will get you banned.\n"
    "• *Example: dropping loot or walking into someone's pickaxe, then killing them because of it.*"
)

RELOAD_RULES = (
    "**Scrim Rules**\n"
    "• You may not fight until reboots are disabled.\n\n"
    "**Supply Package Rules**\n"
    "• Whoever boxes up below or on the care package receives all of the loot.\n"
    "• You may not box up above a currently boxed up player and \"steal the loot\". Doing so will get you banned."
)

BR_RULES = (
    "**Scrim Rules**\n"
    "• You can fight until the player count goes UNDER 90 Players.\n"
    "• After the player count goes under 90, NO FIGHTING until Storm Surge Warning appears.\n"
    "• If Surge Warning does NOT appear, you may fight when 5th zone opens.\n\n"
    "**Boss Rules**\n"
    "• Whoever shoots at the boss first, will receive the loot.\n"
    "• Whoever boxes up the statue first gets the mythic.\n\n"
    "**Care Package Rules**\n"
    "• Whoever boxes up below or on the care package receives all of the loot.\n"
    "• You may not box up above a currently boxed up player and \"steal the loot\". Doing so will get you banned."
)

# --- SCRIM VIEW (JOIN BUTTON WITH PLAYER COUNTER) ---
class ScrimView(discord.ui.View):
    def __init__(self, code: str):
        super().__init__(timeout=None)
        self.code = code
        self.joined_users = set()

    @discord.ui.button(label="✋ Join Match (0)", style=discord.ButtonStyle.secondary)
    async def join_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        user = interaction.user
        if user.id not in self.joined_users:
            self.joined_users.add(user.id)
            button.label = f"✋ Join Match ({len(self.joined_users)})"
            await interaction.response.edit_message(view=self)
            first_click = True
        else:
            first_click = False
        try:
            await user.send(f"Your custom game code: **{self.code}**")
            msg_text = "Sent the code to your Direct Messages! 📩"
        except discord.Forbidden:
            msg_text = "❌ Please enable Direct Messages on this server!"
        if first_click:
            await interaction.followup.send(msg_text, ephemeral=True)
        else:
            await interaction.response.send_message(msg_text, ephemeral=True)

# --- CLOSE TICKET BUTTON (PERSISTENT) ---
class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒 Close Ticket", style=discord.ButtonStyle.danger, custom_id="persistent_close_ticket_button")
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("This channel will be deleted in 5 seconds...")
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete()
        except discord.Forbidden:
            await interaction.followup.send("❌ Bot does not have permission to delete channels!", ephemeral=True)
        except Exception as e:
            print(f"Error deleting ticket channel: {e}", flush=True)

# --- TICKET CATEGORY DROPDOWN (PERSISTENT) ---
class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(
                label="Report a Griefer",
                description="Report players ruining matches",
                emoji="🚨",
                value="griefer"
            ),
            discord.SelectOption(
                label="Discord Help",
                description="Server, roles & verification support",
                emoji="💬",
                value="discord_help"
            ),
            discord.SelectOption(
                label="Fortnite Help",
                description="Custom match & gameplay assistance",
                emoji="🎮",
                value="fortnite_help"
            ),
        ]
        super().__init__(
            placeholder="Select a ticket category...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="persistent_ticket_select"
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        category_value = self.values[0]
        category_info = {
            "griefer": ("report", "🚨 Report a Griefer", "Please provide the player's **Epic Name**, a short description of the rule broken, and **video evidence/clip**."),
            "discord_help": ("discord-help", "💬 Discord Help", "Please describe your issue regarding the server, roles, or verification. Staff will assist you shortly!"),
            "fortnite_help": ("fortnite-help", "🎮 Fortnite Help", "Please describe your issue regarding custom matches or gameplay. Staff will assist you shortly!")
        }
        prefix, title, desc = category_info[category_value]
        try:
            guild = interaction.guild
            user = interaction.user
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
                guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }
            ticket_channel = await guild.create_text_channel(
                name=f"{prefix}-{user.name}",
                overwrites=overwrites,
                reason=f"New ticket ({title}) by {user.name}"
            )
            embed = discord.Embed(
                title=f"{title} – {user.name}",
                description=desc,
                color=discord.Color.red() if category_value == "griefer" else discord.Color.blue()
            )
            await ticket_channel.send(content=f"Welcome {user.mention}!", embed=embed, view=CloseTicketView())
            await interaction.followup.send(f"✅ Created your ticket: {ticket_channel.mention}", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("❌ Bot does not have permission to manage channels (*Manage Channels*)!", ephemeral=True)
        except Exception as e:
            print(f"Error creating ticket: {e}", flush=True)
            await interaction.followup.send("❌ An error occurred while creating the ticket.", ephemeral=True)

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())

# --- MATH VERIFICATION SYSTEM ---
class VerifyModal(discord.ui.Modal):
    def __init__(self, num1: int, num2: int):
        super().__init__(title="Server Verification")
        self.answer = num1 + num2
        self.user_input = discord.ui.TextInput(
            label=f"What is {num1} + {num2}?",
            placeholder="Enter the number here...",
            required=True,
            max_length=5
        )
        self.add_item(self.user_input)

    async def on_submit(self, interaction: discord.Interaction):
        if self.user_input.value.strip() == str(self.answer):
            role = discord.utils.get(interaction.guild.roles, name="Verified")
            if role:
                try:
                    await interaction.user.add_roles(role)
                    await interaction.response.send_message(
                        "✅ Correct! You have been verified and given the **Verified** role.",
                        ephemeral=True
                    )
                except discord.Forbidden:
                    await interaction.response.send_message(
                        "✅ Correct answer, but I don't have permission to assign the **Verified** role (check role hierarchy).",
                        ephemeral=True
                    )
            else:
                await interaction.response.send_message(
                    "✅ Correct answer! (Create a role named **Verified** on this server so I can assign it automatically.)",
                    ephemeral=True
                )
        else:
            await interaction.response.send_message(
                "❌ Incorrect answer. Please click the verify button and try again!",
                ephemeral=True
            )

class VerifyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="✅ Verify", style=discord.ButtonStyle.success, custom_id="persistent_verify_button")
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        num1 = random.randint(1, 15)
        num2 = random.randint(1, 15)
        await interaction.response.send_modal(VerifyModal(num1, num2))

# --- BOT EVENTS ---
@bot.event
async def on_ready():
    bot.add_view(TicketView())
    bot.add_view(CloseTicketView())
    bot.add_view(VerifyView())
    print(f"Logged in as {bot.user}", flush=True)
    await bot.tree.sync()
    print("Commands synced successfully!", flush=True)

# --- HELPER FUNCTION FOR SCRIM EMBEDS ---
async def create_scrim_embed(interaction: discord.Interaction, title: str, game_mode: str, party_size: str, kod: str, mode_type: str):
    embed = discord.Embed(
        title=title,
        description=(
            "A new custom match has been opened!\n"
            "**Please click ✋ to sign up for the match.**\n\n"
            "❓ *If you don't know how to join a custom match, please check out the **#how-to-join-custom-match** channel!*\n\n"
            "Make sure to have the correct amount of players in your party."
        ),
        color=discord.Color.from_rgb(255, 170, 0)
    )
    embed.add_field(name="Game Mode", value=game_mode, inline=True)
    embed.add_field(name="Max Party Size", value=party_size, inline=True)
    embed.add_field(name="Allowed Platforms", value="PC / Windows, PlayStation, Xbox, Mobile, Nintendo Switch", inline=False)
    if mode_type == "reload":
        embed.add_field(name="🔄 Reload Scrim Rules", value=RELOAD_RULES, inline=False)
    else:
        embed.add_field(name="🏆 Battle Royale Scrim Rules", value=BR_RULES, inline=False)
    embed.add_field(name="📜 General Rules", value=GENERAL_RULES, inline=False)
    embed.set_footer(
        text=f"Host: {interaction.user.name}",
        icon_url=interaction.user.display_avatar.url
    )
    view = ScrimView(code=kod)
    await interaction.response.send_message(content="@everyone", embed=embed, view=view)
    msg = await interaction.original_response()
    await asyncio.sleep(120)
    try:
        await msg.delete()
    except discord.NotFound:
        pass

# --- RELOAD SCRIM COMMANDS ---
@bot.tree.command(name="solo_reload", description="Creates a Solo Reload custom match announcement.")
async def solo_reload(interaction: discord.Interaction, code: str):
    await create_scrim_embed(interaction, "Solo Reload Scrim", "Solo Reload", "1", code, "reload")

@bot.tree.command(name="duo_reload", description="Creates a Duo Reload custom match announcement.")
async def duo_reload(interaction: discord.Interaction, code: str):
    await create_scrim_embed(interaction, "Duo Reload Scrim", "Duo Reload", "2", code, "reload")

@bot.tree.command(name="trio_reload", description="Creates a Trio Reload custom match announcement.")
async def trio_reload(interaction: discord.Interaction, code: str):
    await create_scrim_embed(interaction, "Trio Reload Scrim", "Trio Reload", "3", code, "reload")

@bot.tree.command(name="squad_reload", description="Creates a Squad Reload custom match announcement.")
async def squad_reload(interaction: discord.Interaction, code: str):
    await create_scrim_embed(interaction, "Squad Reload Scrim", "Squad Reload", "4", code, "reload")

# --- BATTLE ROYALE SCRIM COMMANDS ---
@bot.tree.command(name="solo_br", description="Creates a Solo Battle Royale custom match announcement.")
async def solo_br(interaction: discord.Interaction, code: str):
    await create_scrim_embed(interaction, "Solo Battle Royale Scrim", "Solo BR", "1", code, "br")

@bot.tree.command(name="duo_br", description="Creates a Duo Battle Royale custom match announcement.")
async def duo_br(interaction: discord.Interaction, code: str):
    await create_scrim_embed(interaction, "Duo Battle Royale Scrim", "Duo BR", "2", code, "br")

@bot.tree.command(name="squad_br", description="Creates a Squad Battle Royale custom match announcement.")
async def squad_br(interaction: discord.Interaction, code: str):
    await create_scrim_embed(interaction, "Squad Battle Royale Scrim", "Squad BR", "4", code, "br")

# --- SUPPORT, VERIFICATION & ADMIN COMMANDS ---
@bot.tree.command(name="ticket_panel", description="Sends the Help & Support Center panel with category selection.")
async def ticket_panel(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🎫 Help & Support Center",
        description=(
            "Need help or want to report a player?\n"
            "Select the appropriate category from the menu below to open a private ticket:\n\n"
            "🚨 **Report a Griefer** – Report players ruining matches\n"
            "💬 **Discord Help** – Server, roles & verification support\n"
            "🎮 **Fortnite Help** – Custom match & gameplay assistance"
        ),
        color=discord.Color.green()
    )
    await interaction.response.send_message(embed=embed, view=TicketView())

@bot.tree.command(name="verify_panel", description="Sends the math verification panel.")
@app_commands.checks.has_permissions(manage_roles=True)
async def verify_panel(interaction: discord.Interaction):
    embed = discord.Embed(
        title="✅ Server Verification",
        description=(
            "Click the **Verify** button below and solve a quick math problem to prove you're human and gain access to the server."
        ),
        color=discord.Color.green()
    )
    await interaction.response.send_message(embed=embed, view=VerifyView())

@bot.tree.command(name="rules", description="Displays official server rules.")
async def rules(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📜 SERVER RULES",
        color=discord.Color.gold()
    )
    embed.add_field(
        name="1. Behavior & Respect",
        value=(
            "• Respect all community members. Toxicity, harassment, and hate speech will not be tolerated.\n"
            "• No NSFW, racist, threatening, or violence-promoting content.\n"
            "• Keep language civil – refrain from excessive profanity."
        ),
        inline=False
    )
    embed.add_field(
        name="2. Chat & Text Channels",
        value=(
            "• Use channels according to their specified topics and descriptions.\n"
            "• No spamming, flooding, or unnecessary tagging of @everyone / @here.\n"
            "• Advertising other Discord servers, YouTube, or Twitch channels without staff permission is strictly prohibited."
        ),
        inline=False
    )
    embed.add_field(
        name="3. Games & Custom Matches",
        value=(
            "• Follow all custom game rules (Zone Rules).\n"
            "• Respecting the prohibition of loot stealing and early killing is mandatory.\n"
            "• Cheating, using third-party software, and unauthorized teaming will result in an immediate ban."
        ),
        inline=False
    )
    embed.add_field(
        name="4. Verification",
        value="• Clicking the reaction under this message indicates full acceptance of the rules and grants access to the rest of the server.",
        inline=False
    )
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ping", description="Checks the bot's latency and connection status.")
async def ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    await interaction.response.send_message(f"🏓 **Pong!** Latency: **{latency}ms**", ephemeral=True)

@bot.tree.command(name="clear", description="Deletes a specified number of messages from the channel.")
@app_commands.checks.has_permissions(manage_messages=True)
async def clear(interaction: discord.Interaction, amount: int):
    if amount <= 0:
        await interaction.response.send_message("❌ Amount must be greater than 0.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=amount)
    await interaction.followup.send(f"✅ Deleted **{len(deleted)}** messages.", ephemeral=True)

bot.run("YOUR_DISCORD_TOKEN")
