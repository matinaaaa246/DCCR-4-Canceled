import re
import shutil
import sys

TARGET_PATH = "/root/DCCRs/dccr3/M.py"
BACKUP_PATH = "/root/DCCRs/dccr3/M.py.bak"

shutil.copyfile(TARGET_PATH, BACKUP_PATH)
print("Backup created at", BACKUP_PATH)

with open(TARGET_PATH, "r", encoding="utf-8") as f:
    content = f.read()

old_norm = """def normalize_signal_text(text: str) -> str:
    \"\"\"
    Jodasaaziee kalemat-e kelidi ba khatt-e jadid dar soorati ke be ham chasbide bashand
    ya format-e squished dashte bashand.
    \"\"\"
    if not text:
        return \"\"
    pattern = r'(?i)\\s*(Symbol|ACTION|ENTRY|SL|TP1|TP2|TP3|RR|WIN\\s*RATE|HOLD\\s*REASON|RETRY\\s*CONDITION)\\s*[:\\-]\\s*'
    return re.sub(pattern, r'\\n\\1: ', text).strip()"""

new_norm = """def normalize_signal_text(text: str) -> str:
    \"\"\"
    Jodasaaziee kalemat-e kelidi ba khatt-e jadid dar soorati ke be ham chasbide bashand
    ya format-e squished dashte bashand.
    \"\"\"
    if not text:
        return \"\"
    pattern = r'(?i)[*_~`\\s]*\\b(Symbol|ACTION|ENTRY|SL|TP1|TP2|TP3|RR|WIN\\s*RATE|HOLD\\s*REASON|RETRY\\s*CONDITION)\\b[*_~`\\s]*[:\\-][*_~`\\s]*'
    return re.sub(pattern, r'\\n\\1: ', text).strip()"""

if old_norm in content:
    content = content.replace(old_norm, new_norm, 1)
    print("normalize_signal_text replaced successfully")
else:
    print("WARNING: old_norm not found")

# 2. Update format_signal_text
old_format_func = """def format_signal_text(text: str, default_symbol: str = "") -> str:
    \"\"\"
    Estekhraje daghigh va tamiz-e block-e signal va hazfe matn-e tahlil-e farsi.
    Dar soorati ke Symbol dar matn UNKNOWN ya ghalat bashad, ba default_symbol jaygozin mishavad.
    Har ghesmat (Symbol, Action, Entry, SL, TP1, TP2, TP3, RR, Win Rate) dar yek khatte mojaza gharar migirad.
    \"\"\"
    if not text:
        return \"\"

    norm_text = normalize_signal_text(text)

    # Peida kardane noghteye shorooe signal (Symbol ya ACTION ya ENTRY)
    match_start = re.search(r'(?i)[*_~`\\s]*\\b(?:Symbol|ACTION|ENTRY)\\b[*_~`\\s]*[:\\-]', norm_text)
    if match_start:
        signal_part = norm_text[match_start.start():].strip()
    else:
        signal_part = norm_text.strip()

    keyword_map = {
        'SYMBOL': 'Symbol',
        'ACTION': 'ACTION',
        'ENTRY': 'ENTRY',
        'SL': 'SL',
        'TP1': 'TP1',
        'TP2': 'TP2',
        'TP3': 'TP3',
        'RR': 'RR',
        'WIN RATE': 'WIN RATE',
        'HOLD REASON': 'HOLD REASON',
        'RETRY CONDITION': 'RETRY CONDITION',
    }

    lines = []
    has_symbol = False
    for raw_line in signal_part.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        m_kw = re.match(r'^[*_~`\\s]*([A-Za-z0-9 ]+?)[*_~`\\s]*[:\\-]\\s*(.*)$', line)
        if not m_kw:
            continue
        raw_key = m_kw.group(1).strip().upper()
        if raw_key not in keyword_map:
            continue
        canon_key = keyword_map[raw_key]
        val = m_kw.group(2).strip().strip('*_`[] ')

        if canon_key == 'Symbol':
            has_symbol = True
            if default_symbol and (not val or \"UNKNOWN\" in val.upper() or \"نام\" in val or \"/\" not in val):
                val = f\"{default_symbol}/USDT\" if \"/\" not in default_symbol else default_symbol
            lines.append(f\"Symbol: {val}\")
        elif canon_key == 'WIN RATE':
            if not val.endswith('%') and val.replace('.', '').isdigit():
                val += '%'
            lines.append(f\"WIN RATE: {val}\")
        else:
            lines.append(f\"{canon_key}: {val}\")

    if not has_symbol and default_symbol:
        sym_val = f\"{default_symbol}/USDT\" if \"/\" not in default_symbol else default_symbol
        lines.insert(0, f\"Symbol: {sym_val}\")

    return \"\\n\".join(lines).strip()"""

new_format_func = """def format_signal_text(text: str, default_symbol: str = "") -> str:
    \"\"\"
    Estekhraje daghigh va tamiz-e block-e signal va hazfe matn-e tahlil-e farsi.
    Dar soorati ke Symbol dar matn UNKNOWN ya ghalat bashad, ba default_symbol jaygozin mishavad.
    Har ghesmat (Symbol, Action, Entry, SL, TP1, TP2, TP3, RR, Win Rate) dar yek khatte mojaza gharar migirad.
    \"\"\"
    if not text:
        return \"\"

    norm_text = normalize_signal_text(text)

    canonical_order = [
        \"Symbol\",
        \"ACTION\",
        \"ENTRY\",
        \"SL\",
        \"TP1\",
        \"TP2\",
        \"TP3\",
        \"RR\",
        \"WIN RATE\",
        \"HOLD REASON\",
        \"RETRY CONDITION\"
    ]
    keyword_map = {k.upper(): k for k in canonical_order}

    kw_pattern = r\"(?i)(?:[*_~`\\s]*)(\\b(?:\" + \"|\".join(re.escape(k) for k in canonical_order) + r\")\\b)(?:[*_~`\\s]*)(?:[:\\-])\"

    matches = list(re.finditer(kw_pattern, norm_text))
    extracted = {}

    for i, m in enumerate(matches):
        raw_key = m.group(1).upper()
        norm_key = keyword_map.get(raw_key)
        if not norm_key:
            continue

        val_start = m.end()
        val_end = matches[i + 1].start() if i + 1 < len(matches) else len(norm_text)
        chunk = norm_text[val_start:val_end].strip()

        val_line = chunk.splitlines()[0] if chunk.splitlines() else \"\"
        clean_val = val_line.strip().strip(\"*_`[] ,;\")

        if norm_key == \"Symbol\":
            if default_symbol and (not clean_val or \"UNKNOWN\" in clean_val.upper() or \"نام\" in clean_val or \"/\" not in clean_val):
                clean_val = f\"{default_symbol}/USDT\" if \"/\" not in default_symbol else default_symbol
        elif norm_key == \"WIN RATE\":
            wr_m = re.search(r\"(\\d+(?:\\.\\d+)?)\\s*%\", clean_val)
            if wr_m:
                clean_val = f\"{wr_m.group(1)}%\"
            else:
                num_m = re.search(r\"(\\d+(?:\\.\\d+)?)\", clean_val)
                if num_m:
                    clean_val = f\"{num_m.group(1)}%\"

        extracted[norm_key] = clean_val

    if \"Symbol\" not in extracted and default_symbol:
        sym_val = f\"{default_symbol}/USDT\" if \"/\" not in default_symbol else default_symbol
        extracted[\"Symbol\"] = sym_val

    output_lines = []
    for k in canonical_order:
        if k in extracted and extracted[k]:
            output_lines.append(f\"{k}: {extracted[k]}\")

    return \"\\n\".join(output_lines).strip()"""

if old_format_func in content:
    content = content.replace(old_format_func, new_format_func, 1)
    print("format_signal_text replaced successfully")
else:
    print("WARNING: old_format_func not matched exactly, will need regex replacement")

# 3. Update AI_TIMEOUT default
content = content.replace('os.environ.get("AI_TIMEOUT", "240")', 'os.environ.get("AI_TIMEOUT", "600")')
print("AI_TIMEOUT default updated to 600")

# 4. Update demo account trade inclusion to start from beginning of day
old_dt_check = "if s_tz < created_dt:\n                        continue"
new_dt_check = "if s_tz < created_dt.replace(hour=0, minute=0, second=0, microsecond=0):\n                        continue"
if old_dt_check in content:
    content = content.replace(old_dt_check, new_dt_check, 1)
    print("Demo account trade date check updated to day-inclusive")
else:
    print("WARNING: old_dt_check not found")

# 5. Add backtest empty feedback in run_daily_backtest
old_bt_end = """        save_text_to_file(agg_dir, f"{target_date}_all_symbols_backtest.txt", agg_report)
        broadcast_telegram_message(agg_report)
        logger.info("[Backtest] Gozaresh-e tajmie roozaneh-ye kolle symbol-ha ersal shod.")

    # Mohasebeye shabaneh-ye hesab-haye demo baraye tamame karbaran"""

new_bt_end = """        save_text_to_file(agg_dir, f"{target_date}_all_symbols_backtest.txt", agg_report)
        broadcast_telegram_message(agg_report)
        logger.info("[Backtest] Gozaresh-e tajmie roozaneh-ye kolle symbol-ha ersal shod.")
    else:
        logger.info(f"[Backtest] Hich natayeji baraye {target_date} yaft nashod.")
        broadcast_telegram_message(f"ℹ️ گزارش بک تست روزانه ({target_date}):\\n\\nبرای این تاریخ هیچ سیگنال معتبری در سیستم ثبت نشده است.")

    # Mohasebeye shabaneh-ye hesab-haye demo baraye tamame karbaran"""

if old_bt_end in content:
    content = content.replace(old_bt_end, new_bt_end, 1)
    print("Backtest empty feedback added")
else:
    print("WARNING: old_bt_end not found")

with open(TARGET_PATH, "w", encoding="utf-8") as f:
    f.write(content)

print("Patch applied to", TARGET_PATH)
