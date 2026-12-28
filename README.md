# Fortnite Custom Scrims Bot

A Discord bot built with `discord.py` for managing Fortnite custom matches (Reload & Battle Royale), category-based support tickets, server rules, and math verification.

## Features
- **Custom Match Announcements** (`/solo_reload`, `/duo_reload`, `/trio_reload`, `/squad_reload`, `/solo_br`, `/duo_br`, `/squad_br`) with a `Join Match` button, live player counter, DM code delivery, and mode-specific rules.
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
1. Create a role named **`Verified`** (exact capitalization) and place the bot's role **above** `Verified` in the server role list.
2. Grant the bot **Manage Channels**, **Manage Roles**, and **Manage Messages** permissions.
3. Open `bot.py` and replace `"YOUR_DISCORD_TOKEN"` at the bottom with your bot token (or use an environment variable). **Never push your real token to GitHub.**

## Run the Bot
Run: `python bot.py` *(Or `py bot.py` on Windows if needed.)*

## AI Assistance Note
This project was created and refined with AI assistance (Gemini) for code structure, `discord.py` components, and documentation.
