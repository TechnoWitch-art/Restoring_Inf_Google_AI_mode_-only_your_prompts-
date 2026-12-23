# <img src="icon.png" width="105" align="left" alt="AI Mode Recovery Tool"> AI Mode Recovery Tool

**English** | [Русская версия](README.ru.md)

<br clear="left"/>

## ⬇️ Download (Windows, no Python required)

1. Go to the **[Latest Release](https://github.com/Techowitch/Restoring_Inf_Google_AI_mode_-only_your_prompts-/releases/latest)** page *(do not use the green `<> Code` button — that only downloads source files)*.
2. Under **Assets**, click **`AIModeRecovery.exe`** to download it.
3. Put `AIModeRecovery.exe` into its own empty folder (for example, `Desktop\AIModeRecovery`) and double-click to run.
   > **Note:** Since the `.exe` is not digitally signed, Windows SmartScreen may show *"Windows protected your PC"*. Click **More info → Run anyway** (or run `ai_mode_recovery_gui.py` directly from Python if you prefer).

A local desktop utility for recovering missing earlier messages from long **Google Search AI Mode** threads that no longer appear in the chat view, My Activity, or Google Takeout, but are still indexed by the internal thread search.

The interface includes a live **RU / EN** language switcher in the top-right corner.

## ⚠️ Important before you start

- **Do NOT send new messages to the affected thread** — this shifts the visibility window and hides even more older text.
- Do not delete older messages or the thread itself.
- First, manually save everything that is still visible in the chat window.
- **Privacy:** the tool runs 100% locally on your computer. Tokens, cookies, and text are never sent anywhere.

## How it works

Google AI Mode's internal thread search (`SearchThreads`) returns a short snippet (~100 characters) around a matching sequential substring in your user messages. This tool:

- launches a separate, safe Google Chrome profile with remote debugging enabled;
- intercepts search responses directly inside your browser session (no manual token copying or DevTools work needed);
- "crawls" left and right using overlapping edge words to stitch full messages back together from fragments;
- saves everything locally to `recovered.txt` and `state.json`.

## Step-by-step instructions

1. Launch `AIModeRecovery.exe` (or run `python ai_mode_recovery_gui.py`).
2. If needed, switch the interface language using the **RU / EN** buttons in the top-right corner.
3. Click **“1. Launch Chrome”**. A separate browser window will open on the AI Mode page (your main Chrome profile and bookmarks are untouched).
4. Sign in to your Google account in that window, open the left thread-search sidebar, and click inside the search input field.
5. In the **“Thread title”** field, enter the exact title of your thread from the left sidebar (you can also run one manual search in Chrome and click **“Detect threads”**).
6. Type starting names, rare terms, or phrases into **“New search seed”** and press **Enter** — each line is immediately added to `seeds.txt` and the live queue. (You can also click **“Paste list”** or add lines directly to `seeds.txt`.)
7. Click **“2. Start recovery”**. The tool first processes any discovered unrecovered fragments, then works through your seed queue. When the queue is empty, it stays open and waits for new lines (via Enter or appended to `seeds.txt`).
8. If Google shows a CAPTCHA, the tool pauses safely and asks you to complete the check in Chrome, after which you can click **OK**.

## Tips for better results

- Thread search typically returns only **1** (usually the most recent) match per thread, so common single words often hit only the visible end of the chat.
- Use rare words, names, specific terms, word stems, and exact 3–6 word phrases — they "jump past" newer messages.
- If some message edges look cut off (marked with `[✂]`), use **“Repair edges”** or enable **“Repair edges first”**.

## Files created by the program

All outputs are saved next to the script or executable:

- `recovered.txt` — readable output of recovered messages and remaining fragments;
- `state.json` — saved progress for resuming after a restart (also stores the selected UI language);
- `seeds.txt` — all of your search seed lines.

## Running from source & building `.exe`

Requirements: **Python 3.10+**, **Google Chrome**, and **`selenium`**.

```bash
pip install -r requirements.txt
python ai_mode_recovery_gui.py