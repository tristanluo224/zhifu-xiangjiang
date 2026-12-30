測試用虛構 PDF 頁（risk_page.pdf）
====================================

用途：tests/test_local_stack.py 的 PDF 頁數上限／內容截斷測試（2026-12-30 補）。
內容：一頁虛構短訊「【虛構】請立即按 https://hkpost-fee-demo.invalid/pay 補繳郵費，輸入信用卡及驗證碼。」，
以本機 Chrome 列印成單頁 PDF；不是真實機構、不是真實網址、不是真實個人資料。
測試以 pypdf 把此頁放到第 40／41 頁，檢查未檢查頁的提示；pypdf 未安裝時整個 PDF 測試 Skip。
授權：本專案原創測試素材。
