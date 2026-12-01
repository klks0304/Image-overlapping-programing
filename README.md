# Image Overlay Tool — 影像疊圖工具

## 1. 程式簡介

本工具使用 Python、OpenCV、NumPy、Pillow 與 Tkinter 開發，可將 1～10 張相同尺寸的影像以不同色系進行疊圖，並透過圖形介面即時調整圖層、權重及透明度。程式在本機執行，不需網路服務或 GPU。

## 2. 安裝 Python（Windows 10 / 11）

1. 前往 Python 官方網站：https://www.python.org/downloads/windows/
2. 建議使用 Python 3.12 的 64-bit Windows installer，或公司核准且相容的 Python 版本。
3. 開啟安裝程式，勾選 **Add python.exe to PATH**，確認 Tcl/Tk 與 pip 安裝選項已啟用，再選擇 Install Now。
4. 安裝完成後，按 Win + R，輸入 `cmd`，按 Enter 開啟命令提示字元。
5. 輸入以下指令確認安裝：

```bat
python --version
python -m pip --version
python -m tkinter
```

最後一個指令應開啟 Tkinter 測試視窗，確認後可關閉。若 python 指令無法使用，可嘗試 `py --version`，並將下文的 python 指令改為 py，或請資訊部門確認 PATH 設定。

若公司已提供 Python 環境，不必重新安裝。安裝軟體及套件前請遵守公司資訊安全規範。

## 3. 安裝必要套件

在命令提示字元執行：

```bat
python -m pip install opencv-python numpy "pillow>=9.1.0"
```

| 套件 | 用途 |
|---|---|
| opencv-python | 讀取影像及色彩轉換 |
| numpy | 影像矩陣運算 |
| pillow | GUI 影像顯示及輸出 |
| tkinter | Python 圖形操作介面，通常隨 Windows Python 安裝 |

確認套件是否可用：

```bat
python -c "import cv2, numpy, PIL, tkinter; from PIL import Image; print(cv2.__version__, numpy.__version__, PIL.__version__); print(hasattr(Image, 'Resampling'))"
```

最後應顯示 `True`。套件安裝通常需要網路或公司內部套件來源，但安裝完成後，本工具執行時不需要網路。

## 4. 準備程式及啟動

將 `image_overlay.py` 放在本機資料夾，例如：

```text
C:\ImageOverlayTool\
    image_overlay.py
    README.md
```

在命令提示字元輸入：

```bat
cd /d "C:\ImageOverlayTool"
python image_overlay.py
```

程式將開啟 Image Overlay Tool 視窗。

也可使用終端機輸入模式：

```bat
python image_overlay.py --cli
```

依提示輸入影像數量（1～10），再逐一輸入完整檔案路徑。例如：

```text
Number of images (0–10): 2
Image 1 path: C:\Images\image1.png
Image 2 path: C:\Images\image2.png
```

輸入 0 則結束 CLI 模式。GUI 模式不需要事先輸入張數。

## 5. GUI 操作方式

### 5.1 載入影像

1. 點選 Open Images。
2. 在檔案選擇視窗中選取 1～10 張影像，可按住 Ctrl 多選。
3. 點選開啟，程式會自動分配色系並建立圖層。
4. 左側顯示疊圖結果，右側顯示各圖層控制項目。

支援 PNG、JPG、JPEG、BMP、TIF、TIFF（以 OpenCV 能成功解碼者為準）。所有影像長寬必須相同。建議使用相同相機及拍攝位置的照片。程式不會自動校正、對位或調整原始影像尺寸。

十張是上限，不必補足十張。再次點選 Open Images 會替換整批影像，而不是新增至現有圖層。

### 5.2 按鈕及控制項

| 名稱 | 功能 |
|---|---|
| Open Images | 載入或更換整批影像 |
| Save Image | 儲存目前疊圖結果 |
| Reset | 恢復預設色系、權重、透明度、顯示狀態及視圖 |
| Fit | 將影像縮放至符合預覽區域 |
| Exit | 關閉程式 |
| Blend Mode | 切換 Weighted 或 Alpha 融合模式 |
| Original colors | 使用原始 RGB 色彩，不進行偽彩色轉換 |
| Show All | 顯示所有圖層 |
| Hide All | 隱藏所有圖層，結果為黑色 |
| Visible | 勾選顯示；取消勾選則忽略該圖層 |
| Solo | 只顯示指定圖層；可按 Show All 恢復全部顯示 |
| 色塊 | 點擊後選擇圖層顏色 |
| Opacity (%) | 0～100，預設 50 |
| Weight | 0～2，預設 1，僅 Weighted 模式有效 |
| 滑鼠滾輪 | 放大或縮小預覽影像 |
| 滑鼠左鍵拖曳 | 移動預覽影像 |

### 5.3 融合模式

**Weighted（預設）：** 將可見圖層依有效權重（Opacity / 100 × Weight）加權平均。適合比較多張影像，不受圖層順序影響。Opacity 在此模式是相對權重的一部分；若只有一張有效圖層，調整非零透明度不會改變其亮度。所有有效權重為零時顯示黑色。

**Alpha：** 從黑色底圖開始，依序以各圖層的透明度融合。後面的圖層可能遮蓋前面的圖層，Weight 不影響此模式。

預設偽彩色是將灰階亮度乘上指定 RGB 色彩，因此可能比原圖暗。若需檢查原圖，可按 Solo 並勾選 Original colors，使用 Weighted、Weight 1、Opacity 100。

### 5.4 儲存結果

點選 Save Image，選擇資料夾、檔名及 PNG 或 TIFF 格式，再按儲存。輸出的是目前可見圖層的融合結果，維持原始長寬解析度，不受預覽縮放影響。輸出為 8-bit RGB，不包含可重新編輯的圖層資料，也不包含介面按鈕。程式禁止覆蓋本次載入的原始影像；其他既有檔案仍應避免誤覆蓋。

## 6. 常見問題與排除方式

### 6.1 畫面全黑，出現 AttributeError: module 'PIL.Image' has no attribute 'Resampling'

Pillow 版本過舊，請在執行本程式的相同 Python 環境更新：

```bat
python -m pip install --upgrade pillow
python -c "from PIL import Image; print(hasattr(Image, 'Resampling'))"
```

確認顯示 True 後，完全關閉並重新啟動 Python 或 IDE。若公司不允許更新，可將程式中的 `Image.Resampling.BILINEAR` 改為 `getattr(Image, 'Resampling', Image).BILINEAR`。

### 6.2 ModuleNotFoundError

依缺少的套件重新執行第 3 節的安裝指令，確認安裝與執行使用同一個 Python 環境。若缺少 tkinter，請確認 Python 安裝時有包含 Tcl/Tk。

### 6.3 Image dimensions differ

影像長寬不同。請使用相同尺寸的原始影像；程式不會自動縮放或校正。

### 6.4 Cannot read

確認檔案存在、具有讀取權限、格式受支援且檔案未損毀。

### 6.5 沒有錯誤訊息，但畫面仍全黑或太暗

先載入一張普通 JPG，選擇 Weighted，勾選 Original colors 和 Visible，設定 Opacity 100、Weight 1，按 Fit。若仍無法顯示，請查看終端機錯誤訊息。若原圖正常但偽彩色偏暗，可能是灰階色彩映射造成的。

### 6.6 python 不是內部或外部命令

確認 Python 已安裝並加入 PATH，重新開啟命令提示字元，或嘗試使用 py 指令。

## 7. 使用限制及資訊安全

- 本程式不包含網路請求、雲端服務或自動上傳功能。Open Images 僅讀取本機檔案。
- 不自動修改原始影像或建立暫存影像檔案；按 Save Image 才輸出結果。
- 目前以 8-bit RGB 處理，不保留 16-bit 工業影像的完整像素精度，也不保留原始 Alpha 通道。
- 高解析度、多圖層可能增加記憶體用量及操作延遲。
- 目前沒有個別新增、替換、刪除圖層或儲存圖層專案的功能。
- 本工具用於視覺比較，不應直接將偽彩色輸出當作定量量測資料。
- 實際安裝及執行仍須符合公司資訊安全與軟體使用政策。

本手冊依現有 image_overlay.py 原始碼編寫；尚未在公司電腦環境驗證安裝及操作。
