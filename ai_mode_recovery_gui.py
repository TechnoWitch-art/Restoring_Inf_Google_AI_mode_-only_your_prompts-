import json
import os
import queue
import random
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

APP_NAME = "AI Mode Recovery Tool"
DEBUG_HOST = "127.0.0.1"
DEBUG_PORT = 9222
DEBUG_ADDR = f"{DEBUG_HOST}:{DEBUG_PORT}"
AI_MODE_URL = "https://www.google.com/search?udm=50"

# Локализация интерфейса (RU / EN)
I18N: dict[str, dict[str, str]] = {
    "ru": {
        "lang_label": "Язык:",
        "lang_switched": "[i] Язык интерфейса переключён на русский.",
        "instr_frame": "Краткая инструкция (всё работает локально на вашем ПК)",
        "instr_text": (
            "1) Нажмите «1. Запустить Chrome» — откроется отдельный безопасный профиль на странице Режима ИИ.\n"
            "2) Войдите в аккаунт, раскройте левую панель поиска по веткам и кликните в поле ввода. "
            "⚠ НЕ пишите новые сообщения в пропавшую ветку!\n"
            "3) Впишите точное название ветки (или нажмите «Определить ветки» после любого ручного поиска), "
            "добавьте слова через Enter и запустите сбор."
        ),
        "thread_title_label": "Название ветки:",
        "btn_detect_threads": "Определить ветки",
        "btn_launch_chrome": "1. Запустить Chrome",
        "seed_frame": "Новое зерно поиска (нажмите Enter — строка сразу запишется в seeds.txt и очередь)",
        "btn_add_seed": "Добавить (Enter)",
        "btn_bulk_add": "Вставить список",
        "btn_open_seeds": "Открыть seeds.txt",
        "btn_start": "2. Запустить сбор",
        "btn_repair": "Дочинить края",
        "btn_pause": "Пауза",
        "btn_resume": "Продолжить",
        "btn_stop": "Стоп",
        "chk_repair_on_start": "Сначала дочинить края",
        "btn_save": "Сохранить",
        "btn_open_out": "recovered.txt",
        "btn_open_folder": "Папка",
        "status_prefix": "Статус:",
        "current_prefix": "Сейчас:",
        "status_ready": "Готов к запуску",
        "status_chrome_already": "Chrome уже открыт (порт {port})",
        "status_chrome_launched": "Chrome запущен — войдите в Google",
        "status_connecting": "Подключение к Chrome…",
        "status_working": "Работаю…",
        "status_connect_error": "Ошибка подключения",
        "status_paused": "На паузе",
        "status_stopping": "Остановка…",
        "status_repairing": "Чиню край {idx}/{total}…",
        "status_crawling_loose": "Разбираю обрывок…",
        "status_crawling_queue": "Ищу по очереди…",
        "status_waiting": "Очередь пуста — ожидаю новые строки (Enter или seeds.txt)",
        "status_stopped": "Остановлен (всё сохранено)",
        "counters": (
            "Сообщений: {msgs} (обрез.: {trunc}) | Обрывков: {loose} | "
            "В очереди: {pending} | Сниппетов: {snips}"
        ),
        "tab_log": "Поиск и журнал",
        "tab_msgs": "Собранные сообщения",
        "tab_settings": "Настройки",
        "pane_log": "Живой журнал",
        "pane_queue": "Очередь строк",
        "pane_msg_list": "Список сообщений ([✂] — похожи на обрезанные)",
        "pane_msg_preview": "Текст сообщения",
        "set_chrome_path": "Путь к Chrome:",
        "btn_browse": "Выбрать...",
        "set_target_chars": "Целевая длина крайнего запроса (симв., каскад → 22 → 18):",
        "set_min_overlap": "Мин. общих символов для склейки:",
        "set_max_steps": "Макс. шагов влево/вправо на сообщение:",
        "set_delay": "Пауза между запросами (мин / макс сек):",
        "set_wait_resp": "Таймаут ожидания ответа SearchThreads (сек):",
        "btn_reset_state": "Сбросить прогресс (state.json) — начать заново",
        "ctx_cut": "Вырезать",
        "ctx_copy": "Копировать",
        "ctx_paste": "Вставить",
        "ctx_select_all": "Выделить всё",
        "tag_loose": "[обрывок]",
        "msg_item": "{mark}#{idx} ({length} симв.): {preview}…",
        "dlg_search_not_found_title": "Поле поиска не найдено",
        "dlg_search_not_found_msg": (
            "В окне Chrome откройте левую панель поиска по веткам,\n"
            "кликните внутрь поля ввода и нажмите OK."
        ),
        "dlg_captcha_title": "Требуется проверка в Chrome",
        "dlg_captcha_msg": (
            "3 запроса подряд не получили ответа.\n"
            "Возможно, Google показал капчу или закрылась панель поиска.\n"
            "Проверьте окно Chrome, кликните в поле поиска и нажмите OK."
        ),
        "dlg_open_err_title": "Ошибка открытия",
        "dlg_pick_chrome_title": "Выберите chrome.exe",
        "dlg_pick_chrome_all": "Все файлы",
        "dlg_chrome_not_found_title": "Chrome не найден",
        "dlg_chrome_not_found_msg": "Выберите путь к chrome.exe во вкладке «Настройки».",
        "dlg_chrome_launch_err_title": "Не удалось запустить Chrome",
        "dlg_chrome_not_running_title": "Chrome не запущен",
        "dlg_chrome_not_running_msg": "Сначала нажмите «1. Запустить Chrome».",
        "dlg_chrome_need_start_msg": (
            "Сначала нажмите «1. Запустить Chrome», войдите в Google и откройте поиск по веткам."
        ),
        "dlg_connect_err_title": "Ошибка подключения",
        "dlg_empty_threads_title": "Пока пусто",
        "dlg_empty_threads_msg": (
            "В открытом окне Chrome введите любое слово в поиск по веткам,\n"
            "дождитесь результатов и нажмите «Определить ветки» снова.\n"
            "(Либо просто скопируйте название ветки вручную.)"
        ),
        "dlg_select_thread_title": "Выберите ветку",
        "btn_select": "Выбрать",
        "dlg_bulk_title": "Вставить список зёрен (1 строка = 1 фраза)",
        "btn_bulk_submit": "Добавить все строки в seeds.txt и очередь",
        "dlg_stop_first_title": "Остановите сбор",
        "dlg_stop_first_msg": "Сначала нажмите «Стоп».",
        "dlg_reset_title": "Сбросить прогресс?",
        "dlg_reset_msg": (
            "Очистить state.json и начать сбор с нуля?\n"
            "(seeds.txt не удалится; recovered.txt лучше сохранить отдельно)"
        ),
        "dlg_no_title_title": "Нет названия ветки",
        "dlg_no_title_msg": "Укажите точное название ветки из левой панели поиска Chrome.",
        "log_retry_clear": "[!] Поле содержало «{actual}» вместо «{query}», очищаю повторно...",
        "log_no_response": "[!] Нет ответа SearchThreads на этот запрос.",
        "log_seeds_write_err": "[!] Не удалось записать в seeds.txt: {err}",
        "log_seeds_loaded": "[seeds.txt] Подхвачено новых строк: {count}",
        "log_seeds_more": "   ... и ещё {count}",
        "log_seeds_none": "[seeds.txt] Новых строк не найдено.",
        "log_chrome_already": "[Chrome] Безопасный Chrome уже запущен на порту {port}.",
        "log_chrome_launched": "[Chrome] Запущен безопасный профиль: {path}",
        "log_chrome_hint": "Войдите в Google, раскройте поиск по веткам и кликните в поле ввода.",
        "log_seed_added": "[+] Добавлено зерно: {line}",
        "log_seed_exists": "[=] Строка уже была в очереди или проверена: {line}",
        "log_bulk_added": "[+] Добавлено строк: {count}",
        "log_saved": "[✓] Сохранено в {out_file} и {state_file}",
        "log_reset": "[i] Прогресс сброшен.",
        "log_resume": "[>] Продолжение.",
        "log_pause": "[||] Пауза.",
        "log_stop_requested": "[■] Запрошена остановка, сохраняю прогресс…",
        "log_searching": "→ Ищу ({length} симв.): {query}",
        "log_step": "   [{side} #{step}] {length} симв. | {preview}",
        "log_boundary": "   Граница ({side}) достигнута.",
        "log_no_truncated": "Подозрительно обрезанных краёв не найдено.",
        "log_repair_found": (
            "\nНайдено сообщений с подозрительными краями: {count}. "
            "Дотягиваю (~{target} симв.)…\n"
        ),
        "log_repair_head": "=== [ПОЧИНКА КРАЯ {idx}/{total} | {length} симв.] ===",
        "log_repair_start": '   Начало: "{preview}…"',
        "log_repair_end": '   Конец:  "…{preview}"',
        "log_repair_done": "✔ Дотянуто! +{delta} симв. (стало {length})\n",
        "log_repair_nothing": "   (дальше краёв сервер больше ничего не отдал)\n",
        "log_not_found_target": "   (в целевой ветке ничего не нашлось)",
        "log_already_covered": "   (уже полностью есть в собранных сообщениях)",
        "log_crawl_start": "   Старт ({length} симв.): {preview}…",
        "log_crawl_saved": "✔ Сохранено сообщение ({length} симв.).",
        "log_connected": "[✓] Подключено к Chrome.",
        "log_connect_err": "[Ошибка подключения к Chrome] {err}",
        "log_repair_finished": "\n=== Починка краёв завершена ===",
        "log_loose_header": "\n=== [ОБРЫВОК] «{seed}» ===",
        "log_queue_header": "\n=== [ИЗ ОЧЕРЕДИ] «{word}» ===",
        "log_queues_empty": (
            "\n=== Очереди пусты. Добавьте строку в поле выше (Enter) или в seeds.txt ==="
        ),
        "log_worker_err": "[Ошибка в потоке сбора] {err}",
        "out_messages_hdr": "=== СОБРАННЫЕ СООБЩЕНИЯ ({count}) ===\n",
        "out_msg_hdr": "----- СООБЩЕНИЕ {idx} ({length} симв.) -----\n{msg}\n",
        "out_loose_hdr": "\n=== ОСТАВШИЕСЯ ОБРЫВКИ ({count}) ===\n",
        "out_snips_hdr": "\n\n=== ВСЕ УНИКАЛЬНЫЕ СНИППЕТЫ ({count}) ===\n",
        "seeds_file_header": (
            "# По одному слову, корню или целой фразе на строку (запятые сохраняются).\n"
            "# Новые строки можно добавлять прямо из окна программы (Enter) или в этот файл.\n"
        ),
        "side_left": "влево",
        "side_right": "вправо",
    },
    "en": {
        "lang_label": "Language:",
        "lang_switched": "[i] Interface language switched to English.",
        "instr_frame": "Quick guide (everything runs locally on your PC)",
        "instr_text": (
            "1) Click “1. Launch Chrome” — a separate safe profile will open on the AI Mode page.\n"
            "2) Sign in to Google, open the left thread-search sidebar, and click inside the search input. "
            "⚠ Do NOT send new messages to the affected thread!\n"
            "3) Enter the exact thread title (or click “Detect threads” after any manual search), "
            "add seed phrases via Enter, and start recovery."
        ),
        "thread_title_label": "Thread title:",
        "btn_detect_threads": "Detect threads",
        "btn_launch_chrome": "1. Launch Chrome",
        "seed_frame": "New search seed (press Enter — the line is immediately added to seeds.txt and the queue)",
        "btn_add_seed": "Add (Enter)",
        "btn_bulk_add": "Paste list",
        "btn_open_seeds": "Open seeds.txt",
        "btn_start": "2. Start recovery",
        "btn_repair": "Repair edges",
        "btn_pause": "Pause",
        "btn_resume": "Resume",
        "btn_stop": "Stop",
        "chk_repair_on_start": "Repair edges first",
        "btn_save": "Save",
        "btn_open_out": "recovered.txt",
        "btn_open_folder": "Folder",
        "status_prefix": "Status:",
        "current_prefix": "Current:",
        "status_ready": "Ready to start",
        "status_chrome_already": "Chrome is already open (port {port})",
        "status_chrome_launched": "Chrome launched — sign in to Google",
        "status_connecting": "Connecting to Chrome…",
        "status_working": "Working…",
        "status_connect_error": "Connection error",
        "status_paused": "Paused",
        "status_stopping": "Stopping…",
        "status_repairing": "Repairing edge {idx}/{total}…",
        "status_crawling_loose": "Processing fragment…",
        "status_crawling_queue": "Searching from queue…",
        "status_waiting": "Queue is empty — waiting for new lines (Enter or seeds.txt)",
        "status_stopped": "Stopped (everything saved)",
        "counters": (
            "Messages: {msgs} (trunc.: {trunc}) | Fragments: {loose} | "
            "Queued: {pending} | Snippets: {snips}"
        ),
        "tab_log": "Search & Log",
        "tab_msgs": "Recovered Messages",
        "tab_settings": "Settings",
        "pane_log": "Live Log",
        "pane_queue": "Search Queue",
        "pane_msg_list": "Messages ([✂] — may be truncated)",
        "pane_msg_preview": "Message text",
        "set_chrome_path": "Chrome path:",
        "btn_browse": "Browse...",
        "set_target_chars": "Target edge query length (chars, cascade → 22 → 18):",
        "set_min_overlap": "Min overlap characters for merge:",
        "set_max_steps": "Max left/right steps per message:",
        "set_delay": "Delay between queries (min / max sec):",
        "set_wait_resp": "SearchThreads response timeout (sec):",
        "btn_reset_state": "Reset progress (state.json) — start over",
        "ctx_cut": "Cut",
        "ctx_copy": "Copy",
        "ctx_paste": "Paste",
        "ctx_select_all": "Select all",
        "tag_loose": "[fragment]",
        "msg_item": "{mark}#{idx} ({length} chars): {preview}…",
        "dlg_search_not_found_title": "Search box not found",
        "dlg_search_not_found_msg": (
            "In Chrome, open the left thread-search panel,\n"
            "click inside the input field, and press OK."
        ),
        "dlg_captcha_title": "Check required in Chrome",
        "dlg_captcha_msg": (
            "3 consecutive queries got no response.\n"
            "Google may have shown a CAPTCHA or the search panel was closed.\n"
            "Check the Chrome window, click the search box, and press OK."
        ),
        "dlg_open_err_title": "Open error",
        "dlg_pick_chrome_title": "Select chrome.exe",
        "dlg_pick_chrome_all": "All files",
        "dlg_chrome_not_found_title": "Chrome not found",
        "dlg_chrome_not_found_msg": "Please select the path to chrome.exe in the “Settings” tab.",
        "dlg_chrome_launch_err_title": "Failed to launch Chrome",
        "dlg_chrome_not_running_title": "Chrome is not running",
        "dlg_chrome_not_running_msg": "Please click “1. Launch Chrome” first.",
        "dlg_chrome_need_start_msg": (
            "Click “1. Launch Chrome” first, sign in to Google, and open thread search."
        ),
        "dlg_connect_err_title": "Connection error",
        "dlg_empty_threads_title": "Nothing captured yet",
        "dlg_empty_threads_msg": (
            "In the opened Chrome window, type any word into thread search,\n"
            "wait for results, and click “Detect threads” again.\n"
            "(Or simply copy the thread title manually.)"
        ),
        "dlg_select_thread_title": "Select a thread",
        "btn_select": "Select",
        "dlg_bulk_title": "Paste list of seeds (1 line = 1 phrase)",
        "btn_bulk_submit": "Add all lines to seeds.txt and queue",
        "dlg_stop_first_title": "Stop recovery first",
        "dlg_stop_first_msg": "Please click “Stop” first.",
        "dlg_reset_title": "Reset progress?",
        "dlg_reset_msg": (
            "Clear state.json and start over from scratch?\n"
            "(seeds.txt will be kept; back up recovered.txt first if needed)"
        ),
        "dlg_no_title_title": "Missing thread title",
        "dlg_no_title_msg": "Enter the exact thread title from Chrome's left search sidebar.",
        "log_retry_clear": "[!] Input contained “{actual}” instead of “{query}”, clearing again...",
        "log_no_response": "[!] No SearchThreads response for this query.",
        "log_seeds_write_err": "[!] Failed to write to seeds.txt: {err}",
        "log_seeds_loaded": "[seeds.txt] Loaded new lines: {count}",
        "log_seeds_more": "   ... and {count} more",
        "log_seeds_none": "[seeds.txt] No new lines found.",
        "log_chrome_already": "[Chrome] Safe Chrome instance is already running on port {port}.",
        "log_chrome_launched": "[Chrome] Launched safe profile: {path}",
        "log_chrome_hint": "Sign in to Google, open thread search, and click inside the input field.",
        "log_seed_added": "[+] Seed added: {line}",
        "log_seed_exists": "[=] Line already queued or tested: {line}",
        "log_bulk_added": "[+] Lines added: {count}",
        "log_saved": "[✓] Saved to {out_file} and {state_file}",
        "log_reset": "[i] Progress reset.",
        "log_resume": "[>] Resumed.",
        "log_pause": "[||] Paused.",
        "log_stop_requested": "[■] Stop requested, saving progress…",
        "log_searching": "→ Searching ({length} chars): {query}",
        "log_step": "   [{side} #{step}] {length} chars | {preview}",
        "log_boundary": "   Boundary ({side}) reached.",
        "log_no_truncated": "No suspiciously truncated edges found.",
        "log_repair_found": (
            "\nFound messages with suspicious edges: {count}. "
            "Extending (~{target} chars)…\n"
        ),
        "log_repair_head": "=== [EDGE REPAIR {idx}/{total} | {length} chars] ===",
        "log_repair_start": '   Start: "{preview}…"',
        "log_repair_end": '   End:   "…{preview}"',
        "log_repair_done": "✔ Extended! +{delta} chars (now {length})\n",
        "log_repair_nothing": "   (server returned nothing further beyond the edges)\n",
        "log_not_found_target": "   (nothing found in the target thread)",
        "log_already_covered": "   (already fully covered in recovered messages)",
        "log_crawl_start": "   Start ({length} chars): {preview}…",
        "log_crawl_saved": "✔ Message saved ({length} chars).",
        "log_connected": "[✓] Connected to Chrome.",
        "log_connect_err": "[Chrome connection error] {err}",
        "log_repair_finished": "\n=== Edge repair completed ===",
        "log_loose_header": "\n=== [FRAGMENT] “{seed}” ===",
        "log_queue_header": "\n=== [FROM QUEUE] “{word}” ===",
        "log_queues_empty": (
            "\n=== Queues are empty. Add a line above (Enter) or in seeds.txt ==="
        ),
        "log_worker_err": "[Worker thread error] {err}",
        "out_messages_hdr": "=== RECOVERED MESSAGES ({count}) ===\n",
        "out_msg_hdr": "----- MESSAGE {idx} ({length} chars) -----\n{msg}\n",
        "out_loose_hdr": "\n=== REMAINING FRAGMENTS ({count}) ===\n",
        "out_snips_hdr": "\n\n=== ALL UNIQUE SNIPPETS ({count}) ===\n",
        "seeds_file_header": (
            "# One word, stem, or full phrase per line (commas are preserved).\n"
            "# You can add new lines directly in the app window (Enter) or in this file.\n"
        ),
        "side_left": "left",
        "side_right": "right",
    },
}


def get_base_dir() -> Path:
    """Рядом с .exe (если собрано PyInstaller) или рядом со скриптом."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent

def get_resource_path(filename: str) -> Path:
    """Путь к вшитым ресурсам внутри .exe (PyInstaller) или рядом со скриптом."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / filename
    return Path(__file__).resolve().parent / filename

def get_chrome_profile_dir() -> Path:
    # Отдельный профиль обязателен для --remote-debugging-port в Chrome 136+
    return Path.home() / "AIModeRecovery_ChromeProfile"


BASE_DIR = get_base_dir()
STATE_FILE = BASE_DIR / "state.json"
OUT_FILE = BASE_DIR / "recovered.txt"
SEEDS_FILE = BASE_DIR / "seeds.txt"

HOOK_JS = r"""
if (!window.__st_hooked) {
  window.__st_hooked = true;
  window.__st_inbox = [];

  const origFetch = window.fetch;
  window.fetch = async function(...args) {
    const res = await origFetch.apply(this, args);
    try {
      const url = typeof args[0] === 'string' ? args[0] : (args[0] && args[0].url) || '';
      if (url.includes('SearchThreads')) {
        const txt = await res.clone().text();
        window.__st_inbox.push({ url, text: txt, ts: Date.now() });
      }
    } catch (e) {}
    return res;
  };

  const origOpen = XMLHttpRequest.prototype.open;
  const origSend = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open = function(method, url, ...rest) {
    this.__st_url = String(url || '');
    return origOpen.call(this, method, url, ...rest);
  };
  XMLHttpRequest.prototype.send = function(...args) {
    this.addEventListener('load', function() {
      try {
        if (this.__st_url && this.__st_url.includes('SearchThreads')) {
          window.__st_inbox.push({ url: this.__st_url, text: this.responseText, ts: Date.now() });
        }
      } catch (e) {}
    });
    return origSend.apply(this, args);
  };
}
"""

CLEAR_JS = r"""
const el = arguments[0];
const proto = el.tagName === 'TEXTAREA'
  ? window.HTMLTextAreaElement.prototype
  : window.HTMLInputElement.prototype;
const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
if (setter) setter.call(el, '');
else el.value = '';
el.dispatchEvent(new Event('input', { bubbles: true }));
el.dispatchEvent(new Event('change', { bubbles: true }));
"""

ANY_THREAD_RE = re.compile(r'\["((?:\\.|[^"\\])+)",\s*\d+\],\s*\["((?:\\.|[^"\\])*)"')


def norm(text: str) -> str:
    text = text.replace("\u00a0", " ")
    text = re.sub(r"^…+\s*", "", text)
    text = re.sub(r"\s*…+$", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def strip_edge_punct(text: str) -> str:
    return re.sub(r'^[«"\'(\[—–.,;:\s-]+|[.,;:!?»"\')\]—–\s-]+$', "", text).strip()


def extract_all_titles(raw_text: str) -> list[str]:
    titles = []
    for m in ANY_THREAD_RE.finditer(raw_text):
        try:
            t = json.loads(f'"{m.group(1)}"').strip()
            if t and t not in titles:
                titles.append(t)
        except Exception:
            pass
    return titles


def extract_snippets(raw_text: str, thread_title: str) -> list[str]:
    if not thread_title:
        return []
    pat = re.compile(
        r'\["' + re.escape(thread_title) + r'",\s*\d+\],\s*\["((?:\\.|[^"\\])*)"'
    )
    found = []
    for m in pat.finditer(raw_text):
        try:
            s = norm(json.loads(f'"{m.group(1)}"'))
            if s and s not in found:
                found.append(s)
        except Exception:
            pass
    return found


def merge_two(buf: str, cand: str, min_overlap: int, prefer: str = "both") -> str | None:
    if cand in buf:
        return buf
    if buf in cand:
        return cand
    max_k = min(len(buf), len(cand))
    if prefer in ("right", "both"):
        for k in range(max_k, min_overlap - 1, -1):
            if buf.endswith(cand[:k]):
                return buf + cand[k:]
    if prefer in ("left", "both"):
        for k in range(max_k, min_overlap - 1, -1):
            if buf.startswith(cand[len(cand) - k:]):
                return cand[:len(cand) - k] + buf
    return None


def edge_query_by_chars(text: str, side: str, target_chars: int = 30, skip_edge_word: bool = False) -> str:
    """Берёт последовательность целых слов длиной до target_chars (при skip_edge_word отбрасывает обрубленное крайнее слово)."""
    words = text.split()
    if skip_edge_word and len(words) > 2:
        words = words[1:] if side == "left" else words[:-1]
    if not words:
        return ""

    picked = []
    total = 0
    seq = words if side == "left" else list(reversed(words))
    for w in seq:
        add_len = len(w) + (1 if picked else 0)
        if picked and total + add_len > target_chars:
            break
        picked.append(w)
        total += add_len

    if side == "right":
        picked.reverse()
    return strip_edge_punct(" ".join(picked))


def edge_query_candidates(text: str, side: str, target_chars: int = 30) -> list[str]:
    """4 варианта запроса по краю: target → target (без крайнего обрубка) → 22 (без обрубка) → 18."""
    specs = [
        (target_chars, False),
        (target_chars, True),
        (min(target_chars, 22), True),
        (min(target_chars, 18), False),
    ]
    out = []
    for chars, skip in specs:
        q = edge_query_by_chars(text, side, target_chars=chars, skip_edge_word=skip)
        if q and q not in out:
            out.append(q)
    return out


def mid_seed(snippet: str, target_chars: int = 30) -> str:
    words = [strip_edge_punct(w) for w in snippet.split()]
    words = [w for w in words if w]
    if len(words) <= 6:
        return " ".join(words)
    mid = len(words) // 2
    picked = []
    total = 0
    for w in words[max(0, mid - 3): mid + 4]:
        add_len = len(w) + (1 if picked else 0)
        if picked and total + add_len > target_chars:
            break
        picked.append(w)
        total += add_len
    return " ".join(picked)


def looks_truncated(msg: str) -> bool:
    if not msg:
        return False
    left_bad = not bool(re.match(r'^[А-ЯЁA-Z0-9«"\'(—–-]', msg))
    right_bad = bool(re.search(r'[,:;\-—–]$', msg)) or not bool(re.search(r'[.!?»"\')]$', msg))
    return left_bad or right_bad


def parse_file_lines(raw: str) -> list[str]:
    out = []
    for line in raw.splitlines():
        clean = line.strip()
        if clean and not clean.startswith("#") and clean not in out:
            out.append(clean)
    return out


def is_port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def find_chrome_executable() -> str | None:
    candidates = []
    if sys.platform == "win32":
        for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if base:
                candidates.append(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe")
        for c in candidates:
            if c.exists():
                return str(c)
    elif sys.platform == "darwin":
        mac_path = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        if mac_path.exists():
            return str(mac_path)
    for name in ("chrome", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def make_context_menu(widget: tk.Widget, tr_fn):
    menu = tk.Menu(widget, tearoff=0)

    def show(e):
        # Пересобираем пункты при открытии, чтобы подписи сразу учитывали выбранный язык
        menu.delete(0, "end")
        menu.add_command(label=tr_fn("ctx_cut"), command=lambda: widget.event_generate("<<Cut>>"))
        menu.add_command(label=tr_fn("ctx_copy"), command=lambda: widget.event_generate("<<Copy>>"))
        menu.add_command(label=tr_fn("ctx_paste"), command=lambda: widget.event_generate("<<Paste>>"))
        menu.add_separator()
        menu.add_command(
            label=tr_fn("ctx_select_all"),
            command=lambda: widget.select_range(0, tk.END)
            if isinstance(widget, ttk.Entry)
            else widget.tag_add("sel", "1.0", "end"),
        )
        widget.focus_set()
        menu.tk_popup(e.x_root, e.y_root)

    widget.bind("<Button-3>", show)


class BrowserSearcher:
    def __init__(self, debug_addr: str, log_fn, ask_continue_fn, stop_event: threading.Event, tr_fn):
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options

        self.log = log_fn
        self.ask_continue = ask_continue_fn
        self.stop_event = stop_event
        self.tr = tr_fn
        self.search_el = None
        self.consecutive_timeouts = 0

        opts = Options()
        opts.add_experimental_option("debuggerAddress", debug_addr)
        self.driver = webdriver.Chrome(options=opts)
        self.driver.execute_script(HOOK_JS)
        self.ensure_search_box()

    def ensure_search_box(self):
        try:
            candidates = self.driver.find_elements("css selector", "input")
            for el in candidates:
                try:
                    t = (el.get_attribute("type") or "text").lower()
                    if t not in ("text", "search", ""):
                        continue
                    if not el.is_displayed():
                        continue
                    rect = el.rect
                    if rect["width"] > 100 and rect["x"] < 520:
                        self.search_el = el
                        return
                except Exception:
                    continue
        except Exception:
            pass

        self.ask_continue(
            self.tr("dlg_search_not_found_title"),
            self.tr("dlg_search_not_found_msg"),
        )
        if not self.stop_event.is_set():
            try:
                self.search_el = self.driver.switch_to.active_element
            except Exception:
                self.search_el = None

    def _force_clear_box(self):
        from selenium.webdriver.common.keys import Keys

        el = self.search_el
        el.click()
        try:
            el.clear()
        except Exception:
            pass
        val = el.get_attribute("value") or ""
        if val:
            self.driver.execute_script(CLEAR_JS, el)
        val = el.get_attribute("value") or ""
        if val:
            el.send_keys(Keys.END)
            el.send_keys(Keys.BACKSPACE * (len(val) + 5))

    def search(self, query: str, thread_title: str, delay_min: float, delay_max: float, wait_sec: float = 5.5) -> list[str]:
        from selenium.common.exceptions import StaleElementReferenceException

        self.driver.execute_script(HOOK_JS)

        for attempt in range(2):
            try:
                if self.search_el is None:
                    self.ensure_search_box()
                if self.search_el is None:
                    return []
                self._force_clear_box()
                time.sleep(0.2)
                self.driver.execute_script("window.__st_inbox = [];")
                self.search_el.send_keys(query)
                time.sleep(0.1)

                actual = (self.search_el.get_attribute("value") or "").strip()
                if actual != query.strip():
                    self.log(self.tr("log_retry_clear", actual=actual, query=query))
                    self._force_clear_box()
                    time.sleep(0.2)
                    self.driver.execute_script("window.__st_inbox = [];")
                    self.search_el.send_keys(query)
                break
            except StaleElementReferenceException:
                self.search_el = None
                if attempt == 1:
                    raise

        deadline = time.time() + wait_sec
        got = None
        while time.time() < deadline and not self.stop_event.is_set():
            time.sleep(0.25)
            inbox = self.driver.execute_script("return window.__st_inbox || [];")
            if inbox:
                time.sleep(0.35)
                inbox = self.driver.execute_script("return window.__st_inbox || [];")
                got = inbox[-1]["text"]
                break

        pause_left = random.uniform(delay_min, max(delay_min, delay_max))
        end_p = time.time() + pause_left
        while time.time() < end_p and not self.stop_event.is_set():
            time.sleep(0.15)

        if got is None:
            self.consecutive_timeouts += 1
            self.log(self.tr("log_no_response"))
            if self.consecutive_timeouts >= 3 and not self.stop_event.is_set():
                self.ask_continue(
                    self.tr("dlg_captcha_title"),
                    self.tr("dlg_captcha_msg"),
                )
                self.consecutive_timeouts = 0
                if not self.stop_event.is_set():
                    self.ensure_search_box()
            return []

        self.consecutive_timeouts = 0
        return extract_snippets(got, thread_title)


class RecoveryApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1040x740")
        self.root.minsize(860, 620)

        self.ui_queue: queue.Queue = queue.Queue()
        self.state_lock = threading.Lock()
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.worker_thread: threading.Thread | None = None

        self.state = self._load_state()
        initial_lang = self.state.get("language", "ru")
        if initial_lang not in I18N:
            initial_lang = "ru"

        # Обычное строковое поле безопасно для чтения из рабочего потока
        self.current_lang: str = initial_lang
        self.lang_var = tk.StringVar(value=initial_lang)

        self.chrome_path_var = tk.StringVar(value=find_chrome_executable() or "")
        self.title_var = tk.StringVar()
        self.seed_var = tk.StringVar()
        self.repair_on_start_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar()
        self.current_query_var = tk.StringVar(value="—")
        self.counters_var = tk.StringVar()
        self._status_state: tuple[str, dict] = ("status_ready", {})

        # Настройки по умолчанию
        self.target_chars_var = tk.IntVar(value=30)
        self.min_overlap_var = tk.IntVar(value=8)
        self.max_steps_var = tk.IntVar(value=80)
        self.delay_min_var = tk.DoubleVar(value=1.6)
        self.delay_max_var = tk.DoubleVar(value=2.6)
        self.wait_resp_var = tk.DoubleVar(value=5.5)

        # Потокобезопасный кэш параметров для рабочего потока
        self._cfg: dict = {}
        self._sync_cfg_cache()
        for var in (
            self.title_var,
            self.target_chars_var,
            self.min_overlap_var,
            self.max_steps_var,
            self.delay_min_var,
            self.delay_max_var,
            self.wait_resp_var,
        ):
            var.trace_add("write", lambda *_args: self._sync_cfg_cache())

        if self.state.get("thread_title"):
            self.title_var.set(self.state["thread_title"])

        self._ensure_seeds_file()
        self._build_ui()
        self._apply_language()
        self._sync_seeds_from_file(quiet=True)
        self._refresh_views()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(150, self._poll_ui_queue)

    def tr(self, key: str, **kwargs) -> str:
        lang_dict = I18N.get(self.current_lang, I18N["ru"])
        template = lang_dict.get(key, I18N["ru"].get(key, key))
        return template.format(**kwargs) if kwargs else template

    def _sync_cfg_cache(self):
        def _safe_int(var: tk.IntVar, default: int) -> int:
            try:
                return int(var.get())
            except (tk.TclError, ValueError):
                return default

        def _safe_float(var: tk.DoubleVar, default: float) -> float:
            try:
                return float(var.get())
            except (tk.TclError, ValueError):
                return default

        self._cfg = {
            "thread_title": self.title_var.get().strip(),
            "target_chars": _safe_int(self.target_chars_var, 30),
            "min_overlap": _safe_int(self.min_overlap_var, 8),
            "max_steps": _safe_int(self.max_steps_var, 80),
            "delay_min": _safe_float(self.delay_min_var, 1.6),
            "delay_max": _safe_float(self.delay_max_var, 2.6),
            "wait_resp": _safe_float(self.wait_resp_var, 5.5),
        }

    def _set_status(self, key: str, **kwargs):
        self._status_state = (key, kwargs)
        self.status_var.set(self.tr(key, **kwargs))

    def _default_state(self) -> dict:
        lang = getattr(self, "current_lang", "ru")
        return {
            "language": lang,
            "thread_title": "",
            "messages": [],
            "loose_queue": [],
            "pending_seeds": [],
            "tried_queries": [],
            "tried_loose": [],
            "all_snippets": [],
            "seen_file_seeds": [],
        }

    def _load_state(self) -> dict:
        if STATE_FILE.exists():
            try:
                data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
                st = self._default_state()
                st.update({k: data.get(k, v) for k, v in st.items()})
                return st
            except Exception:
                pass
        return self._default_state()

    def _ensure_seeds_file(self):
        if not SEEDS_FILE.exists():
            SEEDS_FILE.write_text(self.tr("seeds_file_header"), encoding="utf-8")

    def _is_covered_unlocked(self, frag: str) -> bool:
        f = norm(frag).lower()
        return bool(f) and any(f in m.lower() for m in self.state["messages"])

    def _save_all(self):
        with self.state_lock:
            self.state["language"] = self.current_lang
            self.state["thread_title"] = self.title_var.get().strip()
            STATE_FILE.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")
            loose_left = [s for s in self.state["loose_queue"] if not self._is_covered_unlocked(s)]
            parts = [self.tr("out_messages_hdr", count=len(self.state["messages"]))]
            for idx, msg in enumerate(self.state["messages"], 1):
                parts.append(self.tr("out_msg_hdr", idx=idx, length=len(msg), msg=msg))
            parts.append(self.tr("out_loose_hdr", count=len(loose_left)))
            parts.append("\n---\n".join(loose_left))
            parts.append(self.tr("out_snips_hdr", count=len(self.state["all_snippets"])))
            parts.append("\n---\n".join(self.state["all_snippets"]))
            OUT_FILE.write_text("\n".join(parts), encoding="utf-8")

    def _append_seed_to_file(self, line: str):
        try:
            with SEEDS_FILE.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError as e:
            self.log(self.tr("log_seeds_write_err", err=e))

    def _sync_seeds_from_file(self, quiet: bool = True) -> int:
        if not SEEDS_FILE.exists():
            return 0
        try:
            raw = SEEDS_FILE.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return 0

        lines = parse_file_lines(raw)
        added_items = []
        with self.state_lock:
            for line in lines:
                if line in self.state["seen_file_seeds"]:
                    continue
                self.state["seen_file_seeds"].append(line)
                if line not in self.state["pending_seeds"] and line not in self.state["tried_queries"]:
                    self.state["pending_seeds"].append(line)
                    added_items.append(line)

        if added_items:
            self._save_all()
            self.log(self.tr("log_seeds_loaded", count=len(added_items)))
            for it in added_items[:10]:
                self.log(f"   + {it}")
            if len(added_items) > 10:
                self.log(self.tr("log_seeds_more", count=len(added_items) - 10))
            self.ui_queue.put(("refresh", None))
        elif not quiet:
            self.log(self.tr("log_seeds_none"))
        return len(added_items)

    def _build_ui(self):
        pad = {"padx": 8, "pady": 4}

        # Верхняя панель с названием и переключателем языка RU / EN
        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=8, pady=(6, 2))
        ttk.Label(header, text=APP_NAME, font=("Segoe UI", 11, "bold")).pack(side="left")

        lang_box = ttk.Frame(header)
        lang_box.pack(side="right")
        self.lbl_lang = ttk.Label(lang_box)
        self.lbl_lang.pack(side="left", padx=(0, 6))
        ttk.Radiobutton(
            lang_box,
            text="RU",
            value="ru",
            variable=self.lang_var,
            style="Toolbutton",
            width=4,
            command=self.on_language_change,
        ).pack(side="left", padx=1)
        ttk.Radiobutton(
            lang_box,
            text="EN",
            value="en",
            variable=self.lang_var,
            style="Toolbutton",
            width=4,
            command=self.on_language_change,
        ).pack(side="left", padx=1)

        self.warn_frame = ttk.LabelFrame(self.root)
        self.warn_frame.pack(fill="x", **pad)
        self.lbl_instr = ttk.Label(self.warn_frame, justify="left", wraplength=980)
        self.lbl_instr.pack(anchor="w", padx=8, pady=5)

        top = ttk.Frame(self.root)
        top.pack(fill="x", **pad)

        self.lbl_thread_title = ttk.Label(top)
        self.lbl_thread_title.grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.title_entry = ttk.Entry(top, textvariable=self.title_var)
        self.title_entry.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        make_context_menu(self.title_entry, self.tr)

        self.btn_detect = ttk.Button(top, command=self.detect_threads)
        self.btn_detect.grid(row=0, column=2, padx=3)
        self.btn_launch = ttk.Button(top, command=self.launch_chrome)
        self.btn_launch.grid(row=0, column=3, padx=3)
        top.columnconfigure(1, weight=1)

        self.seed_frame = ttk.LabelFrame(self.root)
        self.seed_frame.pack(fill="x", **pad)

        self.seed_entry = ttk.Entry(self.seed_frame, textvariable=self.seed_var)
        self.seed_entry.pack(side="left", fill="x", expand=True, padx=(8, 6), pady=6)
        self.seed_entry.bind("<Return>", self.on_add_seed_enter)
        make_context_menu(self.seed_entry, self.tr)

        self.btn_add_seed = ttk.Button(self.seed_frame, command=self.on_add_seed_enter)
        self.btn_add_seed.pack(side="left", padx=3, pady=6)
        self.btn_bulk = ttk.Button(self.seed_frame, command=self.open_bulk_add_dialog)
        self.btn_bulk.pack(side="left", padx=3, pady=6)
        self.btn_open_seeds = ttk.Button(self.seed_frame, command=lambda: self._open_path(SEEDS_FILE))
        self.btn_open_seeds.pack(side="left", padx=(3, 8), pady=6)

        ctrl = ttk.Frame(self.root)
        ctrl.pack(fill="x", **pad)
        self.start_btn = ttk.Button(ctrl, command=lambda: self.start_worker(repair_only=False))
        self.start_btn.pack(side="left", padx=(0, 4))
        self.repair_btn = ttk.Button(ctrl, command=lambda: self.start_worker(repair_only=True))
        self.repair_btn.pack(side="left", padx=4)
        self.pause_btn = ttk.Button(ctrl, command=self.toggle_pause, state="disabled")
        self.pause_btn.pack(side="left", padx=4)
        self.stop_btn = ttk.Button(ctrl, command=self.stop_worker, state="disabled")
        self.stop_btn.pack(side="left", padx=4)
        self.chk_repair = ttk.Checkbutton(ctrl, variable=self.repair_on_start_var)
        self.chk_repair.pack(side="left", padx=10)

        self.btn_save = ttk.Button(ctrl, command=self.manual_save)
        self.btn_save.pack(side="right", padx=3)
        self.btn_open_out = ttk.Button(ctrl, command=lambda: self._open_path(OUT_FILE))
        self.btn_open_out.pack(side="right", padx=3)
        self.btn_open_folder = ttk.Button(ctrl, command=lambda: self._open_path(BASE_DIR))
        self.btn_open_folder.pack(side="right", padx=3)

        status_box = ttk.Frame(self.root)
        status_box.pack(fill="x", padx=8, pady=(2, 4))
        self.lbl_status_prefix = ttk.Label(status_box)
        self.lbl_status_prefix.pack(side="left")
        ttk.Label(status_box, textvariable=self.status_var, foreground="#1a6e37").pack(side="left", padx=(4, 14))
        self.lbl_current_prefix = ttk.Label(status_box)
        self.lbl_current_prefix.pack(side="left")
        ttk.Label(status_box, textvariable=self.current_query_var).pack(side="left", padx=(4, 14))
        ttk.Label(status_box, textvariable=self.counters_var).pack(side="right")

        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=8, pady=(2, 8))

        self.tab_log = ttk.Frame(self.nb)
        self.nb.add(self.tab_log, text="")
        pane = ttk.PanedWindow(self.tab_log, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=4, pady=4)

        self.left_log_frame = ttk.LabelFrame(pane)
        self.log_text = scrolledtext.ScrolledText(self.left_log_frame, state="disabled", wrap="word", font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True, padx=4, pady=4)
        pane.add(self.left_log_frame, weight=3)

        self.right_q_frame = ttk.LabelFrame(pane)
        self.queue_list = tk.Listbox(self.right_q_frame, font=("Segoe UI", 9))
        self.queue_list.pack(fill="both", expand=True, padx=4, pady=4)
        pane.add(self.right_q_frame, weight=1)

        self.tab_msgs = ttk.Frame(self.nb)
        self.nb.add(self.tab_msgs, text="")
        mpane = ttk.PanedWindow(self.tab_msgs, orient="horizontal")
        mpane.pack(fill="both", expand=True, padx=4, pady=4)

        self.mleft_frame = ttk.LabelFrame(mpane)
        self.msg_list = tk.Listbox(self.mleft_frame, font=("Segoe UI", 9))
        self.msg_list.pack(fill="both", expand=True, padx=4, pady=4)
        self.msg_list.bind("<<ListboxSelect>>", self.on_select_message)
        mpane.add(self.mleft_frame, weight=1)

        self.mright_frame = ttk.LabelFrame(mpane)
        self.msg_preview = scrolledtext.ScrolledText(self.mright_frame, wrap="word", font=("Segoe UI", 10))
        self.msg_preview.pack(fill="both", expand=True, padx=4, pady=4)
        make_context_menu(self.msg_preview, self.tr)
        mpane.add(self.mright_frame, weight=3)

        self.tab_set = ttk.Frame(self.nb)
        self.nb.add(self.tab_set, text="")
        sf = ttk.Frame(self.tab_set, padding=14)
        sf.pack(fill="x", anchor="n")

        self.lbl_set_chrome = ttk.Label(sf)
        self.lbl_set_chrome.grid(row=0, column=0, sticky="w", pady=4)
        ce = ttk.Entry(sf, textvariable=self.chrome_path_var, width=60)
        ce.grid(row=0, column=1, sticky="ew", padx=6)
        make_context_menu(ce, self.tr)
        self.btn_browse_chrome = ttk.Button(sf, command=self.pick_chrome_path)
        self.btn_browse_chrome.grid(row=0, column=2)

        self.lbl_set_target = ttk.Label(sf)
        self.lbl_set_target.grid(row=1, column=0, sticky="w", pady=4)
        ttk.Spinbox(sf, from_=18, to=60, textvariable=self.target_chars_var, width=6).grid(row=1, column=1, sticky="w", padx=6)

        self.lbl_set_overlap = ttk.Label(sf)
        self.lbl_set_overlap.grid(row=2, column=0, sticky="w", pady=4)
        ttk.Spinbox(sf, from_=5, to=25, textvariable=self.min_overlap_var, width=6).grid(row=2, column=1, sticky="w", padx=6)

        self.lbl_set_steps = ttk.Label(sf)
        self.lbl_set_steps.grid(row=3, column=0, sticky="w", pady=4)
        ttk.Spinbox(sf, from_=10, to=150, textvariable=self.max_steps_var, width=6).grid(row=3, column=1, sticky="w", padx=6)

        self.lbl_set_delay = ttk.Label(sf)
        self.lbl_set_delay.grid(row=4, column=0, sticky="w", pady=4)
        df = ttk.Frame(sf)
        df.grid(row=4, column=1, sticky="w", padx=6)
        ttk.Spinbox(df, from_=0.8, to=10.0, increment=0.2, textvariable=self.delay_min_var, width=6).pack(side="left")
        ttk.Label(df, text=" — ").pack(side="left")
        ttk.Spinbox(df, from_=1.0, to=15.0, increment=0.2, textvariable=self.delay_max_var, width=6).pack(side="left")

        self.lbl_set_wait = ttk.Label(sf)
        self.lbl_set_wait.grid(row=5, column=0, sticky="w", pady=4)
        ttk.Spinbox(sf, from_=2.0, to=15.0, increment=0.5, textvariable=self.wait_resp_var, width=6).grid(row=5, column=1, sticky="w", padx=6)

        ttk.Separator(sf).grid(row=6, column=0, columnspan=3, sticky="ew", pady=14)
        self.btn_reset = ttk.Button(sf, command=self.reset_state)
        self.btn_reset.grid(row=7, column=0, columnspan=2, sticky="w")
        sf.columnconfigure(1, weight=1)

    def _apply_language(self):
        self.root.title(APP_NAME)
        self.lbl_lang.configure(text=self.tr("lang_label"))

        self.warn_frame.configure(text=self.tr("instr_frame"))
        self.lbl_instr.configure(text=self.tr("instr_text"))

        self.lbl_thread_title.configure(text=self.tr("thread_title_label"))
        self.btn_detect.configure(text=self.tr("btn_detect_threads"))
        self.btn_launch.configure(text=self.tr("btn_launch_chrome"))

        self.seed_frame.configure(text=self.tr("seed_frame"))
        self.btn_add_seed.configure(text=self.tr("btn_add_seed"))
        self.btn_bulk.configure(text=self.tr("btn_bulk_add"))
        self.btn_open_seeds.configure(text=self.tr("btn_open_seeds"))

        self.start_btn.configure(text=self.tr("btn_start"))
        self.repair_btn.configure(text=self.tr("btn_repair"))
        self.pause_btn.configure(
            text=self.tr("btn_resume") if self.pause_event.is_set() else self.tr("btn_pause")
        )
        self.stop_btn.configure(text=self.tr("btn_stop"))
        self.chk_repair.configure(text=self.tr("chk_repair_on_start"))

        self.btn_save.configure(text=self.tr("btn_save"))
        self.btn_open_out.configure(text=self.tr("btn_open_out"))
        self.btn_open_folder.configure(text=self.tr("btn_open_folder"))

        self.lbl_status_prefix.configure(text=self.tr("status_prefix"))
        self.lbl_current_prefix.configure(text=self.tr("current_prefix"))
        status_key, status_kwargs = self._status_state
        self.status_var.set(self.tr(status_key, **status_kwargs))

        self.nb.tab(self.tab_log, text=self.tr("tab_log"))
        self.nb.tab(self.tab_msgs, text=self.tr("tab_msgs"))
        self.nb.tab(self.tab_set, text=self.tr("tab_settings"))

        self.left_log_frame.configure(text=self.tr("pane_log"))
        self.right_q_frame.configure(text=self.tr("pane_queue"))
        self.mleft_frame.configure(text=self.tr("pane_msg_list"))
        self.mright_frame.configure(text=self.tr("pane_msg_preview"))

        self.lbl_set_chrome.configure(text=self.tr("set_chrome_path"))
        self.btn_browse_chrome.configure(text=self.tr("btn_browse"))
        self.lbl_set_target.configure(text=self.tr("set_target_chars"))
        self.lbl_set_overlap.configure(text=self.tr("set_min_overlap"))
        self.lbl_set_steps.configure(text=self.tr("set_max_steps"))
        self.lbl_set_delay.configure(text=self.tr("set_delay"))
        self.lbl_set_wait.configure(text=self.tr("set_wait_resp"))
        self.btn_reset.configure(text=self.tr("btn_reset_state"))

        self._refresh_views()

    def on_language_change(self):
        new_lang = self.lang_var.get()
        if new_lang not in I18N or new_lang == self.current_lang:
            return
        self.current_lang = new_lang
        self._apply_language()
        self._save_all()
        self.log(self.tr("lang_switched"))

    def _open_path(self, path: Path):
        if not path.exists():
            self._save_all()
        try:
            if sys.platform == "win32":
                os.startfile(str(path))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except Exception as e:
            messagebox.showerror(self.tr("dlg_open_err_title"), str(e))

    def log(self, text: str):
        self.ui_queue.put(("log", text))

    def _poll_ui_queue(self):
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "log":
                    self.log_text.configure(state="normal")
                    self.log_text.insert("end", payload + "\n")
                    self.log_text.see("end")
                    self.log_text.configure(state="disabled")
                elif kind == "status":
                    key, kwargs = payload
                    self._set_status(key, **kwargs)
                elif kind == "query":
                    self.current_query_var.set(payload)
                elif kind == "refresh":
                    self._refresh_views()
                elif kind == "worker_done":
                    self.start_btn.configure(state="normal")
                    self.repair_btn.configure(state="normal")
                    self.pause_btn.configure(state="disabled", text=self.tr("btn_pause"))
                    self.stop_btn.configure(state="disabled")
                    self._refresh_views()
        except queue.Empty:
            pass
        self.root.after(150, self._poll_ui_queue)

    def _refresh_views(self):
        with self.state_lock:
            msgs = list(self.state["messages"])
            loose = [s for s in self.state["loose_queue"] if not self._is_covered_unlocked(s)]
            pending = list(self.state["pending_seeds"])
            snips_n = len(self.state["all_snippets"])

        trunc_count = sum(1 for m in msgs if looks_truncated(m))
        self.counters_var.set(
            self.tr(
                "counters",
                msgs=len(msgs),
                trunc=trunc_count,
                loose=len(loose),
                pending=len(pending),
                snips=snips_n,
            )
        )

        tag_loose = self.tr("tag_loose")
        self.queue_list.delete(0, "end")
        for s in loose[:40]:
            self.queue_list.insert("end", f"{tag_loose} {s[:45]}…")
        for w in pending:
            self.queue_list.insert("end", w)

        cur_sel = self.msg_list.curselection()
        self.msg_list.delete(0, "end")
        for i, m in enumerate(msgs, 1):
            mark = "[✂] " if looks_truncated(m) else ""
            self.msg_list.insert(
                "end",
                self.tr("msg_item", mark=mark, idx=i, length=len(m), preview=m[:36]),
            )
        if cur_sel and cur_sel[0] < len(msgs):
            self.msg_list.selection_set(cur_sel[0])

    def on_select_message(self, _event=None):
        sel = self.msg_list.curselection()
        if not sel:
            return
        idx = sel[0]
        with self.state_lock:
            if idx < len(self.state["messages"]):
                txt = self.state["messages"][idx]
            else:
                return
        self.msg_preview.delete("1.0", "end")
        self.msg_preview.insert("1.0", txt)

    def pick_chrome_path(self):
        p = filedialog.askopenfilename(
            title=self.tr("dlg_pick_chrome_title"),
            filetypes=[("Chrome", "chrome.exe"), (self.tr("dlg_pick_chrome_all"), "*.*")],
        )
        if p:
            self.chrome_path_var.set(p)

    def launch_chrome(self):
        if is_port_open(DEBUG_HOST, DEBUG_PORT):
            self.log(self.tr("log_chrome_already", port=DEBUG_PORT))
            self._set_status("status_chrome_already", port=DEBUG_PORT)
            return

        chrome_path = self.chrome_path_var.get().strip() or find_chrome_executable()
        if not chrome_path or not Path(chrome_path).exists():
            messagebox.showwarning(
                self.tr("dlg_chrome_not_found_title"),
                self.tr("dlg_chrome_not_found_msg"),
            )
            return

        profile_dir = get_chrome_profile_dir()
        profile_dir.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.Popen(
                [
                    chrome_path,
                    f"--remote-debugging-port={DEBUG_PORT}",
                    f"--user-data-dir={profile_dir}",
                    "--no-first-run",
                    "--no-default-browser-check",
                    AI_MODE_URL,
                ],
                close_fds=True,
            )
            self.log(self.tr("log_chrome_launched", path=profile_dir))
            self.log(self.tr("log_chrome_hint"))
            self._set_status("status_chrome_launched")
        except Exception as e:
            messagebox.showerror(self.tr("dlg_chrome_launch_err_title"), str(e))

    def detect_threads(self):
        if not is_port_open(DEBUG_HOST, DEBUG_PORT):
            messagebox.showinfo(
                self.tr("dlg_chrome_not_running_title"),
                self.tr("dlg_chrome_not_running_msg"),
            )
            return
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options

            opts = Options()
            opts.add_experimental_option("debuggerAddress", DEBUG_ADDR)
            driver = webdriver.Chrome(options=opts)
            driver.execute_script(HOOK_JS)
            inbox = driver.execute_script("return window.__st_inbox || [];")
            titles = []
            for item in reversed(inbox):
                for t in extract_all_titles(item.get("text", "")):
                    if t not in titles:
                        titles.append(t)
        except Exception as e:
            messagebox.showerror(self.tr("dlg_connect_err_title"), str(e))
            return

        if not titles:
            messagebox.showinfo(
                self.tr("dlg_empty_threads_title"),
                self.tr("dlg_empty_threads_msg"),
            )
            return

        win = tk.Toplevel(self.root)
        win.title(self.tr("dlg_select_thread_title"))
        win.geometry("460x260")
        lb = tk.Listbox(win, font=("Segoe UI", 10))
        lb.pack(fill="both", expand=True, padx=10, pady=10)
        for t in titles:
            lb.insert("end", t)

        def pick():
            sel = lb.curselection()
            if sel:
                self.title_var.set(titles[sel[0]])
                self._save_all()
            win.destroy()

        ttk.Button(win, text=self.tr("btn_select"), command=pick).pack(pady=(0, 10))

    def on_add_seed_enter(self, _event=None):
        line = self.seed_var.get().strip()
        if not line:
            return "break"
        self._add_seed_line(line)
        self.seed_var.set("")
        return "break"

    def _add_seed_line(self, line: str) -> bool:
        clean = line.strip()
        if not clean or clean.startswith("#"):
            return False
        added = False
        with self.state_lock:
            if clean not in self.state["seen_file_seeds"]:
                self.state["seen_file_seeds"].append(clean)
                self._append_seed_to_file(clean)
            if clean not in self.state["pending_seeds"] and clean not in self.state["tried_queries"]:
                self.state["pending_seeds"].append(clean)
                added = True
        if added:
            self.log(self.tr("log_seed_added", line=clean))
            self._save_all()
            self._refresh_views()
        else:
            self.log(self.tr("log_seed_exists", line=clean))
        return added

    def open_bulk_add_dialog(self):
        win = tk.Toplevel(self.root)
        win.title(self.tr("dlg_bulk_title"))
        win.geometry("500x360")
        txt = scrolledtext.ScrolledText(win, wrap="word", font=("Segoe UI", 10))
        txt.pack(fill="both", expand=True, padx=10, pady=10)
        make_context_menu(txt, self.tr)

        def submit():
            lines = parse_file_lines(txt.get("1.0", "end"))
            count = sum(1 for ln in lines if self._add_seed_line(ln))
            self.log(self.tr("log_bulk_added", count=count))
            win.destroy()

        ttk.Button(win, text=self.tr("btn_bulk_submit"), command=submit).pack(pady=(0, 10))

    def manual_save(self):
        self._save_all()
        self.log(self.tr("log_saved", out_file=OUT_FILE.name, state_file=STATE_FILE.name))

    def reset_state(self):
        if self.worker_thread and self.worker_thread.is_alive():
            messagebox.showinfo(
                self.tr("dlg_stop_first_title"),
                self.tr("dlg_stop_first_msg"),
            )
            return
        if not messagebox.askyesno(
            self.tr("dlg_reset_title"),
            self.tr("dlg_reset_msg"),
        ):
            return
        with self.state_lock:
            self.state = self._default_state()
        self._save_all()
        self._refresh_views()
        self.log(self.tr("log_reset"))

    def _ask_continue_sync(self, title: str, msg: str):
        done = threading.Event()

        def show():
            messagebox.showinfo(title, msg)
            done.set()

        self.root.after(0, show)
        while not done.is_set() and not self.stop_event.is_set():
            time.sleep(0.2)

    def _wait_if_paused(self) -> bool:
        while self.pause_event.is_set() and not self.stop_event.is_set():
            time.sleep(0.2)
        return not self.stop_event.is_set()

    def start_worker(self, repair_only: bool = False):
        if self.worker_thread and self.worker_thread.is_alive():
            return
        title = self.title_var.get().strip()
        if not title:
            messagebox.showwarning(
                self.tr("dlg_no_title_title"),
                self.tr("dlg_no_title_msg"),
            )
            return
        if not is_port_open(DEBUG_HOST, DEBUG_PORT):
            messagebox.showwarning(
                self.tr("dlg_chrome_not_running_title"),
                self.tr("dlg_chrome_need_start_msg"),
            )
            return

        self._sync_cfg_cache()
        self._sync_seeds_from_file(quiet=True)
        self._save_all()
        self.stop_event.clear()
        self.pause_event.clear()
        self.start_btn.configure(state="disabled")
        self.repair_btn.configure(state="disabled")
        self.pause_btn.configure(state="normal", text=self.tr("btn_pause"))
        self.stop_btn.configure(state="normal")
        self._set_status("status_connecting")

        do_repair = repair_only or self.repair_on_start_var.get()
        self.worker_thread = threading.Thread(
            target=self._run_worker,
            args=(do_repair, repair_only),
            daemon=True,
        )
        self.worker_thread.start()

    def toggle_pause(self):
        if self.pause_event.is_set():
            self.pause_event.clear()
            self.pause_btn.configure(text=self.tr("btn_pause"))
            self._set_status("status_working")
            self.log(self.tr("log_resume"))
        else:
            self.pause_event.set()
            self.pause_btn.configure(text=self.tr("btn_resume"))
            self._set_status("status_paused")
            self.log(self.tr("log_pause"))

    def stop_worker(self):
        self.stop_event.set()
        self.pause_event.clear()
        self._set_status("status_stopping")
        self.log(self.tr("log_stop_requested"))

    def _add_loose(self, snippet: str):
        s = norm(snippet)
        with self.state_lock:
            if (
                s
                and not self._is_covered_unlocked(s)
                and s not in self.state["loose_queue"]
                and s not in self.state["tried_loose"]
            ):
                self.state["loose_queue"].append(s)

    def _integrate_message(self, new_buf: str, min_overlap: int) -> str:
        with self.state_lock:
            cur = new_buf
            changed = True
            while changed:
                changed = False
                for i in range(len(self.state["messages"]) - 1, -1, -1):
                    merged = merge_two(self.state["messages"][i], cur, min_overlap, "both")
                    if merged is not None:
                        cur = merged
                        self.state["messages"].pop(i)
                        changed = True
            self.state["messages"].append(cur)
            self.state["loose_queue"] = [s for s in self.state["loose_queue"] if not self._is_covered_unlocked(s)]
        return cur

    def _query_server(self, searcher: BrowserSearcher, q: str, force: bool = False) -> list[str]:
        clean_q = norm(q)
        if not clean_q:
            return []
        with self.state_lock:
            if not force and clean_q in self.state["tried_queries"]:
                return []
            if clean_q not in self.state["tried_queries"]:
                self.state["tried_queries"].append(clean_q)

        cfg = self._cfg
        self.ui_queue.put(("query", clean_q))
        self.log(self.tr("log_searching", length=len(clean_q), query=clean_q))
        snips = searcher.search(
            clean_q,
            cfg["thread_title"],
            cfg["delay_min"],
            cfg["delay_max"],
            cfg["wait_resp"],
        )
        with self.state_lock:
            for s in snips:
                if s not in self.state["all_snippets"]:
                    self.state["all_snippets"].append(s)
        return snips

    def _expand_edges(self, searcher: BrowserSearcher, buf: str) -> str:
        cfg = self._cfg
        min_ov = cfg["min_overlap"]
        max_steps = cfg["max_steps"]
        target_chars = cfg["target_chars"]

        for side in ("right", "left"):
            side_label = self.tr("side_right" if side == "right" else "side_left")
            for step in range(max_steps):
                if not self._wait_if_paused():
                    return buf
                updated = False
                for q in edge_query_candidates(buf, side, target_chars):
                    if not self._wait_if_paused():
                        return buf
                    with self.state_lock:
                        already = q in self.state["tried_queries"]
                    if already:
                        continue
                    snips = self._query_server(searcher, q)
                    for s in snips:
                        merged = merge_two(buf, s, min_ov, side)
                        if merged is not None and len(merged) > len(buf):
                            buf = merged
                            updated = True
                            preview = buf[-90:] if side == "right" else buf[:90]
                            self.log(
                                self.tr(
                                    "log_step",
                                    side=side_label,
                                    step=step + 1,
                                    length=len(buf),
                                    preview=preview,
                                )
                            )
                        elif s not in buf:
                            self._add_loose(s)
                    if updated:
                        break
                if not updated:
                    self.log(self.tr("log_boundary", side=side_label))
                    break
        return buf

    def _repair_truncated_edges(self, searcher: BrowserSearcher):
        cfg = self._cfg
        min_ov = cfg["min_overlap"]
        target_chars = cfg["target_chars"]
        with self.state_lock:
            targets = [m for m in self.state["messages"] if looks_truncated(m)]

        if not targets:
            self.log(self.tr("log_no_truncated"))
            return

        self.log(self.tr("log_repair_found", count=len(targets), target=target_chars))
        for idx, orig in enumerate(targets, 1):
            if not self._wait_if_paused():
                return
            self.ui_queue.put(("status", ("status_repairing", {"idx": idx, "total": len(targets)})))
            self.log(self.tr("log_repair_head", idx=idx, total=len(targets), length=len(orig)))
            self.log(self.tr("log_repair_start", preview=orig[:65]))
            self.log(self.tr("log_repair_end", preview=orig[-65:]))
            grown = self._expand_edges(searcher, orig)
            if len(grown) > len(orig):
                self._integrate_message(grown, min_ov)
                self._save_all()
                self.ui_queue.put(("refresh", None))
                self.log(self.tr("log_repair_done", delta=len(grown) - len(orig), length=len(grown)))
            else:
                self.log(self.tr("log_repair_nothing"))

    def _crawl_one(self, searcher: BrowserSearcher, seed: str, prefer_snippet: str | None = None):
        min_ov = self._cfg["min_overlap"]
        first = self._query_server(searcher, seed, force=True)
        if not first:
            self.log(self.tr("log_not_found_target"))
            return

        buf = None
        if prefer_snippet:
            for s in first:
                merged = merge_two(s, prefer_snippet, min_ov, "both")
                if merged is not None:
                    buf = merged
                    break

        if buf is None:
            with self.state_lock:
                uncovered = [s for s in first if not self._is_covered_unlocked(s)]
            if not uncovered:
                self.log(self.tr("log_already_covered"))
                return
            buf = uncovered[0]

        for s in first:
            if s != buf:
                self._add_loose(s)

        self.log(self.tr("log_crawl_start", length=len(buf), preview=buf[:95]))
        buf = self._expand_edges(searcher, buf)

        final_msg = self._integrate_message(buf, min_ov)
        self._save_all()
        self.ui_queue.put(("refresh", None))
        self.log(self.tr("log_crawl_saved", length=len(final_msg)))

    def _run_worker(self, do_repair: bool, repair_only: bool):
        try:
            searcher = BrowserSearcher(
                DEBUG_ADDR,
                self.log,
                self._ask_continue_sync,
                self.stop_event,
                self.tr,
            )
            self.log(self.tr("log_connected"))
            self.ui_queue.put(("status", ("status_working", {})))
        except Exception as e:
            self.log(self.tr("log_connect_err", err=e))
            self.ui_queue.put(("status", ("status_connect_error", {})))
            self.ui_queue.put(("worker_done", None))
            return

        waiting_logged = False
        try:
            if do_repair and not self.stop_event.is_set():
                self._repair_truncated_edges(searcher)

            if repair_only:
                self.log(self.tr("log_repair_finished"))
                return

            while self._wait_if_paused():
                self._sync_seeds_from_file(quiet=True)

                # ПРИОРИТЕТ 1: найденные обрывки
                snip = None
                with self.state_lock:
                    self.state["loose_queue"] = [
                        s for s in self.state["loose_queue"] if not self._is_covered_unlocked(s)
                    ]
                    while self.state["loose_queue"]:
                        cand = self.state["loose_queue"].pop(0)
                        if cand not in self.state["tried_loose"]:
                            self.state["tried_loose"].append(cand)
                            snip = cand
                            break

                if snip is not None:
                    waiting_logged = False
                    self.ui_queue.put(("status", ("status_crawling_loose", {})))
                    seed = mid_seed(snip, self._cfg["target_chars"])
                    self.log(self.tr("log_loose_header", seed=seed))
                    self._crawl_one(searcher, seed, prefer_snippet=snip)
                    continue

                # ПРИОРИТЕТ 2: очередь строк пользователя
                word = None
                with self.state_lock:
                    while self.state["pending_seeds"]:
                        cand = self.state["pending_seeds"].pop(0)
                        if cand not in self.state["tried_queries"]:
                            word = cand
                            break

                if word is not None:
                    waiting_logged = False
                    self.ui_queue.put(("status", ("status_crawling_queue", {})))
                    self.log(self.tr("log_queue_header", word=word))
                    self._crawl_one(searcher, word)
                    continue

                if not waiting_logged:
                    waiting_logged = True
                    self.ui_queue.put(("query", "—"))
                    self.ui_queue.put(("status", ("status_waiting", {})))
                    self.log(self.tr("log_queues_empty"))
                time.sleep(0.8)
        except Exception as e:
            self.log(self.tr("log_worker_err", err=e))
        finally:
            self._save_all()
            self.ui_queue.put(("query", "—"))
            self.ui_queue.put(("status", ("status_stopped", {})))
            self.ui_queue.put(("worker_done", None))

    def on_close(self):
        self.stop_event.set()
        self.pause_event.clear()
        self._save_all()
        self.root.destroy()


def main():
    try:
        import selenium  # noqa: F401
    except ImportError:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Selenium is not installed / Не установлен selenium",
            "Install the library with / Установите библиотеку командой:\n\npip install selenium",
        )
        return

    root = tk.Tk()
    RecoveryApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()