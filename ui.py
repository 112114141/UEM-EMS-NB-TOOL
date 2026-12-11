import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from datetime import datetime, timedelta
import threading
import time
import webbrowser
import platform
from grab_core import GrabCore


def _font(size, bold=False, underline=False):
    family = 'PingFang SC' if platform.system() == 'Darwin' else '微软雅黑'
    style = []
    if bold:
        style.append('bold')
    if underline:
        style.append('underline')
    return (family, size, ' '.join(style) if style else 'normal')


def _mono_font(size):
    return ('Menlo', size) if platform.system() == 'Darwin' else ('Consolas', size)


class CircularPicker(ttk.Frame):
    """循环滑动选择器：上下按钮/鼠标滚轮调节，数值循环（如 59->0->1）"""

    def __init__(self, master, max_val, initial=0, label=''):
        super().__init__(master)
        self.max_val = max_val
        self.value = int(initial) % (max_val + 1)
        self.var = tk.StringVar(value=f'{self.value:02d}')

        if label:
            ttk.Label(self, text=label, font=_font(8), foreground='gray').pack(side='top')
        self.btn_up = ttk.Button(self, text='▲', width=3, command=self._up)
        self.btn_up.pack(side='top')
        self.lbl = ttk.Label(
            self, textvariable=self.var, font=_mono_font(14),
            anchor='center', width=3, relief='sunken', padding=2
        )
        self.lbl.pack(side='top')
        self.btn_down = ttk.Button(self, text='▼', width=3, command=self._down)
        self.btn_down.pack(side='top')

        for w in (self, self.btn_up, self.lbl, self.btn_down):
            w.bind('<MouseWheel>', self._on_wheel)
            w.bind('<Button-4>', lambda e: self._down())
            w.bind('<Button-5>', lambda e: self._up())

    def _up(self):
        self.value = (self.value - 1) % (self.max_val + 1)
        self.var.set(f'{self.value:02d}')

    def _down(self):
        self.value = (self.value + 1) % (self.max_val + 1)
        self.var.set(f'{self.value:02d}')

    def _on_wheel(self, event):
        # 向上滚动 -> 数值+1；向下滚动 -> 数值-1
        if getattr(event, 'delta', 0) > 0:
            self._down()
        else:
            self._up()

    def get(self):
        return self.value

    def set(self, value):
        self.value = int(value) % (self.max_val + 1)
        self.var.set(f'{self.value:02d}')


class GrabUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('UEM Course Grabbing Tool')
        self.root.resizable(True, True)
        self.root.minsize(760, 620)
        self.core = None
        self.stop_flag = False
        self.grab_thread = None
        self.verify_thread = None
        self.fetch_thread = None
        self.refresh_core = None
        self._refresh_running = False
        self._stop_refresh = False
        self._refresh_fail_count = 0
        self._search_after_id = None
        self.grab_success = False
        self.all_courses = []
        self.course_data = []
        self.selected = set()
        self._build_ui()
        self._center_window()

    def _center_window(self):
        """默认全屏：立即铺满屏幕 + 窗口映射后延迟最大化（双保险）"""
        self.root.update_idletasks()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.root.geometry(f'{screen_w}x{screen_h}+0+0')
        self.root.after(100, self._apply_maximized)
        self.root.bind('<F11>', lambda e: self._toggle_fullscreen())

    def _apply_maximized(self):
        try:
            self.root.state('zoomed')
        except Exception:
            try:
                self.root.attributes('-zoomed', True)
            except Exception:
                pass

    def _toggle_fullscreen(self):
        try:
            current = bool(self.root.attributes('-fullscreen'))
            self.root.attributes('-fullscreen', not current)
        except Exception:
            pass

    def _build_ui(self):
        title_frame = tk.Frame(self.root)
        title_frame.pack(fill='x', pady=(10, 6))
        self.user_label = tk.Label(
            title_frame, text='', font=_font(11, bold=True), fg='#2980B9'
        )
        self.user_label.pack(side='right', padx=16)
        tk.Label(
            title_frame, text='应急管理大学教务管理系统抢课工具',
            font=_font(16, bold=True)
        ).pack(expand=True)

        info_frame = ttk.LabelFrame(self.root, text='选课信息', padding=10)
        info_frame.pack(fill='x', padx=12, pady=4)

        ttk.Label(info_frame, text='Cookie:').grid(
            row=0, column=0, sticky='nw', pady=2
        )
        cookie_inner = ttk.Frame(info_frame)
        cookie_inner.grid(row=0, column=1, columnspan=3, sticky='we', pady=2)
        self.cookie_text = tk.Text(
            cookie_inner, height=3, width=72, wrap='none',
            font=_mono_font(8), relief='sunken', borderwidth=1
        )
        cookie_scroll = ttk.Scrollbar(
            cookie_inner, orient='horizontal',
            command=self.cookie_text.xview
        )
        self.cookie_text.configure(xscrollcommand=cookie_scroll.set)
        self.cookie_text.pack(side='left', fill='x', expand=True)
        cookie_scroll.pack(side='left', fill='y')

        action_frame = ttk.Frame(info_frame)
        action_frame.grid(row=1, column=1, columnspan=3, sticky='we', pady=(4, 0))
        self.verify_btn = ttk.Button(
            action_frame, text='验证Cookie', command=self.verify_cookie, width=12
        )
        self.verify_btn.pack(side='left')
        self.verify_var = tk.StringVar(value='')
        ttk.Label(action_frame, textvariable=self.verify_var,
                  font=_font(9)).pack(side='left', padx=(8, 16))

        self.fetch_btn = ttk.Button(
            action_frame, text='拉取课程', command=self.fetch_courses, width=12
        )
        self.fetch_btn.pack(side='left')
        ttk.Label(action_frame, text='搜索:').pack(side='left', padx=(16, 2))
        self.search_entry = ttk.Entry(action_frame, width=16)
        self.search_entry.pack(side='left')
        self.search_entry.bind('<KeyRelease>', self._on_search_key)

        self.fetch_status_var = tk.StringVar(value='填写 Cookie 后点「拉取课程」获取全部课程')
        ttk.Label(info_frame, textvariable=self.fetch_status_var,
                  font=_font(9)).grid(row=2, column=1, columnspan=3, sticky='w', pady=(4, 0))

        course_frame = ttk.LabelFrame(
            self.root,
            text='课程列表（点击「选」列勾选要抢的课程，可多选，勾哪个抢哪个）',
            padding=10
        )
        course_frame.pack(fill='both', expand=True, padx=12, pady=4)

        tools_frame = ttk.Frame(course_frame)
        tools_frame.pack(fill='x', pady=(0, 4))
        ttk.Button(tools_frame, text='全选', width=8,
                   command=self._select_all).pack(side='left')
        ttk.Button(tools_frame, text='清空', width=8,
                   command=self._clear_selection).pack(side='left', padx=6)
        ttk.Button(tools_frame, text='刷新余量', width=10,
                   command=self.refresh_remaining).pack(side='left', padx=6)
        ttk.Label(tools_frame, text='（余量显示「-」表示未查询，勾选后点「刷新余量」查实时）',
                  font=_font(8), foreground='gray').pack(side='left', padx=(8, 0))

        list_inner = ttk.Frame(course_frame)
        list_inner.pack(fill='both', expand=True)

        self.course_tree = ttk.Treeview(
            list_inner,
            columns=('sel', 'sn', 'assign', 'remain', 'capacity'),
            show='tree headings',
            height=9
        )
        self.course_tree.heading('#0', text='课程名')
        self.course_tree.heading('sel', text='选')
        self.course_tree.heading('sn', text='班号')
        self.course_tree.heading('assign', text='教师/时间')
        self.course_tree.heading('remain', text='余量')
        self.course_tree.heading('capacity', text='容量')
        self.course_tree.column('#0', width=160, anchor='w')
        self.course_tree.column('sel', width=40, anchor='center')
        self.course_tree.column('sn', width=55, anchor='center')
        self.course_tree.column('assign', width=300, anchor='w')
        self.course_tree.column('remain', width=55, anchor='center')
        self.course_tree.column('capacity', width=55, anchor='center')
        self.course_tree.tag_configure('sel_row', background='#d4edda')
        self.course_tree.pack(side='left', fill='both', expand=True)
        course_scroll = ttk.Scrollbar(
            list_inner, orient='vertical',
            command=self.course_tree.yview
        )
        self.course_tree.configure(yscrollcommand=course_scroll.set)
        course_scroll.pack(side='right', fill='y')
        self.course_tree.bind('<Button-1>', self._on_tree_click)
        self.course_tree.bind('<<TreeviewSelect>>',
            lambda e: self.course_tree.selection_set(()))

        time_frame = ttk.LabelFrame(self.root, text='时间设置', padding=10)
        time_frame.pack(fill='x', padx=12, pady=4)

        ttk.Label(time_frame, text='开放时间:').grid(
            row=0, column=0, sticky='w', pady=2
        )
        self.date_entry = ttk.Entry(time_frame, width=12)
        self.date_entry.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.date_entry.grid(row=0, column=1, sticky='w', pady=2)

        pick_frame = ttk.Frame(time_frame)
        pick_frame.grid(row=0, column=2, sticky='w', padx=(8, 0))
        now = datetime.now()
        self.hour_picker = CircularPicker(pick_frame, 23, initial=now.hour, label='时')
        self.hour_picker.pack(side='left', padx=1)
        ttk.Label(pick_frame, text=':', font=_mono_font(14)).pack(side='left', padx=1)
        self.minute_picker = CircularPicker(pick_frame, 59, initial=now.minute, label='分')
        self.minute_picker.pack(side='left', padx=1)
        ttk.Label(pick_frame, text=':', font=_mono_font(14)).pack(side='left', padx=1)
        self.second_picker = CircularPicker(pick_frame, 59, initial=now.second, label='秒')
        self.second_picker.pack(side='left', padx=1)

        btn_frame = ttk.Frame(time_frame)
        btn_frame.grid(row=0, column=3, sticky='w', padx=(12, 0))
        ttk.Button(btn_frame, text='1分钟后', width=8,
                   command=lambda: self._quick_time(1)).pack(side='left', padx=2)
        ttk.Button(btn_frame, text='5分钟后', width=8,
                   command=lambda: self._quick_time(5)).pack(side='left', padx=2)
        ttk.Button(btn_frame, text='清空', width=6,
                   command=self._clear_time).pack(side='left', padx=2)

        ttk.Label(
            time_frame,
            text='日期默认今天；时/分/秒用上下箭头或鼠标滚轮循环选择',
            font=_font(8), foreground='gray'
        ).grid(row=1, column=1, columnspan=3, sticky='w')

        ttk.Label(time_frame, text='提前量(秒):').grid(
            row=2, column=0, sticky='w', pady=(6, 2)
        )
        self.advance_entry = ttk.Entry(time_frame, width=8)
        self.advance_entry.insert(0, '10')
        self.advance_entry.grid(row=2, column=1, sticky='w', pady=(6, 2))

        ctrl_frame = ttk.Frame(self.root)
        ctrl_frame.pack(fill='x', padx=12, pady=6)

        self.start_btn = ttk.Button(ctrl_frame, text='开始抢课', command=self.start_grab)
        self.start_btn.pack(side='left', padx=(0, 10))
        self.stop_btn = ttk.Button(ctrl_frame, text='停止', command=self.stop_grab, state='disabled')
        self.stop_btn.pack(side='left', padx=10)

        self.status_var = tk.StringVar(value='待机')
        ttk.Label(ctrl_frame, textvariable=self.status_var,
                  font=_font(10, bold=True)).pack(side='right')

        # 底部水印（先 pack 到底部，避免被日志区挤出可视区域）
        watermark_frame = tk.Frame(self.root)
        watermark_frame.pack(side='bottom', fill='x', pady=(0, 4))
        watermark_inner = tk.Frame(watermark_frame)
        watermark_inner.pack(side='right', padx=12)
        tk.Label(watermark_inner, text='made by ',
                 font=_font(8), fg='gray').pack(side='left')
        link_label = tk.Label(watermark_inner, text='112114141',
                 font=_font(8, underline=True), fg='blue',
                 cursor='hand2')
        link_label.pack(side='left')
        link_label.bind('<Button-1>',
            lambda e: webbrowser.open('https://github.com/112114141'))
        tk.Label(watermark_inner, text='[左晟宇] with ❤️',
                 font=_font(8), fg='gray').pack(side='left')

        log_header = ttk.Frame(self.root)
        log_header.pack(fill='x', padx=12)
        ttk.Label(log_header, text='日志', font=_font(9, bold=True)).pack(side='left')
        ttk.Button(log_header, text='清空', command=self.clear_log).pack(side='right')

        self.log_text = scrolledtext.ScrolledText(
            self.root, width=100, height=10, font=_mono_font(9),
            state='disabled'
        )
        self.log_text.pack(fill='both', expand=True, padx=12, pady=(2, 4))

        self.log_text.tag_config('success', foreground='#27AE60')
        self.log_text.tag_config('error', foreground='#E74C3C')
        self.log_text.tag_config('warning', foreground='#E67E22')
        self.log_text.tag_config('info', foreground='#2980B9')

    @staticmethod
    def _key(c):
        return (c['name'], c['sn'])

    def _on_search_key(self, event):
        """搜索框输入防抖：300ms 内只触发一次过滤"""
        if self._search_after_id:
            try:
                self.root.after_cancel(self._search_after_id)
            except Exception:
                pass
        self._search_after_id = self.root.after(300, self._apply_filter)

    def _apply_filter(self):
        self._search_after_id = None
        kw = self.search_entry.get().strip()
        if kw:
            self.course_data = [
                c for c in self.all_courses
                if kw in c['name'] or kw in c['sn'] or kw in c.get('assign', '')
            ]
        else:
            self.course_data = list(self.all_courses)

        self.course_tree.delete(*self.course_tree.get_children())
        for i, c in enumerate(self.course_data):
            key = self._key(c)
            is_sel = key in self.selected
            self.course_tree.insert(
                '', 'end',
                text=c['name'],
                values=(
                    '☑' if is_sel else '☐',
                    c['sn'], c['assign'],
                    '-' if c['remaining'] < 0 else c['remaining'],
                    c['capacity']
                ),
                iid=str(i),
                tags=('sel_row',) if is_sel else ()
            )
        self.fetch_status_var.set(
            f'显示 {len(self.course_data)} / {len(self.all_courses)} 个教学班'
        )

    def _on_tree_click(self, event):
        region = self.course_tree.identify('region', event.x, event.y)
        if region not in ('tree', 'cell'):
            return
        item = self.course_tree.identify_row(event.y)
        if not item:
            return
        col = self.course_tree.identify_column(event.x)
        if col != '#1':
            return
        idx = self.course_tree.index(item)
        if idx >= len(self.course_data):
            return

        c = self.course_data[idx]
        key = self._key(c)
        vals = list(self.course_tree.item(item, 'values'))

        if key in self.selected:
            self.selected.discard(key)
            vals[0] = '☐'
            self.course_tree.item(item, values=vals, tags=())
        else:
            self.selected.add(key)
            vals[0] = '☑'
            self.course_tree.item(item, values=vals, tags=('sel_row',))

    def _select_all(self):
        for c in self.course_data:
            self.selected.add(self._key(c))
        self._apply_filter()

    def _clear_selection(self):
        self.selected.clear()
        self._apply_filter()

    def _get_log_tag(self, msg):
        if '✅' in msg or '成功' in msg:
            return 'success'
        if '✗' in msg or '失败' in msg or '过期' in msg:
            return 'error'
        if '⚠' in msg:
            return 'warning'
        if '✓' in msg or '>>>' in msg:
            return 'info'
        return 'normal'

    def _update_status(self, msg):
        if '倒计时' in msg:
            self.status_var.set('倒计时中')
        elif '开始秒抢' in msg:
            self.status_var.set('秒抢中')
        elif '抢课成功' in msg:
            self.status_var.set('已完成 ✅')
        elif '已停止' in msg:
            self.status_var.set('已停止')

    def append_log(self, msg):
        self.log_text.config(state='normal')
        tag = self._get_log_tag(msg)
        self.log_text.insert('end', msg + '\n', tag)
        self.log_text.see('end')
        lines = int(self.log_text.index('end-1c').split('.')[0])
        if lines > 500:
            self.log_text.delete('1.0', f'{lines - 500}.0')
        self.log_text.config(state='disabled')
        self._update_status(msg)

    def log(self, msg):
        self.root.after(0, lambda: self.append_log(msg))

    def clear_log(self):
        self.log_text.config(state='normal')
        self.log_text.delete('1.0', 'end')
        self.log_text.config(state='disabled')

    def _get_cookie(self):
        cookie = self.cookie_text.get('1.0', 'end-1c').strip()
        cookie = cookie.replace('\n', '').replace('\r', '').replace('\t', '')
        if cookie and '=' not in cookie:
            cookie = f'EXESAC.SAAS.SessionId={cookie}'
        return cookie

    def verify_cookie(self):
        cookie = self._get_cookie()
        if not cookie:
            messagebox.showwarning('提示', '请填写 Cookie')
            return
        self.verify_btn.config(state='disabled')
        self.verify_var.set('验证中...')
        self.verify_thread = threading.Thread(
            target=self._run_verify, args=(cookie,), daemon=True
        )
        self.verify_thread.start()

    def _run_verify(self, cookie):
        try:
            core = GrabCore(cookie)
            ok = core.check_cookie()
            if ok:
                name = core.get_student_name()
                self.root.after(0, lambda: self._on_verify_done(True, '✓ 有效', name))
            else:
                self.root.after(0, lambda: self._on_verify_done(False, '✗ 已过期', ''))
        except Exception as e:
            self.root.after(0, lambda: self._on_verify_done(False, f'✗ 错误: {e}', ''))

    def _on_verify_done(self, ok, msg, name=''):
        self.verify_btn.config(state='normal')
        self.verify_var.set(msg)
        if ok and name:
            self.user_label.config(text=f'你好，{name}')
        elif not ok:
            self.user_label.config(text='')

    def fetch_courses(self):
        cookie = self._get_cookie()
        if not cookie:
            messagebox.showwarning('提示', '请填写 Cookie')
            return
        self.fetch_btn.config(state='disabled')
        self.fetch_status_var.set('正在拉取课程...')
        self.fetch_thread = threading.Thread(
            target=self._run_fetch, args=(cookie,), daemon=True
        )
        self.fetch_thread.start()

    def _run_fetch(self, cookie):
        try:
            core = GrabCore(
                cookie, log_func=self.log,
                alert_func=self._alert_cookie_expired
            )
            ok, result = core.load_all_courses()
            if not ok:
                self.root.after(0, lambda: self._on_fetch_done(False, None, result, None))
                return

            announce_time = core.get_announcement_time()
            # 1. 课程列表立即显示（余量先显示"-"），不等待余量查询
            self.root.after(0, lambda: self._on_fetch_done(True, result, '', core, announce_time))

            # 2. 后台流式查询余量：拉一个更新一个
            self.root.after(0, lambda: self.fetch_status_var.set(
                f'✓ 已显示 {len(result)} 个教学班，正在后台查询余量（拉一个更新一个）...'
            ))

            def on_progress(done, total, updated):
                if self._stop_refresh:
                    return
                if updated:
                    self.root.after(0, lambda u=updated: self._update_rows(u))
                if done % 10 == 0 or done == total:
                    self.root.after(0, lambda d=done, t=total: self.fetch_status_var.set(
                        f'正在查询余量 {d}/{t} 个课程号...'
                    ))

            core.batch_query_courses(result, max_workers=5, progress=on_progress)
            self.root.after(0, lambda: self.fetch_status_var.set(
                '✓ 余量查询完成'
            ))
        except Exception as e:
            self.root.after(0, lambda: self._on_fetch_done(False, None, f'异常: {e}', None))

    def _on_fetch_done(self, ok, courses, msg, core=None, announce_time=None):
        self.fetch_btn.config(state='normal')
        if not ok:
            self.fetch_status_var.set(f'✗ {msg}')
            return
        self.all_courses = courses
        self.selected.clear()
        self.refresh_core = core
        self._apply_filter()
        if announce_time:
            self._set_time_input(announce_time)
            self.fetch_status_var.set(
                f'✓ 已拉取 {len(courses)} 个教学班，公告时间 '
                f'{announce_time.strftime("%m-%d %H:%M")} 已填入，余量后台查询中...'
            )
        else:
            self.fetch_status_var.set(
                f'✓ 已拉取 {len(courses)} 个教学班，余量后台查询中...'
            )


    def _update_rows(self, courses):
        """只更新指定课程对应的表格行（流式余量更新用）"""
        key_index = {self._key(c): i for i, c in enumerate(self.course_data)}
        items = self.course_tree.get_children()
        for c in courses:
            idx = key_index.get(self._key(c))
            if idx is not None and idx < len(items):
                vals = list(self.course_tree.item(items[idx], 'values'))
                vals[3] = '-' if c['remaining'] < 0 else c['remaining']
                vals[4] = c['capacity']
                self.course_tree.item(items[idx], values=vals)

    def _refresh_selected_once(self):
        """抢到后刷新已选课程的余量（只执行一次）"""
        if not self.selected or not self.refresh_core or self._refresh_running:
            return
        courses = [c for c in self.all_courses if self._key(c) in self.selected]
        if not courses:
            return
        self._refresh_running = True
        threading.Thread(
            target=self._bg_refresh_once, args=(courses,), daemon=True
        ).start()

    def _bg_refresh_once(self, courses):
        try:
            if self.refresh_core:
                self.refresh_core._refresh_course_data(courses, quiet=True)
        except Exception:
            pass
        finally:
            self._refresh_running = False
            self.root.after(0, self._refresh_display_values)

    def _refresh_display_values(self):
        items = self.course_tree.get_children()
        for i, cd in enumerate(self.course_data):
            if i < len(items):
                vals = list(self.course_tree.item(items[i], 'values'))
                vals[3] = '-' if cd['remaining'] < 0 else cd['remaining']
                vals[4] = cd['capacity']
                self.course_tree.item(items[i], values=vals)

    def refresh_remaining(self):
        cookie = self._get_cookie()
        if not cookie:
            messagebox.showwarning('提示', '请填写 Cookie')
            return
        courses = [c for c in self.all_courses if self._key(c) in self.selected]
        if not courses:
            messagebox.showwarning('提示', '请先勾选课程')
            return
        self.fetch_btn.config(state='disabled')
        self.fetch_status_var.set('正在查询实时余量...')
        self.fetch_thread = threading.Thread(
            target=self._run_refresh_remaining, args=(cookie, courses), daemon=True
        )
        self.fetch_thread.start()

    def _run_refresh_remaining(self, cookie, courses):
        try:
            core = GrabCore(
                cookie, log_func=self.log,
                alert_func=self._alert_cookie_expired
            )
            r = core._start_select()
            if r['status'] != 'success':
                msg = f'选课未开放：{r["message"]}'
                self.root.after(0, lambda: self._on_refresh_remaining(False, msg))
                return
            core.lubn = r['lubn']
            core.select_type = r['type']
            core._extract_apis_from_page(core.lubn, core.select_type)
            if not core.cstask_id:
                self.root.after(0, lambda: self._on_refresh_remaining(False, '未获取到选课任务ID'))
                return
            ok = core._refresh_course_data(courses)
            msg = '实时余量已更新' if ok else '查询失败'
            self.root.after(0, lambda: self._on_refresh_remaining(ok, msg))
        except Exception as e:
            self.root.after(0, lambda: self._on_refresh_remaining(False, f'异常: {e}'))

    def _on_refresh_remaining(self, ok, msg):
        self.fetch_btn.config(state='normal')
        self.fetch_status_var.set(('✓ ' if ok else '✗ ') + msg)
        self._apply_filter()

    def _quick_time(self, minutes):
        t = datetime.now() + timedelta(minutes=minutes)
        self._set_time_input(t)

    def _set_time_input(self, t):
        self.date_entry.delete(0, 'end')
        self.date_entry.insert(0, t.strftime('%Y-%m-%d'))
        self.hour_picker.set(t.hour)
        self.minute_picker.set(t.minute)
        self.second_picker.set(t.second)

    def _clear_time(self):
        now = datetime.now()
        self.date_entry.delete(0, 'end')
        self.date_entry.insert(0, now.strftime('%Y-%m-%d'))
        self.hour_picker.set(0)
        self.minute_picker.set(0)
        self.second_picker.set(0)

    def start_grab(self):
        cookie = self._get_cookie()
        if not cookie:
            messagebox.showwarning('提示', '请填写 Cookie')
            return

        date_text = self.date_entry.get().strip().replace('/', '-')
        if not date_text:
            messagebox.showwarning('提示', '请填写开放日期（默认今天）')
            return
        try:
            d = datetime.strptime(date_text, '%Y-%m-%d')
        except ValueError:
            messagebox.showwarning('提示', '日期格式错误，应为 2026-12-05')
            return

        open_time = d.replace(
            hour=self.hour_picker.get(),
            minute=self.minute_picker.get(),
            second=self.second_picker.get(),
            microsecond=0
        )

        if open_time < datetime.now():
            if not messagebox.askyesno('提示', '开放时间已过，将立即开始抢课，是否继续？'):
                return

        try:
            advance = float(self.advance_entry.get().strip())
        except ValueError:
            advance = 10.0
        advance = max(0.0, min(advance, 120.0))

        courses = [c for c in self.all_courses if self._key(c) in self.selected]

        if not courses:
            if not messagebox.askyesno(
                '提示',
                '还未勾选课程。\n\n到点后工具将自动拉取全部课程并全部抢。\n是否继续？'
            ):
                return

        self.stop_flag = False
        self.grab_success = False
        self._stop_refresh = True
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.status_var.set('初始化中...')
        self.clear_log()

        self.core = GrabCore(
            cookie, log_func=self.log, update_func=self._update_courses,
            alert_func=self._alert_cookie_expired,
            countdown_func=self._update_countdown
        )
        self.grab_thread = threading.Thread(
            target=self._run_grab,
            args=(open_time, advance, courses),
            daemon=True
        )
        self.grab_thread.start()

    def _update_courses(self, courses):
        def do_update():
            key_map = {(c['name'], c['sn']): c for c in courses}
            for c in self.all_courses:
                key = (c['name'], c['sn'])
                if key in key_map:
                    c['remaining'] = key_map[key]['remaining']
                    c['capacity'] = key_map[key]['capacity']
            items = self.course_tree.get_children()
            for i, cd in enumerate(self.course_data):
                if i < len(items):
                    vals = list(self.course_tree.item(items[i], 'values'))
                    vals[3] = '-' if cd['remaining'] < 0 else cd['remaining']
                    vals[4] = cd['capacity']
                    self.course_tree.item(items[i], values=vals)
        self.root.after(0, do_update)

    def _alert_cookie_expired(self, msg):
        def do_alert():
            messagebox.showerror('Cookie 过期', msg)
        self.root.after(0, do_alert)

    def _run_grab(self, open_time, advance, courses):
        try:
            self.grab_success = self.core.run(
                open_time, advance, courses, lambda: self.stop_flag
            )
        except Exception as e:
            self.log(f'✗ 程序异常: {e}')
        finally:
            self.root.after(0, self._on_finish)

    def _on_finish(self):
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self._stop_refresh = False
        if self.grab_success:
            self._play_success_sound()
            self._refresh_selected_once()
        if self.status_var.get() not in ('已完成 ✅', '已停止'):
            self.status_var.set('待机')

    def _play_success_sound(self):
        def play():
            try:
                import winsound
                for _ in range(3):
                    winsound.Beep(1200, 200)
                    time.sleep(0.12)
            except Exception:
                try:
                    self.root.bell()
                except Exception:
                    pass
        threading.Thread(target=play, daemon=True).start()

    def _update_countdown(self, seconds):
        def do_update():
            self.status_var.set(f'倒计时 {int(seconds)} 秒')
        self.root.after(0, do_update)

    def stop_grab(self):
        self.stop_flag = True
        self.log('用户点击停止，正在停止...')

    def run(self):
        self.root.mainloop()