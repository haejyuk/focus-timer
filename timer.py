import tkinter as tk
from tkinter import simpledialog, messagebox
import math
import json
import os
import winsound
import threading
from datetime import date, datetime

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sessions.json")

# ── 토스 컬러 팔레트 ──
BG       = "#FFFFFF"   # 배경
SURFACE  = "#F2F4F6"   # 보조 면
TRACK    = "#E5E8EB"   # 링 트랙 / 비활성
BLUE     = "#3182F6"   # 토스 블루 (집중)
BLUE_DK  = "#1B64DA"   # 눌림
GREEN    = "#00C49A"   # 휴식
GREEN_DK = "#00A37F"
TEXT     = "#191F28"   # 진한 글자
SUB      = "#8B95A1"   # 보조 글자
DISABLED = "#C4C9D0"
FONT     = "Malgun Gothic"

# ── 기하 ──
SIZE     = 228
CX = CY  = SIZE // 2
R_OUTER  = 96
R_INNER  = 68


# ════════════════════════════════════════════════════════════════
#  커스텀 위젯: 둥근 버튼
# ════════════════════════════════════════════════════════════════
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command, bg, fg, hover=None,
                 width=120, height=52, radius=16, font_size=12):
        super().__init__(parent, width=width, height=height,
                         bg=parent.cget("bg"), highlightthickness=0, bd=0)
        self.command = command
        self.bg, self.fg = bg, fg
        self.hover = hover or bg
        self.radius, self.w, self.h = radius, width, height
        self.font = (FONT, font_size, "bold")
        self.text = text
        self.enabled = True
        self._draw(bg, fg)
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", lambda e: self.enabled and self._draw(self.hover, self.fg))
        self.bind("<Leave>", lambda e: self.enabled and self._draw(self.bg, self.fg))
        self.config(cursor="hand2")

    def _round_rect(self, x1, y1, x2, y2, r, **kw):
        pts = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2,
               x2-r, y2, x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1]
        return self.create_polygon(pts, smooth=True, **kw)

    def _draw(self, fill, fg):
        self.delete("all")
        self._round_rect(1, 1, self.w-1, self.h-1, self.radius,
                         fill=fill, outline=fill)
        self.create_text(self.w//2, self.h//2, text=self.text,
                         fill=fg, font=self.font)

    def _click(self, _):
        if self.enabled and self.command:
            self.command()

    def set_text(self, t):
        self.text = t
        self._draw(self.bg, self.fg)

    def set_colors(self, bg, fg, hover=None):
        self.bg, self.fg, self.hover = bg, fg, (hover or bg)
        self._draw(bg, fg)

    def set_enabled(self, on):
        self.enabled = on
        if on:
            self.config(cursor="hand2")
            self._draw(self.bg, self.fg)
        else:
            self.config(cursor="arrow")
            self._draw(SURFACE, DISABLED)


# ════════════════════════════════════════════════════════════════
#  커스텀 위젯: 둥근 슬라이더 (토스 느낌)
# ════════════════════════════════════════════════════════════════
class TossSlider(tk.Canvas):
    def __init__(self, parent, frm, to, command, width=300, height=40):
        super().__init__(parent, width=width, height=height,
                         bg=parent.cget("bg"), highlightthickness=0, bd=0)
        self.frm, self.to = frm, to
        self.command = command
        self.w, self.h = width, height
        self.pad = 18
        self.cy = height // 2
        self.value = frm
        self.enabled = True
        self.bind("<Button-1>", self._on_drag)
        self.bind("<B1-Motion>", self._on_drag)
        self._draw()

    def _val_to_x(self, v):
        frac = (v - self.frm) / (self.to - self.frm)
        return self.pad + frac * (self.w - 2*self.pad)

    def _draw(self):
        self.delete("all")
        x1, x2 = self.pad, self.w - self.pad
        hx = self._val_to_x(self.value)
        # 트랙
        self.create_line(x1, self.cy, x2, self.cy, fill=TRACK,
                         width=8, capstyle="round")
        # 채움
        fill_c = BLUE if self.enabled else TRACK
        self.create_line(x1, self.cy, hx, self.cy, fill=fill_c,
                         width=8, capstyle="round")
        # 핸들 그림자 + 원
        r = 13
        self.create_oval(hx-r, self.cy-r+2, hx+r, self.cy+r+2,
                         fill="#E5E8EB", outline="")
        self.create_oval(hx-r, self.cy-r, hx+r, self.cy+r,
                         fill=BG, outline=TRACK, width=1)
        self.create_oval(hx-5, self.cy-5, hx+5, self.cy+5,
                         fill=(BLUE if self.enabled else DISABLED), outline="")

    def _on_drag(self, e):
        if not self.enabled:
            return
        x1, x2 = self.pad, self.w - self.pad
        frac = max(0.0, min(1.0, (e.x - x1) / (x2 - x1)))
        v = round(self.frm + frac * (self.to - self.frm))
        if v != self.value:
            self.value = v
            self._draw()
            if self.command:
                self.command(v)
        else:
            self._draw()

    def set(self, v, fire=False):
        self.value = max(self.frm, min(self.to, int(v)))
        self._draw()
        if fire and self.command:
            self.command(self.value)

    def set_enabled(self, on):
        self.enabled = on
        self._draw()


# ════════════════════════════════════════════════════════════════
#  데이터
# ════════════════════════════════════════════════════════════════
def load_log():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_session(task, minutes):
    log = load_log()
    today = str(date.today())
    log.setdefault(today, []).append(
        {"task": task, "minutes": minutes,
         "at": datetime.now().strftime("%H:%M")})
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)


def beep_done():
    threading.Thread(target=lambda: [winsound.Beep(f, 180)
                     for f in [784, 988, 1175, 988, 784]], daemon=True).start()


def beep_tick():
    threading.Thread(target=lambda: winsound.Beep(880, 60), daemon=True).start()


# ════════════════════════════════════════════════════════════════
#  앱
# ════════════════════════════════════════════════════════════════
class TimerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Focus")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)
        self._center_window(300, 520)

        self.set_min      = 25
        self.total_sec    = 25 * 60
        self.remain_sec   = 25 * 60
        self.running      = False
        self.break_mode   = False
        self.task         = ""
        self.display_text = "25:00"
        self.hint_text    = "돌리거나 밀어서 시간을 정하세요"
        self._job         = None
        self._syncing     = False
        self.mini         = None

        self._build_ui()
        self._build_mini()
        self._set_minutes(25)

        # 최소화 / 복귀 감지
        self.root.bind("<Unmap>", self._on_unmap)
        self.root.bind("<Map>", self._on_map)

    def _center_window(self, w, h):
        self.root.update_idletasks()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    # ── UI ──────────────────────────────────────────────────────
    def _build_ui(self):
        self.lbl_task = tk.Label(self.root, text="집중 타이머",
                                 font=(FONT, 14, "bold"), fg=TEXT, bg=BG)
        self.lbl_task.pack(pady=(14, 1))

        self.lbl_mode = tk.Label(self.root, text="",
                                 font=(FONT, 9), fg=SUB, bg=BG)
        self.lbl_mode.pack(pady=(0, 4))

        self.canvas = tk.Canvas(self.root, width=SIZE, height=SIZE,
                                bg=BG, highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_dial)
        self.canvas.bind("<B1-Motion>", self._on_dial)

        # 프리셋 (둥근 알약 버튼)
        pf = tk.Frame(self.root, bg=BG)
        pf.pack(pady=(8, 2))
        for label, m in [("25분", 25), ("30분", 30), ("50분", 50), ("1시간", 60)]:
            RoundedButton(pf, label, lambda mm=m: self._set_minutes(mm),
                          bg=SURFACE, fg=TEXT, hover=TRACK,
                          width=56, height=32, radius=16, font_size=9
                          ).pack(side="left", padx=3)

        # 슬라이더
        sf = tk.Frame(self.root, bg=BG)
        sf.pack(pady=(8, 0), fill="x", padx=26)
        self.slider = TossSlider(sf, 1, 60, self._on_slider, width=240, height=34)
        self.slider.pack()
        self.slider.set(25)

        # 직접 입력 링크
        self.lbl_custom = tk.Label(self.root, text="직접 입력하기",
                                   font=(FONT, 9, "underline"),
                                   fg=SUB, bg=BG, cursor="hand2")
        self.lbl_custom.pack(pady=(1, 1))
        self.lbl_custom.bind("<Button-1>", lambda e: self._ask_custom())

        # 컨트롤
        cf = tk.Frame(self.root, bg=BG)
        cf.pack(pady=(12, 0))
        self.btn_start = RoundedButton(cf, "시작하기", self._on_start,
                                       bg=BLUE, fg="#FFFFFF", hover=BLUE_DK,
                                       width=132, height=44, radius=15, font_size=12)
        self.btn_start.pack(side="left", padx=4)
        self.btn_stop = RoundedButton(cf, "중단", self._on_stop,
                                      bg=SURFACE, fg=TEXT, hover=TRACK,
                                      width=66, height=44, radius=15, font_size=11)
        self.btn_stop.pack(side="left", padx=4)
        self.btn_stop.set_enabled(False)

        # 기록 보기 링크
        self.lbl_stats = tk.Label(self.root, text="집중 기록 보기",
                                  font=(FONT, 9), fg=SUB, bg=BG, cursor="hand2")
        self.lbl_stats.pack(pady=(10, 0))
        self.lbl_stats.bind("<Button-1>", lambda e: self._show_stats())

    # ── 미니 팝업 (최소화 시 우측 하단) ─────────────────────────
    def _build_mini(self):
        self.mini = tk.Toplevel(self.root)
        self.mini.overrideredirect(True)
        self.mini.attributes("-topmost", True)
        self.mini.configure(bg=BLUE)
        self.mini.withdraw()

        self.mini_time = tk.Label(self.mini, text="00:00",
                                  font=(FONT, 19, "bold"),
                                  fg="#FFFFFF", bg=BLUE)
        self.mini_time.pack(padx=16, pady=(8, 0))
        self.mini_sub = tk.Label(self.mini, text="",
                                 font=(FONT, 8),
                                 fg="#D6E4FF", bg=BLUE)
        self.mini_sub.pack(padx=16, pady=(0, 8))

        # 클릭하면 원래 창으로 복귀
        for w in (self.mini, self.mini_time, self.mini_sub):
            w.bind("<Button-1>", self._restore)
            w.config(cursor="hand2")

    def _show_mini(self):
        self._update_mini()
        self.mini.update_idletasks()
        w = max(150, self.mini.winfo_reqwidth())
        h = self.mini.winfo_reqheight()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = sw - w - 24
        y = sh - h - 64            # 작업표시줄 위
        self.mini.geometry(f"{w}x{h}+{x}+{y}")
        self.mini.deiconify()
        self.mini.lift()
        self.mini.attributes("-topmost", True)

    def _hide_mini(self):
        if self.mini:
            self.mini.withdraw()

    def _update_mini(self):
        if not self.mini:
            return
        color = GREEN if self.break_mode else BLUE
        self.mini.configure(bg=color)
        self.mini_time.configure(bg=color, text=self.display_text)
        sub_color = "#CFF8EC" if self.break_mode else "#D6E4FF"
        if self.running or 0 < self.remain_sec < self.total_sec:
            elapsed = (self.total_sec - self.remain_sec) // 60
            if self.break_mode:
                txt = f"휴식 · {elapsed}분 지남"
            else:
                txt = f"{self.task or '집중'} · {elapsed}분 지남"
        else:
            txt = "대기 중 · 클릭해서 열기"
        self.mini_sub.configure(bg=color, fg=sub_color, text=txt)

    def _on_unmap(self, e):
        if e.widget is self.root and self.root.state() == "iconic":
            self._show_mini()

    def _on_map(self, e):
        if e.widget is self.root:
            self._hide_mini()

    def _restore(self, _=None):
        self._hide_mini()
        self.root.deiconify()
        self.root.state("normal")
        self.root.lift()
        self.root.focus_force()

    # ── 링 그리기 ───────────────────────────────────────────────
    def _draw_ring(self, fraction, color=BLUE):
        self.canvas.delete("all")
        self._arc(0, 1.0, TRACK)
        if fraction > 0:
            self._arc(0, fraction, color)
        self.canvas.create_oval(CX-R_INNER, CY-R_INNER, CX+R_INNER, CY+R_INNER,
                                fill=BG, outline=BG)
        # 눈금 (아주 옅게)
        for i in range(60):
            a = math.radians(i*6 - 90)
            major = i % 5 == 0
            r1 = R_OUTER + 4
            r2 = R_OUTER + (11 if major else 8)
            self.canvas.create_line(
                CX+r1*math.cos(a), CY+r1*math.sin(a),
                CX+r2*math.cos(a), CY+r2*math.sin(a),
                fill=("#C4C9D0" if major else "#E5E8EB"),
                width=(2 if major else 1))
        # 가운데 텍스트
        self.canvas.create_text(CX, CY-4, text=self.display_text,
                                fill=TEXT, font=(FONT, 34, "bold"))
        if not self.running and self.hint_text:
            self.canvas.create_text(CX, CY+30, text=self.hint_text,
                                    fill=SUB, font=(FONT, 8))

    def _arc(self, s, e, color):
        ext = (e - s) * 360
        if abs(ext) < 0.1:
            return
        self.canvas.create_arc(CX-R_OUTER, CY-R_OUTER, CX+R_OUTER, CY+R_OUTER,
                               start=-(s*360 - 90 + ext), extent=ext,
                               fill=color, outline=color, style="pieslice")

    # ── 시간 설정 ───────────────────────────────────────────────
    def _set_minutes(self, m, from_slider=False):
        if self.running:
            return
        m = max(1, min(60, int(round(m))))
        self.set_min, self.total_sec, self.remain_sec = m, m*60, m*60
        self.display_text = f"{m:02d}:00"
        if not from_slider:
            self._syncing = True
            self.slider.set(m)
            self._syncing = False
        self.lbl_mode.config(
            text=f"{m}분 집중  ·  {5 if m <= 25 else 10}분 휴식", fg=SUB)
        self._draw_ring(m/60.0, BLUE)

    def _on_slider(self, val):
        if self._syncing or self.running:
            return
        self._set_minutes(val, from_slider=True)

    def _on_dial(self, e):
        if self.running:
            return
        dx, dy = e.x - CX, e.y - CY
        if dx*dx + dy*dy < 500:
            return
        clock = (math.degrees(math.atan2(dy, dx)) + 90) % 360
        self._set_minutes(max(1, round(clock/6.0)))

    def _ask_custom(self):
        if self.running:
            return
        s = simpledialog.askstring("직접 입력", "집중 시간 (1~60분):",
                                   initialvalue=str(self.set_min), parent=self.root)
        if s is None:
            return
        try:
            self._set_minutes(int(s))
        except ValueError:
            messagebox.showwarning("입력 오류", "숫자를 입력해주세요.", parent=self.root)

    # ── 시작 / 일시정지 / 재개 ──────────────────────────────────
    def _on_start(self):
        if self.running:
            self.running = False
            if self._job:
                self.root.after_cancel(self._job)
            self.btn_start.set_text("이어서 하기")
            self.hint_text = "잠시 멈췄어요"
            self._draw_ring(self.remain_sec/3600.0,
                            GREEN if self.break_mode else BLUE)
            return

        if 0 < self.remain_sec < self.total_sec:
            self.running = True
            self.btn_start.set_text("일시정지")
            self.hint_text = ""
            self._tick()
            return

        task = simpledialog.askstring("작업 이름", "어떤 작업에 집중할까요?",
                                      parent=self.root)
        if task is None:
            return
        self.task = task.strip() or "작업"
        self.break_mode = False
        self.total_sec = self.remain_sec = self.set_min * 60
        self.hint_text = ""
        self.lbl_task.config(text=self.task)
        self.lbl_mode.config(text=f"{self.set_min}분 집중 중", fg=BLUE)
        self.btn_start.set_text("일시정지")
        self.btn_stop.set_enabled(True)
        self.slider.set_enabled(False)
        self.running = True
        self._tick()

    def _on_stop(self):
        if not self.btn_stop.enabled:
            return
        if messagebox.askyesno("세션 중단", "지금 세션을 중단할까요?", parent=self.root):
            self._reset_state()

    def _reset_state(self):
        if self._job:
            self.root.after_cancel(self._job)
        self.running = self.break_mode = False
        self.task = ""
        self.hint_text = "돌리거나 밀어서 시간을 정하세요"
        self.lbl_task.config(text="집중 타이머")
        self.btn_start.set_text("시작하기")
        self.btn_stop.set_enabled(False)
        self.slider.set_enabled(True)
        self._set_minutes(self.set_min)

    # ── 타이머 루프 ─────────────────────────────────────────────
    def _tick(self):
        if not self.running:
            return
        if self.remain_sec <= 0:
            self._on_finish()
            return
        m, s = divmod(self.remain_sec, 60)
        self.display_text = f"{m:02d}:{s:02d}"
        self._draw_ring(self.remain_sec/3600.0, GREEN if self.break_mode else BLUE)
        if self.mini and self.mini.winfo_viewable():
            self._update_mini()
        if not self.break_mode and self.remain_sec <= 10:
            beep_tick()
        self.remain_sec -= 1
        self._job = self.root.after(1000, self._tick)

    def _on_finish(self):
        self.running = False
        self.display_text = "00:00"
        self._draw_ring(0)
        # 최소화 상태면 창을 복귀시켜 알림이 보이도록
        self._hide_mini()
        if self.root.state() == "iconic":
            self._restore()
        if not self.break_mode:
            fm = self.total_sec // 60
            save_session(self.task, fm)
            beep_done()
            br = 5 if fm <= 25 else 10
            if messagebox.askyesno(
                    "집중 완료",
                    f"'{self.task}'\n{fm}분 집중을 끝냈어요! 🎉\n\n{br}분 쉬었다 할까요?",
                    parent=self.root):
                self._start_break(br)
            else:
                self._reset_state()
        else:
            beep_done()
            messagebox.showinfo("휴식 끝", "잘 쉬었나요?\n다시 집중해봐요!", parent=self.root)
            self._reset_state()

    def _start_break(self, mins):
        self.break_mode = True
        self.total_sec = self.remain_sec = mins * 60
        self.hint_text = ""
        self.lbl_task.config(text="잠깐 휴식")
        self.lbl_mode.config(text=f"{mins}분 동안 쉬어요", fg=GREEN)
        self.btn_start.set_text("일시정지")
        self.btn_stop.set_enabled(True)
        self.running = True
        self._tick()

    # ── 기록 ────────────────────────────────────────────────────
    def _show_stats(self):
        log = load_log()
        win = tk.Toplevel(self.root)
        win.title("집중 기록")
        win.configure(bg=BG)
        win.resizable(False, False)
        w, h = 380, 480
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        tk.Label(win, text="집중 기록", font=(FONT, 18, "bold"),
                 fg=TEXT, bg=BG).pack(pady=(24, 4))

        total_all = sum(s["minutes"] for d in log.values() for s in d)
        tk.Label(win, text=f"지금까지 총 {total_all}분 집중했어요",
                 font=(FONT, 11), fg=BLUE, bg=BG).pack(pady=(0, 10))

        frame = tk.Frame(win, bg=SURFACE)
        frame.pack(fill="both", expand=True, padx=20, pady=4)
        text = tk.Text(frame, bg=SURFACE, fg=TEXT, font=(FONT, 10),
                       relief="flat", wrap="word", pady=12, padx=14, bd=0)
        text.pack(fill="both", expand=True)

        if not log:
            text.insert("end", "아직 기록이 없어요.\n첫 집중을 시작해보세요!")
        else:
            for day in sorted(log.keys(), reverse=True)[:7]:
                sess = log[day]
                tot = sum(s["minutes"] for s in sess)
                text.insert("end", f"{day}   {len(sess)}회 · {tot}분\n", "header")
                for s in sess:
                    text.insert("end", f"   {s.get('at','')}   {s['task']}   {s['minutes']}분\n", "row")
                text.insert("end", "\n")
        text.tag_configure("header", foreground=TEXT, font=(FONT, 12, "bold"),
                           spacing3=4)
        text.tag_configure("row", foreground=SUB, spacing1=2)
        text.config(state="disabled")

        RoundedButton(win, "닫기", win.destroy, bg=BLUE, fg="#FFFFFF",
                      hover=BLUE_DK, width=120, height=48, radius=16,
                      font_size=12).pack(pady=16)


def main():
    root = tk.Tk()
    TimerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
