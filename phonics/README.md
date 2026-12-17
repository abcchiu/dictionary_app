# 自然發音轉盤（Phonics Spinner）

一個給孩子自己轉、自己聽的自然發音練習網頁。三個摩天輪轉盤分別是 **字首**、**母音**、**字尾**，轉出來的字會用彩色字母寫在四線格上，附上大圖示、中文意思（可開關注音），並由預錄的 Kokoro 語音拼讀：先念字首＋母音（ca），再念整個字（cat）。

直接用 Chrome 或 Edge 開啟 `index.html` 就能使用（不需要伺服器、不需要網路；有網路時會載入 Noto 字型讓表情圖示更一致）。

## 功能

- 三個關卡：① 短母音（cat）、② 子音組合（ship、frog、duck）、③ 長母音（cake、rain、boat、night）
- 真的字／+ 外星字：外星字是照規則能念、但沒有意思的字，用來練真正的拼讀能力
- 再拼一次、慢慢拼（慢速語音）、再聽一次；點單字、圖片或拼拼貓也會念
- 聽音拼字挑戰：聽一個字，用 ◀ ▶ 或點轉盤上的字母把三個轉盤轉到對的位置；同音不同拼法（例如 rain／rane）會算聲音對，並提示正確拼法
- 星星：每完成一次拼讀或答對一題得一顆星，集滿 10 顆有慶祝動畫（存在瀏覽器裡）
- 鎖住轉盤：每個轉盤旁有 🔒，鎖住的轉盤轉的時候不動，只會轉出符合的字（沒有真的字時改轉外星字）
- 空白鍵／Enter 可以直接轉

## 檔案

| 檔案 | 說明 |
| --- | --- |
| `index.html` | 頁面、轉盤、挑戰模式（全部在這一個檔案） |
| `data.js` | 字庫（由 `tools/build_data.py` 產生） |
| `audio/short.js`、`audio/blend.js`、`audio/long.js` | 各關卡的預錄語音（base64 MP3，切換關卡時才載入） |
| `fonts/` | Andika 字型（SIL Open Font License），單層 a、g，適合初學者 |
| `tools/` | 產生字庫和語音的腳本 |

## 修改字庫、重新產生語音

字庫寫在 `tools/build_data.py` 的 `MODES` 裡，一行一個字：`單字 字首 母音 字尾 圖示 中文`（沒有字尾用 `-`）。

```bash
pip install pypinyin kokoro-onnx lameenc
# 真字的發音取自開源 misaki 詞典（pip download misaki，解開 whl 取 misaki/data/us_gold.json）
python3 tools/build_data.py /path/to/us_gold.json
# Kokoro 模型：github.com/thewh1teagle/kokoro-onnx 的 model-files-v1.0（kokoro-v1.0.onnx、voices-v1.0.bin）
python3 tools/gen_audio.py /path/to/model_dir
```

語音是 Kokoro v1.0（Apache-2.0）的 `af_heart` 聲音，用音標直接合成，所以「ca」「ga」這種拼讀片段也能念得清楚。
