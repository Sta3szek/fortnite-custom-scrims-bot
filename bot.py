import asyncio
import random
import re
import discord
from discord import app_commands
from discord.ext import commands

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# --- CHANNEL ID CONFIGURATION ---
# Replace 0 with your actual #scrim_rules channel ID (e.g. 123456789012345678)
SCRIM_RULES_CHANNEL_ID = 0
MIN_CODE_LENGTH = 4

# --- RULES CONSTANTS ---
RELOAD_RULES = (
    "**Scrim Rules**\n"
    "• Do not fight until reboots are disabled.\n"
    "• Play safely and respect zone rotations without griefing.\n\n"
    "**Supply Package Rules**\n"
    "• Whoever boxes up below or on the supply drop receives the loot.\n"
    "• Boxing up above a boxed player to steal loot is strictly forbidden and results in a ban."
)

BR_RULES = (
    "**Scrim Rules**\n"
    "• You may fight until the player count drops **under 90 players**.\n"
    "• Once under 90 players, **no fighting** is allowed until a Storm Surge warning appears.\n"
    "• If no Surge warning appears, fighting resumes when the **5th zone** opens.\n\n"
    "**Boss & Statue Rules**\n"
    "• Whoever shoots the boss first claims the loot.\n"
    "• Whoever boxes up the statue first gets the mythic.\n\n"
    "**Care Package Rules**\n"
    "• Whoever boxes up below or on the care package receives the loot.\n"
    "• Boxing up above another boxed player to steal loot is forbidden and results in a ban."
)


def get_scrim_rules_channel_mention() -> str:
    if SCRIM_RULES_CHANNEL_ID:
        return f"<#{SCRIM_RULES_CHANNEL_ID}>"
    return "**#scrim_rules** *(set `SCRIM_RULES_CHANNEL_ID` in `bot.py`)*"


async def validate_scrim_code(interaction: discord.Interaction, code: str) -> str | None:
    cleaned_code = code.strip()
    if len(cleaned_code) < MIN_CODE_LENGTH:
        await interaction.response.send_message(
            f"❌ Custom match code must be at least **{MIN_CODE_LENGTH} characters** long (letters, numbers, or symbols).",
            ephemeral=True
        )
        return None
    return cleaned_code


def resolve_ping_target(guild: discord.Guild | None, ping: str | None) -> tuple[str | None, discord.AllowedMentions]:
    if not ping or not ping.strip():
        return None, discord.AllowedMentions.none()

    raw = ping.strip()
    lower = raw.lower()

    if lower in ("everyone", "@everyone"):
        return "@everyone", discord.AllowedMentions(everyone=True)

    if lower in ("here", "@here"):
        return "@here", discord.AllowedMentions(everyone=True)

    if guild is not None:
        role_id: int | None = None
        mention_match = re.fullmatch(r"<@&(\d+)>", raw)
        if mention_match:
            role_id = int(mention_match.group(1))
        elif raw.isdigit():
            role_id = int(raw)

        role = guild.get_role(role_id) if role_id is not None else None
        if role is None:
            role_name = raw.lstrip("@")
            role = discord.utils.find(lambda r: r.name.lower() == role_name.lower(), guild.roles)

        if role is not None and role != guild.default_role:
            return role.mention, discord.AllowedMentions(roles=[role])

    return raw, discord.AllowedMentions.none()


async def ping_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    choices: list[app_commands.Choice[str]] = [
        app_commands.Choice(name="@everyone", value="@everyone"),
        app_commands.Choice(name="@here", value="@here"),
    ]

    if interaction.guild:
        bot_member = interaction.guild.me
        for role in reversed(interaction.guild.roles):
            if role.is_default() or role.managed:
                continue
            if bot_member and role >= bot_member.top_role:
                continue
            choices.append(app_commands.Choice(name=f"@{role.name}", value=role.mention))

    typed = current.strip().lower().lstrip("@")
    if typed:
        filtered = [c for c in choices if typed in c.name.lower().lstrip("@")]
    else:
        filtered = choices

    return filtered[:25]


# --- SCRIM VIEW (JOIN BUTTON WITH PLAYER COUNTER) ---
class ScrimView(discord.ui.View):
    def __init__(self, code: str):
        super().__init__(timeout=None)
        self.code = code
        self.joined_users = set()

    @discord.ui.button(label="✋ Join Match (0)", style=discord.ButtonStyle.primary)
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
            await user.send(f"🎮 **Custom Game Code:** `{self.code}`")
            msg_text = "📩 Sent the custom match code to your Direct Messages!"
        except discord.Forbidden:
            msg_text = "❌ Please enable Direct Messages on this server to receive the code."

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
        await interaction.response.send_message("🗑️ This ticket channel will be deleted in **5 seconds**...")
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
                description="Report players breaking rules or ruining matches",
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
                description="Custom match codes & gameplay assistance",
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
            "griefer": (
                "report",
                "🚨 Report a Griefer",
                "Please provide the player's **Epic Name**, a short description of the rule broken, and **video evidence/clip**.",
                discord.Color.from_rgb(235, 64, 52)
            ),
            "discord_help": (
                "discord-help",
                "💬 Discord Help",
                "Please describe your issue regarding the server, roles, or verification. Staff will assist you shortly!",
                discord.Color.from_rgb(52, 152, 219)
            ),
            "fortnite_help": (
                "fortnite-help",
                "🎮 Fortnite Help",
                "Please describe your issue regarding custom matches or gameplay. Staff will assist you shortly!",
                discord.Color.from_rgb(46, 204, 113)
            ),
        }
        prefix, title, desc, color = category_info[category_value]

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
                title=f"{title} • {user.display_name}",
                description=desc,
                color=color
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
async def create_scrim_embed(
    interaction: discord.Interaction,
    title: str,
    game_mode: str,
    party_size: str,
    code: str,
    mode_type: str,
    ping: str | None = None,
):
    valid_code = await validate_scrim_code(interaction, code)
    if valid_code is None:
        return

    rules_channel_link = get_scrim_rules_channel_mention()
    ping_text, allowed_mentions = resolve_ping_target(interaction.guild, ping)

    embed = discord.Embed(
        title=f"⚡ {title}",
        description=(
            "A new custom match has been opened!\n"
            "**Click ✋ Join Match below to receive the custom code in your DMs.**\n\n"
            f"📖 Full rules & channel: {rules_channel_link}\n"
            "Make sure your party has the exact allowed number of players."
        ),
        color=discord.Color.from_rgb(255, 165, 0)
    )
    embed.add_field(name="Game Mode", value=f"`{game_mode}`", inline=True)
    embed.add_field(name="Max Party Size", value=f"`{party_size}`", inline=True)
    embed.add_field(name="Allowed Platforms", value="PC / Windows, PlayStation, Xbox, Mobile, Nintendo Switch", inline=False)

    if mode_type == "reload":
        embed.add_field(name="🔄 Reload Scrim Rules", value=RELOAD_RULES, inline=False)
    else:
        embed.add_field(name="🏆 Battle Royale Scrim Rules", value=BR_RULES, inline=False)

    embed.set_footer(
        text=f"Host: {interaction.user.display_name} • Auto-deletes in 2 minutes",
        icon_url=interaction.user.display_avatar.url
    )

    view = ScrimView(code=valid_code)
    await interaction.response.send_message(
        content=ping_text,
        embed=embed,
        view=view,
        allowed_mentions=allowed_mentions,
    )
    msg = await interaction.original_response()
    await asyncio.sleep(120)
    try:
        await msg.delete()
    except discord.NotFound:
        pass


# --- RELOAD SCRIM COMMANDS ---
@bot.tree.command(name="solo_reload", description="Creates a Solo Reload custom match announcement.")
@app_commands.describe(
    code="Custom match code (minimum 4 characters)",
    ping="What to ping (@everyone, @here, or a role)",
)
@app_commands.autocomplete(ping=ping_autocomplete)
async def solo_reload(interaction: discord.Interaction, code: str, ping: str | None = None):
    await create_scrim_embed(interaction, "Solo Reload Scrim", "Solo Reload", "1", code, "reload", ping)


@bot.tree.command(name="duo_reload", description="Creates a Duo Reload custom match announcement.")
@app_commands.describe(
    code="Custom match code (minimum 4 characters)",
    ping="What to ping (@everyone, @here, or a role)",
)
@app_commands.autocomplete(ping=ping_autocomplete)
async def duo_reload(interaction: discord.Interaction, code: str, ping: str | None = None):
    await create_scrim_embed(interaction, "Duo Reload Scrim", "Duo Reload", "2", code, "reload", ping)


@bot.tree.command(name="trio_reload", description="Creates a Trio Reload custom match announcement.")
@app_commands.describe(
    code="Custom match code (minimum 4 characters)",
    ping="What to ping (@everyone, @here, or a role)",
)
@app_commands.autocomplete(ping=ping_autocomplete)
async def trio_reload(interaction: discord.Interaction, code: str, ping: str | None = None):
    await create_scrim_embed(interaction, "Trio Reload Scrim", "Trio Reload", "3", code, "reload", ping)


@bot.tree.command(name="squad_reload", description="Creates a Squad Reload custom match announcement.")
@app_commands.describe(
    code="Custom match code (minimum 4 characters)",
    ping="What to ping (@everyone, @here, or a role)",
)
@app_commands.autocomplete(ping=ping_autocomplete)
async def squad_reload(interaction: discord.Interaction, code: str, ping: str | None = None):
    await create_scrim_embed(interaction, "Squad Reload Scrim", "Squad Reload", "4", code, "reload", ping)


# --- BATTLE ROYALE SCRIM COMMANDS ---
@bot.tree.command(name="solo_br", description="Creates a Solo Battle Royale custom match announcement.")
@app_commands.describe(
    code="Custom match code (minimum 4 characters)",
    ping="What to ping (@everyone, @here, or a role)",
)
@app_commands.autocomplete(ping=ping_autocomplete)
async def solo_br(interaction: discord.Interaction, code: str, ping: str | None = None):
    await create_scrim_embed(interaction, "Solo Battle Royale Scrim", "Solo BR", "1", code, "br", ping)


@bot.tree.command(name="duo_br", description="Creates a Duo Battle Royale custom match announcement.")
@app_commands.describe(
    code="Custom match code (minimum 4 characters)",
    ping="What to ping (@everyone, @here, or a role)",
)
@app_commands.autocomplete(ping=ping_autocomplete)
async def duo_br(interaction: discord.Interaction, code: str, ping: str | None = None):
    await create_scrim_embed(interaction, "Duo Battle Royale Scrim", "Duo BR", "2", code, "br", ping)


@bot.tree.command(name="squad_br", description="Creates a Squad Battle Royale custom match announcement.")
@app_commands.describe(
    code="Custom match code (minimum 4 characters)",
    ping="What to ping (@everyone, @here, or a role)",
)
@app_commands.autocomplete(ping=ping_autocomplete)
async def squad_br(interaction: discord.Interaction, code: str, ping: str | None = None):
    await create_scrim_embed(interaction, "Squad Battle Royale Scrim", "Squad BR", "4", code, "br", ping)


# --- RULES, SUPPORT, VERIFICATION & ADMIN COMMANDS ---
@bot.tree.command(name="scrim_rules", description="Displays scrim rules and a one-click link to #scrim_rules.")
async def scrim_rules(interaction: discord.Interaction):
    rules_channel_link = get_scrim_rules_channel_mention()

    embed = discord.Embed(
        title="⚔️ Scrim Rules",
        description=(
            f"Click here to open the channel directly: {rules_channel_link}\n"
            "Read the mode-specific rules below before joining any custom match."
        ),
        color=discord.Color.from_rgb(255, 165, 0)
    )
    embed.add_field(name="🔄 Reload Mode Rules", value=RELOAD_RULES, inline=False)
    embed.add_field(name="🏆 Battle Royale Mode Rules", value=BR_RULES, inline=False)
    embed.set_footer(text=f"Rules channel: {rules_channel_link}")
    await interaction.response.send_message(embed=embed)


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
        color=discord.Color.from_rgb(52, 152, 219)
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
        color=discord.Color.from_rgb(46, 204, 113)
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
            "• Keep language civil and avoid excessive profanity."
        ),
        inline=False
    )
    embed.add_field(
        name="2. Chat & Text Channels",
        value=(
            "• Use each channel according to its topic and rules.\n"
            "• No spamming, flooding, or unnecessary `@everyone` / `@here` pings.\n"
            "• Advertising other servers, YouTube, or Twitch channels without staff approval is prohibited."
        ),
        inline=False
    )
    embed.add_field(
        name="3. Games & Custom Matches",
        value=(
            "• Follow all custom match rules (including zone/surge rules and loot rules).\n"
            "• No loot stealing, grief baiting, unauthorized teaming, or third-party cheats.\n"
            "• Rule violations can result in a timeout or permanent ban."
        ),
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
    await interaction.followup.send(f"🧹 Deleted **{len(deleted)}** messages.", ephemeral=True)


bot.run("YOUR_DISCORD_TOKEN")
