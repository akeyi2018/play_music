# mp3_player.py
import tkinter as tk
from tkinter import filedialog
import pygame
from pydub import AudioSegment
import numpy as np
from settings import *

class ConfigurePlayer:
    def __init__(self, master, meter_manager, utility):
        self.master = master
        self.meter_manager = meter_manager
        self.utility = utility

        pygame.mixer.init()

        # 再生状態
        self.playing = False
        self.paused = False
        self.current_file = None
        self.user_dragging = False

        # afterジョブ管理
        self.update_job = None

        # サンプル管理
        self.samples = None
        self.rate = RATE
        self.chunk_size = int(self.rate * 0.05)
        self.index = 0
        self.play_start_sec = 0.0
        self.duration_seconds = 0

        # UI設定
        self.font = ("Arial", 12)

        self.create_widgets()

    # ----------------- UI -----------------
    def create_widgets(self):
        control_frame = tk.Frame(self.master)
        control_frame.grid(row=CONTROLL_ROW_POSITION, column=0, sticky="w", padx=5, pady=5)

        self.load_button = tk.Button(control_frame, text="Load", font=self.font, command=self.load_file)
        self.load_button.grid(row=0, column=0, padx=5)
        self.play_button = tk.Button(control_frame, text="Play", font=self.font, state=tk.DISABLED,
                                     command=self.toggle_play_pause)
        self.play_button.grid(row=0, column=1, padx=5)
        self.stop_button = tk.Button(control_frame, text="Stop", font=self.font, command=self.stop_media)
        self.stop_button.grid(row=0, column=2, padx=5)
        self.switch_button = tk.Button(control_frame, text="VU SW", font=self.font, command=self.switch_meter)
        self.switch_button.grid(row=0, column=3, padx=5)

        # スライダー
        self.progress_slider = tk.Scale(self.master, from_=0, to=100, orient="horizontal",
                                        showvalue=False, length=300)
        self.progress_slider.grid(row=SLIDER_ROW_POSITION, column=0, pady=2)
        self.progress_slider.bind("<Button-1>", self.on_slider_press)
        self.progress_slider.bind("<ButtonRelease-1>", self.on_slider_release)

        # 時間ラベル
        self.time_label = tk.Label(self.master, text="00:00 / 00:00", font=self.font)
        self.time_label.grid(row=SLIDER_LABEL_ROW_POSITION, column=0, pady=2)

    # ----------------- ファイルロード -----------------
    def load_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("Audio files", "*.mp3 *.wav *.ogg"), ("All files", "*.*")]
        )
        if not path:
            return
        self.current_file = path

        display_name = path.split("/")[-1]
        if len(display_name) > 50:
            display_name = display_name[:25] + "..." + display_name[-20:]
        self.master.title(f"Playing: {display_name}")

        self.configure_audio_player(path)

    # ----------------- 音声プレイヤー設定 -----------------
    def configure_audio_player(self, path):
        self.cancel_update()
        pygame.mixer.music.stop()
        self.playing = False
        self.paused = False
        self.play_start_sec = 0.0
        self.play_button.config(text="Play")

        pygame.mixer.music.load(path)
        self.audio_segment = AudioSegment.from_file(path).set_channels(1).set_frame_rate(self.rate)
        self.samples = np.array(self.audio_segment.get_array_of_samples()).astype(np.float32)
        self.samples /= np.max(np.abs(self.samples))
        self.duration_seconds = len(self.samples) / self.rate

        self.progress_slider.config(to=self.duration_seconds)
        self.time_label.config(text=f"00:00 / {self.utility.format_time(self.duration_seconds)}")
        self.play_button.config(state=tk.NORMAL)
        self.index = 0
        self.progress_slider.set(0)
        self.user_dragging = False

        self.meter_manager.show_default_meter()

    # ----------------- 共通 after 管理 -----------------
    def cancel_update(self):
        if self.update_job:
            self.master.after_cancel(self.update_job)
            self.update_job = None

    def schedule_update(self, func, interval):
        self.cancel_update()

        def wrapped():
            cont = func()
            if cont:
                self.update_job = self.master.after(interval, wrapped)
            else:
                self.cancel_update()

        self.update_job = self.master.after(interval, wrapped)

    # ----------------- 音楽更新 -----------------
    def update_meter(self):
        if not self.playing or self.paused or self.samples is None:
            return False

        pos_ms = pygame.mixer.music.get_pos()
        if not pygame.mixer.music.get_busy() or pos_ms < 0:
            self._finish_playback()
            return False

        current_sec = self.play_start_sec + pos_ms / 1000.0
        self.index = int(current_sec * self.rate)
        if self.index + self.chunk_size > len(self.samples):
            self._finish_playback()
            return False

        chunk = self.samples[self.index:self.index + self.chunk_size]

        freqs, amp = self.utility.calculate_fft(chunk, self.rate)
        all_bands = (
            self.utility.multi_band_energies(freqs, amp, BASS_RANGES, BASS_GAIN) +
            self.utility.multi_band_energies(freqs, amp, MID_RANGES, MID_GAIN) +
            self.utility.multi_band_energies(freqs, amp, TREBLE_RANGES, TREBLE_GAIN)
        )

        self.meter_manager.update_current(all_bands)

        if not self.user_dragging:
            self.progress_slider.set(current_sec)
            self.time_label.config(
                text=f"{self.utility.format_time(current_sec)} / {self.utility.format_time(self.duration_seconds)}"
            )

        if UDP_IP and UDP_PORT:
            msg = ",".join(f"{val:.2f}" for val in all_bands)
            self.utility.send_udp_rgb_message(msg)

        return True

    def _finish_playback(self):
        self.playing = False
        self.paused = False
        self.play_start_sec = 0.0
        self.index = 0
        self.play_button.config(text="Play")
        self.progress_slider.set(self.duration_seconds)
        self.time_label.config(
            text=f"{self.utility.format_time(self.duration_seconds)} / {self.utility.format_time(self.duration_seconds)}"
        )

    # ----------------- 再生 / 停止 -----------------
    def toggle_play_pause(self):
        if not self.playing:
            self.playing = True
            self.paused = False
            self.play_start_sec = self.index / self.rate
            pygame.mixer.music.play(start=self.play_start_sec)
            self.play_button.config(text="Pause")
            self.schedule_update(self.update_meter, UPDATE_RATE)
        elif self.paused:
            self.paused = False
            pygame.mixer.music.unpause()
            self.play_button.config(text="Pause")
            self.schedule_update(self.update_meter, UPDATE_RATE)
        else:
            self.paused = True
            pygame.mixer.music.pause()
            self.play_button.config(text="Play")
            self.cancel_update()

    def stop_media(self):
        pygame.mixer.music.stop()
        self.playing = False
        self.paused = False
        self.play_start_sec = 0.0
        self.index = 0
        self.progress_slider.set(0)
        self.time_label.config(text=f"00:00 / {self.utility.format_time(self.duration_seconds)}")
        self.play_button.config(text="Play")
        self.cancel_update()

    # ----------------- スライダー操作 -----------------
    def on_slider_press(self, event):
        self.user_dragging = True

    def on_slider_release(self, event):
        self.user_dragging = False
        pos_seconds = float(self.progress_slider.get())
        self.play_start_sec = pos_seconds
        self.index = int(pos_seconds * self.rate)
        pygame.mixer.music.stop()
        pygame.mixer.music.play(start=pos_seconds)
        self.playing = True
        self.paused = False
        self.play_button.config(text="Pause")
        self.schedule_update(self.update_meter, UPDATE_RATE)

        self.time_label.config(
            text=f"{self.utility.format_time(pos_seconds)} / {self.utility.format_time(self.duration_seconds)}"
        )

    # ----------------- メータ切替 -----------------
    def switch_meter(self):
        meters = list(self.meter_manager.meters.keys())
        if self.meter_manager.current_meter not in meters:
            self.meter_manager.show_default_meter()
        else:
            idx = meters.index(self.meter_manager.current_meter)
            self.meter_manager.show_meter(meters[(idx + 1) % len(meters)])
