import asyncio
import random
import discord
from discord import app_commands
from discord.ext import commands

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# --- CHANNEL ID CONFIGURATION ---
# Replace 0 with your actual #scrim_rules channel ID (e.g. 123456789012345678)
SCRIM_RULES_CHANNEL_ID = 0

# --- SHORTENED RULES CONSTANTS ---
RELOAD_RULES = (
    "**Scrims**\n"
    "• No fighting until reboots are disabled.\n\n"
    "**Supply Drops**\n"
    "• Box below or on the drop to claim loot.\n"
    "• Never box above someone to steal loot (ban)."
)

BR_RULES = (
    "**Scrims**\n"
    "• Fighting allowed under **90** players.\n"
    "• Under 90 players: no fighting until Storm Surge warning (or 5th zone if no warning).\n\n"
    "**Bosses & Statues**\n"
    "• First shot on the boss claims the loot; first box on the statue claims the mythic.\n\n"
    "**Care Packages**\n"
    "• Box below or on the package for loot; no boxing above others to steal (ban)."
)


def get_scrim_rules_channel_mention() -> str:
    if SCRIM_RULES_CHANNEL_ID:
        return f"<#{SCRIM_RULES_CHANNEL_ID}>"
    return "**#scrim_rules** *(set `SCRIM_RULES_CHANNEL_ID` in `bot.py`)*"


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
            await user.send(f"🎮 **Custom Match Code:** `{self.code}`")
            msg_text = "📩 Sent the custom match code to your DMs!"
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
        await interaction.response.send_message("🗑️ Closing ticket channel in **5 seconds**...")
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete()
        except discord.Forbidden:
            await interaction.followup.send("❌ Missing **Manage Channels** permission.", ephemeral=True)
        except Exception as e:
            print(f"Error deleting ticket channel: {e}", flush=True)


# --- TICKET CATEGORY DROPDOWN (PERSISTENT) ---
class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(
                label="Report a Griefer",
                description="Report rule-breakers or griefers with clip/ID",
                emoji="🚨",
                value="griefer"
            ),
            discord.SelectOption(
                label="Discord Help",
                description="Roles, verification & server issues",
                emoji="💬",
                value="discord_help"
            ),
            discord.SelectOption(
                label="Fortnite Help",
                description="Custom matches, codes & gameplay help",
                emoji="🎮",
                value="fortnite_help"
            ),
        ]
        super().__init__(
            placeholder="Choose a support category...",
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
                "🚨 Griefer Report",
                "Share the player's **Epic Name**, which rule was broken, and **video evidence**.",
                discord.Color.from_rgb(235, 64, 52)
            ),
            "discord_help": (
                "discord-help",
                "💬 Discord Support",
                "Describe your issue with roles, verification, or server settings.",
                discord.Color.from_rgb(52, 152, 219)
            ),
            "fortnite_help": (
                "fortnite-help",
                "🎮 Fortnite Support",
                "Describe your custom match or gameplay question. Staff will reply soon.",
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
                reason=f"Ticket ({title}) opened by {user.name}"
            )
            embed = discord.Embed(
                title=f"{title} • {user.display_name}",
                description=desc,
                color=color
            )
            await ticket_channel.send(content=f"{user.mention}", embed=embed, view=CloseTicketView())
            await interaction.followup.send(f"✅ Ticket opened: {ticket_channel.mention}", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("❌ Bot needs **Manage Channels** permission to create tickets.", ephemeral=True)
        except Exception as e:
            print(f"Error creating ticket: {e}", flush=True)
            await interaction.followup.send("❌ Could not create the ticket.", ephemeral=True)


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
            label=f"Solve: {num1} + {num2} = ?",
            placeholder="Type the answer...",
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
                        "✅ Verified! You now have the **Verified** role.",
                        ephemeral=True
                    )
                except discord.Forbidden:
                    await interaction.response.send_message(
                        "✅ Correct! Check bot role hierarchy to assign **Verified**.",
                        ephemeral=True
                    )
            else:
                await interaction.response.send_message(
                    "✅ Correct! Create a **Verified** role on the server for automatic assignment.",
                    ephemeral=True
                )
        else:
            await interaction.response.send_message(
                "❌ Wrong answer. Click **Verify** and try again.",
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
    rules_channel_link = get_scrim_rules_channel_mention()

    embed = discord.Embed(
        title=f"⚡ {title}",
        description=(
            "Custom lobby is live! Click **✋ Join Match** below to get the code via DM.\n"
            f"📖 Full rules: {rules_channel_link}"
        ),
        color=discord.Color.from_rgb(255, 165, 0)
    )
    embed.add_field(name="Mode", value=f"`{game_mode}`", inline=True)
    embed.add_field(name="Party Limit", value=f"`{party_size}`", inline=True)
    embed.add_field(name="Platforms", value="All Platforms", inline=True)

    if mode_type == "reload":
        embed.add_field(name="🔄 Reload Rules", value=RELOAD_RULES, inline=False)
    else:
        embed.add_field(name="🏆 Battle Royale Rules", value=BR_RULES, inline=False)

    embed.set_footer(
        text=f"Hosted by {interaction.user.display_name} • Expires in 2m",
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


# --- RULES, SUPPORT, VERIFICATION & ADMIN COMMANDS ---
@bot.tree.command(name="scrim_rules", description="Shows scrim rules and a quick link to #scrim_rules.")
async def scrim_rules(interaction: discord.Interaction):
    rules_channel_link = get_scrim_rules_channel_mention()

    embed = discord.Embed(
        title="⚔️ Scrim Rules Overview",
        description=(
            f"Jump straight to the full rules channel: {rules_channel_link}\n"
            "Breaking scrim rules can result in a timeout or ban."
        ),
        color=discord.Color.from_rgb(255, 165, 0)
    )
    embed.add_field(name="🔄 Reload", value=RELOAD_RULES, inline=False)
    embed.add_field(name="🏆 Battle Royale", value=BR_RULES, inline=False)
    embed.set_footer(text=f"Channel link: {rules_channel_link}")
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="ticket_panel", description="Sends the Help & Support Center panel with category selection.")
async def ticket_panel(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🎫 Support Center",
        description=(
            "Pick a category below to open a private ticket:\n"
            "• 🚨 **Report a Griefer** – Report rule-breakers\n"
            "• 💬 **Discord Help** – Roles & verification\n"
            "• 🎮 **Fortnite Help** – Custom matches & gameplay"
        ),
        color=discord.Color.from_rgb(52, 152, 219)
    )
    await interaction.response.send_message(embed=embed, view=TicketView())


@bot.tree.command(name="verify_panel", description="Sends the math verification panel.")
@app_commands.checks.has_permissions(manage_roles=True)
async def verify_panel(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🛡️ Server Verification",
        description="Click **✅ Verify** and solve a quick math question to unlock the server.",
        color=discord.Color.from_rgb(46, 204, 113)
    )
    await interaction.response.send_message(embed=embed, view=VerifyView())


@bot.tree.command(name="rules", description="Displays official server rules.")
async def rules(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📜 Server Rules",
        color=discord.Color.gold()
    )
    embed.add_field(
        name="1. Conduct",
        value="• Be respectful; no hate speech, harassment, or NSFW.\n• Keep chat clean and on-topic.",
        inline=False
    )
    embed.add_field(
        name="2. Chat & Promo",
        value="• No spam or ping abuse.\n• No unauthorized server, YouTube, or Twitch ads.",
        inline=False
    )
    embed.add_field(
        name="3. Custom Matches",
        value="• Follow mode rules and zone timing.\n• No cheating, teaming, or loot stealing.",
        inline=False
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="ping", description="Checks the bot's latency and connection status.")
async def ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    await interaction.response.send_message(f"🏓 **Pong!** `{latency}ms`", ephemeral=True)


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
