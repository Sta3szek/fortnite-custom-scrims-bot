# fortnite-custom-scrims-bot
Discord bot for Fortnite Reload and Battle Royale custom scrims, category tickets, server rules, and math verification.
# Fortnite Custom Scrims Bot

A Discord bot built with `discord.py` for managing Fortnite custom matches (Reload & Battle Royale), category-based support tickets, server rules, and math verification.

## Features
- **Custom Match Announcements** (`/solo_reload`, `/duo_reload`, `/trio_reload`, `/squad_reload`, `/solo_br`, `/duo_br`, `/squad_br`) with a `Join Match` button, live player counter, DM code delivery, and mode-specific rules.
- **Category Ticket System** (`/ticket_panel`) with a dropdown menu (`Report a Griefer`, `Discord Help`, `Fortnite Help`) and a persistent close button.
- **Math Verification** (`/verify_panel`) using a modal popup that assigns the `Verified` role automatically.
- **Server Rules & Utilities** (`/zasady`, `/ping`, `/clear`).

## Installation (From Scratch - Without Python)

### 1. Install Python
1. Download Python 3 from [python.org/downloads](https://www.python.org/downloads/).
2. Run the installer and check **"Add python.exe to PATH"** on the first screen before clicking **Install Now**.
3. Verify the installation in a terminal / PowerShell:
   ```bash
   python --version
