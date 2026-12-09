# Music-Reactive LED Controller (Windows 11 + Raspberry Pi)

Windows 11 PCで再生中の音楽をリアルタイムに解析し、ネットワーク経由で Raspberry Pi に接続された LED を音に合わせて制御するプロトタイプアプリケーションです。

A prototype application that analyzes audio playing on a Windows 11 PC in real time and controls LEDs connected to a Raspberry Pi over the network in sync with the music.

---

## 🎥 Demo Video (16 sec) / デモ動画（16秒）

実機での動作の様子は以下のYouTubeショート動画（16秒）からご覧いただけます。  
Watch the 16-second live hardware demo on YouTube Shorts:

👉 **[Watch Demo Video on YouTube (16s)]([https://www.youtube.com/shorts/-3DT0dnSvtw])**

*PC画面上の音声再生・解析と、Raspberry Pi側のLED発光がリアルタイムに連動している様子を記録した実機デモです。*  
*Real-time synchronization between audio playback/analysis on Windows 11 and LED illumination on Raspberry Pi.*

---

## 🛠 System Overview / システム構成

```text
[Windows 11 PC]                          [Raspberry Pi]
 Audio Playback & Real-time Analysis  ──▶  Network (UDP/Socket)  ──▶  GPIO / LED Control
