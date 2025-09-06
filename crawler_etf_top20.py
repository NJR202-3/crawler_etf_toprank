import requests
import pandas as pd
import yfinance as yf


def get_top20_etfs(month: str = "202508") -> list:
    """
    從證交所 API 取得該月份成交金額前 20 名的 ETF 代號

    參數:
        month (str): 查詢月份 (格式 YYYYMM)

    回傳:
        list: 前 20 名 ETF 代號清單
    """
    url = f"https://www.twse.com.tw/rwd/zh/ETFReport/ETFMonthly?response=json&month={month}"
    resp = requests.get(url)
    data = resp.json()

    # 建立 DataFrame
    df = pd.DataFrame(data["data"], columns=data["fields"])

    # 刪掉空白或小計
    df = df[df["證券代號"].str.strip() != ""]

    # 成交金額轉換型態，排序取前 20
    df["成交金額(A)"] = df["成交金額(A)"].str.replace(",", "").astype(float)
    df_top20 = df.sort_values("成交金額(A)", ascending=False).head(20)

    top20_codes = df_top20["證券代號"].tolist()
    print("前 20 ETF：", top20_codes)

    return top20_codes


def get_etf_history(top20_codes: list, start_date: str, end_date: str, output_csv: str = "etf_history.csv"):
    """
    根據前 20 名 ETF 清單，下載歷史價格並整理成一份 DataFrame

    參數:
        top20_codes (list): ETF 代號清單
        start_date (str): 起始日期
        end_date (str): 結束日期
        output_csv (str): 匯出的 CSV 檔名
    """
    final_df = pd.DataFrame()

    for code in top20_codes:
        ticker = f"{code}.TW"
        print(f"下載 {ticker} 的數據中...")

        try:
            hist = yf.download(ticker, start=start_date, end=end_date, auto_adjust=False)
        except Exception as e:
            print(f"⚠️ {ticker} 下載失敗: {e}")
            continue

        if hist.empty or "Volume" not in hist.columns:
            print(f"⚠️ {ticker} 沒有效價格資料，跳過")
            continue

        # 去掉成交量為 0，缺值補前值
        hist = hist[hist["Volume"] > 0].ffill()

        # 多層欄位處理
        if isinstance(hist.columns, pd.MultiIndex):
            hist.columns = hist.columns.droplevel(1)

        # 股價四捨五入
        price_cols = ["Open", "High", "Low", "Close"]
        if "Adj Close" in hist.columns:
            hist.rename(columns={"Adj Close": "Adj_Close"}, inplace=True)
            price_cols.append("Adj_Close")
        hist[price_cols] = hist[price_cols].round(2)

        # Volume 整數化
        hist["Volume"] = hist["Volume"].fillna(0).astype(int)

        # 日期格式化
        hist.index = hist.index.strftime("%Y-%m-%d")

        # 重置索引，加上 etf_id
        hist.reset_index(inplace=True)
        hist.insert(0, "etf_id", ticker)
        hist.columns = hist.columns.str.lower()

        final_df = pd.concat([final_df, hist], ignore_index=True)

    # 匯出 CSV
    if not final_df.empty:
        final_df.to_csv(output_csv, index=False, encoding="utf-8")
        print(f"✅ 歷史資料已存 {output_csv}, 共 {len(final_df)} 筆")
    else:
        print("⚠️ 沒抓到任何歷史資料")

    return final_df


# ------------------------------
# 主程式執行範例
# ------------------------------
if __name__ == "__main__":
    month = "202508"
    top20 = get_top20_etfs(month)

    start_date = "2020-09-01"
    end_date = "2025-08-31"
    final_df = get_etf_history(top20, start_date, end_date)