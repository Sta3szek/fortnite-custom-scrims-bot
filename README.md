# Fortnite Custom Scrims Bot

A Discord bot built with `discord.py` for managing Fortnite custom matches (Reload & Battle Royale), category-based support tickets, server rules, and math verification.

## Features
- **Custom Match Announcements** (`/solo_reload`, `/duo_reload`, `/trio_reload`, `/squad_reload`, `/solo_br`, `/duo_br`, `/squad_br`) with a `Join Match` button, live player counter, DM code delivery, minimum 4-character code check, optional `ping` autocomplete (`@everyone`, `@here`, or server roles), and mode-specific rules.
- **Scrim Rules Command** (`/scrim_rules`) showing mode rules and a one-click link to `#scrim_rules`.
- **Category Ticket System** (`/ticket_panel`) with a dropdown menu (`Report a Griefer`, `Discord Help`, `Fortnite Help`) and a persistent close button.
- **Math Verification** (`/verify_panel`) using a modal popup that assigns the `Verified` role automatically.
- **Server Rules & Utilities** (`/rules`, `/ping`, `/clear`).

## Installation (From Scratch - Without Python)

### 1. Install Python
1. Download Python 3 from [python.org/downloads](https://www.python.org/downloads/).
2. Run the installer and check **"Add python.exe to PATH"** on the first screen before clicking **Install Now**.
3. Verify the installation in a terminal / PowerShell by running: `python --version` *(On Windows, if `python` is not recognized, try `py --version`.)*

### 2. Get the Project Files
1. Download or clone this repository into a folder on your computer.
2. Open a terminal / PowerShell inside that folder.

### 3. Install Dependencies
Run: `pip install -r requirements.txt` (or `pip install discord.py`)

## Discord & Bot Setup
1. Create a role named **`Verified`** (exact capitalization) and place the bot's role **higher** than `Verified` in the server role list (**Server Settings -> Roles**). Discord does not allow a bot to assign roles placed above or equal to its own highest role.
2. Grant the bot **Manage Channels**, **Manage Roles**, and **Manage Messages** permissions.
3. Open `bot.py` and replace `""` in `bot.run("")` at the bottom with your bot token (or use an environment variable). **Never push your real token to GitHub.**

## Verification & Role Hierarchy
For `/verify_panel` to assign the **`Verified`** role automatically:
- The role must be named **`Verified`**.
- In **Server Settings -> Roles**, drag the bot's role **above** the **`Verified`** role. If `Verified` is placed higher than the bot's role, verification will fail with a hierarchy/permission error.

## Scrim Pings (`ping` Option)
When running any scrim command (for example `/solo_reload code:xxxx ping:@everyone` or `/duo_br code:xxxx`):
- `code` requires at least **4 characters**.
- `ping` is optional and provides autocomplete suggestions for `@everyone`, `@here`, and assignable server roles (roles below the bot's top role). You can also type or paste a role mention/ID.

## Scrim Rules Channel Setup (`/scrim_rules`)
To make the one-click `#scrim_rules` channel link work in `/scrim_rules` and scrim embeds:

1. In Discord, enable **Developer Mode** (*User Settings* -> *Advanced* -> *Developer Mode*).
2. Right-click your **`#scrim_rules`** text channel and select **Copy Channel ID**.
3. Open `bot.py` and replace `0` in `SCRIM_RULES_CHANNEL_ID` with your copied ID:

```python
SCRIM_RULES_CHANNEL_ID = 123456789012345678
## Discord Developer Portal Setup

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Open the **Bot** tab on the left menu and copy your **Bot Token** (keep it secret and never commit it to GitHub).
3. Go to **OAuth2** -> **URL Generator**:
   - Under **Scopes**, select `bot` and `applications.commands`.
   - Under **Bot Permissions**, select:
     - `Manage Channels` (for ticket channels)
     - `Manage Roles` (for assigning the `Verified` role)
     - `Manage Messages` (for `/clear` and message cleanup)
     - `Send Messages`, `Embed Links`, and `Read Message History`
4. Copy the generated URL, open it in your browser, and invite the bot to your Discord server.
5. Paste your token into `bot.py` (or load it from an environment variable).
6. Save `bot.py` and restart the bot.

## Run the Bot

Run: `python bot.py` *(Or `py bot.py` on Windows if needed.)*

## AI Assistance Note

This project was created and refined with AI assistance (Gemini) for code structure, `discord.py` components, and documentation.
