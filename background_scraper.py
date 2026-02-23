import time
from database import init_db, save_items
from prototype_scraper import scrape_yahoo_auctions_closed

# DaaSとして提供する予定のニッチキーワードリスト
# APIサーバーで翻訳された後の「日本語キーワード」を設定しておく
KEYWORDS = [
    "ポケモンカード リーリエ PSA10",
    "遊戯王 ブルーアイズ レリーフ",
    # 需要に合わせてニッチな検索キーワードを追加可能
]

def run_background_scraping():
    print("=" * 40)
    print("【DaaS バックグラウンド定期スクレイピング開始】")
    print("=" * 40)
    
    init_db()
    
    for keyword in KEYWORDS:
        print(f"[{keyword}] のデータを定期取得中...")
        results = scrape_yahoo_auctions_closed(keyword)
        
        if results:
            saved = save_items(keyword, results)
            print(f"-> SQLite DBに {saved} 件の新規データを保存しました。")
        else:
            print(f"-> データの取得に失敗したか、新しいデータがありません。")
            
        # 連続アクセスによるアクセス制限を避けるための待機（ヤフオクへの負荷軽減）
        time.sleep(5)
        
    print("バックグラウンド更新完了。")

if __name__ == "__main__":
    run_background_scraping()
