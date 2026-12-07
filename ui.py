import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from datetime import datetime
import threading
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


class GrabUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('UEM Course Grabbing Tool')
        self.root.geometry('860x820')
        self.root.resizable(False, False)
        self.core = None
        self.stop_flag = False
        self.grab_thread = None
        self.verify_thread = None
        self.fetch_thread = None
        self.all_courses = []
        self.course_data = []
        self.main_sel = set()
        self.backup_sel = set()
        self._build_ui()
        self._center_window()

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f'+{x}+{y}')

    def _build_ui(self):
        tk.Label(
            self.root, text='应急管理大学教务管理系统抢课工具',
            font=_font(16, bold=True)
        ).pack(pady=(10, 6))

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
        self.search_entry.bind('<KeyRelease>', lambda e: self._apply_filter())

        self.fetch_status_var = tk.StringVar(value='填写 Cookie 后点「拉取课程」获取全部课程')
        ttk.Label(info_frame, textvariable=self.fetch_status_var,
                  font=_font(9)).grid(row=2, column=1, columnspan=3, sticky='w', pady=(4, 0))

        course_frame = ttk.LabelFrame(
            self.root,
            text='课程列表（点「主」优先抢，点「备」兜底抢，可任意勾选多个，想抢哪个选哪个）',
            padding=10
        )
        course_frame.pack(fill='both', expand=False, padx=12, pady=4)

        tools_frame = ttk.Frame(course_frame)
        tools_frame.pack(fill='x', pady=(0, 4))
        ttk.Button(tools_frame, text='全选主选', width=10,
                   command=self._select_all_main).pack(side='left')
        ttk.Button(tools_frame, text='清空选择', width=10,
                   command=self._clear_selection).pack(side='left', padx=6)

        list_inner = ttk.Frame(course_frame)
        list_inner.pack(fill='both', expand=True)

        self.course_tree = ttk.Treeview(
            list_inner,
            columns=('main', 'backup', 'sn', 'assign', 'remain', 'capacity'),
            show='tree headings',
            height=9
        )
        self.course_tree.heading('#0', text='课程名')
        self.course_tree.heading('main', text='主')
        self.course_tree.heading('backup', text='备')
        self.course_tree.heading('sn', text='班号')
        self.course_tree.heading('assign', text='教师/时间')
        self.course_tree.heading('remain', text='余量')
        self.course_tree.heading('capacity', text='容量')
        self.course_tree.column('#0', width=150, anchor='w')
        self.course_tree.column('main', width=40, anchor='center')
        self.course_tree.column('backup', width=40, anchor='center')
        self.course_tree.column('sn', width=50, anchor='center')
        self.course_tree.column('assign', width=260, anchor='w')
        self.course_tree.column('remain', width=50, anchor='center')
        self.course_tree.column('capacity', width=50, anchor='center')
        self.course_tree.tag_configure('main_sel', background='#d4edda')
        self.course_tree.tag_configure('backup_sel', background='#fff3cd')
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
        sb_frame = ttk.Frame(time_frame)
        sb_frame.grid(row=0, column=1, sticky='w', pady=2)

        self.year_sb = ttk.Spinbox(sb_frame, from_=2024, to=2035, width=5, justify='center')
        self.year_sb.set('')
        self.year_sb.pack(side='left')
        ttk.Label(sb_frame, text='-').pack(side='left')

        self.month_sb = ttk.Spinbox(sb_frame, from_=1, to=12, width=3, justify='center')
        self.month_sb.set('')
        self.month_sb.pack(side='left')
        ttk.Label(sb_frame, text='-').pack(side='left')

        self.day_sb = ttk.Spinbox(sb_frame, from_=1, to=31, width=3, justify='center')
        self.day_sb.set('')
        self.day_sb.pack(side='left')
        ttk.Label(sb_frame, text=' ').pack(side='left')

        self.hour_sb = ttk.Spinbox(sb_frame, from_=0, to=23, width=3, justify='center')
        self.hour_sb.set('')
        self.hour_sb.pack(side='left')
        ttk.Label(sb_frame, text=':').pack(side='left')

        self.min_sb = ttk.Spinbox(sb_frame, from_=0, to=59, width=3, justify='center')
        self.min_sb.set('')
        self.min_sb.pack(side='left')
        ttk.Label(sb_frame, text=':').pack(side='left')

        self.sec_sb = ttk.Spinbox(sb_frame, from_=0, to=59, width=3, justify='center')
        self.sec_sb.set('')
        self.sec_sb.pack(side='left')

        ttk.Label(time_frame, text='提前量(秒):').grid(
            row=0, column=2, sticky='e', pady=2, padx=(20, 0)
        )
        self.advance_entry = ttk.Entry(time_frame, width=8)
        self.advance_entry.insert(0, '10')
        self.advance_entry.grid(row=0, column=3, sticky='w', pady=2)

        ctrl_frame = ttk.Frame(self.root)
        ctrl_frame.pack(fill='x', padx=12, pady=6)

        self.start_btn = ttk.Button(ctrl_frame, text='开始抢课', command=self.start_grab)
        self.start_btn.pack(side='left', padx=(0, 10))
        self.stop_btn = ttk.Button(ctrl_frame, text='停止', command=self.stop_grab, state='disabled')
        self.stop_btn.pack(side='left', padx=10)

        self.status_var = tk.StringVar(value='待机')
        ttk.Label(ctrl_frame, textvariable=self.status_var,
                  font=_font(10, bold=True)).pack(side='right')

        log_header = ttk.Frame(self.root)
        log_header.pack(fill='x', padx=12)
        ttk.Label(log_header, text='日志', font=_font(9, bold=True)).pack(side='left')
        ttk.Button(log_header, text='清空', command=self.clear_log).pack(side='right')

        self.log_text = scrolledtext.ScrolledText(
            self.root, width=100, height=11, font=_mono_font(9),
            state='disabled'
        )
        self.log_text.pack(fill='both', expand=True, padx=12, pady=(2, 4))

        self.log_text.tag_config('success', foreground='#27AE60')
        self.log_text.tag_config('error', foreground='#E74C3C')
        self.log_text.tag_config('warning', foreground='#E67E22')
        self.log_text.tag_config('info', foreground='#2980B9')

        watermark_frame = tk.Frame(self.root)
        watermark_frame.pack(side='right', padx=12, pady=(0, 4))
        tk.Label(watermark_frame, text='made by ',
                 font=_font(8), fg='gray').pack(side='left')
        link_label = tk.Label(watermark_frame, text='112114141',
                 font=_font(8, underline=True), fg='blue',
                 cursor='hand2')
        link_label.pack(side='left')
        link_label.bind('<Button-1>',
            lambda e: webbrowser.open('https://github.com/112114141'))
        tk.Label(watermark_frame, text='[左晟宇] with ❤️',
                 font=_font(8), fg='gray').pack(side='left')

    @staticmethod
    def _key(c):
        return (c['name'], c['sn'])

    def _apply_filter(self):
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
            is_main = key in self.main_sel
            is_backup = key in self.backup_sel
            if is_main:
                tags = ('main_sel',)
            elif is_backup:
                tags = ('backup_sel',)
            else:
                tags = ()
            self.course_tree.insert(
                '', 'end',
                text=c['name'],
                values=(
                    '☑' if is_main else '☐',
                    '☑' if is_backup else '☐',
                    c['sn'], c['assign'], c['remaining'], c['capacity']
                ),
                iid=str(i), tags=tags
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
        if col not in ('#1', '#2'):
            return
        idx = self.course_tree.index(item)
        if idx >= len(self.course_data):
            return

        c = self.course_data[idx]
        key = self._key(c)
        vals = list(self.course_tree.item(item, 'values'))

        if col == '#1':
            if key in self.main_sel:
                self.main_sel.discard(key)
                vals[0] = '☐'
                self.course_tree.item(item, values=vals, tags=())
            else:
                self.main_sel.add(key)
                if key in self.backup_sel:
                    self.backup_sel.discard(key)
                    vals[1] = '☐'
                vals[0] = '☑'
                self.course_tree.item(item, values=vals, tags=('main_sel',))

        elif col == '#2':
            if key in self.backup_sel:
                self.backup_sel.discard(key)
                vals[1] = '☐'
                self.course_tree.item(item, values=vals, tags=())
            else:
                self.backup_sel.add(key)
                if key in self.main_sel:
                    self.main_sel.discard(key)
                    vals[0] = '☐'
                vals[1] = '☑'
                self.course_tree.item(item, values=vals, tags=('backup_sel',))

    def _select_all_main(self):
        for c in self.course_data:
            key = self._key(c)
            self.main_sel.add(key)
            self.backup_sel.discard(key)
        self._apply_filter()

    def _clear_selection(self):
        self.main_sel.clear()
        self.backup_sel.clear()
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
                self.root.after(0, lambda: self._on_verify_done(True, '✓ 有效'))
            else:
                self.root.after(0, lambda: self._on_verify_done(False, '✗ 已过期'))
        except Exception as e:
            self.root.after(0, lambda: self._on_verify_done(False, f'✗ 错误: {e}'))

    def _on_verify_done(self, ok, msg):
        self.verify_btn.config(state='normal')
        self.verify_var.set(msg)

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
            core = GrabCore(cookie, log_func=self.log)
            ok, result = core.load_all_courses()
            if ok:
                self.root.after(0, lambda: self._on_fetch_done(True, result, ''))
            else:
                self.root.after(0, lambda: self._on_fetch_done(False, None, result))
        except Exception as e:
            self.root.after(0, lambda: self._on_fetch_done(False, None, f'异常: {e}'))

    def _on_fetch_done(self, ok, courses, msg):
        self.fetch_btn.config(state='normal')
        if not ok:
            self.fetch_status_var.set(f'✗ {msg}')
            return
        self.all_courses = courses
        self.main_sel.clear()
        self.backup_sel.clear()
        self._apply_filter()
        self.fetch_status_var.set(
            f'✓ 已拉取 {len(courses)} 个教学班（点「主」或「备」勾选要抢的课程）'
        )

    def start_grab(self):
        cookie = self._get_cookie()
        if not cookie:
            messagebox.showwarning('提示', '请填写 Cookie')
            return

        parts = [
            self.year_sb.get().strip(), self.month_sb.get().strip(),
            self.day_sb.get().strip(), self.hour_sb.get().strip(),
            self.min_sb.get().strip(), self.sec_sb.get().strip(),
        ]
        if not all(parts):
            messagebox.showwarning('提示', '请填写完整的开放时间')
            return
        try:
            open_time = datetime.strptime(
                f'{parts[0]}-{parts[1]}-{parts[2]} {parts[3]}:{parts[4]}:{parts[5]}',
                '%Y-%m-%d %H:%M:%S'
            )
        except ValueError:
            messagebox.showwarning('提示', '时间格式错误')
            return

        try:
            advance = float(self.advance_entry.get().strip())
        except ValueError:
            advance = 10.0
        advance = max(0.0, min(advance, 120.0))

        primary = [c for c in self.all_courses if self._key(c) in self.main_sel]
        backup = [c for c in self.all_courses if self._key(c) in self.backup_sel]

        if not primary and not backup:
            if not messagebox.askyesno(
                '提示',
                '还未勾选课程。\n\n到点后工具将自动拉取全部课程并全部抢。\n是否继续？'
            ):
                return

        self.stop_flag = False
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.status_var.set('初始化中...')
        self.clear_log()

        self.core = GrabCore(
            cookie, log_func=self.log, update_func=self._update_courses,
            alert_func=self._alert_cookie_expired
        )
        self.grab_thread = threading.Thread(
            target=self._run_grab,
            args=(open_time, advance, primary, backup),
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
                    vals[4] = cd['remaining']
                    vals[5] = cd['capacity']
                    self.course_tree.item(items[i], values=vals)
        self.root.after(0, do_update)

    def _alert_cookie_expired(self, msg):
        def do_alert():
            messagebox.showerror('Cookie 过期', msg)
        self.root.after(0, do_alert)

    def _run_grab(self, open_time, advance, primary, backup):
        try:
            self.core.run(open_time, advance, primary, backup,
                          lambda: self.stop_flag)
        except Exception as e:
            self.log(f'✗ 程序异常: {e}')
        finally:
            self.root.after(0, self._on_finish)

    def _on_finish(self):
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        if self.status_var.get() not in ('已完成 ✅', '已停止'):
            self.status_var.set('待机')

    def stop_grab(self):
        self.stop_flag = True
        self.log('用户点击停止，正在停止...')

    def run(self):
        self.root.mainloop()