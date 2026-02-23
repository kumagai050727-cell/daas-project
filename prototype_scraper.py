import requests
from bs4 import BeautifulSoup
import json
import time

from database import init_db, save_items

def scrape_yahoo_auctions_closed(keyword):
    """
    ヤフオクの落札相場からデータを取得するプロトタイプ関数
    """
    url = "https://auctions.yahoo.co.jp/closedsearch/closedsearch"
    params = {
        "va": keyword,
        "b": 1,
        "n": 50, # 1ページあたりの件数
    }
    # ヤフオク等、一般的なサイトはUser-Agentがないと弾かれることがあります
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    print(f"[{keyword}] の落札データを取得中...")
    try:
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()
    except Exception as e:
        print(f"リクエストエラー: {e}")
        return []
    
    soup = BeautifulSoup(response.text, "html.parser")
    
    items = []
    # 検索結果の各要素 (Product クラス)
    for product in soup.select("li.Product"):
        try:
            title_elem = product.select_one(".Product__titleLink")
            price_elem = product.select_one(".Product__priceValue")
            
            if title_elem and price_elem:
                title = title_elem.text.strip()
                # 余分な文字（円、カンマ）を取り除き数値化
                price_str = price_elem.text.strip().replace("円", "").replace(",", "")
                item_url = title_elem.get("href", "")
                
                # 金額以外が含まれている場合のエラーハンドリング
                if price_str.isdigit():
                    items.append({
                        "title": title,
                        "price_jpy": int(price_str),
                        "url": item_url
                    })
        except Exception as e:
            continue
            
    return items

if __name__ == "__main__":
    # テストとして「ポケモンカード リーリエ」で検索
    search_keyword = "ポケモンカード リーリエ PSA10"
    
    print("=" * 40)
    print("【DaaS (Data API) プロトタイプ検証】")
    print("=" * 40)
    
    # DB初期化
    init_db()
    
    results = scrape_yahoo_auctions_closed(search_keyword)
    
    if results:
        print(f"取得成功: 最新 {len(results)} 件の落札データを見つけました。")
        print("-" * 40)
        print("サンプルデータ (上位3件):")
        for i, item in enumerate(results[:3], 1):
            # Windowsコンソールの文字化け防止のため円記号(¥)をJPYに変更
            print(f"{i}. {item['title'][:40]}... / JPY {item['price_jpy']:,}")
        
        # 取得したデータをJSONに保存（APIでの出力形式）
        output_file = "scraped_data.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print("-" * 40)
        print(f"詳細データを [{output_file}] にJSON形式で保存しました。")
        
        # さらにSQLiteへ保存
        saved = save_items(search_keyword, results)
        print(f"SQLite DBに {saved} 件の新規データを保存しました。")
    else:
        print("データが取得できませんでした。")
        print("サイト側の仕様変更でHTMLセレクタが変わったか、アクセス制限の可能性があります。")
