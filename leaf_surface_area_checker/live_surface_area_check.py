from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from refined_metrics import estimate_leaf_surface_area


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Live webcam leaf surface-area checker")
    parser.add_argument("--camera-index", type=int, default=0, help="Primary webcam index (default: 0)")
    parser.add_argument(
        "--alternate-camera-index",
        type=int,
        default=1,
        help="USB webcam index used by the Switch Camera button (default: 1)",
    )
    parser.add_argument("--width", type=int, default=1280, help="Capture width")
    parser.add_argument("--height", type=int, default=720, help="Capture height")
    parser.add_argument(
        "--save-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "captures",
        help="Folder for saved frames",
    )
    parser.add_argument(
        "--min-contour-area",
        type=int,
        default=300,
        help="Ignore contours smaller than this many pixels",
    )
    return parser.parse_args()


def open_camera(cv2, index: int, width: int, height: int):
    capture = cv2.VideoCapture(index)
    if not capture.isOpened():
        return None

    capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    return capture


class SurfaceAreaApp:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.args.save_dir.mkdir(parents=True, exist_ok=True)

        try:
            import cv2
            from PIL import Image, ImageTk
            import tkinter as tk
            from tkinter import ttk
        except ImportError as exc:
            raise RuntimeError(
                "Tkinter/Pillow/OpenCV are required. Install pillow and use a Python build with Tk support."
            ) from exc

        self.cv2 = cv2
        self.Image = Image
        self.ImageTk = ImageTk
        self.tk = tk
        self.ttk = ttk
        self.active_index = args.camera_index
        self.secondary_index = args.alternate_camera_index
        self.capture = open_camera(cv2, self.active_index, args.width, args.height)
        if self.capture is None:
            raise RuntimeError(f"Could not open webcam index {args.camera_index}.")

        self.root = tk.Tk()
        self.root.title("Leaf Surface Area Checker")
        self.root.geometry("1200x780")
        self.root.configure(bg="#111827")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.frame = None
        self.photo = None
        self.running = True

        self._build_ui()
        self.root.after(20, self._update_frame)

    def _build_ui(self):
        style = self.ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure("TFrame", background="#111827")
        style.configure("Card.TFrame", background="#1f2937")
        style.configure("TLabel", background="#111827", foreground="#f9fafb", font=("Segoe UI", 11))
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 18), foreground="#f9fafb")
        style.configure("Muted.TLabel", foreground="#cbd5e1")
        style.configure("TButton", font=("Segoe UI Semibold", 11), padding=(12, 8))

        outer = self.ttk.Frame(self.root)
        outer.pack(fill="both", expand=True, padx=16, pady=16)

        header = self.ttk.Frame(outer, style="Card.TFrame")
        header.pack(fill="x", pady=(0, 12))
        self.ttk.Label(header, text="Leaf Surface Area Checker", style="Title.TLabel").pack(anchor="w", padx=16, pady=(12, 2))
        self.status_label = self.ttk.Label(header, text=f"Camera index: {self.active_index}", style="Muted.TLabel")
        self.status_label.pack(anchor="w", padx=16, pady=(0, 12))

        body = self.ttk.Frame(outer)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        preview_card = self.ttk.Frame(body, style="Card.TFrame")
        preview_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        preview_card.rowconfigure(0, weight=1)
        preview_card.columnconfigure(0, weight=1)

        self.video_label = self.tk.Label(preview_card, bg="#030712")
        self.video_label.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)

        control_card = self.ttk.Frame(body, style="Card.TFrame")
        control_card.grid(row=0, column=1, sticky="nsew")
        control_card.columnconfigure(0, weight=1)

        self.metrics_label = self.ttk.Label(control_card, text="Leaf area: --", style="Title.TLabel", wraplength=260)
        self.metrics_label.pack(anchor="w", padx=16, pady=(16, 8))

        self.contour_label = self.ttk.Label(control_card, text="Contours: --", style="Muted.TLabel")
        self.contour_label.pack(anchor="w", padx=16, pady=(0, 16))

        self.coverage_label = self.ttk.Label(control_card, text="Coverage: --", style="Muted.TLabel")
        self.coverage_label.pack(anchor="w", padx=16, pady=(0, 16))

        self.ttk.Button(control_card, text="Switch Camera", command=self.switch_camera).pack(fill="x", padx=16, pady=(0, 10))
        self.ttk.Button(control_card, text="Save Frame", command=self.save_frame).pack(fill="x", padx=16, pady=(0, 10))
        self.ttk.Button(control_card, text="Quit", command=self.close).pack(fill="x", padx=16, pady=(0, 10))

        self.ttk.Label(
            control_card,
            text="Switch Camera toggles between the built-in webcam and the USB webcam.",
            style="Muted.TLabel",
            wraplength=260,
        ).pack(anchor="w", padx=16, pady=(12, 16))

    def _update_status(self):
        self.status_label.configure(text=f"Camera index: {self.active_index}")

    def _reopen_capture(self, index: int):
        next_capture = open_camera(self.cv2, index, self.args.width, self.args.height)
        if next_capture is None:
            return False
        self.capture.release()
        self.capture = next_capture
        self.active_index = index
        self._update_status()
        return True

    def switch_camera(self):
        next_index = self.secondary_index if self.active_index == self.args.camera_index else self.args.camera_index
        if not self._reopen_capture(next_index):
            self.metrics_label.configure(text=f"Could not open camera {next_index}")

    def save_frame(self):
        if self.frame is None:
            return
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        image_path = self.args.save_dir / f"leaf_area_{stamp}.jpg"
        self.cv2.imwrite(str(image_path), self.frame)
        self.metrics_label.configure(text=f"Saved: {image_path.name}")

    def _update_frame(self):
        if not self.running:
            return

        ok, frame = self.capture.read()
        if not ok or frame is None:
            self.metrics_label.configure(text="Failed to read from webcam")
            self.root.after(100, self._update_frame)
            return

        self.frame = frame
        result = estimate_leaf_surface_area(frame, min_contour_area=self.args.min_contour_area)
        annotated = result.annotated_frame

        label = f"Leaf area: {result.area_px:.1f}px"
        contour_text = f"Contours: {result.contour_count}"
        coverage_text = f"Coverage: {result.coverage_pct:.2f}%"
        self.metrics_label.configure(text=label)
        self.contour_label.configure(text=contour_text)
        self.coverage_label.configure(text=coverage_text)

        self.cv2.putText(annotated, label, (20, 40), self.cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
        self.cv2.putText(annotated, contour_text, (20, 80), self.cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
        self.cv2.putText(annotated, coverage_text, (20, 120), self.cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)

        rgb = self.cv2.cvtColor(annotated, self.cv2.COLOR_BGR2RGB)
        image = self.Image.fromarray(rgb)
        image = image.resize((860, 600))
        self.photo = self.ImageTk.PhotoImage(image)
        self.video_label.configure(image=self.photo)

        self.root.after(30, self._update_frame)

    def run(self):
        self.root.mainloop()

    def close(self):
        self.running = False
        try:
            self.capture.release()
        except Exception:
            pass
        self.cv2.destroyAllWindows()
        self.root.destroy()


def main() -> int:
    args = parse_args()
    app = SurfaceAreaApp(args)
    print("Use the window buttons to switch camera, save a frame, or quit.")
    print(f"Primary camera index: {args.camera_index}; secondary camera index: {args.alternate_camera_index}")
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
