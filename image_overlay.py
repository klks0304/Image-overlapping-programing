import argparse
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
import cv2
import numpy as np
from PIL import Image, ImageTk

COLORS = ['#FF3333', '#22CC55', '#3377FF', '#FFDD00', '#BB33EE',
          '#00CCDD', '#FF8800', '#FF66AA', '#88BB22', '#8866CC']
TYPES = [('Images', '*.png *.jpg *.jpeg *.bmp *.tif *.tiff'), ('All files', '*')]


def load_images(paths):
    if not 1 <= len(paths) <= 10:
        raise ValueError('Select 1–10 images.')
    images = []
    for path in paths:
        bgr = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError(f'Cannot read: {path}')
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        if images and rgb.shape != images[0].shape:
            raise ValueError(f'Image dimensions differ: {path}')
        images.append(rgb)
    return images


def tint(rgb, color):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    c = np.array([int(color[i:i+2], 16) for i in (1, 3, 5)], dtype=np.float32)
    return gray[..., None] * c


def blend(layers, mode, original=False):
    out = np.zeros(layers[0]['rgb'].shape, dtype=np.float32)
    total = 0.0
    for layer in layers:
        if not layer['visible'].get():
            continue
        a = layer['opacity'].get() / 100
        img = layer['rgb'] if original else layer['tinted']
        if mode == 'Weighted':
            p = a * layer['weight'].get()
            out += p * img
            total += p
        else:
            out *= 1 - a
            out += a * img
    if mode == 'Weighted' and total > 0:
        out /= total
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


class OverlayApp:
    def __init__(self, root):
        self.root = root
        root.title('Image Overlay Tool')
        root.geometry('1200x780')
        self.layers = []
        self.paths = []
        self.result = None
        self.pending = None
        self.zoom = 1.0
        self.offset = [0, 0]
        self.drag = None
        self.photo = None
        self.mode = tk.StringVar(value='Weighted')
        self.original = tk.BooleanVar(value=False)
        bar = ttk.Frame(root, padding=8)
        bar.pack(fill='x')
        for label, command in [('Open Images', self.open), ('Save Image', self.save),
                               ('Reset', self.reset), ('Fit', self.fit), ('Exit', root.destroy)]:
            ttk.Button(bar, text=label, command=command).pack(side='left', padx=3)
        self.status = tk.StringVar(value='Open 1–10 images to begin.')
        ttk.Label(root, textvariable=self.status, padding=6).pack(side='bottom', fill='x')
        body = ttk.Panedwindow(root, orient='horizontal')
        body.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(body, bg='#17191e', highlightthickness=0)
        body.add(self.canvas, weight=4)
        side = ttk.Frame(body, padding=8, width=350)
        body.add(side, weight=1)
        ttk.Label(side, text='Blend Mode').pack(anchor='w')
        combo = ttk.Combobox(side, textvariable=self.mode, values=['Weighted', 'Alpha'], state='readonly')
        combo.pack(fill='x', pady=4)
        combo.bind('<<ComboboxSelected>>', lambda e: self.schedule())
        ttk.Checkbutton(side, text='Original colors', variable=self.original, command=self.schedule).pack(anchor='w')
        buttons = ttk.Frame(side)
        buttons.pack(fill='x', pady=6)
        ttk.Button(buttons, text='Show All', command=lambda: self.show_all(True)).pack(side='left')
        ttk.Button(buttons, text='Hide All', command=lambda: self.show_all(False)).pack(side='left')
        sc = tk.Canvas(side, width=330, highlightthickness=0)
        sb = ttk.Scrollbar(side, orient='vertical', command=sc.yview)
        sb.pack(side='right', fill='y')
        sc.pack(side='left', fill='both', expand=True)
        sc.configure(yscrollcommand=sb.set)
        self.panel = ttk.Frame(sc)
        win = sc.create_window((0, 0), window=self.panel, anchor='nw')
        self.panel.bind('<Configure>', lambda e: sc.configure(scrollregion=sc.bbox('all')))
        sc.bind('<Configure>', lambda e: sc.itemconfigure(win, width=e.width))
        self.canvas.bind('<Configure>', lambda e: self.draw())
        self.canvas.bind('<MouseWheel>', lambda e: self.change_zoom(1.15 if e.delta > 0 else 1/1.15))
        self.canvas.bind('<Button-4>', lambda e: self.change_zoom(1.15))
        self.canvas.bind('<Button-5>', lambda e: self.change_zoom(1/1.15))
        self.canvas.bind('<ButtonPress-1>', self.start_drag)
        self.canvas.bind('<B1-Motion>', self.move_drag)

    def open(self):
        paths = filedialog.askopenfilenames(filetypes=TYPES)
        if paths:
            self.load(paths)

    def load(self, paths):
        try:
            images = load_images(paths)
            layers = []
            for i, rgb in enumerate(images):
                layers.append(dict(rgb=rgb, tinted=tint(rgb, COLORS[i]), color=COLORS[i],
                                   visible=tk.BooleanVar(value=True), opacity=tk.DoubleVar(value=50),
                                   weight=tk.DoubleVar(value=1)))
        except Exception as exc:
            messagebox.showerror('Load error', str(exc))
            return
        self.paths, self.layers = list(paths), layers
        self.build_controls()
        self.zoom, self.offset = 1.0, [0, 0]
        self.schedule()

    def build_controls(self):
        for child in self.panel.winfo_children():
            child.destroy()
        for i, layer in enumerate(self.layers):
            frame = ttk.LabelFrame(self.panel, text=f'Layer {i+1}', padding=5)
            frame.pack(fill='x', pady=4)
            ttk.Label(frame, text=Path(self.paths[i]).name, wraplength=270).pack(anchor='w')
            row = ttk.Frame(frame)
            row.pack(fill='x')
            ttk.Checkbutton(row, text='Visible', variable=layer['visible'], command=self.schedule).pack(side='left')
            color_btn = tk.Button(row, bg=layer['color'], width=3, command=lambda j=i: self.pick_color(j))
            color_btn.pack(side='left', padx=5)
            layer['button'] = color_btn
            ttk.Button(row, text='Solo', command=lambda j=i: self.solo(j)).pack(side='right')
            for name, key, maximum, step in [('Opacity (%)', 'opacity', 100, 1), ('Weight', 'weight', 2, 0.1)]:
                tk.Scale(frame, label=name, variable=layer[key], from_=0, to=maximum,
                         resolution=step, orient='horizontal', command=lambda v: self.schedule()).pack(fill='x')

    def pick_color(self, i):
        layer = self.layers[i]
        _, color = colorchooser.askcolor(color=layer['color'], parent=self.root)
        if color:
            layer['color'] = color
            layer['tinted'] = tint(layer['rgb'], color)
            layer['button'].configure(bg=color)
            self.schedule()

    def show_all(self, value):
        for layer in self.layers:
            layer['visible'].set(value)
        self.schedule()

    def solo(self, i):
        for j, layer in enumerate(self.layers):
            layer['visible'].set(i == j)
        self.schedule()

    def reset(self):
        self.mode.set('Weighted')
        self.original.set(False)
        for i, layer in enumerate(self.layers):
            layer['visible'].set(True)
            layer['opacity'].set(50)
            layer['weight'].set(1)
            layer['color'] = COLORS[i]
            layer['tinted'] = tint(layer['rgb'], COLORS[i])
            layer['button'].configure(bg=COLORS[i])
        self.fit()
        self.schedule()

    def schedule(self):
        if self.pending is not None:
            self.root.after_cancel(self.pending)
        self.pending = self.root.after(60, self.refresh)

    def refresh(self):
        self.pending = None
        if not self.layers:
            return
        self.result = blend(self.layers, self.mode.get(), self.original.get())
        self.draw()

    def draw(self):
        self.canvas.delete('all')
        if self.result is None:
            return
        h, w = self.result.shape[:2]
        cw, ch = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        scale = min(cw/w, ch/h) * self.zoom
        # Render only the visible crop, avoiding enormous zoomed bitmaps.
        x = (cw-w*scale)/2 + self.offset[0]
        y = (ch-h*scale)/2 + self.offset[1]
        left, top = max(0, x), max(0, y)
        right, bottom = min(cw, x+w*scale), min(ch, y+h*scale)
        if right > left and bottom > top:
            im = Image.fromarray(self.result)
            crop = ((left-x)/scale, (top-y)/scale, (right-x)/scale, (bottom-y)/scale)
            im = im.resize((max(1, round(right-left)), max(1, round(bottom-top))), Image.Resampling.BILINEAR, box=crop)
            self.photo = ImageTk.PhotoImage(im)
            self.canvas.create_image(left, top, image=self.photo, anchor='nw')
        active = sum(layer['visible'].get() for layer in self.layers)
        self.status.set(f'{w} × {h} | {active}/{len(self.layers)} visible | Zoom: {scale*100:.0f}% | {self.mode.get()}')

    def fit(self):
        self.zoom, self.offset = 1.0, [0, 0]
        self.draw()

    def change_zoom(self, factor):
        self.zoom = min(20, max(0.1, self.zoom*factor))
        self.draw()

    def start_drag(self, event):
        self.drag = (event.x, event.y)

    def move_drag(self, event):
        if self.drag is not None:
            self.offset[0] += event.x-self.drag[0]
            self.offset[1] += event.y-self.drag[1]
            self.drag = (event.x, event.y)
            self.draw()

    def save(self):
        if not self.layers:
            return
        path = filedialog.asksaveasfilename(defaultextension='.png', filetypes=[('PNG', '*.png'), ('TIFF', '*.tiff')])
        if not path:
            return
        try:
            target = Path(path).resolve()
            if any(target == Path(p).resolve() or (target.exists() and target.samefile(p)) for p in self.paths):
                raise ValueError('Cannot overwrite an input image.')
            result = blend(self.layers, self.mode.get(), self.original.get())
            Image.fromarray(result).save(path)
            messagebox.showinfo('Saved', str(path))
        except Exception as exc:
            messagebox.showerror('Save error', str(exc))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', action='store_true', help='Enter image paths in terminal')
    args = parser.parse_args()
    paths = []
    if args.cli:
        while True:
            try:
                n = int(input('Number of images (0–10): '))
                if 0 <= n <= 10:
                    break
            except ValueError:
                pass
            print('Enter an integer from 0 to 10.')
        if n == 0:
            return
        paths = [input(f'Image {i+1} path: ').strip().strip('"').strip("'") for i in range(n)]
    root = tk.Tk()
    app = OverlayApp(root)
    if paths:
        app.load(paths)
    root.mainloop()


if __name__ == '__main__':
    main()
