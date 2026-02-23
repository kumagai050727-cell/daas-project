from fastapi import FastAPI, Query, HTTPException, BackgroundTasks
from typing import Optional
import json
import os
from datetime import datetime
from deep_translator import GoogleTranslator

from database import init_db, get_items_by_keyword, save_items
from prototype_scraper import scrape_yahoo_auctions_closed

app = FastAPI(
    title="Japan Niche Data API (Anime & TCG)",
    description="Provides real-time auction data from Japanese secondary markets.",
    version="1.0.0"
)

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/")
def read_root():
    return {
        "status": "active", 
        "message": "Welcome to Japan Niche Data API. Use /api/v1/market-price endpoint for data.",
        "documentation": "/docs"
    }

@app.get("/api/v1/market-price")
def get_market_price(
    background_tasks: BackgroundTasks,
    keyword: str = Query(..., description="Search keyword (English or Japanese)", example="pokemon lillie psa10"),
    limit: Optional[int] = Query(50, description="Number of results to return", ge=1, le=100),
    use_cache: bool = Query(True, description="Use cached data if available (faster)")
):
    """
    指定されたキーワードを自動で日本語に翻訳し、最近の落札価格データ（日本円）を取得します。
    """
    
    # 実際にはここに顧客のAPIキー認証（RapidAPI経由の場合はRapidAPIのヘッダー確認）が入ります
    
    # 1. 英語キーワードを日本語に自動翻訳する
    try:
        translated_keyword = GoogleTranslator(source='en', target='ja').translate(keyword)
        
        import re
        if re.search(r'[a-zA-Z]', keyword) and not re.search(r'[a-zA-Z]', translated_keyword):
             pass 

        print(f"Original Keyword: {keyword} -> Translated: {translated_keyword}")
    except Exception as e:
        print(f"Translation failed: {e}")
        translated_keyword = keyword # フォールバック
        
    # 2. SQLiteデータベースによるキャッシュの確認
    if use_cache:
        db_results = get_items_by_keyword(translated_keyword, limit)
        if db_results:
            print(f"Returning {len(db_results)} items from DB cache for: {translated_keyword}")
            return {
                "original_keyword": keyword,
                "translated_keyword": translated_keyword,
                "timestamp": datetime.now().isoformat(),
                "count": len(db_results),
                "currency": "JPY",
                "source": "database_cache",
                "data": db_results
            }

    # 3. キャッシュを使わない、またはDBに無い場合はリアルタイムにスクレイピングを実行
    print(f"Executing real-time scrape for: {translated_keyword}")
    try:
        results = scrape_yahoo_auctions_closed(translated_keyword)
        if not results:
            raise HTTPException(status_code=404, detail=f"No data found for: {translated_keyword}")
            
        # 取得した結果をバックグラウンドタスクで非同期にDBへ保存
        background_tasks.add_task(save_items, translated_keyword, results)
            
        return {
            "original_keyword": keyword,
            "translated_keyword": translated_keyword,
            "timestamp": datetime.now().isoformat(),
            "count": len(results[:limit]),
            "currency": "JPY",
            "source": "live_scrape",
            "data": results[:limit]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    # 開発用サーバーの起動
    print("Starting API Server on http://localhost:8000")
    print("Interactive API Docs available at http://localhost:8000/docs")
    uvicorn.run("api_server:app", host="127.0.0.1", port=8000, reload=True)
