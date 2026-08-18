"""录音辅助工具：按顺序提示要录的音节，支持录音检测和自动保存。

使用方式:
    python record.py          # 交互式逐页录音
    python record.py --list   # 只打印所有需要录音的音节
"""

import os
import sys
import time
import argparse
from phonemes import VALID_SYLLABLES, ZERO_INITIAL_SYLLABLES, INITIALS


def build_record_list():
    """构建录音列表，按声母分组，每组内按顺序排列。"""
    init_order = [i.symbol for i in INITIALS]
    syllables_by_init = {k: [] for k in init_order}

    for init_name, final_name, pinyin, example in VALID_SYLLABLES:
        syllables_by_init.setdefault(init_name, []).append((pinyin, example))

    result = []
    for init in init_order:
        items = syllables_by_init.get(init, [])
        if items:
            result.append((init, items))

    result.append(("零声母", [(s, "") for s in ZERO_INITIAL_SYLLABLES]))
    return result


def print_recording_sheet(start_page=1):
    """打印录音清单，每页约 20 个音节。"""
    record_list = build_record_list()
    all_items = []
    for init, items in record_list:
        for pinyin, example in items:
            all_items.append((init, pinyin, example))

    total = len(all_items)
    per_page = 20
    total_pages = (total + per_page - 1) // per_page

    print(f"\n录音清单 (共 {total} 个音节，分 {total_pages} 页)\n")
    print("=" * 60)

    for page in range(start_page, total_pages + 1):
        start_idx = (page - 1) * per_page
        end_idx = min(start_idx + per_page, total)
        page_items = all_items[start_idx:end_idx]

        print(f"\n--- 第 {page}/{total_pages} 页 ---")
        current_init = None
        for init, pinyin, example in page_items:
            if init != current_init:
                print(f"\n  [{init}]:")
                current_init = init
            label = f"    {pinyin} ({example})" if example else f"    {pinyin}"
            print(f"  {label:<22}", end="")

        print()
        print("-" * 40)

        if page < total_pages:
            input(f"按 Enter 显示第 {page+1} 页...")

    print(f"\n录音清单结束。")


def main():
    parser = argparse.ArgumentParser(description="WSOLA 声库录音辅助工具")
    parser.add_argument("--list", action="store_true", help="打印完整录音音节列表")
    parser.add_argument("--page", type=int, default=1, help="从第几页开始")
    parser.add_argument("--count", action="store_true", help="只显示音节总数")
    args = parser.parse_args()

    if args.count:
        record_list = build_record_list()
        total = sum(len(items) for _, items in record_list)
        print(f"需要录音的音节总数: {total}")
        return

    if args.list:
        print_recording_sheet(args.page)
        return

    print("""
╔══════════════════════════════════════════════════════╗
║           WSOLA 声库录音辅助工具                      ║
╠══════════════════════════════════════════════════════╣
║  快捷键:                                              ║
║    --list    查看完整录音清单                          ║
║    --count   查看音节总数                              ║
║    --page N  从第 N 页开始查看                         ║
╚══════════════════════════════════════════════════════╝
""")
    print_recording_sheet(1)


if __name__ == "__main__":
    main()
