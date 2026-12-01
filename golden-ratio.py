"""GoldenRatio: 入力値を比率 1:r の左右に当てはめ、相手の値を求めるミニツール。

「A : x」はAを比率の1側と考えるため x=A*r、
「x : A」はAを比率のr側と考えるため x=A/r。
6種類の比率と近似値は旧GoldenRatio.pyのものを継承している。
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import tkinter.font as tkfont
from typing import NamedTuple

APP_DIR = Path(__file__).resolve().parent
THEME_FILE = APP_DIR / "design_theme.json"


class Ratio(NamedTuple):
    name: str
    english: str
    value: float


# 旧版の比率と近似値を変更しない。
RATIOS = (
    Ratio("黄金比", "Golden", 1.618),
    Ratio("大和比", "Japanese", 1.414),
    Ratio("白銀比", "Silver", 2.414),
    Ratio("青銅比", "Bronze", 3.302),
    Ratio("白金比", "Platinum", 1.732),
    Ratio("第2黄金比", "Second golden", 2.618),
)

DEFAULT_COLORS = {
    "background": "#242424",
    "surface": "#363636",
    "surface_alt": "#484848",
    "accent": "#008080",
    "accent_hover": "#3471B8",
    "accent_text": "#FFFFFF",
    "text": "#F2F2F2",
    "muted": "#BDBDBD",
    "border": "#595959",
}
FIELD_BG = "#FFFFFF"   # 入力欄・結果欄はテーマ色と独立して白地にする。
FIELD_FG = "#111111"   # 白地に十分なコントラストを持つ黒系文字。
FIELD_BORDER = "#AAB7C2"


def enable_windows_dpi_awareness() -> None:
    """MemoChaと同じシステムDPI認識をTkの起動前に設定する。"""
    if sys.platform != "win32":
        return
    import ctypes

    try:
        # EXEのマニフェストで設定済みの場合はその設定が使われる。
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (OSError, AttributeError):
        ctypes.windll.user32.SetProcessDPIAware()


def calculate_pair(value: float, ratio: float) -> tuple[float, float]:
    """(Aをr側にしたときのx, Aを1側にしたときのx)を返す。"""
    if not math.isfinite(value):
        raise ValueError("有限の数値を入力してください。")
    if ratio <= 0 or not math.isfinite(ratio):
        raise ValueError("比率は正の有限な数値にしてください。")
    divided, multiplied = value / ratio, value * ratio
    if not math.isfinite(divided) or not math.isfinite(multiplied):
        raise ValueError("計算結果が大きすぎます。")
    return divided, multiplied


def parse_input(raw: str) -> float:
    s = raw.strip().replace(",", "")
    if not s:
        raise ValueError("入力値を指定してください。")
    try:
        value = float(s)
    except ValueError as exc:
        raise ValueError("数値を入力してください（例：100、125.5）。") from exc
    if not math.isfinite(value):
        raise ValueError("有限の数値を入力してください。")
    if value < 0:
        raise ValueError("0以上の数値を入力してください。")
    return value


def read_colors(path: Path = THEME_FILE) -> dict[str, str]:
    colors = DEFAULT_COLORS.copy()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return colors
    if not isinstance(data, dict):
        return colors
    supplied = data.get("colors")
    if not isinstance(supplied, dict):
        return colors
    for key in colors:
        candidate = supplied.get(key)
        if (isinstance(candidate, str) and len(candidate) == 7
                and candidate.startswith("#")
                and all(ch in "0123456789abcdefABCDEF" for ch in candidate[1:])):
            colors[key] = candidate
    return colors


def choose_font(root: tk.Tk, preferred: str = "Yu Gothic UI") -> str:
    installed = set(tkfont.families(root))
    for candidate in (preferred, "Meiryo", "Noto Sans CJK JP", "Arial"):
        if candidate in installed:
            return candidate
    return "TkDefaultFont"


def format_result(number: float, decimals: int, max_chars: int = 12) -> str:
    """通常は固定小数点。極端に長い数値だけ指数表記で欄からのはみ出しを防ぐ。"""
    shown = f"{number:,.{decimals}f}"
    if len(shown) <= max_chars:
        return shown
    for precision in range(5, 0, -1):
        candidate = f"{number:.{precision}e}"
        if len(candidate) <= max_chars:
            return candidate
    return f"{number:.1e}"


def heading_for(raw: str) -> tuple[str, str]:
    """入力値に合わせ列見出しを変える。長い入力値は列幅保護のため一般名にする。"""
    label = raw.strip()
    if not label or len(label) > 8 or "\n" in label:
        label = "入力値"
    return f"{label} : x", f"x : {label}"


class GoldenRatioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.dpi_scale = root.winfo_fpixels("1i") / 96 if sys.platform == "win32" else 1
        self.colors = read_colors()
        self.font = choose_font(root)
        self.input_var = tk.StringVar(value="")
        self.digits_var = tk.StringVar(value="2")
        self.status_var = tk.StringVar(value="入力値を入力して、計算 (Enter)を押してください。")
        self.main_header_var = tk.StringVar()
        self.other_header_var = tk.StringVar()
        self.results: list[tuple[tk.StringVar, tk.StringVar]] = []
        self.result_labels: list[tk.Label] = []
        self._current_values: list[tuple[float, float]] = []

        root.title("GoldenRatio — 比率計算")
        root.configure(bg=self.colors["background"])
        self._styles()
        self._build_ui()
        # Tkに任せるポイント指定の文字とは別に、固定の設計寸法だけを換算する。
        root.update_idletasks()
        fit_width = max(self._pixels(455), root.winfo_reqwidth())
        fit_height = max(self._pixels(505), root.winfo_reqheight() + 5)
        root.geometry(f"{fit_width}x{fit_height}")
        root.minsize(fit_width, fit_height)
        self.input_var.trace_add("write", lambda *_: self._on_input_changed())
        self._update_headers()
        root.after_idle(self.input_entry.focus_set)
        root.bind("<Return>", self._enter_to_calculate)

    def _pixels(self, value: int) -> int:
        return round(value * self.dpi_scale)

    def _styles(self) -> None:
        c = self.colors
        px = self._pixels
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("G.TButton", background=c["accent"], foreground=c["accent_text"],
                        relief="flat", borderwidth=0, padding=(px(14), px(9)),
                        font=(self.font, 11, "bold"))
        style.map("G.TButton", background=[("active", c["accent_hover"])])
        style.configure("G.TCombobox", fieldbackground=FIELD_BG, foreground=FIELD_FG,
                        background=c["surface_alt"], arrowcolor=c["text"], padding=px(4),
                        font=(self.font, 10))
        style.map("G.TCombobox", fieldbackground=[("readonly", FIELD_BG)],
                  foreground=[("readonly", FIELD_FG)])

    def _text(self, parent: tk.Misc, value: str, *, bg: str | None = None,
              fg: str | None = None, size: int = 10, bold: bool = False,
              **kwargs) -> tk.Label:
        c = self.colors
        return tk.Label(parent, text=value, bg=bg or c["surface"], fg=fg or c["text"],
                        font=(self.font, size, "bold" if bold else "normal"), **kwargs)

    def _panel(self, parent: tk.Misc) -> tk.Frame:
        c = self.colors
        return tk.Frame(parent, bg=c["surface"], bd=0, highlightthickness=self._pixels(1),
                        highlightbackground=c["border"])

    def _build_ui(self) -> None:
        c = self.colors
        px = self._pixels
        outer = tk.Frame(self.root, bg=c["background"], padx=px(14), pady=px(12))
        outer.pack(fill="both", expand=True)

        header = tk.Frame(outer, bg=c["background"])
        header.pack(fill="x", pady=(0, px(9)))
        title = self._text(header, "GoldenRatio", size=19, bold=True,
                           bg=c["background"])
        title.pack(side="left")
        help_button = tk.Button(header, text="?", command=self._help,
                                font=(self.font, 11, "bold"), bg=c["surface_alt"],
                                fg=c["text"], activebackground=c["accent"],
                                activeforeground=c["accent_text"], relief="flat", bd=0,
                                cursor="hand2", width=3)
        help_button.pack(side="right", padx=(px(8), px(2)), pady=px(2))
        self._text(outer, "比率 1 : r の相手の数値（x）を計算", size=9,
                   bg=c["background"], fg=c["muted"]).pack(anchor="w", pady=(0, px(11)))

        control = self._panel(outer)
        control.pack(fill="x", pady=(0, px(10)))
        area = tk.Frame(control, bg=c["surface"], padx=px(12), pady=px(11))
        area.pack(fill="x")
        top = tk.Frame(area, bg=c["surface"])
        top.pack(fill="x")
        self._text(top, "入力値", bold=True, size=11).pack(side="left", padx=(0, px(9)))
        self.input_entry = tk.Entry(top, textvariable=self.input_var, justify="right",
                                    width=11, bg=FIELD_BG, fg=FIELD_FG,
                                    insertbackground=FIELD_FG, selectbackground="#C9E7E5",
                                    selectforeground=FIELD_FG,
                                    font=(self.font, 18, "bold"), relief="flat", bd=px(4),
                                    highlightbackground=FIELD_BORDER,
                                    highlightcolor=c["accent"], highlightthickness=px(1))
        self.input_entry.pack(side="left", fill="x", expand=True, ipady=px(1))
        self.calc_button = ttk.Button(top, text="計算  (Enter)", style="G.TButton",
                                      width=14, command=self.calculate)
        self.calc_button.pack(side="right", padx=(px(9), 0))
        bottom = tk.Frame(area, bg=c["surface"])
        bottom.pack(fill="x", pady=(px(10), 0))
        self._text(bottom, "小数点以下", size=9, fg=c["muted"]).pack(side="left")
        self.digits_combo = ttk.Combobox(bottom, textvariable=self.digits_var,
                                         values=("0", "1", "2", "3", "4"),
                                         state="readonly", width=3, justify="center",
                                         style="G.TCombobox")
        self.digits_combo.pack(side="left", padx=(px(6), 0))
        self.digits_combo.bind("<<ComboboxSelected>>", self._on_digits_changed)
        self._text(bottom, "Enterキーでも計算できます", fg=c["muted"], size=9).pack(side="right")

        table = self._panel(outer)
        table.pack(fill="x")
        head = tk.Frame(table, bg=c["surface_alt"], padx=px(8), pady=px(8))
        head.pack(fill="x", padx=px(1), pady=(px(1), px(3)))
        self._configure_columns(head)
        self._text(head, "比率 (1 : r)", size=9, bold=True,
                   bg=c["surface_alt"]).grid(row=0, column=0, sticky="w", padx=(px(3), px(2)))
        self._heading_label(head, self.main_header_var, primary=True).grid(
            row=0, column=1, sticky="ew", padx=px(3))
        self._heading_label(head, self.other_header_var).grid(
            row=0, column=2, sticky="ew", padx=px(3))

        for i, ratio in enumerate(RATIOS):
            row_bg = c["surface"] if i % 2 == 0 else "#3C3C3C"
            line = tk.Frame(table, bg=row_bg, padx=px(8), pady=px(1))
            line.pack(fill="x", padx=px(1))
            self._configure_columns(line)
            names = tk.Frame(line, bg=row_bg)
            names.grid(row=0, column=0, sticky="w", padx=(px(3), px(2)))
            self._text(names, ratio.name, size=10, bold=True,
                       bg=row_bg).pack(side="left")
            self._text(names, f"{ratio.value:.3f}", size=8, fg=c["muted"],
                       bg=row_bg).pack(side="left", padx=(px(5), 0))
            main_var, other_var = tk.StringVar(), tk.StringVar()
            self.results.append((main_var, other_var))
            self._value_box(line, main_var, 1, primary=True)
            self._value_box(line, other_var, 2)

        footer = tk.Frame(outer, bg=c["background"])
        footer.pack(fill="x", pady=(px(11), 0))
        self.status_label = tk.Label(footer, textvariable=self.status_var,
                                     bg=c["background"], fg=c["muted"],
                                     anchor="w", justify="left", wraplength=px(425),
                                     font=(self.font, 9))
        self.status_label.pack(fill="x")

    def _configure_columns(self, container: tk.Frame) -> None:
        container.columnconfigure(0, minsize=self._pixels(132), weight=0)
        container.columnconfigure(1, minsize=self._pixels(133), weight=1)
        container.columnconfigure(2, minsize=self._pixels(133), weight=1)

    def _heading_label(self, parent: tk.Frame, text_var: tk.StringVar,
                       primary: bool = False) -> tk.Label:
        c = self.colors
        return tk.Label(parent, textvariable=text_var, bg=c["surface_alt"],
                        fg=c["text"] if primary else c["muted"],
                        font=(self.font, 11, "bold" if primary else "normal"),
                        anchor="center")

    def _value_box(self, parent: tk.Frame, value_var: tk.StringVar, column: int,
                   primary: bool = False) -> None:
        px = self._pixels
        frame = tk.Frame(parent, bg=self.colors["accent"] if primary else FIELD_BORDER,
                         padx=px(2 if primary else 1), pady=px(2 if primary else 1))
        frame.grid(row=0, column=column, sticky="ew", padx=px(3))
        value_label = tk.Label(frame, textvariable=value_var, bg=FIELD_BG, fg=FIELD_FG,
                               font=(self.font, 12 if primary else 11, "bold"),
                               anchor="e", padx=px(8), pady=px(2), cursor="hand2")
        value_label.pack(fill="both", expand=True)
        value_label.bind("<Button-1>", lambda _event, v=value_var: self.copy_value(v.get()))
        self.result_labels.append(value_label)

    def _update_headers(self) -> None:
        a, b = heading_for(self.input_var.get())
        self.main_header_var.set(a)
        self.other_header_var.set(b)

    def _on_input_changed(self) -> None:
        """入力変更後の旧計算結果を消し、表示と入力値の食い違いを防ぐ。"""
        self._update_headers()
        self._current_values.clear()
        for main_var, other_var in self.results:
            main_var.set("")
            other_var.set("")
        if self.input_var.get().strip():
            self.status_var.set("計算 (Enter)を押すと結果を表示します。")
        else:
            self.status_var.set("入力値を入力して、計算 (Enter)を押してください。")
        self.status_label.configure(fg=self.colors["muted"])

    def _on_digits_changed(self, _event: tk.Event) -> None:
        """入力値が未指定なら桁数を変更してもエラーを出さない。"""
        if self.input_var.get().strip():
            self.calculate()

    def _enter_to_calculate(self, event: tk.Event) -> str | None:
        if event.widget in (self.input_entry, self.calc_button):
            self.calculate()
            return "break"
        return None

    def calculate(self) -> None:
        try:
            value = parse_input(self.input_var.get())
            decimals = int(self.digits_var.get())
            if not (0 <= decimals <= 4):
                raise ValueError("小数点以下は0～4桁から選択してください。")
            pair_values = [calculate_pair(value, r.value) for r in RATIOS]
        except (ValueError, OverflowError) as exc:
            for main_var, other_var in self.results:
                main_var.set("—")
                other_var.set("—")
            self.status_var.set(f"入力エラー：{exc}")
            self.status_label.configure(fg="#FFA89F")
            return

        self._current_values = pair_values
        for (main_var, other_var), (divided, multiplied) in zip(self.results, pair_values):
            main_var.set(format_result(multiplied, decimals))
            other_var.set(format_result(divided, decimals))
        self.status_var.set("計算しました。数値をクリックするとコピーできます。")
        self.status_label.configure(fg=self.colors["muted"])

    def copy_value(self, shown: str) -> None:
        if not shown or shown == "—":
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(shown.replace(",", ""))
        self.status_var.set(f"コピーしました：{shown}")
        self.status_label.configure(fg=self.colors["muted"])

    def _help(self) -> None:
        messagebox.showinfo(
            "比率の見方",
            "黄金比（1 : 1.618）で入力値が100の場合\n\n"
            "100 : x  →  x = 100 × 1.618 = 161.80\n"
            "x : 100  →  x = 100 ÷ 1.618 ≒ 61.80\n\n"
            "左の結果が『入力値 : x』、右が『x : 入力値』です。\n"
            "結果をクリックすると数値をコピーできます。",
            parent=self.root,
        )


def main() -> None:
    enable_windows_dpi_awareness()
    root = tk.Tk()
    GoldenRatioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
