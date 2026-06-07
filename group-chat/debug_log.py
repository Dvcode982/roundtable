"""调试日志：同时输出到终端和 debug.log 文件。"""
import sys
from datetime import datetime
from pathlib import Path

DEBUG_FILE = Path(__file__).parent / "debug.log"


def _safe_print(text: str):
    """终端打印，编码失败时替换字符。"""
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode(sys.stdout.encoding or 'utf-8', errors='replace').decode(sys.stdout.encoding or 'utf-8', errors='replace'))


def log(title: str, content: str, max_len: int = 0):
    """写入 debug.log + 终端打印。max_len>0 时截断终端输出，文件写完整。"""
    ts = datetime.now().strftime("%H:%M:%S")
    full_text = content

    # 终端输出（截断）
    terminal_text = content if max_len <= 0 else content[:max_len]
    if max_len > 0 and len(content) > max_len:
        terminal_text += f"\n... (truncated, total {len(content)} chars)"

    _safe_print(f"\n{'='*60}")
    _safe_print(f"[{ts}] {title}")
    _safe_print(f"{'='*60}")
    _safe_print(terminal_text)

    # 文件写入（完整）
    with open(DEBUG_FILE, "a", encoding="utf-8") as f:
        f.write(f"\n{'='*70}\n")
        f.write(f"[{ts}] {title}\n")
        f.write(f"{'='*70}\n")
        f.write(full_text)
        f.write("\n")


def clear():
    """清空日志文件。"""
    DEBUG_FILE.write_text("", encoding="utf-8")
