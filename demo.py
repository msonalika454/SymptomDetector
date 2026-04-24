"""
demo.py — Interactive Symptom Detector Demo
Run directly in IDLE or terminal: python demo.py
No browser, no server — pure Python console UI.
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from model import predict, ALL_SYMPTOMS, DISEASES

# ── Console encoding / unicode-safe glyphs ────────────────────────────────────
def _supports(text: str) -> bool:
    enc = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        text.encode(enc)
        return True
    except Exception:
        return False

try:
    # Helps on Windows terminals that otherwise default to cp1252/cp437.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

GLYPH_HEAVY = "═" if _supports("═") else "="
GLYPH_LIGHT = "─" if _supports("─") else "-"
GLYPH_BLOCK = "█" if _supports("█") else "#"
GLYPH_SHADE = "░" if _supports("░") else "."

# ── ANSI colours (fallback-safe) ──────────────────────────────────────────────
try:
    import colorama; colorama.init()
    CYAN   = "\033[96m";  GREEN  = "\033[92m";  YELLOW = "\033[93m"
    RED    = "\033[91m";  PURPLE = "\033[95m";  BOLD   = "\033[1m"
    DIM    = "\033[2m";   RESET  = "\033[0m";   LINE   = "\033[94m"
except ImportError:
    CYAN=GREEN=YELLOW=RED=PURPLE=BOLD=DIM=RESET=LINE=""

W = 64   # console width

SEVERITY_COLOR = {
    "Mild":             GREEN,
    "Mild-Moderate":    GREEN,
    "Moderate":         YELLOW,
    "Moderate-High":    YELLOW,
    "Moderate-Chronic": YELLOW,
    "High":             RED,
    "Chronic":          PURPLE,
}

# ── Helpers ───────────────────────────────────────────────────────────────────
def bar(prob, width=30):
    filled = int(prob * width)
    return GLYPH_BLOCK * filled + GLYPH_SHADE * (width - filled)

def fmt(sym): return sym.replace("_", " ")

def header():
    print("\n" + LINE + GLYPH_HEAVY * W + RESET)
    print(BOLD + CYAN + "  🩺  MULTICLASS SYMPTOM DETECTOR".center(W) + RESET)
    print(DIM  + "  AI-powered · 20 diseases · 51 symptoms".center(W) + RESET)
    print(LINE + GLYPH_HEAVY * W + RESET)

def divider(): print(LINE + GLYPH_LIGHT * W + RESET)

def print_results(results):
    print()
    divider()
    print(BOLD + "  PREDICTION RESULTS".ljust(W) + RESET)
    divider()

    medals = ["🥇", "🥈", "🥉", "  4.", "  5."]
    for i, r in enumerate(results):
        pct   = r["probability"] * 100
        sev   = r["severity"]
        scol  = SEVERITY_COLOR.get(sev, "")
        medal = medals[i] if i < len(medals) else f"  {i+1}."

        print(f"\n  {medal} {BOLD}{r['disease']}{RESET}  "
              f"{scol}[{sev}]{RESET}")
        print(f"     {CYAN}{bar(r['probability'])}{RESET}  {BOLD}{pct:.1f}%{RESET}")

        if r["matched_symptoms"]:
            matched = ", ".join(fmt(s) for s in r["matched_symptoms"])
            print(f"     {DIM}Matched: {matched}{RESET}")

        print(f"     {DIM}{r['description']}{RESET}")
        print(f"     {GREEN}💡 {r['advice']}{RESET}")

    print()
    divider()

# ── Symptom chooser ───────────────────────────────────────────────────────────
CATEGORIES = {
    "Fever & General":   ["fever","high_fever","chills","fatigue","night_sweats","weight_loss","swollen_lymph_nodes"],
    "Respiratory":       ["cough","dry_cough","productive_cough","sore_throat","runny_nose","nasal_congestion","sneezing","shortness_of_breath","chest_pain","chest_tightness","rapid_breathing"],
    "Neurological":      ["headache","dizziness","confusion","blurred_vision","stiff_neck","loss_of_smell","loss_of_taste","insomnia","anxiety"],
    "Digestive":         ["nausea","vomiting","diarrhea","abdominal_pain","loss_of_appetite","bloating","constipation","yellowing_skin","dark_urine","pale_stools"],
    "Musculoskeletal":   ["body_ache","joint_pain","muscle_weakness","back_pain"],
    "Skin & Sensory":    ["skin_rash","itching","hives","redness","swelling","eye_redness","ear_pain"],
    "Cardiovascular":    ["palpitations","chest_pain","rapid_breathing"],
    "Metabolic":         ["excessive_thirst","frequent_urination"],
}

def pick_symptoms_menu():
    """Let user browse categories and pick symptoms."""
    selected = set()
    cat_names = list(CATEGORIES.keys())

    while True:
        print(f"\n  {BOLD}SELECT SYMPTOMS{RESET}  "
              f"{DIM}(currently selected: {len(selected)}){RESET}")
        divider()

        for i, cat in enumerate(cat_names, 1):
            print(f"  {CYAN}{i:2d}{RESET}. {cat}")
        print(f"  {YELLOW} A{RESET}. Add symptom by name")
        print(f"  {GREEN} R{RESET}. Review / remove selected symptoms")
        print(f"  {GREEN} P{RESET}. Predict  ← run analysis")
        print(f"  {RED}  Q{RESET}. Quit")
        divider()

        if selected:
            sel_str = ", ".join(fmt(s) for s in sorted(selected))
            print(f"  {DIM}Selected: {sel_str}{RESET}")
        print()

        choice = input("  Enter choice: ").strip().upper()

        if choice == "Q":
            print("\n  Goodbye! Stay healthy. 👋\n")
            sys.exit()

        elif choice == "P":
            if not selected:
                print(f"  {RED}⚠ Please select at least one symptom first.{RESET}")
            else:
                return list(selected)

        elif choice == "R":
            if not selected:
                print(f"  {DIM}No symptoms selected yet.{RESET}")
                continue
            print(f"\n  {BOLD}Your selected symptoms:{RESET}")
            sel_list = sorted(selected)
            for i, s in enumerate(sel_list, 1):
                print(f"  {i:2d}. {fmt(s)}")
            inp = input(f"\n  Enter numbers to remove (e.g. 1,3) or ENTER to go back: ").strip()
            if inp:
                for tok in inp.split(","):
                    try:
                        idx = int(tok.strip()) - 1
                        if 0 <= idx < len(sel_list):
                            selected.discard(sel_list[idx])
                    except ValueError:
                        pass

        elif choice == "A":
            q = input("  Type symptom name (partial ok): ").strip().lower().replace(" ", "_")
            matches = [s for s in ALL_SYMPTOMS if q in s]
            if not matches:
                print(f"  {RED}No matching symptoms found.{RESET}")
            elif len(matches) == 1:
                selected.add(matches[0])
                print(f"  {GREEN}✓ Added: {fmt(matches[0])}{RESET}")
            else:
                print(f"  Matches:")
                for i, m in enumerate(matches, 1):
                    print(f"  {i:2d}. {fmt(m)}")
                idx_inp = input("  Enter numbers (e.g. 1,3): ").strip()
                for tok in idx_inp.split(","):
                    try:
                        selected.add(matches[int(tok.strip()) - 1])
                    except (ValueError, IndexError):
                        pass

        elif choice.isdigit():
            cat_idx = int(choice) - 1
            if 0 <= cat_idx < len(cat_names):
                cat = cat_names[cat_idx]
                syms = CATEGORIES[cat]
                print(f"\n  {BOLD}{cat}{RESET}")
                divider()
                for i, s in enumerate(syms, 1):
                    tick = GREEN + "✓" + RESET if s in selected else " "
                    print(f"  {tick} {i:2d}. {fmt(s)}")
                print(f"\n  Enter numbers to toggle (e.g. 1,3,5) or ENTER to go back:")
                inp = input("  > ").strip()
                for tok in inp.split(","):
                    try:
                        idx = int(tok.strip()) - 1
                        if 0 <= idx < len(syms):
                            s = syms[idx]
                            if s in selected:
                                selected.discard(s)
                            else:
                                selected.add(s)
                    except ValueError:
                        pass
        else:
            print(f"  {RED}Invalid choice.{RESET}")


# ── Quick demo presets ────────────────────────────────────────────────────────
PRESETS = {
    "1": ("Flu-like",      ["fever","headache","body_ache","dry_cough","fatigue","chills"]),
    "2": ("COVID-like",    ["fever","dry_cough","loss_of_smell","loss_of_taste","fatigue","shortness_of_breath"]),
    "3": ("Stomach upset", ["nausea","vomiting","diarrhea","abdominal_pain","fever"]),
    "4": ("Dengue/Malaria",["high_fever","joint_pain","skin_rash","nausea","fatigue"]),
    "5": ("Anxiety/Panic", ["anxiety","palpitations","shortness_of_breath","dizziness","insomnia"]),
}

def main():
    header()
    print(f"\n  {BOLD}Welcome!{RESET} This tool predicts the most likely diseases")
    print(f"  based on your symptoms using a RandomForest classifier.")
    print(f"\n  {DIM}⚠  For demonstration only — not a medical diagnosis.{RESET}\n")

    while True:
        divider()
        print(f"  {BOLD}MAIN MENU{RESET}")
        divider()
        print(f"  {CYAN}1{RESET}. Browse & select symptoms  (full menu)")
        print(f"  {CYAN}2{RESET}. Quick demo presets")
        print(f"  {CYAN}3{RESET}. Type symptoms manually")
        print(f"  {RED}Q{RESET}. Quit")
        divider()

        choice = input("  Enter choice: ").strip().upper()

        if choice == "Q":
            print("\n  Goodbye! Stay healthy. 👋\n")
            break

        elif choice == "1":
            symptoms = pick_symptoms_menu()
            print(f"\n  {DIM}Analysing {len(symptoms)} symptom(s)…{RESET}")
            results = predict(symptoms, top_n=5)
            print_results(results)
            input("  Press ENTER to continue…")

        elif choice == "2":
            print(f"\n  {BOLD}QUICK PRESETS{RESET}")
            divider()
            for k, (label, syms) in PRESETS.items():
                print(f"  {CYAN}{k}{RESET}. {label:20s}  {DIM}{', '.join(fmt(s) for s in syms[:3])}…{RESET}")
            print(f"  {RED}B{RESET}. Back")
            divider()
            p = input("  Enter preset number: ").strip()
            if p in PRESETS:
                label, symptoms = PRESETS[p]
                print(f"\n  {BOLD}Preset: {label}{RESET}")
                print(f"  Symptoms: {', '.join(fmt(s) for s in symptoms)}")
                print(f"\n  {DIM}Analysing…{RESET}")
                results = predict(symptoms, top_n=5)
                print_results(results)
                input("  Press ENTER to continue…")

        elif choice == "3":
            print(f"\n  Type symptom names separated by commas.")
            print(f"  {DIM}Use underscores or spaces, e.g.: fever, sore throat, dry cough{RESET}")
            raw = input("  Symptoms: ").strip()
            symptoms = [s.strip().replace(" ", "_").lower() for s in raw.split(",") if s.strip()]
            valid   = [s for s in symptoms if s in ALL_SYMPTOMS]
            invalid = [s for s in symptoms if s not in ALL_SYMPTOMS]
            if invalid:
                print(f"  {YELLOW}Ignored (unknown): {', '.join(invalid)}{RESET}")
            if not valid:
                print(f"  {RED}No valid symptoms found. Try option 1 to browse.{RESET}")
            else:
                print(f"  {GREEN}Recognised: {', '.join(fmt(s) for s in valid)}{RESET}")
                print(f"  {DIM}Analysing…{RESET}")
                results = predict(valid, top_n=5)
                print_results(results)
                input("  Press ENTER to continue…")

        else:
            print(f"  {RED}Invalid choice.{RESET}")


if __name__ == "__main__":
    main()
