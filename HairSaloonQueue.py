import os
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime

try:
    from PIL import Image, ImageTk, ImageDraw, ImageFilter, ImageEnhance
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from test import Queue, Customer, Server, fmt_clock, fmt_duration

IMAGE_FILE = "download (8).jfif"
NUM_SERVERS = 2


ACCENT = '#e0658a'        # rose
ACCENT_HOVER = '#c9496f'
ACCENT_DARK = '#8c2f52'
DISABLED_BG = '#dccbd2'
TEXT = '#4a1d3a'          # deep plum
SOFT = '#fff5f8'
BORDER = '#f0b6c8'
GREEN = '#2e9e6b'
RED = '#d6455d'

FONT = "Segoe UI"
TITLE_FONT = "Georgia"


class HairSalonQueueApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Hair Salon Queue Manager")

        # ---------- Window size ----------
        try:
            self.root.state('zoomed')                # Windows
        except tk.TclError:
            try:
                self.root.attributes('-zoomed', True)  # Linux
            except tk.TclError:
                self.root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}")
        self.root.update()
        W = max(self.root.winfo_width(), 900)
        H = max(self.root.winfo_height(), 600)
        self.W, self.H = W, H
        cx = W // 2

        
        self.canvas = tk.Canvas(root, width=W, height=H, highlightthickness=0, bd=0, bg='#f7c6d4')
        self.canvas.pack(fill="both", expand=True)

       
        pw, ph = int(W * 0.68), int(H * 0.95)
        px0, py0 = (W - pw) // 2, (H - ph) // 2
        self.panel_w = pw

        self.build_background(W, H, pw, ph, px0, py0)
        self.setup_styles()

        y = lambda f: int(H * f)

        
        self.canvas.create_text(cx, y(0.07), text="HAIR SALON QUEUE",
                                font=(TITLE_FONT, 26, "bold"), fill=ACCENT_DARK)
        self.canvas.create_line(cx - 150, y(0.100), cx + 150, y(0.100), fill=ACCENT, width=3)

        
        self.canvas.create_text(cx - 12, y(0.13), text="Customer Name", anchor="e",
                                font=(FONT, 12), fill=TEXT)
        self.customer_name_entry = self.make_entry(22)
        self.canvas.create_window(cx + 12, y(0.13), window=self.customer_name_entry, anchor="w")

        self.canvas.create_text(cx - 12, y(0.172), text="Service Type", anchor="e",
                                font=(FONT, 12), fill=TEXT)
        self.service_type_entry = self.make_entry(22)
        self.canvas.create_window(cx + 12, y(0.172), window=self.service_type_entry, anchor="w")

        self.customer_name_entry.bind("<Return>", lambda e: self.service_type_entry.focus())
        self.service_type_entry.bind("<Return>", lambda e: self.add_customer())

        
        self.add_button = self.make_button("Add Customer", self.add_customer, 18)
        self.clear_button = self.make_button("Remove All / Reset", self.clear_queue, 18)
        self.canvas.create_window(cx - 110, y(0.228), window=self.add_button)
        self.canvas.create_window(cx + 110, y(0.228), window=self.clear_button)

        
        self.canvas.create_text(cx - 265, y(0.282), text="Search", anchor="e",
                                font=(FONT, 12), fill=TEXT)
        self.search_entry = self.make_entry(20)
        self.canvas.create_window(cx - 250, y(0.282), window=self.search_entry, anchor="w")
        self.search_entry.bind("<Return>", lambda e: self.search_customer())
        self.search_button = self.make_button("Search", self.search_customer, 8)
        self.canvas.create_window(cx + 20, y(0.282), window=self.search_button, anchor="w")
        self.showall_button = self.make_button("Show All", self.update_queue_display, 8)
        self.canvas.create_window(cx + 125, y(0.282), window=self.showall_button, anchor="w")

        
        self.canvas.create_text(cx, y(0.332), text="Waiting Queue",
                                font=(TITLE_FONT, 14, "bold", "italic"), fill=ACCENT_DARK)
        self.queue_listbox = tk.Listbox(
            root, font=(FONT, 12), bg=SOFT, fg=TEXT, bd=0, relief="flat",
            highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT,
            selectbackground=ACCENT, selectforeground="white", activestyle="none")
        self.canvas.create_window(cx, y(0.35), window=self.queue_listbox, anchor="n",
                                  width=int(pw * 0.72), height=y(0.105))

        self.summary_id = self.canvas.create_text(
            cx, y(0.478), text="REMAINING CUSTOMERS: 0",
            font=(FONT, 11, "bold"), fill=TEXT)

        
        self.servers = [Server(f"Seat {i + 1}") for i in range(NUM_SERVERS)]
        self.cards = []
        card_w = int(pw * 0.455)
        card_top, card_bottom = y(0.505), y(0.700)
        offsets = (-(card_w // 2 + 8), card_w // 2 + 8)
        for i, off in enumerate(offsets):
            ccx = cx + off
            self.canvas.create_rectangle(ccx - card_w // 2, card_top, ccx + card_w // 2, card_bottom,
                                         fill='#fff8fb', outline=BORDER, width=2)
            self.canvas.create_text(ccx, card_top + 16, text=f"SEAT {i + 1}",
                                    font=(TITLE_FONT, 13, "bold"), fill=ACCENT_DARK)
            status_id = self.canvas.create_text(ccx, card_top + 40, text="",
                                                font=(FONT, 10, "bold"), fill=GREEN)
            info_id = self.canvas.create_text(ccx, card_top + 60, text="Free", anchor="n",
                                              width=card_w - 20, justify="center",
                                              font=(FONT, 10), fill=TEXT)
            start_btn = self.make_button("Start", lambda i=i: self.start_service(i), 9)
            end_btn = self.make_button("End", lambda i=i: self.end_service(i), 9)
            self.canvas.create_window(ccx - 60, card_bottom - 22, window=start_btn)
            self.canvas.create_window(ccx + 60, card_bottom - 22, window=end_btn)
            self.set_enabled(end_btn, False)
            self.cards.append({"status": status_id, "info": info_id,
                               "start": start_btn, "end": end_btn})

        
        self.stats_id = self.canvas.create_text(
            cx, y(0.725), text="", font=(FONT, 11), fill=TEXT, justify="center")

        
        self.canvas.create_text(cx, y(0.762), text="Customer Records",
                                font=(TITLE_FONT, 14, "bold", "italic"), fill=ACCENT_DARK)

        table_frame = tk.Frame(root, bg=BORDER, bd=0)
        table_frame.pack_propagate(False)
        cols = ("No", "Name", "Service", "Seat", "Arrival", "Start", "End",
                "Service Time", "Waiting Time")
        widths = (40, 100, 100, 80, 80, 80, 80, 95, 95)
        self.table = ttk.Treeview(table_frame, columns=cols, show="headings", style="Salon.Treeview")
        for col, w in zip(cols, widths):
            self.table.heading(col, text=col)
            self.table.column(col, width=w, minwidth=40, anchor="center", stretch=True)
        self.table.tag_configure("odd", background="#ffffff")
        self.table.tag_configure("even", background="#ffeef3")
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y", padx=(0, 1), pady=1)
        self.table.pack(side="left", fill="both", expand=True, padx=(1, 0), pady=1)
        self.canvas.create_window(cx, y(0.782), window=table_frame, anchor="n",
                                  width=pw - 50, height=y(0.14))

        
        self.exit_button = self.make_button("Exit", root.quit, 8)
        self.canvas.create_window(cx, y(0.952), window=self.exit_button)

        
        self.queue = Queue()
        self.records = []       # finished customers
        self.counter = 0        # customer number generator

        self.update_queue_display()
        self.refresh_stats()

   
    def build_background(self, W, H, pw, ph, px0, py0):
        """Full-window background picture + frosted glass panel."""
        if PIL_AVAILABLE and os.path.exists(IMAGE_FILE):
            img = Image.open(IMAGE_FILE).convert("RGB")
            scale = max(W / img.width, H / img.height)
            img = img.resize((int(img.width * scale) + 1, int(img.height * scale) + 1), Image.LANCZOS)
            left, top = (img.width - W) // 2, (img.height - H) // 2
            img = img.crop((left, top, left + W, top + H))
            img = ImageEnhance.Brightness(img).enhance(0.88)

            self.bg_photo = ImageTk.PhotoImage(img)
            self.canvas.create_image(0, 0, image=self.bg_photo, anchor="nw")

            region = img.crop((px0, py0, px0 + pw, py0 + ph)).filter(ImageFilter.GaussianBlur(16))
            region = Image.alpha_composite(region.convert("RGBA"),
                                           Image.new("RGBA", (pw, ph), (255, 240, 246, 214)))
            mask = Image.new("L", (pw, ph), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=32, fill=255)
            panel = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
            panel.paste(region, (0, 0), mask)
            ImageDraw.Draw(panel).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=32,
                                                    outline=(255, 255, 255, 235), width=3)
            self.panel_photo = ImageTk.PhotoImage(panel)
            self.canvas.create_image(px0, py0, image=self.panel_photo, anchor="nw")
        else:
            self.canvas.configure(bg='#f7c6d4')
            self.canvas.create_rectangle(px0, py0, px0 + pw, py0 + ph,
                                         fill='#fff0f5', outline='white', width=3)

    def setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Salon.Treeview", font=(FONT, 10), rowheight=26,
                        background="#ffffff", fieldbackground="#ffffff",
                        foreground=TEXT, borderwidth=0)
        style.configure("Salon.Treeview.Heading", font=(FONT, 10, "bold"),
                        background=ACCENT, foreground="white", relief="flat", padding=5)
        style.map("Salon.Treeview.Heading", background=[("active", ACCENT_HOVER)])
        style.map("Salon.Treeview", background=[("selected", ACCENT)],
                  foreground=[("selected", "white")])
        style.configure("Vertical.TScrollbar", background=BORDER, troughcolor=SOFT,
                        bordercolor=SOFT, arrowcolor=ACCENT_DARK)

    def make_entry(self, width):
        return tk.Entry(self.root, font=(FONT, 12), width=width, bg="white", fg=TEXT,
                        relief="flat", bd=0, highlightthickness=2,
                        highlightbackground=BORDER, highlightcolor=ACCENT,
                        insertbackground=ACCENT_DARK)

    def make_button(self, text, command, width):
        btn = tk.Button(self.root, text=text, command=command, width=width,
                        font=(FONT, 11, "bold"), bg=ACCENT, fg="white",
                        activebackground=ACCENT_HOVER, activeforeground="white",
                        disabledforeground="white", relief="flat", bd=0,
                        cursor="hand2", pady=5)
        btn.bind("<Enter>", lambda e: btn["state"] == "normal" and btn.config(bg=ACCENT_HOVER))
        btn.bind("<Leave>", lambda e: btn["state"] == "normal" and btn.config(bg=ACCENT))
        return btn

    @staticmethod
    def set_enabled(btn, enabled):
        if enabled:
            btn.config(state="normal", bg=ACCENT, cursor="hand2")
        else:
            btn.config(state="disabled", bg=DISABLED_BG, cursor="arrow")

   
    def add_customer(self):
        name = self.customer_name_entry.get().strip()
        service = self.service_type_entry.get().strip()
        if not name:
            messagebox.showwarning("Input Error", "Please enter a customer name")
            return
        self.counter += 1
        customer = Customer(self.counter, name, service, datetime.now())
        self.queue.enqueue(customer)
        self.customer_name_entry.delete(0, tk.END)
        self.service_type_entry.delete(0, tk.END)
        self.customer_name_entry.focus()
        self.update_queue_display()

    def start_service(self, i):
        """Server i takes the next customer from the shared queue."""
        server = self.servers[i]
        if server.is_busy():
            messagebox.showinfo("Seat Busy", f"{server.name} must finish the current service first.")
            return
        if self.queue.is_empty():
            messagebox.showinfo("Queue Empty", "No customers in the queue")
            return
        customer = self.queue.dequeue()
        server.start_service(customer)
        self.set_enabled(self.cards[i]["start"], False)
        self.set_enabled(self.cards[i]["end"], True)
        self.update_queue_display()
        self.update_info()

    def end_service(self, i):
        server = self.servers[i]
        customer = server.end_service()
        if customer is None:
            messagebox.showinfo("No Service", f"{server.name} has no service in progress.")
            return
        self.records.append(customer)
        tag = "even" if len(self.records) % 2 == 0 else "odd"
        self.table.insert("", tk.END, tags=(tag,), values=(
            customer.number, customer.name, customer.service, customer.server,
            fmt_clock(customer.arrival_time), fmt_clock(customer.start_time),
            fmt_clock(customer.end_time), fmt_duration(customer.service_time),
            fmt_duration(customer.waiting_time)))
        self.table.yview_moveto(1)
        self.set_enabled(self.cards[i]["start"], True)
        self.set_enabled(self.cards[i]["end"], False)
        self.update_info()

    def clear_queue(self):
        if not messagebox.askyesno("Reset", "Clear the queue, all records and reset both seats' timers?"):
            return
        self.queue = Queue()
        self.servers = [Server(f"Seat {i + 1}") for i in range(NUM_SERVERS)]
        self.records = []
        self.counter = 0
        for row in self.table.get_children():
            self.table.delete(row)
        for card in self.cards:
            self.set_enabled(card["start"], True)
            self.set_enabled(card["end"], False)
        self.update_queue_display()
        self.update_info()

    def search_customer(self):
        query = self.search_entry.get().strip().lower()
        if not query:
            messagebox.showwarning("Input Error", "Please enter a search query")
            return
        self.queue_listbox.delete(0, tk.END)
        matches = [c for c in self.queue.get_all()
                   if query in c.name.lower() or query in c.service.lower()
                   or query == str(c.number)]
        if matches:
            for c in matches:
                self.queue_listbox.insert(tk.END, self.queue_line(c))
        else:
            self.queue_listbox.insert(tk.END, "No matching customers found")

  
    @staticmethod
    def queue_line(c):
        return f"  {c}   -   arrived {fmt_clock(c.arrival_time)}"

    def update_queue_display(self):
        self.queue_listbox.delete(0, tk.END)
        for c in self.queue.get_all():
            self.queue_listbox.insert(tk.END, self.queue_line(c))
        self.canvas.itemconfig(self.summary_id,
                               text=f"REMAINING CUSTOMERS: {self.queue.size()}")

    def update_info(self):
        now = datetime.now()
        for server, card in zip(self.servers, self.cards):
            served = sum(1 for c in self.records if c.server == server.name)
            busy = server.is_busy()
            self.canvas.itemconfig(
                card["status"],
                text=f"{'●  BUSY' if busy else '●  IDLE'}    Idle time: "
                     f"{fmt_duration(server.total_idle(now))}    Served: {served}",
                fill=RED if busy else GREEN)
            c = server.current
            if c:
                running = (now - c.start_time).total_seconds()
                text = (f"Now serving: {c}\nStarted {fmt_clock(c.start_time)}  |  "
                        f"Waited {fmt_duration(c.waiting_time)}  |  Running {fmt_duration(running)}")
            else:
                text = "Free - waiting for a customer"
            self.canvas.itemconfig(card["info"], text=text)

    def refresh_stats(self):
        """Updates live info every second."""
        n = len(self.records)
        avg_wait = sum(c.waiting_time for c in self.records) / n if n else 0
        avg_service = sum(c.service_time for c in self.records) / n if n else 0
        self.canvas.itemconfig(
            self.stats_id,
            text=f"Customers served: {n}     |     Avg waiting time: {fmt_duration(avg_wait)}"
                 f"     |     Avg service time: {fmt_duration(avg_service)}")
        self.update_info()
        self.root.after(1000, self.refresh_stats)


if __name__ == "__main__":
    root = tk.Tk()
    app = HairSalonQueueApp(root)
    root.mainloop()
